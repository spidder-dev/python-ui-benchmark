"""Runs the benchmark: each framework's app is started, measured with measure.js, and stopped.

    BENCH_VENVS=/path/to/venvs SPIDDER=/path/to/spidder python3 run.py [framework ...]

BENCH_VENVS holds one virtualenv per framework (venv-streamlit, venv-gradio, ...); SPIDDER is the
spidder command; PYODIDE is the folder of the `pyodide` npm package. Results go to
results/results.json (raw runs) and results/results.md (medians).
"""
import json
import os
import pathlib
import shutil
import signal
import statistics
import subprocess
import sys
import time
import urllib.request

import psutil

HERE = pathlib.Path(__file__).resolve().parent
APPS = HERE / "apps"
VENVS = pathlib.Path(os.environ["BENCH_VENVS"])
SPIDDER = os.environ.get("SPIDDER", "spidder")
PYODIDE = pathlib.Path(os.environ.get("PYODIDE", VENVS / "pyo/node_modules/pyodide"))
RUNS = int(os.environ.get("RUNS", "5"))
SESSIONS = int(os.environ.get("SESSIONS", "20"))


def py(fw):
    return str(VENVS / f"venv-{fw}" / "bin" / "python")


def static_dir(name):
    """The folder a static app is served from, built fresh."""
    out = VENVS / f"serve-{name}"
    shutil.rmtree(out, ignore_errors=True)
    if name == "spidder":
        subprocess.run([SPIDDER, "build", "app.py", "--out-dir", str(out)], cwd=APPS / "spidder", check=True, capture_output=True)
    else:
        out.mkdir()
        for f in ["index.html", "main.py", "data.py"]:
            shutil.copy(APPS / "pyodide" / f, out / f)
        for f in ["pyodide.js", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]:
            shutil.copy(PYODIDE / f, out / f)
    return out


FRAMEWORKS = {
    # name: (command, cwd, url)
    "spidder": (lambda: [sys.executable, "-m", "http.server", "8501", "--bind", "127.0.0.1", "-d", str(static_dir("spidder"))], HERE, "http://127.0.0.1:8501/"),
    "pyodide": (lambda: [sys.executable, "-m", "http.server", "8507", "--bind", "127.0.0.1", "-d", str(static_dir("pyodide"))], HERE, "http://127.0.0.1:8507/"),
    "streamlit": (lambda: [py("streamlit"), "-m", "streamlit", "run", "app.py", "--server.port", "8500", "--server.headless", "true",
                           "--browser.gatherUsageStats", "false"], APPS / "streamlit", "http://127.0.0.1:8500/"),
    "gradio": (lambda: [py("gradio"), "app.py"], APPS / "gradio", "http://127.0.0.1:8502/"),
    "dash": (lambda: [py("dash"), "app.py"], APPS / "dash", "http://127.0.0.1:8503/"),
    "nicegui": (lambda: [py("nicegui"), "app.py"], APPS / "nicegui", "http://127.0.0.1:8504/"),
    "reflex": (lambda: [str(VENVS / "venv-reflex/bin/reflex"), "run", "--env", "prod", "--single-port", "--frontend-port", "8505", "--backend-port", "8505"],
               APPS / "reflex", "http://127.0.0.1:8505/"),
}


def tree_rss(proc):
    """Resident memory of a server and all its child processes, in MB."""
    try:
        p = psutil.Process(proc.pid)
        procs = [p] + p.children(recursive=True)
        return sum(x.memory_info().rss for x in procs if x.is_running()) / 2**20
    except psutil.NoSuchProcess:
        return float("nan")


def wait_http(url, timeout=300):
    end = time.time() + timeout
    while time.time() < end:
        try:
            urllib.request.urlopen(url, timeout=3)
            return
        except Exception:
            time.sleep(1)
    raise TimeoutError(url)


def measure(args):
    out = subprocess.run(["node", str(HERE / "measure.js"), json.dumps(args)], capture_output=True, text=True, timeout=1800)
    rows = [json.loads(l) for l in out.stdout.splitlines() if l.startswith("{")]
    for r in rows:
        if "error" in r:
            raise RuntimeError(r["error"])
    return rows


def sessions(url, server):
    """Memory the server needs for each extra open session."""
    env = dict(os.environ)
    m = subprocess.Popen(["node", str(HERE / "measure.js"), json.dumps({"url": url, "mode": "sessions", "n": SESSIONS + 1})],
                         stdout=subprocess.PIPE, text=True, env=env)
    base = None
    for line in m.stdout:
        if line.startswith("FIRST"):
            time.sleep(2.5)
            base = tree_rss(server)
        if line.startswith("READY"):
            time.sleep(3)
            full = tree_rss(server)
            break
    m.kill()
    return {"rss_1_session_mb": round(base, 1), f"rss_{SESSIONS + 1}_sessions_mb": round(full, 1),
            "mb_per_extra_session": round((full - base) / SESSIONS, 2)}


