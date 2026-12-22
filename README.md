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
| **Phone** | A mid-range phone: CPU 4× slower (Chrome's CPU throttling), "slow 4G" network (1.6 Mbps down, 750 kbps up, 150 ms round trip) made by `shaper.py` |
| **Server CPU per search** | CPU time the app's server (with its child processes) spends per change of the search box, over 100 changes |
| **Server memory per extra user** | Growth of the server's resident memory from 1 open session to 21, divided by 20 |
| **Server memory, idle** | The server's resident memory after the tests |

**Every app is served through the same nginx with gzip on**, as apps are served in production (behind
a reverse proxy or a CDN). Frameworks differ in whether they compress their own files: Gradio
(brotli), NiceGUI and Reflex do; Streamlit (2.2 MB of JavaScript and CSS), Dash (1.1 MB) and a plain
static file server don't. Without the proxy, that default, not the framework, decided much of the
timing on the phone and far networks; [`results/direct/`](results/direct/) keeps those first runs.

**The slow networks slow every kind of traffic, WebSockets included.** Chrome's own network emulation
(DevTools, `Network.emulateNetworkConditions`) delays page requests but not WebSocket messages: on the
"far" profile a WebSocket round trip took 3–5 ms where a request took 305 ms, so the apps that talk over
a WebSocket (Streamlit, NiceGUI, Reflex, Gradio where it uses one) looked faster than they are.
[`shaper.py`](shaper.py) sits between the browser and nginx and slows everything at the TCP level: every
byte waits half the round trip each way, each direction has a fixed bandwidth, and each new connection
waits one round trip, as a TCP handshake does. Through it, a WebSocket round trip on the far profile takes
303 ms and on the phone 153 ms. Chrome now slows only the CPU. Because connections pay their handshake,
every app loads more slowly than under Chrome's emulation;
[`results/chrome-emulation/`](results/chrome-emulation/) keeps those runs.

spidder and Pyodide are built to static files and served by `python -m http.server` behind the same
nginx, so their "server" figures are what any static host would need: no work per user. Server CPU
and memory are the app's own server, without nginx.

**How "usable" is detected.** Pre-rendered pages (Reflex's production build, spidder `--prerender`)
show HTML before their code has started, and don't hear keys typed that early. So after typing, the
test watches whether the page reacted: a request or WebSocket message sent, or the count changed.
If it did, the app is live and the test waits for the answer, however slow. If nothing happened
within 300 ms, it types the search again. (Earlier versions of the test re-typed on a timer, which
inflated pre-rendered pages' times or restarted slow searches; every affected run was measured again.
A run whose page stops on a wrong answer for 30 s counts as **failed**: medians use the runs that worked,
and the report says how many failed. None failed in the published runs.
All published runs use the current test.)

## Fairness choices

- **Each app is written the way its framework's docs show**, not tuned for this test. Read them in
  `apps/` and `apps_table/`, and open an issue if one isn't idiomatic.
- **Streamlit and Gradio search on Enter.** Streamlit's `text_input` only reruns on Enter or when the
  box loses focus. For Gradio we started with search-as-you-type (`.input`), but it showed stale
  results: the default `trigger_mode="once"` drops keys typed while a search runs, and with
  `"always_last"` an earlier search could still finish after a later one (an emptied box kept
  showing "0 people"). Gradio apps usually search on Enter (`.submit`), so that is what is measured.
  The clock starts at the last key either way.
- **NiceGUI can lose the last keystroke on a slow connection.** Typing "eng" fast on the far network
  (300 ms away), it sometimes stopped on the result for "en" ("137 people") and stayed there: in 3 of
  10 tries outside the benchmark, made with Chrome's network emulation (1 of 5 through the proxy, 2 of 5
  without it); on the phone network (150 ms) it never did. In the published runs, through the shaper,
  every run worked.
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
  delays come only from the shaper's profiles, and in the 30-user test the browsers compete with the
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
`CHROMIUM_PATH` runs an already-installed Chromium. `SHAPER=0` uses Chrome's network emulation instead
of `shaper.py` (WebSocket messages are then not slowed), and `PROXY=0` measures each server directly.

## Results

Run on 22 Dec 2026 with spidder 0.19.1, every app behind the same gzip proxy and the same network
shaper. The headline numbers; [`results/report.md`](results/report.md) has every column. The next
spidder release gives built apps a real page title (spidder#237), so the benchmark will be run again on
it; the SEO test's "Page title" column will change.

### Main test: 200 people

| | Download | Usable, desktop | Content, phone | Usable, phone | Search update, phone | Server CPU per search | Server needed |
|---|---|---|---|---|---|---|---|
| **spidder** | **8.5 KB** | **107 ms** | 780 ms | **984 ms** | **36 ms** | **0** | **none: static files** |
| spidder `--prerender` | 9.8 KB | 121 ms | **483 ms** | 1.0 s | 45 ms | 0 | none: static files |
| Reflex | 346 KB | 600 ms | 562 ms | 3.4 s | 544 ms | 2.1 ms | Python, 149 MB idle |
| Dash | 254 KB | 401 ms | 3.2 s | 3.8 s | 353 ms | 8.3 ms | Python, 56 MB idle |
| NiceGUI | 473 KB | 423 ms | 3.3 s | 4.1 s | 308 ms | 7.3 ms | Python, 104 MB idle |
| Gradio | 348 KB | 414 ms | 3.4 s | 4.3 s | 563 ms | 18.8 ms | Python, 154 MB idle |
| Streamlit | 1.0 MB | 713 ms | 8.1 s | 8.8 s | 311 ms | 45.3 ms | Python, 70 MB idle |
| Pyodide (floor) | 6.1 MB | 3.5 s | 44.5 s | 44.8 s | 56 ms | 0 | none: static files |

### Tests 1, 2, 4 and 8: bigger data, a table, a far network, 30 users

| | 5,000 people: usable, phone | 5,000 people: search, phone | 1,000-row table: download | Table: usable, phone | Far network: usable | Far network: search | 30 users: median per search |
|---|---|---|---|---|---|---|---|
| **spidder** | **2.1 s** | **125 ms** | **25 KB** | **1.2 s** | **1.4 s** | **8 ms** | **245 ms** (no server CPU) |
| Reflex | 6.6 s | 1.8 s | 393 KB | 4.1 s | 3.0 s | 625 ms | 501 ms |
| Dash | 12.5 s | 3.4 s | 411 KB | 4.2 s | 2.8 s | 351 ms | 858 ms |
| NiceGUI | 9.9 s | 5.6 s | 792 KB | 4.6 s | 3.3 s | 331 ms | 496 ms |
| Gradio | 13.2 s | 3.7 s | 403 KB | 6.0 s | 4.7 s | 644 ms | 1.1 s |
| Streamlit | 14.3 s | 3.2 s | 1.4 MB | 11.9 s | 5.1 s | 393 ms | 1.8 s (63% of a core) |
| Pyodide (floor) | 48.9 s | 697 ms | 6.1 MB | 47.1 s | 9.3 s | 12 ms | 457 ms |

The 30-user test (8) and tests 5–7 below were run before the proxy and the shaper were added: the
30 users were on the desktop profile, with no network delay, and tests 5–7 don't depend on the network.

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

- **spidder is usable first on every load test**, on a desktop, a phone and a far network, and the
  gap grows with the data: with 5,000 people it is usable on the phone in 2.1 s against 6.6–14.3 s
  for the server frameworks.
- **Search stays in the page.** spidder updates a search in 8–125 ms on the phone and far networks;
  every server framework pays at least one round trip per search (0.25–5.6 s here), and the server's
  CPU with it. 300 ms from the server, no server framework answered a search in under 331 ms.
- **It needs no server.** Under 30 users the others used 9–63% of a CPU core just for searches;
  spidder and Pyodide used none.
- **Downloads are 13–125× smaller** than the server frameworks' (8.5–25 KB against 250 KB–1.4 MB).
- **Pre-rendering costs little**: spidder `--prerender` shows content first on the phone (483 ms,
  against Reflex's 562 ms) and is usable about 50 ms after plain spidder (1.03 s against 984 ms;
  the runs overlap).

### Where spidder doesn't win

- **Code length:** Streamlit's app is 8 lines; spidder's is 18 (Gradio 14, Dash 16, NiceGUI 17,
  Reflex 27). The same app in spidder's short form is 12 lines, but unstyled.
- **SEO by default:** only Reflex puts the content in the HTML without asking; spidder needs
  `--prerender`.
- **First paint without pre-rendering:** Reflex's pre-rendered text appears before plain spidder's on
  the phone (562 against 780 ms; 807 ms against 1.4 s with 5,000 people), though Reflex can't be used
  for several seconds. With `--prerender`, spidder is first on the main test (483 ms) and level on the
  far network (658 against 654 ms); the 5,000-person test wasn't run with `--prerender`.
- **A pre-rendered page drops early keys.** Until spidder's code has loaded, a pre-rendered search
  box takes what you type and then loses it when the app takes over. The test types again; a person
  would have to.
- **Accessibility:** Reflex also had no problems, so this is a tie, not a win.
- **First build download:** spidder's first `spidder build` downloads Tailwind's 104 MB program once.

### Not measured

Real phones, a real cloud and its bill, thousands of users over real networks, and apps with
charts. Those are next.
