"""Writes results/report.md: one table per test, from the JSON files run.py writes.

    python3 report.py
"""
import json
import pathlib
import statistics

HERE = pathlib.Path(__file__).resolve().parent
R = HERE / "results"
ORDER = ["spidder", "spidder-api", "fasthtml", "shiny", "dash", "nicegui", "gradio", "reflex", "panel", "streamlit", "pyodide"]
NAMES = {"spidder": "spidder", "spidder-api": "spidder + FastAPI", "fasthtml": "FastHTML", "shiny": "Shiny", "dash": "Dash", "nicegui": "NiceGUI",
         "gradio": "Gradio", "reflex": "Reflex", "panel": "Panel", "streamlit": "Streamlit", "pyodide": "Pyodide (no framework)"}


def load(name):
    p = R / name
    return json.loads(p.read_text()) if p.exists() else {}


def med(rows, key):
    vals = [r[key] for r in rows if r.get(key) is not None]
    return statistics.median(vals) if vals else None


def size(b):
    if b is None:
        return "–"
    return f"{b / 1000:,.1f} KB" if b < 1e6 else f"{b / 1e6:,.1f} MB"   # 1 KB is 1,000 bytes


def ms(v):
    if v is None:
        return "–"
    return f"{int(v + 0.5):,} ms" if v < 1000 else f"{v / 1000:,.1f} s"


def rows(data):
    for k in ORDER:
        if k in data:
            yield k, data[k]


def table(head, lines):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in line) + " |" for line in lines]
    return "\n".join(out)


def cell(rows, key, fmt):
    """A median, and how many runs failed (stopped on a wrong answer) when any did."""
    n, bad = len(rows), sum(1 for r in rows if r.get(key) is None)
    v = fmt(med(rows, key))
    return v + (f" ({bad} of {n} runs failed)" if bad else "")


def spread(rows, key):
    """The quickest and the slowest run."""
    vals = [r[key] for r in rows if r.get(key) is not None]
    return f"{ms(min(vals))} to {ms(max(vals))}" if vals else "–"


def spread_table(data):
    parts = [("Usable, desktop", "desktop", "usable_ms"), ("Usable, phone", "phone", "usable_ms"),
             ("Search update, desktop", "search", "search_ms"), ("Search update, phone", "search_phone", "search_ms")]
    return table(["Framework"] + [p[0] for p in parts],
                 [[NAMES[k]] + (["error"] * 4 if "error" in v else [spread(v[a], b) for _, a, b in parts]) for k, v in rows(data)])


def loads_table(data, profiles):
    head = ["Framework", "Download (gzip)"]
    for p in profiles:
        head += [f"Content, {p}", f"Usable, {p}", f"Search update, {p}"]
    lines = []
    for k, v in rows(data):
        if "error" in v:
            lines.append([NAMES[k], f"error: {v['error'][:80]}"] + [""] * (len(head) - 2))
            continue
        first = v[f"load_{profiles[0]}"]
        line = [NAMES[k], size((med(first, "gzip_bytes") or 0) + (med(first, "ws_bytes") or 0))]
        for p in profiles:
            line += [ms(med(v[f"load_{p}"], "content_ms")), cell(v[f"load_{p}"], "usable_ms", ms), cell(v[f"search_{p}"], "search_ms", ms)]
        lines.append(line)
    return table(head, lines)


def main_table(data):
    head = ["Framework", "Download (gzip)", "Content, desktop", "Usable, desktop", "Content, phone", "Usable, phone",
            "Search update, desktop", "Search update, phone", "Server CPU per search", "Server memory per extra user", "Server memory, idle"]
    lines = []
    for k, v in rows(data):
        if "error" in v:
            lines.append([NAMES[k], f"error: {v['error'][:80]}"] + [""] * (len(head) - 2))
            continue
        d, p = v["desktop"], v["phone"]
        lines.append([NAMES[k], size((med(d, "gzip_bytes") or 0) + (med(d, "ws_bytes") or 0)), ms(med(d, "content_ms")), cell(d, "usable_ms", ms),
                      ms(med(p, "content_ms")), cell(p, "usable_ms", ms), cell(v["search"], "search_ms", ms), cell(v["search_phone"], "search_ms", ms),
                      f"{v['cpu']['server_cpu_ms_per_search']:.1f} ms", f"{v['memory']['mb_per_extra_session']:.2f} MB", f"{v['server_idle_rss_mb']:.0f} MB"])
    return table(head, lines)