def tree_cpu(proc):
    p = psutil.Process(proc.pid)
    return sum(sum(x.cpu_times()[:2]) for x in [p] + p.children(recursive=True) if x.is_running())


def server_cpu(url, server, enter):
    """Server CPU time per search: 100 changes of the search box (50 searches, 50 clears)."""
    m = subprocess.Popen(["node", str(HERE / "measure.js"), json.dumps({"url": url, "mode": "cpu", "enter": enter})], stdout=subprocess.PIPE, text=True)
    start = None
    for line in m.stdout:
        if line.startswith("START"):
            time.sleep(1)
            start = tree_cpu(server)
        if line.startswith("DONE"):
            end = tree_cpu(server)
            break
    m.kill()
    return {"server_cpu_ms_per_search": round((end - start) * 1000 / 100, 2)}


def run(name):
    cmd, cwd, url = FRAMEWORKS[name]
    port = int(url.rsplit(":", 1)[1].strip("/"))
    if any(c.laddr.port == port and c.status == psutil.CONN_LISTEN for c in psutil.net_connections("tcp")):
        raise RuntimeError(f"port {port} is already in use: stop whatever is on it first")
    enter = name in ("streamlit", "gradio")   # these two search on Enter (see apps/*/app.py); the rest as you type
    log = open(VENVS / f"server-{name}.log", "w")
    server = subprocess.Popen(cmd(), cwd=cwd, stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
                              env={**os.environ, "PATH": f"/root/.bun/bin:{os.environ['PATH']}", "GRADIO_ANALYTICS_ENABLED": "False",
                                   "REFLEX_TELEMETRY_ENABLED": "False"})
    try:
        wait_http(url)
        if server.poll() is not None:
            raise RuntimeError(f"{name}'s server exited; see its log")
        measure({"url": url, "mode": "load", "runs": 1, "phone": False, "enter": enter})   # warm-up (server caches, JIT)
        result = {
            "desktop": measure({"url": url, "mode": "load", "runs": RUNS, "phone": False, "enter": enter}),
            "phone": measure({"url": url, "mode": "load", "runs": RUNS, "phone": True, "enter": enter}),
            "search": measure({"url": url, "mode": "interact", "runs": RUNS, "enter": enter}),
            "search_phone": measure({"url": url, "mode": "interact", "runs": RUNS, "phone": True, "enter": enter}),
            "cpu": server_cpu(url, server, enter),
            "memory": sessions(url, server),
        }
        result["server_idle_rss_mb"] = round(tree_rss(server), 1)
        return result
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        time.sleep(2)
        try:
            os.killpg(server.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def med(rows, key):
    return statistics.median(r[key] for r in rows)


def table(all_results):
    lines = ["| Framework | Download (gzip) | of which JavaScript | Requests | Content, desktop | Usable, desktop | Content, phone | Usable, phone | Search update, desktop | Search update, phone | Server CPU per search | Server memory per extra user | Server memory, idle |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, r in all_results.items():
        if "error" in r:
            lines.append(f"| {name} | error: {r['error']} |")
            continue
        d, p, s, sp, m = r["desktop"], r["phone"], r["search"], r["search_phone"], r["memory"]
        kb = lambda b: f"{b / 1024:,.0f} KB" if b < 1024 * 1024 else f"{b / 2**20:,.1f} MB"
        lines.append(f"| {name} | {kb(med(d, 'gzip_bytes') + med(d, 'ws_bytes'))} | {kb(med(d, 'js_gzip_bytes'))} | {med(d, 'requests'):.0f} | "
                     f"{med(d, 'content_ms'):,.0f} ms | {med(d, 'usable_ms'):,.0f} ms | {med(p, 'content_ms'):,.0f} ms | {med(p, 'usable_ms'):,.0f} ms | {med(s, 'search_ms'):,.0f} ms | {med(sp, 'search_ms'):,.0f} ms | "
                     f"{r['cpu']['server_cpu_ms_per_search']:.1f} ms | {m['mb_per_extra_session']:.2f} MB | {r['server_idle_rss_mb']:.0f} MB |")
    return "\n".join(lines)


if __name__ == "__main__":
    names = sys.argv[1:] or list(FRAMEWORKS)
    path = HERE / "results" / "results.json"
    path.parent.mkdir(exist_ok=True)
    results = json.loads(path.read_text()) if path.exists() else {}
    for name in names:
        print(f"== {name}", flush=True)
        try:
            results[name] = run(name)
        except Exception as e:
            results[name] = {"error": str(e)[:200]}
        print(json.dumps({k: v for k, v in results[name].items() if k in ("memory", "error")}), flush=True)
        path.write_text(json.dumps(results, indent=1))
    order = [n for n in FRAMEWORKS if n in results]
    (HERE / "results" / "results.md").write_text(table({n: results[n] for n in order}) + "\n")
    print(table({n: results[n] for n in order}))
