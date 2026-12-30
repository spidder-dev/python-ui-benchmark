# Python web UI benchmark: one app, nine frameworks, eight tests

The same small app, a **team directory** (200 people, a search box, a count and the matching
rows), written the usual way in each framework and measured the same way in the same browser.

> **Who made this:** the [spidder](https://github.com/spidder-dev/spidder) team, so read it with that in
> mind. Every app, the harness and every raw run are here so you can check our work. If an app isn't
> written the way its framework recommends, or a measure is unfair, please open an issue or a pull
> request: we'll re-run and publish the change.

| Framework | Version | How the app runs |
|---|---|---|
| spidder | 0.24.10 | Compiled to static files. The data is in the page, and the search runs there |
| spidder + FastAPI | 0.24.10 | The same page, with the data on a FastAPI server: every search asks it, as the frameworks below do |
| Streamlit | 1.69.0 | `streamlit run` (Python server, WebSocket) |
| Dash | 4.5.2 | `app.run()` (Flask server) |
| Gradio | 6.34.0 | `demo.launch()` (Python server) |
| NiceGUI | 4.2.0 | `ui.run()` (Python server, WebSocket) |
| Panel | 1.12.0 | `panel serve` (Bokeh server, WebSocket) |
| FastHTML | 0.15.16 | `serve()` (Python server; HTML from the server, swapped in by htmx) |
| Reflex | 0.12.1.post1 | `reflex run --env prod --single-port` (compiled React frontend + Python backend, WebSocket) |
| Shiny | 1.11.0 | `shiny run` (Python server, WebSocket) |
| Pyodide (no framework) | 314.0.8 | CPython in WebAssembly, building the same app with the DOM: the **floor** for every Python-in-the-browser tool (PyScript, stlite, Shinylive, marimo WASM add their own code on top) |

These are the newest versions on PyPI on the day of the run. We picked the web UI frameworks people download
most, and left out:

- **marimo, Voilà and trame**: notebooks and 3D viewers, where this app would be an odd one to write.
- **Flet**: it paints its page on a canvas. The page holds no text and no input box for a script to find, so this
  test can't tell when it is ready.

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
| **2. Data table** | 1,000 rows in each framework's own table component (spidder's `Table`, and `DataTable` for rows on a server; `st.dataframe`, `gr.Dataframe`, Dash AG Grid, NiceGUI `ui.table`, Panel `Tabulator`, Reflex `data_table`, Shiny `DataGrid`; FastHTML has none, so its app writes an HTML table) |
| **3. Data on the server** | spidder with a FastAPI backend, in every test: the fair pair for the frameworks that keep the data on a server |
| **4. Far network** | A good connection 300 ms from the server (10 Mbps), like a user in India and a server in the US |
| **5. SEO** | Whether the content is in the HTML, before any JavaScript runs (what search engines and link previews read first) |
| **6. Accessibility** | [axe-core](https://github.com/dequelabs/axe-core)'s WCAG 2.1 A and AA audit of the loaded app |
| **7. Footprint** | Install size, packages installed, lines of code, server start and build time |
| **8. 30 users** | 30 browser sessions on one machine, each searching and clearing 10 times at once. The browsers fill the machine themselves (spidder alone, whose server does nothing here, needs 177 ms), and a second run moved some times by more than half, so we don't compare frameworks by it. Its server CPU is the useful part |
| **9. Save to screen** | The app runs in its framework's own development mode, open in a browser. From saving a change in its file to seeing it on the page, on one machine |

## What is measured

All in headless Chromium (Playwright), cache disabled, a fresh browser context per run. Main test:
median of 5 runs; tests 1, 2 and 4: median of 3.

| Measure | Meaning |
|---|---|
| **Download** | Everything the page fetched before the first working search, gzip-compressed (as a CDN would serve it), plus WebSocket data received |
| **Content** | Time until the page shows the full count ("200 people") and the search box (and, for the table, a table or grid) |
| **Usable** | Time until a search typed right after loading returns the right answer ("120 people" for "eng") |
| **Search update** | Time from the last key of "eng" to the right results on screen, after one warm-up search |
| **Phone** | A mid-range phone: CPU 4× slower (Chrome's CPU throttling), "slow 4G" network (1.6 Mbps down, 750 kbps up, 150 ms round trip) made by `shaper.py` |
| **Server CPU per search** | CPU time the app's server (with its child processes) spends per change of the search box, over 100 changes |
| **Server memory per extra user** | Growth of the server's resident memory from 1 open session to 21, divided by 20 |
| **Server memory, idle** | The server's resident memory after the tests |

**Every app is served through the same nginx with gzip on**, as apps are served in production (behind
a reverse proxy or a CDN). Frameworks differ in whether they compress their own files: Gradio
(brotli), NiceGUI and Reflex do; Streamlit (2.2 MB of JavaScript and CSS), Dash (1.1 MB) and a plain
static file server don't. Without the proxy, that default, not the framework, decided much of the
timing on the phone and far networks; [`results/2026-12-22/direct/`](results/2026-12-22/direct/) keeps those first runs.

**The slow networks slow every kind of traffic, WebSockets included.** Chrome's own network emulation
(DevTools, `Network.emulateNetworkConditions`) delays page requests but not WebSocket messages: on the
"far" profile a WebSocket round trip took 3–5 ms where a request took 305 ms, so the apps that talk over
a WebSocket (Streamlit, NiceGUI, Reflex, Gradio where it uses one) looked faster than they are.
[`shaper.py`](shaper.py) sits between the browser and nginx and slows everything at the TCP level: every
byte waits half the round trip each way, each direction has a fixed bandwidth, and each new connection
waits one round trip, as a TCP handshake does. Through it, a WebSocket round trip on the far profile takes
303 ms and on the phone 153 ms. Chrome now slows only the CPU. Because connections pay their handshake,
every app loads more slowly than under Chrome's emulation;
[`results/2026-12-22/chrome-emulation/`](results/2026-12-22/chrome-emulation/) keeps those runs.

spidder and Pyodide are built to static files and served by `python -m http.server` behind the same
nginx, so their "server" figures are what any static host would need: no work per user. Server CPU
and memory are the app's own server, without nginx.

**How "usable" is detected.** Pages that arrive with their HTML ready (spidder, FastHTML, Reflex's
production build) can show it before their code has started, and may not hear keys typed that early. So after typing, the
test watches whether the app heard the search: a request or WebSocket message with the typed word was sent, or the
count changed. If so, it waits for the answer, however slow. If nothing happened within 300 ms (plus the app's own
wait after the last key, see below), it types the search again. A run whose page stops on a wrong answer for 30 s
counts as **failed**: medians use the runs that worked, and the report says how many failed.

## Fairness choices

- **Each app is written the way its framework's docs show**, not tuned for this test. Read them in
  `apps/` and `apps_table/`, and open an issue if one isn't idiomatic.
- **Streamlit and Gradio search on Enter.** Streamlit's `text_input` only reruns on Enter or when the
  box loses focus. For Gradio we started with search-as-you-type (`.input`), but it showed stale
  results: the default `trigger_mode="once"` drops keys typed while a search runs, and with
  `"always_last"` an earlier search could still finish after a later one (an emptied box kept
  showing "0 people"). Gradio apps usually search on Enter (`.submit`), so that is what is measured.
  The clock starts at the last key either way.
- **Some inputs wait for a pause in the typing before they ask the server**, so that they don't ask at every
  letter. We kept each framework's default, so the wait is in its search times: Shiny's text input 250 ms,
  Reflex's controlled input 300 ms, and spidder's `DataTable` (the table test only) 250 ms. The others ask at once.
- **FastHTML's search box has `hx-sync="this:replace"`**, htmx's documented way to let a newer search cancel the one
  before it. Without it, htmx 4 drops a key typed while two requests wait, and our first run stopped on a wrong
  answer: that was our app's mistake, not FastHTML's.
- **FastHTML's files come from the same server here.** Its page loads htmx and Pico CSS from a public CDN. The test
  serves the same files itself, so that the CDN's speed on the day doesn't decide the result.
- **Panel draws inside shadow roots**, which page text leaves out, so for Panel the test looks inside them.
- **NiceGUI is typed in once.** It remembers keys typed before its WebSocket is open and sends them then, so typing
  again would only add to them. Each waiting key has its own 10 ms timer in `nicegui.js`, and sometimes they go out in the
  wrong order: the page then stays on the answer for "e" or "en". On the far network this happened in 1 of 24
  tries outside the benchmark, and never when we waited 3 s before typing. Failed runs, if any, are in the report.
- **Tables page or scroll the way each component does by default**, with a page size of 25 where
  the component asks for one (spidder, Dash, NiceGUI, Panel, and our FastHTML table); Reflex's grid.js table
  paginates by default; Streamlit's, Gradio's and Shiny's tables scroll.
- **Dash's table is AG Grid**: Dash's own `DataTable` is deprecated, and its documentation recommends this one.
- **Dash runs its built-in Flask server**, as `app.run()` does. Behind gunicorn its numbers per
  request would be similar; its idle memory would grow with the number of workers.
- **Reflex runs its production build**, which pre-renders the first HTML, and its server start
  includes the build `reflex run --env prod` does each time.
- **Everything goes over HTTP/1.1**, without encryption, because browsers use HTTP/2 only with HTTPS. This is slower for
  apps that load many files, and for spidder + FastAPI's search on slow networks: a newer search cancels the one before it,
  HTTP/1.1 can only do that by closing the connection, and opening a new one costs one more round trip.
- **Save to screen uses each framework's documented development mode** with its default settings: `spidder dev`; FastHTML's
  `fast_app(live=True)` and `serve(reload=True)`; `shiny run --reload`; Dash's and NiceGUI's `debug=True` and `reload=True`;
  the `gradio` command; `reflex run`; `panel serve --dev` with the `watchfiles` package its documentation asks for; and
  Streamlit's `runOnSave` setting, which saves its user a click on "Always rerun". Defaults matter here: Dash's page asks for
  changes every 3 seconds, and FastHTML's waits 1 second before it connects again. Five of the ten saves change the
  search box's grey text, and five the count's words, in turn; a first save of each kind is a warm-up. There is no nginx
  or slow network, as on a developer's machine (only FastHTML's page goes through nginx, for its CDN files).
- **The accessibility test sees each app as its short version is written.** The failed rule "html-has-lang" (the page doesn't
  say its language) is one setting away in FastHTML (`htmlkw`), Shiny (`lang`), Dash (`index_string`) and NiceGUI
  (`language`); the others set it by default.
- **Download sizes are computed from what was received, gzip-compressed**, so servers that don't
  compress (like `http.server`) aren't penalised and those that do aren't favoured.
- **Everything ran on one machine** (4 CPUs, 16 GB, Linux), server and browsers together, so network
  delays come only from the shaper's profiles, and in the 30-user test the browsers compete with the
  server for the same CPUs. Absolute numbers will differ on your machine; the comparisons are what matter.

## Run it yourself

You need Python 3.10+, Node.js 18+, [uv](https://docs.astral.sh/uv/) and, for Reflex, [Bun](https://bun.sh).

```bash
npm install && npx playwright install chromium
```

```bash
add() { uv venv -q venvs/venv-$1 && VIRTUAL_ENV=venvs/venv-$1 uv pip install -q "${@:2}"; }
for fw in spidder streamlit gradio dash nicegui reflex panel shiny; do add $fw $fw; done
add fasthtml python-fasthtml; add spidder-api spidder fastapi uvicorn; add runner psutil
add dash-table "dash[ag-grid]"; add shiny-table shiny pandas; add panel-table panel pandas
```

```bash
uv pip install -q --python venvs/venv-panel/bin/python --target venvs/dev-extra watchfiles
```

```bash
for f in npm/htmx.org@4.0.2/dist/htmx.min.js gh/answerdotai/fasthtml-js@1.0.13/fasthtml.js gh/answerdotai/surreal@main/surreal.js gh/gnat/css-scope-inline@main/script.js npm/@sveti/blades@latest/css/pico.min.css; do curl -sL --create-dirs -o venvs/cdn/$f https://cdn.jsdelivr.net/$f; done
```

```bash
(mkdir -p venvs/pyo && cd venvs/pyo && npm init -y && npm install pyodide)
```

```bash
export BENCH_VENVS=$PWD/venvs SPIDDER=$PWD/venvs/venv-spidder/bin/spidder
```

```bash
venvs/venv-runner/bin/python run.py --suite main --suite big --suite table --suite far --suite seo --suite a11y --suite footprint --suite crowd --suite reload
```

```bash
python3 report.py
```

nginx must be installed too. Name frameworks after the suites to measure only those
(`run.py --suite big dash nicegui`). `RUNS` and `SESSIONS` change the number of runs and of open users;
`CHROMIUM_PATH` runs an already-installed Chromium. `SHAPER=0` uses Chrome's network emulation instead
of `shaper.py` (WebSocket messages are then not slowed), and `PROXY=0` measures each server directly.

## Results

Medians (5 runs for 200 people, 3 for the rest); every table is in [`results/report.md`](results/report.md).

| Framework | Download | Ready, phone | Search, phone | Ready, desktop | 5,000 people: ready, phone | 5,000 people: search, phone | Search, far network | Save to screen |
|---|---|---|---|---|---|---|---|---|
| spidder | 11.5 KB | 611 ms | 13 ms | 81 ms | 1.8 s | 61 ms | 3 ms | 209 ms |
| spidder + FastAPI | 11.0 KB | 1.0 s | 337 ms | 136 ms | 1.7 s | 453 ms | 626 ms | – |
| FastHTML | 32.9 KB | 1.2 s | 204 ms | 151 ms | 2.8 s | 879 ms | 327 ms | 1.3 s |
| Shiny | 311 KB | 3.1 s | 450 ms | 468 ms | 4.8 s | 1.1 s | 577 ms | 663 ms |
| Dash | 259 KB | 3.1 s | 302 ms | 310 ms | 7.5 s | 2.9 s | 346 ms | 2.6 s |
| NiceGUI | 462 KB | 3.7 s | 252 ms | 357 ms | 6.4 s | 2.4 s | 328 ms | 1.3 s |
| Gradio | 357 KB | 4.0 s | 428 ms | 352 ms | 9.5 s | 2.4 s | 646 ms | 262 ms |
| Reflex | 364 KB | 3.3 s | 533 ms | 505 ms | 5.2 s | 1.8 s | 628 ms | 822 ms |
| Panel | 827 KB | 6.0 s | 274 ms | 401 ms | 10.8 s | 2.0 s | 361 ms | 260 ms |
| Streamlit | 1.1 MB | 8.1 s | 231 ms | 499 ms | 11.4 s | 1.7 s | 367 ms | 55 ms |
| Pyodide (no framework) | 6.4 MB | 40.2 s | 40 ms | 2.4 s | 42.4 s | 438 ms | 8 ms | – |

"Ready" is the "usable" time: the first search that gives the right answer.

**What it shows**

- **spidder's page is ready first**, on every network and at every size. The phone downloads 11.5 KB, and the page comes
  with its content. With the data on a server too (spidder + FastAPI), it is ready before every other framework in
  the list app; FastHTML is close behind with 200 people.
- **With the data in the page, a search asks nobody**: 13 ms on the phone, on any network.
- **With 5,000 people, spidder + FastAPI also searches fastest** of the apps that ask a server: 453 ms on the phone, FastHTML
  879 ms, the others from 1.1 s up.

**Where spidder doesn't win**

- **Searching a short list on a server, over a slow network.** On the phone, FastHTML (204 ms), Streamlit (231 ms), NiceGUI
  (252 ms), Panel (274 ms) and Dash (302 ms) are quicker than spidder + FastAPI (337 ms). spidder cancels the older request
  when a newer key arrives; over HTTP/1.1 that closes the connection, and the newest search first has to connect again.
- **The first thing on the screen.** Reflex shows its page as soon as spidder does with 200 people, and sooner with 5,000 on the
  phone (734 ms against 913 ms). Its first search works later, though: after 5.2 s against 1.8 s.
- **A table on a server.** FastHTML's plain HTML table is ready on the phone after 1.1 s, spidder + FastAPI's `DataTable` after
  1.6 s. On the phone, five frameworks also search their table faster; 250 ms of `DataTable`'s time is its wait after the last key.
- **Content in the HTML.** spidder writes its data into the page; with FastAPI it doesn't, and FastHTML and Reflex do.
- **Save to screen.** Streamlit shows a saved change after 55 ms, spidder after 209 ms. Streamlit runs the script again and sends
  what changed; spidder compiles the file and opens the page again. Panel (260 ms) and Gradio (262 ms) are close behind.
- **Lines of code.** Streamlit's app has 8, Shiny's and Panel's 9, spidder's 16.
- **Python packages in the page's own code.** The server frameworks can call pandas or any other package behind a button. spidder's
  components become JavaScript, so that code goes behind an API.
- **Maturity.** spidder is pre-alpha. Most of the others have been used in production for years.

**Twice, to be sure.** After everything else we ran the main test a second time, with the frameworks in the opposite order
([`results/second-pass/`](results/second-pass/)). On the phone, no "ready" time moved by more than 4%, and the ranking was the same. On the desktop,
where the times are short, single measures moved by up to 16% (Dash, ready: 310 and 261 ms). Two things came out the same way
both times: spidder was ready first, and the same five frameworks searched faster than spidder + FastAPI on the phone.
The save-to-screen test also ran twice: no middle time moved by more than 6%, and the ranking was the same. The report and the page on spidder.in show the first pass.

**Failed runs:** NiceGUI's early keys (see above) went out in the wrong order in 2 of its 50 timed runs in the first pass and in 2 of 20 in the
second. No other framework had a failed run.

**Not measured:** apps with many pages, sign-in or a database; HTTPS with HTTP/2; real phones; other browsers; long sessions;
how pleasant each framework is to work with.

