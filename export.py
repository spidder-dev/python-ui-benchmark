"""Writes the two files behind the results page on spidder.in. Nothing in them is typed by hand.

results/summary.json: medians, the quickest and slowest run, versions and the machine.
results/runs.json: every run of every test in one file, for people who want to check the medians.

    BENCH_VENVS=/path/to/venvs CHROMIUM_PATH=/path/to/chrome python3 export.py
"""
import datetime
import json
import os
import pathlib
import platform
import statistics
import subprocess

from report import NAMES, ORDER, load

HERE = pathlib.Path(__file__).resolve().parent
VENVS = pathlib.Path(os.environ["BENCH_VENVS"])
PACKAGE = {"fasthtml": "python-fasthtml", "spidder-api": "spidder"}


def version(name):
    if name == "pyodide":
        return json.loads((VENVS / "pyo/node_modules/pyodide/package.json").read_text())["version"]
    listed = subprocess.run(["uv", "pip", "list", "--python", str(VENVS / f"venv-{name}/bin/python"), "--format", "json"], capture_output=True, text=True)
    return {p["name"]: p["version"] for p in json.loads(listed.stdout)}[PACKAGE.get(name, name)]


def stat(runs, *keys):
    """Of the sum of these keys in each run: its median, lowest and highest, and how many runs failed."""
    vals = [sum(r[k] for k in keys) for r in runs if all(r.get(k) is not None for k in keys)]
    out = {"mid": round(statistics.median(vals), 1), "low": min(vals), "high": max(vals)} if vals else {"mid": None}
    return {**out, "failed": len(runs) - len(vals)} if len(runs) != len(vals) else out


def loads(v, profiles):
    out = {"bytes": stat(v[f"load_{profiles[0]}"], "gzip_bytes", "ws_bytes")}
    for p in profiles:
        out[p] = {"content": stat(v[f"load_{p}"], "content_ms"), "usable": stat(v[f"load_{p}"], "usable_ms"), "search": stat(v[f"search_{p}"], "search_ms")}
    return out


def cpu():
    for line in pathlib.Path("/proc/cpuinfo").read_text().splitlines():
        if line.startswith("model name"):
            return line.split(":", 1)[1].strip()


main, big, table, far, seo, a11y, foot, crowd, saves = (load(f"{n}.json") for n in ("results", "big", "table", "far", "seo", "a11y", "footprint", "crowd", "reload"))
frameworks = []
for k in ORDER:
    m = main[k]
    frameworks.append({
        "id": k, "name": NAMES[k], "version": version(k),
        "main": {
            "bytes": stat(m["desktop"], "gzip_bytes", "ws_bytes"),
            "desktop": {"content": stat(m["desktop"], "content_ms"), "usable": stat(m["desktop"], "usable_ms"), "search": stat(m["search"], "search_ms")},
            "phone": {"content": stat(m["phone"], "content_ms"), "usable": stat(m["phone"], "usable_ms"), "search": stat(m["search_phone"], "search_ms")},
            "cpu_ms_per_search": m["cpu"]["server_cpu_ms_per_search"], "mb_per_user": m["memory"]["mb_per_extra_session"], "idle_mb": m["server_idle_rss_mb"],
        },
        "big": loads(big[k], ["desktop", "phone"]), "table": loads(table[k], ["desktop", "phone"]), "far": loads(far[k], ["far"]),
        "seo": seo[k]["first_person_in_html"], "a11y": {"rules": a11y[k]["rules_failed"], "ids": [x["id"] for x in a11y[k]["violations"]]},
        "footprint": {x: foot[k][x] for x in ("install_mb", "packages", "app_lines", "table_app_lines", "project_mb") if x in foot[k]},
        # save to screen, in development mode: none for spidder + FastAPI (the same `spidder dev`) and Pyodide (it has no such mode)
        "save": stat([r for r in saves[k] if not r["warm_up"]], "ms") if isinstance(saves.get(k), list) else None,
    })
# The main test was run a second time, in the opposite order: how far its phone times moved, and if the ranking held
second = load("second-pass/results.json")
ready = {k: [statistics.median(r["usable_ms"] for r in d[k]["phone"] if r["usable_ms"] is not None) for d in (main, second)] for k in ORDER}
again = {"phone_ready_moved_pct": round(max(abs(b - a) / a for a, b in ready.values()) * 100),
         "same_order": sorted(ready, key=lambda k: ready[k][0]) == sorted(ready, key=lambda k: ready[k][1])}
day = max(f.stat().st_mtime for f in (HERE / "results").glob("*.json") if f.name not in ("summary.json", "runs.json"))
browser = subprocess.run([os.environ["CHROMIUM_PATH"], "--version"], capture_output=True, text=True).stdout.strip()
summary = {
    "date": datetime.datetime.fromtimestamp(day, datetime.timezone.utc).date().isoformat(), "browser": browser, "python": platform.python_version(),
    "machine": {"cpu": cpu(), "cpus": os.cpu_count(), "ram_gb": round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30), "os": platform.system()},
    "second_pass": again, "frameworks": frameworks,
}
(HERE / "results/summary.json").write_text(json.dumps(summary, indent=1) + "\n")
print("results/summary.json:", len(frameworks), "frameworks,", summary["date"], browser, summary["machine"], again)
runs = {"date": summary["date"], "versions": {f["name"]: f["version"] for f in frameworks}, "main": main, "main, second pass": second, "big list": big, "table": table,
        "far network": far, "seo": seo, "accessibility": a11y, "footprint": foot, "30 users": crowd, "save to screen": saves, "save to screen, second pass": load("second-pass/reload.json")}
(HERE / "results/runs.json").write_text(json.dumps(runs) + "\n")
print("results/runs.json:", (HERE / "results/runs.json").stat().st_size, "bytes")
