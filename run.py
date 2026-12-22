"""Runs the benchmark: each framework's app is started, measured with measure.js, and stopped.

    BENCH_VENVS=/path/to/venvs SPIDDER=/path/to/spidder python3 run.py --suite main [framework ...]

Suites (results/<suite>.json, and a table in results/<suite>.md):

    main       the 200-person app: download, content, usable, search, server CPU and memory
    big        test 1: the same app with 5,000 people
    table      test 2: a 1,000-row table, with each framework's own table component
    far        test 4: a good connection far from the server (300 ms away)
    seo        test 5: is the content in the HTML, before any JavaScript runs?
    a11y       test 6: axe-core's WCAG 2.1 A/AA audit
    footprint  test 7: install size, packages, lines of code, start and build time
    crowd      test 8: 30 users searching at once on this one machine

"spidder-prerender" is spidder built with `--prerender` (test 3): name it to include it.
Every app is measured through the same nginx with gzip on (PROXY=0 measures each server directly), and
through shaper.py, which makes the phone and far networks slow for every kind of traffic, WebSockets
included (SHAPER=0 uses Chrome's own emulation instead, which doesn't slow WebSocket messages). The
server CPU and memory figures are the app's own, without nginx or the shaper.
Reflex's server start includes the production build `reflex run --env prod` does each time it starts.
BENCH_VENVS holds one virtualenv per framework (venv-streamlit, venv-gradio, ..., venv-spidder for the
footprint); SPIDDER is the spidder command; PYODIDE is the folder of the `pyodide` npm package.
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import signal
import statistics
import subprocess
import sys
import time
import urllib.request

import psutil

HERE = pathlib.Path(__file__).resolve().parent
VENVS = pathlib.Path(os.environ["BENCH_VENVS"])
WORK = VENVS / "work"
SPIDDER = os.environ.get("SPIDDER", "spidder")
PYODIDE = pathlib.Path(os.environ.get("PYODIDE", VENVS / "pyo/node_modules/pyodide"))
RUNS = int(os.environ.get("RUNS", "5"))
SESSIONS = int(os.environ.get("SESSIONS", "20"))
ALL = ["spidder", "pyodide", "streamlit", "gradio", "dash", "nicegui", "reflex"]
PORTS = {"spidder": 8501, "spidder-prerender": 8508, "pyodide": 8507, "streamlit": 8500, "gradio": 8502, "dash": 8503, "nicegui": 8504, "reflex": 8505}
VARIANTS = {   # variant: (apps folder, data file, unit, wait for a table)
    "base": ("apps", "data.py", "people", False),
    "big": ("apps", "data_big.py", "people", False),
    "table": ("apps_table", "data_table.py", "rows", True),
}
ENTER = {"streamlit", "gradio"}   # these two search on Enter (see apps/*/app.py); the rest as you type


def source(name):
    return "spidder" if name == "spidder-prerender" else name


def expected(variant):
    folder, data, unit, table = VARIANTS[variant]
    ns = {}
    exec((HERE / "apps" / data).read_text(), ns)
    rows = ns.get("PEOPLE") or ns["ROWS"]
    hits = sum("eng" in r["name"].lower() or "eng" in r["role"].lower() for r in rows)
    return {"total": len(rows), "hits": hits, "unit": unit, "table": table}


def workdir(name, variant):
    """A copy of the app with the variant's data as its data.py."""
    folder, data, _, _ = VARIANTS[variant]
    src = HERE / folder / source(name)
    dst = WORK / variant / name
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".web", ".states", "dist", "__pycache__", "reflex.lock", "data.py"))
    target = dst / "bench" / "data.py" if source(name) == "reflex" else dst / "data.py"
    shutil.copy(HERE / "apps" / data, target)
    return dst


def build_static(name, work):
    """Builds a static app; returns (folder to serve, build seconds)."""
    out = work / "dist"
    t = time.time()
    if source(name) == "spidder":
        cmd = [SPIDDER, "build", "app.py", "--out-dir", str(out)] + (["--prerender"] if name == "spidder-prerender" else [])
        subprocess.run(cmd, cwd=work, check=True, capture_output=True)
    else:
        out.mkdir()
        for f in ["index.html", "main.py", "data.py"]:
            shutil.copy(work / f, out / f)
        for f in ["pyodide.js", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]:
            shutil.copy(PYODIDE / f, out / f)
    return out, time.time() - t


def py(fw):
    return str(VENVS / f"venv-{fw}" / "bin" / "python")


