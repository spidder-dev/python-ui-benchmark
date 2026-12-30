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
    reload     test 9: save a change in the app's file, and time until the open page shows it (development mode)

"spidder-api" is spidder with a FastAPI backend: the data stays on the server and every search asks it (test 3),
as the server frameworks do. "spidder" holds its data in the page and searches there.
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
RESULTS = pathlib.Path(os.environ.get("RESULTS", HERE / "results"))   # another folder keeps a second pass apart
HOT = ["spidder", "fasthtml", "shiny", "dash", "nicegui", "gradio", "reflex", "panel", "streamlit"]   # the reload test
ALL = ["spidder", "spidder-api", "pyodide", "fasthtml", "shiny", "dash", "nicegui", "gradio", "reflex", "panel", "streamlit"]
PORTS = {"streamlit": 8500, "spidder": 8501, "gradio": 8502, "dash": 8503, "nicegui": 8504, "reflex": 8505, "pyodide": 8507,
         "fasthtml": 8509, "panel": 8510, "shiny": 8511, "spidder-api": 8512}
VARIANTS = {   # variant: (apps folder, data file, unit, wait for a table)
    "base": ("apps", "data.py", "people", False),
    "big": ("apps", "data_big.py", "people", False),
    "table": ("apps_table", "data_table.py", "rows", True),
}
ENTER = {"streamlit", "gradio"}   # these two search on Enter (see apps/*/app.py); the rest as you type
SHADOW = {"panel"}                # draws its widgets inside shadow roots, so the test must look inside them
PAUSE = {"shiny": 250, "reflex": 300}   # ms these wait after the last key before they search, by default
KEEPS = {"nicegui"}   # remembers keys typed before its WebSocket is open and sends them then, so the test types once
TABLE_VENV = {"dash": "dash-table", "shiny": "shiny-table", "panel": "panel-table"}   # the table test needs dash[ag-grid], and pandas for the others
CDN = {"fasthtml": "https://cdn.jsdelivr.net/"}   # its page loads htmx and Pico CSS from a CDN: nginx serves the same files
CDN_FILES = VENVS / "cdn"


def expected(variant):
    folder, data, unit, table = VARIANTS[variant]
    ns = {}
    exec((HERE / "apps" / data).read_text(), ns)
    rows = ns.get("PEOPLE") or ns["ROWS"]
    hits = sum("eng" in r["name"].lower() or "eng" in r["role"].lower() for r in rows)
    return {"total": len(rows), "hits": hits, "unit": unit, "table": table}


def page_args(name, variant):
    """What measure.js looks for on this app's page."""
    a = {**expected(variant), "enter": name in ENTER, "shadow": name in SHADOW, "pause": PAUSE.get(name, 0), "keeps": name in KEEPS}
    if name == "spidder-api" and variant == "table":   # DataTable brings its own search box and count
        a.update({"box": '[type="search"]', "totalText": f"of {a['total']:,}", "hitsText": f"of {a['hits']:,}", "pause": 250})
    return a


def workdir(name, variant):
    """A copy of the app with the variant's data as its data.py."""
    folder, data, _, _ = VARIANTS[variant]
    src = HERE / folder / name
    dst = WORK / variant / name
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".web", ".states", "dist", "__pycache__", "reflex.lock", "data.py"))
    target = dst / "bench" / "data.py" if name == "reflex" else dst / "data.py"
    shutil.copy(HERE / "apps" / data, target)
    return dst


def build_static(name, work):
    """Builds a static app; returns (folder to serve, build seconds)."""
    out = work / "dist"
    t = time.time()
    if name.startswith("spidder"):
        subprocess.run([SPIDDER, "build", "app.py", "--out-dir", str(out)], cwd=work, check=True, capture_output=True)
    else:
        out.mkdir()
        for f in ["index.html", "main.py", "data.py"]:
            shutil.copy(work / f, out / f)
        for f in ["pyodide.js", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]:
            shutil.copy(PYODIDE / f, out / f)
    return out, time.time() - t


