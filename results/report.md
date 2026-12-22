# Results

Medians; every run is in the JSON files next to this one. Main test: medians of 5 runs. Tests 1, 2 and 4: medians of 3.

## Main test: 200 people

| Framework | Download (gzip) | Content, desktop | Usable, desktop | Content, phone | Usable, phone | Search update, desktop | Search update, phone | Server CPU per search | Server memory per extra user | Server memory, idle |
|---|---|---|---|---|---|---|---|---|---|---|
| spidder | 8.5 KB | 50 ms | 128 ms | 571 ms | 793 ms | 6 ms | 36 ms | 0.0 ms | 0.00 MB | 19 MB |
| Pyodide (floor) | 6.1 MB | 2.8 s | 2.9 s | 78.9 s | 79.2 s | 10 ms | 56 ms | 0.0 ms | 0.00 MB | 20 MB |
| Streamlit | 1.0 MB | 548 ms | 758 ms | 14.9 s | 15.3 s | 90 ms | 202 ms | 45.1 ms | 0.14 MB | 69 MB |
| Gradio | 348.4 KB | 261 ms | 387 ms | 2.8 s | 3.7 s | 60 ms | 588 ms | 13.4 ms | 0.07 MB | 155 MB |
| Dash | 254.2 KB | 194 ms | 347 ms | 7.3 s | 8.1 s | 50 ms | 570 ms | 7.8 ms | 0.03 MB | 56 MB |
| NiceGUI | 473.0 KB | 232 ms | 396 ms | 3.0 s | 3.5 s | 46 ms | 248 ms | 6.9 ms | 0.26 MB | 105 MB |
| Reflex | 345.7 KB | 118 ms | 533 ms | 306 ms | 3.1 s | 321 ms | 419 ms | 1.8 ms | 0.39 MB | 138 MB |

## Test 1: big list, 5,000 people

| Framework | Download (gzip) | Content, desktop | Usable, desktop | Search update, desktop | Content, phone | Usable, phone | Search update, phone |
|---|---|---|---|---|---|---|---|

## Test 2: a 1,000-row table, with each framework's own table component

| Framework | Download (gzip) | Content, desktop | Usable, desktop | Search update, desktop | Content, phone | Usable, phone | Search update, phone |
|---|---|---|---|---|---|---|---|
| spidder | 24.5 KB | 46 ms | 98 ms | 4 ms | 1.2 s | 1.4 s | 31 ms |
| Streamlit | 1.5 MB | 776 ms | 997 ms | 42 ms | 25.3 s | 25.8 s | 173 ms |

## Test 4: far from the server (300 ms away, 10 Mbps)

| Framework | Download (gzip) | Content, far | Usable, far | Search update, far |
|---|---|---|---|---|

## Test 5: SEO: is the content in the HTML, before any JavaScript runs?

| Framework | People's names in the HTML | Count in the HTML | HTML size | Page title |
|---|---|---|---|---|
| spidder | no | no | 0.4 KB | App |
| spidder `--prerender` | yes | yes | 17.7 KB | App |
| Streamlit | no | no | 2.9 KB | Streamlit |

## Test 6: accessibility (axe-core, WCAG 2.1 A and AA)

| Framework | Rules failed | Elements affected (by impact) | Which rules |
|---|---|---|---|
| spidder | 0 | none | – |
| Streamlit | 1 | 1 serious | color-contrast |

## Test 7: developer footprint

| Framework | Install size | Packages installed | Lines of code (main app) | Lines of code (table app) | Server start | Build |
|---|---|---|---|---|---|---|
| spidder | 17 MB + 104 MB on first build | 2 | 18 | 19 | 0.2 s | 0.2 s |
| Streamlit | 386 MB | 34 | 8 | 8 | 0.5 s | – |

## Test 8: 30 users at once (on one 4-CPU machine, browsers included)

| Framework | Search changes | Median time per change | 95th percentile | Slowest | Server CPU used |
|---|---|---|---|---|---|
| spidder | 600 | 245 ms | 412 ms | 589 ms | 0.0 s (0% of a core) |
| spidder `--prerender` | 600 | 269 ms | 482 ms | 738 ms | 0.0 s (0% of a core) |