def command(name, work, port):
    fw = source(name)
    if fw in ("spidder", "pyodide"):
        out, _ = build_static(name, work)
        return [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1", "-d", str(out)]
    if fw == "streamlit":
        return [py(fw), "-m", "streamlit", "run", "app.py", "--server.port", str(port), "--server.headless", "true", "--browser.gatherUsageStats", "false"]
    if fw == "reflex":
        return [str(VENVS / "venv-reflex/bin/reflex"), "run", "--env", "prod", "--single-port", "--frontend-port", str(port), "--backend-port", str(port)]
    return [py(fw), "app.py"]


def tree(proc):
    p = psutil.Process(proc.pid)
    return [p] + p.children(recursive=True)


def tree_rss(proc):
    try:
        return sum(x.memory_info().rss for x in tree(proc) if x.is_running()) / 2**20
    except psutil.NoSuchProcess:
        return float("nan")


def tree_cpu(proc):
    return sum(sum(x.cpu_times()[:2]) for x in tree(proc) if x.is_running())


def wait_http(url, timeout=600):
    end = time.time() + timeout
    while time.time() < end:
        try:
            urllib.request.urlopen(url, timeout=3)
            return
        except Exception:
            time.sleep(0.2)
    raise TimeoutError(url)


PROXY = os.environ.get("PROXY", "1") != "0"   # every app behind the same gzip proxy (nginx), as in production
SHAPER = PROXY and os.environ.get("SHAPER", "1") != "0"   # and behind shaper.py, which slows every kind of traffic
NGINX_CONF = """worker_processes 1;
pid {dir}/nginx.pid;
error_log {dir}/error.log warn;
events {{ worker_connections 1024; }}
http {{
  access_log off;
  client_body_temp_path {dir}/body; proxy_temp_path {dir}/proxy; fastcgi_temp_path {dir}/fastcgi;
  uwsgi_temp_path {dir}/uwsgi; scgi_temp_path {dir}/scgi;
  gzip on; gzip_comp_level 6; gzip_min_length 256; gzip_proxied any; gzip_vary on;
  gzip_types text/plain text/css text/javascript application/javascript application/json application/wasm
             application/octet-stream text/x-python image/svg+xml;
  map $http_upgrade $connection_upgrade {{ default upgrade; '' close; }}
  server {{
    listen 127.0.0.1:{port};
    location / {{
      proxy_pass http://127.0.0.1:{upstream};
      proxy_http_version 1.1;
      proxy_set_header Upgrade $http_upgrade;
      proxy_set_header Connection $connection_upgrade;
      proxy_set_header Host $http_host;
      proxy_buffering off;
      proxy_read_timeout 3600s;
    }}
  }}
}}
"""


SHAPERS = {}   # app url -> its shaper's control address


class Server:
    def __init__(self, name, variant):
        self.name, self.variant = name, variant
        self.port = PORTS[name]
        self.proxy_port, self.shape_port, self.control_port = self.port + 1000, self.port + 2000, self.port + 3000
        self.app_url = f"http://127.0.0.1:{self.port}/"
        self.proxy_url = f"http://127.0.0.1:{self.proxy_port}/"
        self.url = f"http://127.0.0.1:{self.shape_port}/" if SHAPER else self.proxy_url if PROXY else self.app_url
        self.shaper_control = f"http://127.0.0.1:{self.control_port}" if SHAPER else None
        self.nginx = self.shaper = None
        for port in (self.port, self.proxy_port, self.shape_port, self.control_port):
            if any(c.laddr.port == port and c.status == psutil.CONN_LISTEN for c in psutil.net_connections("tcp")):
                raise RuntimeError(f"port {port} is already in use: stop whatever is on it first")
        work = workdir(name, variant)
        cmd = command(name, work, self.port)   # builds static apps first
        self.log = open(VENVS / f"server-{variant}-{name}.log", "w")
        t = time.time()
        env = self.env()
        if PROXY and source(name) == "reflex":   # Reflex's documented setup behind a proxy: tell it its public address
            env["REFLEX_API_URL"] = env["REFLEX_DEPLOY_URL"] = self.url.rstrip("/")
        self.proc = subprocess.Popen(cmd, cwd=work, stdout=self.log, stderr=subprocess.STDOUT, start_new_session=True, env=env)
        wait_http(self.app_url)
        self.start_s = time.time() - t
        if self.proc.poll() is not None:
            raise RuntimeError(f"{name}'s server exited; see its log")
        if PROXY:
            d = VENVS / f"nginx-{self.proxy_port}"
            shutil.rmtree(d, ignore_errors=True)
            d.mkdir(parents=True)
            (d / "nginx.conf").write_text(NGINX_CONF.format(dir=d, port=self.proxy_port, upstream=self.port))
            self.nginx = subprocess.Popen(["nginx", "-c", str(d / "nginx.conf"), "-g", "daemon off;"], stdout=self.log,
                                          stderr=subprocess.STDOUT, start_new_session=True)
            wait_http(self.proxy_url, timeout=30)
        if SHAPER:
            self.shaper = subprocess.Popen([sys.executable, str(HERE / "shaper.py"), str(self.shape_port), str(self.proxy_port), str(self.control_port)],
                                           stdout=self.log, stderr=subprocess.STDOUT, start_new_session=True)
            wait_http(self.url, timeout=30)
            SHAPERS[self.url] = self.shaper_control

    @staticmethod
    def env():
        return {**os.environ, "PATH": f"/root/.bun/bin:{os.environ['PATH']}", "GRADIO_ANALYTICS_ENABLED": "False", "REFLEX_TELEMETRY_ENABLED": "False"}

    def stop(self):
        if self.shaper:
            self.shaper.terminate()
            self.shaper.wait(timeout=10)
        if self.nginx:
            self.nginx.terminate()
            self.nginx.wait(timeout=10)
        for sig in (signal.SIGTERM, signal.SIGKILL):
            try:
                os.killpg(self.proc.pid, sig)
            except ProcessLookupError:
                return
            time.sleep(2)


def measure(args):
    args = {**args, "shaper": SHAPERS.get(args.get("url"))}
    out = subprocess.run(["node", str(HERE / "measure.js"), json.dumps(args)], capture_output=True, text=True, timeout=3600)
    rows = [json.loads(l) for l in out.stdout.splitlines() if l.startswith("{")]
    for r in rows:
        if "error" in r:
            raise RuntimeError(r["error"])
    return rows


def watch(args, server, marks):
    """Runs measure.js in a mode that prints marks; reads the server at each mark."""
    args = {**args, "shaper": SHAPERS.get(args.get("url"))}
    m = subprocess.Popen(["node", str(HERE / "measure.js"), json.dumps(args)], stdout=subprocess.PIPE, text=True)
    seen, result = {}, None
    for line in m.stdout:
        key = line.strip()
        if key in marks:
            time.sleep(marks[key])
            seen[key] = (tree_rss(server.proc), tree_cpu(server.proc), time.time())
        elif line.startswith("{"):
            result = json.loads(line)
        if key == list(marks)[-1] and args["mode"] != "crowd":
            break
    m.kill()
    m.wait()
    if result and "error" in result:
        raise RuntimeError(result["error"])
    return seen, result


def suite_main(name, base):
    with_server = Server(name, "base")
    s = with_server
    try:
        enter = source(name) in ENTER
        a = {**base, "url": s.url, "enter": enter}
        measure({**a, "mode": "load", "runs": 1})   # warm-up
        r = {
            "desktop": measure({**a, "mode": "load", "runs": RUNS, "profile": "desktop"}),
            "phone": measure({**a, "mode": "load", "runs": RUNS, "profile": "phone"}),
            "search": measure({**a, "mode": "interact", "runs": RUNS, "profile": "desktop"}),
            "search_phone": measure({**a, "mode": "interact", "runs": RUNS, "profile": "phone"}),
        }
        seen, _ = watch({**a, "mode": "cpu"}, s, {"START": 1, "DONE": 0})
        r["cpu"] = {"server_cpu_ms_per_search": round((seen["DONE"][1] - seen["START"][1]) * 1000 / 100, 2)}
        seen, _ = watch({**a, "mode": "sessions", "n": SESSIONS + 1}, s, {"FIRST": 2.5, "READY": 3})
        r["memory"] = {"mb_per_extra_session": round((seen["READY"][0] - seen["FIRST"][0]) / SESSIONS, 2)}
        r["server_idle_rss_mb"] = round(tree_rss(s.proc), 1)
        return r
    finally:
        s.stop()


def suite_loads(name, variant, profiles, runs):
    base = expected(variant)
    s = Server(name, variant)
    try:
        a = {**base, "url": s.url, "enter": source(name) in ENTER}
        measure({**a, "mode": "load", "runs": 1, "profile": "desktop"})   # warm-up
        r = {}
        for p in profiles:
            r[f"load_{p}"] = measure({**a, "mode": "load", "runs": runs, "profile": p})
            r[f"search_{p}"] = measure({**a, "mode": "interact", "runs": runs, "profile": p})
        return r
    finally:
        s.stop()


def suite_seo(name):
    s = Server(name, "base")
    try:
        html = urllib.request.urlopen(s.url, timeout=30).read().decode("utf-8", "replace")
        text = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>|<[^>]+>", " ", html)
        return {"html_bytes": len(html), "first_person_in_html": "Ada Lovelace" in text, "count_in_html": "200 people" in text,
                "title": (re.search(r"<title>(.*?)</title>", html) or [None, ""])[1]}
    finally:
        s.stop()


def suite_a11y(name):
    s = Server(name, "base")
    try:
        v = measure({**expected("base"), "url": s.url, "mode": "axe"})[0]["violations"]
        by = {}
        for x in v:
            by[x["impact"]] = by.get(x["impact"], 0) + x["nodes"]
        return {"rules_failed": len(v), "elements_by_impact": by, "violations": v}
    finally:
        s.stop()


def suite_crowd(name):
    s = Server(name, "base")
    try:
        a = {**expected("base"), "url": s.url, "enter": source(name) in ENTER, "mode": "crowd", "n": 30, "k": 10}
        seen, result = watch(a, s, {"START": 0, "DONE": 0})
        cpu_s = seen["DONE"][1] - seen["START"][1]
        wall = seen["DONE"][2] - seen["START"][2]
        return {**result, "server_cpu_s": round(cpu_s, 2), "server_cpu_pct_of_one_core": round(100 * cpu_s / wall, 1)}
    finally:
        s.stop()


def loc(path):
    n = 0
    for f in sorted(path.rglob("*")):
        if f.is_file() and f.name != "data.py" and f.suffix in (".py", ".html", ".js") and "__pycache__" not in f.parts and ".web" not in f.parts:
            n += sum(1 for l in f.read_text().splitlines() if l.strip() and not l.strip().startswith("#"))
    return n


def du(path):
    return sum(f.stat().st_size for f in pathlib.Path(path).rglob("*") if f.is_file() and not f.is_symlink()) / 2**20


def suite_footprint(name):
    fw = source(name)
    r = {"app_lines": loc(HERE / "apps" / fw), "table_app_lines": loc(HERE / "apps_table" / fw)}
    if fw == "pyodide":
        r.update({"install_mb": round(du(PYODIDE), 1), "packages": 1})
    else:
        venv = VENVS / f"venv-{fw}"   # the whole environment: spidder's compiler is a binary in bin/
        listed = subprocess.run(["uv", "pip", "list", "--python", str(venv / "bin/python"), "--format", "json"], capture_output=True, text=True)
        pkgs = [p["name"] for p in json.loads(listed.stdout) if p["name"].lower() not in ("psutil", "pip")]
        r.update({"install_mb": round(du(venv), 1), "packages": len(pkgs)})
    if fw == "spidder":   # the first `spidder build` downloads Tailwind's standalone program and caches it
        r["first_build_download_mb"] = round(du(pathlib.Path.home() / ".cache" / "spidder"), 1)
    s = Server(name, "base")
    try:
        r["server_start_s"] = round(s.start_s, 2)
    finally:
        s.stop()
    if fw in ("spidder", "pyodide"):
        _, secs = build_static(name, workdir(name, "base"))
        r["build_s"] = round(secs, 2)
    return r


SUITES = {
    "main": lambda n: suite_main(n, expected("base")),
    "big": lambda n: suite_loads(n, "big", ["desktop", "phone"], 3),
    "table": lambda n: suite_loads(n, "table", ["desktop", "phone"], 3),
    "far": lambda n: suite_loads(n, "base", ["far"], 3),
    "seo": suite_seo,
    "a11y": suite_a11y,
    "footprint": suite_footprint,
    "crowd": suite_crowd,
}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", action="append", required=True, choices=list(SUITES))
    ap.add_argument("names", nargs="*")
    args = ap.parse_args()
    for suite in args.suite:
        path = HERE / "results" / ("results.json" if suite == "main" else f"{suite}.json")
        results = json.loads(path.read_text()) if path.exists() else {}
        for name in args.names or ALL:
            print(f"== {suite} {name}", flush=True)
            try:
                results[name] = SUITES[suite](name)
            except Exception as e:
                results[name] = {"error": str(e)[:300]}
            print(json.dumps(results[name])[:300], flush=True)
            path.write_text(json.dumps(results, indent=1))