def command(name, work, port, variant):
    fw = name

    def py(fw):
        venv = TABLE_VENV.get(fw, fw) if variant == "table" else fw
        return str(VENVS / f"venv-{venv}" / "bin" / "python")

    if fw in ("spidder", "pyodide"):
        out, _ = build_static(name, work)
        return [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1", "-d", str(out)]
    if fw == "spidder-api":
        build_static(name, work)
        return [py(fw), "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"]
    if fw == "panel":
        return [py(fw), "-m", "panel", "serve", "app.py", "--port", str(port), "--address", "127.0.0.1", "--index", "app", "--allow-websocket-origin", "*"]
    if fw == "shiny":
        return [py(fw), "-m", "shiny", "run", "app.py", "--port", str(port)]
    if fw == "streamlit":
        return [py(fw), "-m", "streamlit", "run", "app.py", "--server.port", str(port), "--server.headless", "true", "--browser.gatherUsageStats", "false"]
    if fw == "reflex":
        return [str(VENVS / "venv-reflex/bin/reflex"), "run", "--env", "prod", "--single-port", "--frontend-port", str(port), "--backend-port", str(port)]
    return [py(fw), "app.py"]


# Each framework's own development mode, as its documentation gives it. DEV: changes to the app's file; dev_command: the command.
DEV = {
    "fasthtml": [("fast_app()", "fast_app(live=True)"), ("reload=False", "reload=True")],
    "dash": [("debug=False", "debug=True")],
    "nicegui": [("reload=False", "reload=True")],
}
DEV_ENV = {"panel": {"PYTHONPATH": str(VENVS / "dev-extra")}}   # Panel's documentation asks for `watchfiles` with --dev


def dev_command(name, work, port):
    py = str(VENVS / f"venv-{name}" / "bin" / "python")
    app = work / "app.py"
    for old, new in DEV.get(name, []):
        text = app.read_text()
        assert old in text, (name, old)
        app.write_text(text.replace(old, new))
    if name == "spidder":
        return [SPIDDER, "dev", "app.py", "--port", str(port)]
    if name == "gradio":
        return [str(VENVS / "venv-gradio/bin/gradio"), "app.py"]
    if name == "reflex":
        return [str(VENVS / "venv-reflex/bin/reflex"), "run", "--frontend-port", str(port), "--backend-port", str(port + 100)]
    return command(name, work, port, "base") + {"shiny": ["--reload"], "panel": ["--dev"], "streamlit": ["--server.runOnSave", "true"]}.get(name, [])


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
NGINX_CONF = ("user root;\n" if os.geteuid() == 0 else "") + """worker_processes 1;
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
    {cdn}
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


CDN_CONF = '''location /cdn/ {{ alias {files}/; types {{ text/css css; text/javascript js; }} }}
    sub_filter '{address}' '/cdn/';
    sub_filter_once off;'''
SHAPERS = {}   # app url -> its shaper's control address


class Server:
    def __init__(self, name, variant, dev=False):
        # in development mode the browser talks to the app itself, as it does on a developer's machine. (nginx stays
        # for FastHTML, only to serve the files its page loads from a CDN, which this machine can't reach)
        PROXY, SHAPER = (name in CDN, False) if dev else (globals()["PROXY"], globals()["SHAPER"])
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
        self.app_file = work / "bench/bench.py" if name == "reflex" else work / "app.py"
        cmd = dev_command(name, work, self.port) if dev else command(name, work, self.port, variant)   # builds static apps first
        self.log = open(VENVS / f"server-{'dev' if dev else variant}-{name}.log", "w")
        t = time.time()
        env = {**self.env(), **(DEV_ENV.get(name, {}) if dev else {})}
        if PROXY and name == "reflex":   # Reflex's documented setup behind a proxy: tell it its public address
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
            (d / "nginx.conf").write_text(NGINX_CONF.format(dir=d, port=self.proxy_port, upstream=self.port,
                                                                        cdn=CDN_CONF.format(files=CDN_FILES, address=CDN[name]) if name in CDN else ""))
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


def suite_main(name):
    s = Server(name, "base")
    try:
        a = {**page_args(name, "base"), "url": s.url}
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
    s = Server(name, variant)
    try:
        a = {**page_args(name, variant), "url": s.url}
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
        v = measure({**page_args(name, "base"), "url": s.url, "mode": "axe"})[0]["violations"]
        by = {}
        for x in v:
            by[x["impact"]] = by.get(x["impact"], 0) + x["nodes"]
        return {"rules_failed": len(v), "elements_by_impact": by, "violations": v}
    finally:
        s.stop()


def suite_crowd(name):
    s = Server(name, "base")
    try:
        a = {**page_args(name, "base"), "url": s.url, "mode": "crowd", "n": 30, "k": 10}
        seen, result = watch(a, s, {"START": 0, "DONE": 0})
        cpu_s = seen["DONE"][1] - seen["START"][1]
        wall = seen["DONE"][2] - seen["START"][2]
        return {**result, "server_cpu_s": round(cpu_s, 2), "server_cpu_pct_of_one_core": round(100 * cpu_s / wall, 1)}
    finally:
        s.stop()


def suite_reload(name):
    if name in ("spidder-api", "pyodide"):
        raise RuntimeError("no development mode of its own")
    s = Server(name, "base", dev=True)
    try:
        return measure({**page_args(name, "base"), "url": s.url, "mode": "reload", "runs": int(os.environ.get("SAVES", "5")), "file": str(s.app_file)})
    finally:
        s.stop()


def loc(path):
    n = 0
    for f in sorted(path.rglob("*")):
        if f.is_file() and f.name != "data.py" and f.suffix in (".py", ".html", ".js") and "__pycache__" not in f.parts and ".web" not in f.parts:
            n += sum(1 for l in f.read_text().splitlines() if l.strip() and not l.strip().startswith("#"))
    return n


def du(path):
    return sum(f.stat().st_size for f in pathlib.Path(path).rglob("*") if f.is_file() and not f.is_symlink()) / 1e6


def suite_footprint(name):
    fw = name
    r = {"app_lines": loc(HERE / "apps" / fw), "table_app_lines": loc(HERE / "apps_table" / fw)}
    if fw == "pyodide":
        r.update({"install_mb": round(du(PYODIDE), 1), "packages": 1})
    else:
        venv = VENVS / f"venv-{fw}"   # the whole environment: spidder's compiler is a binary in bin/
        listed = subprocess.run(["uv", "pip", "list", "--python", str(venv / "bin/python"), "--format", "json"], capture_output=True, text=True)
        pkgs = [p["name"] for p in json.loads(listed.stdout) if p["name"].lower() not in ("psutil", "pip")]
        r.update({"install_mb": round(du(venv), 1), "packages": len(pkgs)})
    s = Server(name, "base")
    try:
        r["server_start_s"] = round(s.start_s, 2)
        if fw == "reflex":   # its first run downloads React and the rest of its JavaScript into the project
            r["project_mb"] = round(du(WORK / "base" / name / ".web"), 1)
    finally:
        s.stop()
    if fw in ("spidder", "spidder-api", "pyodide"):
        _, secs = build_static(name, workdir(name, "base"))
        r["build_s"] = round(secs, 2)
    return r


SUITES = {
    "main": suite_main,
    "big": lambda n: suite_loads(n, "big", ["desktop", "phone"], 3),
    "table": lambda n: suite_loads(n, "table", ["desktop", "phone"], 3),
    "far": lambda n: suite_loads(n, "base", ["far"], 3),
    "seo": suite_seo,
    "a11y": suite_a11y,
    "footprint": suite_footprint,
    "crowd": suite_crowd,
    "reload": suite_reload,
}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", action="append", required=True, choices=list(SUITES))
    ap.add_argument("names", nargs="*")
    args = ap.parse_args()
    for suite in args.suite:
        path = RESULTS / ("results.json" if suite == "main" else f"{suite}.json")
        results = json.loads(path.read_text()) if path.exists() else {}
        for name in args.names or (HOT if suite == "reload" else ALL):
            print(f"== {suite} {name}", flush=True)
            try:
                results[name] = SUITES[suite](name)
            except Exception as e:
                results[name] = {"error": str(e)[:300]}
            print(json.dumps(results[name])[:300], flush=True)
            path.write_text(json.dumps(results, indent=1))