def main():
    out = ["# Results\n", "Medians; every run is in the JSON files next to this one. "
           "Main test: medians of 5 runs. Tests 1, 2 and 4: medians of 3. Test 9: medians of 10 saves.\n",
           "**spidder** keeps the data in the page and searches there. **spidder + FastAPI** (test 3) leaves it on the server and asks "
           "for every search, as the server frameworks do.\n"]
    out += ["## Main test: 200 people\n", main_table(load("results.json")), "",
            "The quickest and the slowest of the 5 runs:\n", spread_table(load("results.json")), ""]
    out += ["## Test 1: big list, 5,000 people\n", loads_table(load("big.json"), ["desktop", "phone"]), ""]
    out += ["## Test 2: a 1,000-row table, with each framework's own table component\n", loads_table(load("table.json"), ["desktop", "phone"]), ""]
    out += ["## Test 4: far from the server (300 ms away, 10 Mbps)\n", loads_table(load("far.json"), ["far"]), ""]

    seo = load("seo.json")
    out += ["## Test 5: SEO: is the content in the HTML, before any JavaScript runs?\n",
            table(["Framework", "People's names in the HTML", "Count in the HTML", "HTML size", "Page title"],
                  [[NAMES[k], "error" if "error" in v else ("yes" if v["first_person_in_html"] else "no"),
                    "" if "error" in v else ("yes" if v["count_in_html"] else "no"), "" if "error" in v else size(v["html_bytes"]),
                    "" if "error" in v else v["title"]] for k, v in rows(seo)]), ""]

    a11y = load("a11y.json")
    out += ["## Test 6: accessibility (axe-core, WCAG 2.1 A and AA)\n",
            table(["Framework", "Rules failed", "Elements affected (by impact)", "Which rules"],
                  [[NAMES[k], "error" if "error" in v else v["rules_failed"],
                    "" if "error" in v else (", ".join(f"{n} {i}" for i, n in v["elements_by_impact"].items()) or "none"),
                    "" if "error" in v else (", ".join(x["id"] for x in v["violations"]) or "–")] for k, v in rows(a11y)]), ""]

    fp = load("footprint.json")
    out += ["## Test 7: developer footprint\n",
            table(["Framework", "Install size", "Packages installed", "Lines of code (main app)", "Lines of code (table app)", "Server start", "Build"],
                  [[NAMES[k], "error" if "error" in v else f"{v['install_mb']:,.0f} MB" + (f" + {v['project_mb']:,.0f} MB in the project" if "project_mb" in v else ""),
                    v.get("packages", ""), v.get("app_lines", ""), v.get("table_app_lines", ""),
                    f"{v['server_start_s']:.1f} s" if "server_start_s" in v else "", f"{v['build_s']:.1f} s" if "build_s" in v else "–"] for k, v in rows(fp)]), ""]

    crowd = load("crowd.json")
    out += ["## Test 8: 30 users at once (on one 4-CPU machine, browsers included)\n",
            "The 30 browsers fill the machine themselves, so the times say more about them than about a server, and they move between runs. Compare the server CPU.\n",
            table(["Framework", "Search changes", "Median time per change", "95th percentile", "Slowest", "Server CPU used"],
                  [[NAMES[k], "error" if "error" in v else v["changes"], "" if "error" in v else ms(v["p50_ms"]), "" if "error" in v else ms(v["p95_ms"]),
                    "" if "error" in v else ms(v["max_ms"]), "" if "error" in v else f"{v['server_cpu_s']:.1f} s ({v['server_cpu_pct_of_one_core']:.0f}% of a core)"]
                   for k, v in rows(crowd)]), ""]

    kept = {k: v if isinstance(v, dict) else [r for r in v if not r["warm_up"]] for k, v in rows(load("reload.json"))}
    again = {k: [r for r in v if not r["warm_up"]] for k, v in rows(load("second-pass/reload.json")) if isinstance(v, list)}
    of = lambda runs, kind: [r for r in runs if r["kind"] == kind]
    out += ["## Test 9: save to screen (development mode, on this machine)\n",
            "From saving a change in the app's file to seeing it in the open page. Medians of 10 saves: 5 that change what the page looks like, "
            "and 5 that change what the code works out.\n",
            table(["Framework", "All 10 saves", "Quickest and slowest", "A change of looks", "A change of code", "Second pass"],
                  [[NAMES[k]] + (["error"] + [""] * 4 if isinstance(v, dict) else
                    [cell(v, "ms", ms), spread(v, "ms"), cell(of(v, "look"), "ms", ms), cell(of(v, "code"), "ms", ms), cell(again.get(k, []), "ms", ms)])
                   for k, v in kept.items()]), ""]
    (R / "report.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
