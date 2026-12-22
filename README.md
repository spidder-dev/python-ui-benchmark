# Python web UI benchmark: one app, seven ways, eight tests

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

The apps are in [`apps/`](apps/) (the team directory) and [`apps_table/`](apps_table/) (a 1,000-row table
with each framework's own table component). The data is the same for every framework, made by
[`make_data.py`](make_data.py): 200 people, 5,000 people, and 1,000 table rows.

**Full results:** [`results/report.md`](results/report.md), one table per test; every run is in the
JSON files next to it.

## The tests

| Test | What it shows |
|---|---|
| **Main** | The 200-person app: download, time to content and to a working search, on a desktop and an emulated phone; search speed; server CPU and memory |
| **1. Big list** | The same app with 5,000 people |
| **2. Data table** | 1,000 rows in each framework's own table component (spidder-ui `Table`, `st.dataframe`, `gr.Dataframe`, Dash `DataTable`, NiceGUI `ui.table`, Reflex `data_table`) |
| **3. Pre-rendered spidder** | spidder built with `--prerender`, which saves each page's HTML at build time |
| **4. Far network** | A good connection 300 ms from the server (10 Mbps), like a user in India and a server in the US |
| **5. SEO** | Whether the content is in the HTML, before any JavaScript runs (what search engines and link previews read first) |
| **6. Accessibility** | [axe-core](https://github.com/dequelabs/axe-core)'s WCAG 2.1 A and AA audit of the loaded app |
| **7. Footprint** | Install size, packages installed, lines of code, server start and build time |
| **8. 30 users** | 30 browser sessions on one machine, each searching and clearing 10 times at once |

## What is measured

All in headless Chromium (Playwright), cache disabled, a fresh browser context per run. Main test:
median of 5 runs; tests 1, 2 and 4: median of 3.

| Measure | Meaning |
|---|---|
| **Download** | Everything the page fetched before the first working search, gzip-compressed (as a CDN would serve it), plus WebSocket data received |
| **Content** | Time until the page shows the full count ("200 people") and the search box (and, for the table, a table or grid) |
| **Usable** | Time until a search typed right after loading returns the right answer ("120 people" for "eng") |
| **Search update** | Time from the last key of "eng" to the right results on screen, after one warm-up search |
| **Phone** | A mid-range phone, emulated: CPU 4× slower, "slow 4G" network (1.6 Mbps down, 750 kbps up, 150 ms latency) |
| **Server CPU per search** | CPU time the app's server (with its child processes) spends per change of the search box, over 100 changes |
| **Server memory per extra user** | Growth of the server's resident memory from 1 open session to 21, divided by 20 |
| **Server memory, idle** | The server's resident memory after the tests |

spidder and Pyodide are served by `python -m http.server`, a plain static file server, so their
"server" figures are what any static host would need: no work per user.

**How "usable" is detected.** Pre-rendered pages (Reflex's production build, spidder `--prerender`)
show HTML before their code has started, and don't hear keys typed that early. So after typing, the
test watches whether the page reacted: a request or WebSocket message sent, or the count changed.
If it did, the app is live and the test waits for the answer, however slow. If nothing happened
within 300 ms, it types the search again. (Earlier versions of the test re-typed on a timer, which
inflated pre-rendered pages' times or restarted slow searches; every affected run was measured again.
The main-test runs of the five other frameworks were made with the first version of the test, which
had no warm-up search before timing a search update; their first search was always answered, so the
detection change doesn't affect them.)

## Fairness choices

- **Each app is written the way its framework's docs show**, not tuned for this test. Read them in
  `apps/` and `apps_table/`, and open an issue if one isn't idiomatic.
- **Streamlit and Gradio search on Enter.** Streamlit's `text_input` only reruns on Enter or when the
  box loses focus. For Gradio we started with search-as-you-type (`.input`), but it showed stale
  results: the default `trigger_mode="once"` drops keys typed while a search runs, and with
  `"always_last"` an earlier search could still finish after a later one (an emptied box kept
  showing "0 people"). Gradio apps usually search on Enter (`.submit`), so that is what is measured.
  The clock starts at the last key either way.
- **Tables page or scroll the way each component does by default**, with a page size of 25 where
  the component asks for one (spidder-ui, Dash, NiceGUI); Reflex's grid.js table paginates by default;
  Streamlit's and Gradio's tables scroll.
- **Dash runs its built-in Flask server**, as `app.run()` does. Behind gunicorn its numbers per
  request would be similar; its idle memory would grow with the number of workers.
- **Reflex runs its production build**, which pre-renders the first HTML, and its server start
  includes the build `reflex run --env prod` does each time.
- **Download sizes are computed from what was received, gzip-compressed**, so servers that don't
  compress (like `http.server`) aren't penalised and those that do aren't favoured.
- **Everything ran on one machine** (4 CPUs, 16 GB, Linux), server and browsers together, so network
  delays come only from the emulated profiles, and in the 30-user test the browsers compete with the
  server for the same CPUs. Absolute numbers will differ on your machine; the comparisons are what matter.

## Run it yourself

You need Python 3.10+, Node.js 18+, [uv](https://docs.astral.sh/uv/) and, for Reflex, [Bun](https://bun.sh).

```bash
npm install && npx playwright install chromium
```

```bash
for fw in spidder streamlit gradio dash nicegui reflex; do uv venv venvs/venv-$fw && VIRTUAL_ENV=venvs/venv-$fw uv pip install $fw psutil; done
```

```bash
(mkdir -p venvs/pyo && cd venvs/pyo && npm init -y && npm install pyodide)
```

```bash
export BENCH_VENVS=$PWD/venvs SPIDDER=$PWD/venvs/venv-spidder/bin/spidder
```

```bash
venvs/venv-streamlit/bin/python run.py --suite main --suite big --suite table --suite far --suite seo --suite a11y --suite footprint --suite crowd
```

```bash
python3 report.py
```

Name frameworks after the suites to measure only those (`run.py --suite big dash nicegui`), and add
`spidder-prerender` for test 3. `RUNS` and `SESSIONS` change the number of runs and of open users;
`CHROMIUM_PATH` runs an already-installed Chromium.

## Results

Run on 22 Dec 2026. The headline numbers; [`results/report.md`](results/report.md) has every column.

### Main test: 200 people

| | Download | Usable, desktop | Usable, phone | Search update, phone | Server CPU per search | Server needed |
|---|---|---|---|---|---|---|
| **spidder** | **8.5 KB** | **128 ms** | **0.8 s** | **36 ms** | **0** | **none: static files** |
| spidder `--prerender` | 9.8 KB | 137 ms | 1.0 s | 43 ms | 0 | none: static files |
| Reflex | 346 KB | 556 ms | 3.5 s | 426 ms | 2.2 ms | Python, 151 MB idle |
| NiceGUI | 473 KB | 396 ms | 3.5 s | 248 ms | 6.9 ms | Python, 105 MB idle |
| Gradio | 348 KB | 387 ms | 3.7 s | 588 ms | 13.4 ms | Python, 155 MB idle |
| Dash | 254 KB | 347 ms | 8.1 s | 570 ms | 7.8 ms | Python, 56 MB idle |
| Streamlit | 1.0 MB | 758 ms | 15.3 s | 202 ms | 45.1 ms | Python, 69 MB idle |
| Pyodide (floor) | 6.1 MB | 2.9 s | 79.2 s | 56 ms | 0 | none: static files |

### Tests 1, 2, 4 and 8: bigger data, a table, a far network, 30 users

| | 5,000 people: usable, phone | 5,000 people: search, phone | 1,000-row table: download | Table: usable, phone | Far network: usable | 30 users: median per search |
|---|---|---|---|---|---|---|
| **spidder** | **3.3 s** | **123 ms** | **25 KB** | **1.4 s** | **0.76 s** | **245 ms** (no server CPU) |
| Reflex | 7.1 s | 2.3 s | 393 KB | 4.0 s | 1.7 s | 501 ms |
| NiceGUI | 11.4 s | 9.1 s | 792 KB | 4.9 s | 1.8 s | 496 ms |
| Gradio | 13.8 s | 3.6 s | 406 KB | 5.2 s | 3.7 s | 1.1 s |
| Dash | 22.4 s | 8.9 s | 410 KB | 11.4 s | 2.8 s | 858 ms |
| Streamlit | 22.0 s | 2.1 s | 1.5 MB | 26.0 s | 4.9 s | 1.8 s (63% of a core) |
| Pyodide (floor) | 87.8 s | 740 ms | 6.1 MB | 79.2 s | 14.6 s | 457 ms |

### Tests 5, 6 and 7: SEO, accessibility, footprint

| | Content in the HTML (SEO) | Accessibility problems (axe) | Install size | Packages | Lines of code |
|---|---|---|---|---|---|
| **spidder** | no; **yes with `--prerender`** | **0** | **17 MB** (+104 MB Tailwind, downloaded once) | **2** | 18 |
| Reflex | **yes** | **0** | 56 MB | 41 | 27 |
| NiceGUI | no | 1 (`html-has-lang`) | 84 MB | 49 | 17 |
| Gradio | no | 1 (`color-contrast`, 3 elements) | 257 MB | 53 | 14 |
| Dash | no | 1 (`html-has-lang`) | 101 MB | 29 | 16 |
| Streamlit | no | 1 (`color-contrast`) | 396 MB | 34 | **8** |
| Pyodide (floor) | no | 0 | 13 MB | 1 | 33 |

### What it shows

- **spidder is the fastest to use on every load test**, on a desktop, a phone and a far network,
  and the gap grows with the data: with 5,000 people it is usable on the phone in 3.3 s against
  7–22 s for the server frameworks.
- **Search stays in the page.** spidder updates a search in 36–123 ms on the phone; every server
  framework pays a round trip per keystroke (0.2–9 s here), and the server's CPU with it.
- **It needs no server.** Under 30 users the others used 9–63% of a CPU core just for searches;
  spidder and Pyodide used none.
- **Downloads are 13–126× smaller** than the server frameworks' (8.5–25 KB against 250 KB–1.5 MB).

### Where spidder doesn't win

- **Code length:** Streamlit's app is 8 lines; spidder's is 18 (Gradio 14, Dash 16, NiceGUI 17,
  Reflex 27).
- **SEO by default:** only Reflex puts the content in the HTML without asking; spidder needs
  `--prerender`.
- **First paint on a phone:** Reflex's pre-rendered text appears first (0.4–0.65 s on the phone in
  the main and big-list tests, against spidder's 0.6–2.6 s), though it can't be used for several
  seconds. `--prerender` closes most of the gap on the main test (485 ms).
- **Accessibility:** Reflex also had no problems, so this is a tie, not a win.
- **First build download:** spidder's first `spidder build` downloads Tailwind's 104 MB program once.

### Not measured

Real phones, a real cloud and its bill, thousands of users over real networks, and apps with
charts. Those are next.
