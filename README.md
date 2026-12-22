# Python web UI benchmark: one app, seven ways

The same small app, a **team directory** (200 people, a search box, a count and the matching
rows), written the usual way in each framework and measured the same way in the same browser.

> **Who made this:** the [spidder](https://github.com/spidder-dev/spidder) team, so read it with that in
> mind. Every app, the harness and every raw run are here so you can check our work. If an app isn't
> written the way its framework recommends, or a measure is unfair, please open an issue or a pull
> request: we'll re-run and publish the change.

| Framework | Version | How the app runs |
|---|---|---|
| spidder | 0.19.1 | Compiled to static files; served by a plain static file server |
| Streamlit | 1.69.0 | `streamlit run` (Python server, WebSocket) |
| Gradio | 6.34.0 | `demo.launch()` (Python server) |
| Dash | 4.5.2 | `app.run()` (Flask server) |
| NiceGUI | 4.2.0 | `ui.run()` (Python server, WebSocket) |
| Reflex | 0.12.1.post1 | `reflex run --env prod --single-port` (compiled React frontend + Python backend, WebSocket) |
| Pyodide (no framework) | 314.0.8 | CPython in WebAssembly, building the same app with the DOM: the **floor** for every Python-in-the-browser tool (PyScript, stlite, Shinylive, marimo WASM add their own code on top) |

The apps are in [`apps/`](apps/); the data (`apps/data.py`) is the same 200 people for all of them,
made by [`make_data.py`](make_data.py).

## What is measured

All in headless Chromium (Playwright), cache disabled, a fresh browser context per run, median of
5 runs.

| Measure | Meaning |
|---|---|
| **Download** | Everything the page fetched before the first working search, gzip-compressed (as a CDN would serve it), plus WebSocket data received |
| **Content** | Time until the page shows "200 people" and the search box |
| **Usable** | Time until a search typed right after loading returns the right answer ("120 people" for "eng"). Pages that show pre-rendered HTML before their code has started can ignore early keys; the test retries until a search works |
| **Search update** | Time from the last key of "eng" to the right results on screen |
| **Phone** | The same with a mid-range phone emulated: CPU 4× slower, "slow 4G" network (1.6 Mbps down, 750 kbps up, 150 ms latency) |
| **Server CPU per search** | CPU time the app's server (with its child processes) spends per change of the search box, over 100 changes |
| **Server memory per extra user** | Growth of the server's resident memory from 1 open session to 21, divided by 20 |
| **Server memory, idle** | The server's resident memory after the tests |

spidder and Pyodide are served by `python -m http.server`, a plain static file server, so their
"server" figures are what any static host would need: no work per user.

## Fairness choices

- **Each app is written the way its framework's docs show**, not tuned for this test. Read them in
  `apps/` and open an issue if one isn't idiomatic.
- **Streamlit and Gradio search on Enter.** Streamlit's `text_input` only reruns on Enter or when the
  box loses focus. For Gradio we started with search-as-you-type (`.input`), but it showed stale
  results: the default `trigger_mode="once"` drops keys typed while a search runs, and with
  `"always_last"` an earlier search could still finish after a later one (an emptied box kept
  showing "0 people"). Gradio apps usually search on Enter (`.submit`), so that is what is measured.
  The clock starts at the last key either way.
- **Dash runs its built-in Flask server**, as `app.run()` does. Behind gunicorn its numbers per
  request would be similar; its idle memory would grow with the number of workers.
- **Reflex runs its production build**, which pre-renders the first HTML. That's why its *content*
  appears early and its *usable* time is later: the text is on screen before the app works.
- **Download sizes are computed from what was received, gzip-compressed**, so servers that don't
  compress (like `http.server`) aren't penalised and those that do aren't favoured.
- **Everything ran on one machine** (4 CPUs, 16 GB, Linux), server and browser together, so network
  delays come only from the emulated phone profile. Absolute numbers will differ on your machine;
  the comparisons are what matter.

## Run it yourself

You need Python 3.10+, Node.js 18+, [uv](https://docs.astral.sh/uv/) and, for Reflex, [Bun](https://bun.sh).

```bash
npm install && npx playwright install chromium
```

```bash
for fw in streamlit gradio dash nicegui reflex; do uv venv venvs/venv-$fw && VIRTUAL_ENV=venvs/venv-$fw uv pip install $fw psutil; done
```

```bash
(mkdir -p venvs/pyo && cd venvs/pyo && npm init -y && npm install pyodide)
```

```bash
pip install spidder
```

```bash
(cd apps/reflex && ../../venvs/venv-reflex/bin/reflex export --frontend-only --no-zip)
```

```bash
BENCH_VENVS=$PWD/venvs SPIDDER=spidder venvs/venv-streamlit/bin/python run.py
```

The fifth step builds Reflex's frontend once. `run.py streamlit dash` measures only the frameworks
you name; `RUNS` and `SESSIONS` change the number of runs and of open users.

`run.py` starts each app, measures it with `measure.js`, stops it, and writes
`results/results.json` (every run) and `results/results.md` (medians).

## Results

Run on 22 Dec 2026 (medians of 5 runs; every run is in [`results/results.json`](results/results.json)).

| | Download (gzip) | Usable, desktop | Content, phone | Usable, phone | Search update, desktop | Search update, phone | Server CPU per search | Server needed |
|---|---|---|---|---|---|---|---|---|
| **spidder** | **8.5 KB** | **128 ms** | 571 ms | **0.8 s** | **6 ms** | **36 ms** | **0** | **none: static files** |
| Streamlit | 1.0 MB | 758 ms | 14.9 s | 15.3 s | 90 ms | 202 ms | 45.1 ms | Python, 69 MB idle |
| Gradio | 348 KB | 387 ms | 2.8 s | 3.7 s | 60 ms | 588 ms | 13.4 ms | Python, 155 MB idle |
| Dash | 254 KB | 347 ms | 7.3 s | 8.1 s | 50 ms | 570 ms | 7.8 ms | Python, 56 MB idle |
| NiceGUI | 473 KB | 396 ms | 3.0 s | 3.5 s | 46 ms | 248 ms | 6.9 ms | Python, 105 MB idle |
| Reflex | 346 KB | 533 ms | **306 ms** | 3.1 s | 321 ms | 419 ms | 1.8 ms | Python, 138 MB idle |
| Pyodide (floor) | 6.1 MB | 2.9 s | 78.9 s | 79.2 s | 10 ms | 56 ms | 0 | none: static files |

"Usable" includes typing the three letters of the test search. "Server needed" is the server's
resident memory when idle; spidder and Pyodide need only a static file host (the 19 MB measured is
Python's own `http.server`). The full table, with requests and memory per extra user, is in
[`results/results.md`](results/results.md).

### What it shows

- **Download:** spidder's app, with all 200 people's data, is **8.5 KB**: 30× smaller than Dash, 41×
  smaller than Gradio and Reflex, 56× smaller than NiceGUI, 126× smaller than Streamlit, and 735×
  smaller than CPython in WebAssembly.
- **Usable on a mid-range phone:** **0.8 s** for spidder; 3.1–3.7 s for Reflex, NiceGUI and Gradio;
  8.1 s for Dash; 15.3 s for Streamlit; 79 s for Pyodide.
- **Search on a phone network:** **36 ms** for spidder, because it runs in the page. Every server
  framework pays a round trip per search: 202–588 ms here, and more on a real network.
- **Server work:** the server frameworks spend 1.8–45 ms of CPU per search and keep a 56–155 MB
  Python process running. spidder needs no server: any static host or CDN serves it.
- **Where spidder doesn't win:** Reflex's production build pre-renders its HTML, so its *content*
  shows first on the phone (306 ms against spidder's 571 ms), though it can't be used until 3.1 s.
  spidder has the same option, `spidder build --prerender`, which this run didn't use.
- **Memory per extra user** was small for every framework at this app size (0.03–0.39 MB); it grows
  with what each session keeps (Streamlit's docs warn about per-session dataframes).

### Not measured

Large lists (thousands of rows), apps with charts or dataframes, many users on a real network, and
cost in a real cloud. Those are next.
