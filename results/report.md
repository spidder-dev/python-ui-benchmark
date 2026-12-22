# Results

Medians; every run is in the JSON files next to this one. Main test: medians of 5 runs. Tests 1, 2 and 4: medians of 3.

## Main test: 200 people

| Framework | Download (gzip) | Content, desktop | Usable, desktop | Content, phone | Usable, phone | Search update, desktop | Search update, phone | Server CPU per search | Server memory per extra user | Server memory, idle |
|---|---|---|---|---|---|---|---|---|---|---|
| spidder | 8.5 KB | 50 ms | 128 ms | 571 ms | 793 ms | 6 ms | 36 ms | 0.0 ms | 0.00 MB | 19 MB |
| spidder `--prerender` | 9.8 KB | 60 ms | 118 ms | 345 ms | 829 ms | 4 ms | 37 ms | 0.0 ms | 0.00 MB | 19 MB |
| Pyodide (floor) | 6.1 MB | 2.8 s | 2.9 s | 78.9 s | 79.2 s | 10 ms | 56 ms | 0.0 ms | 0.00 MB | 20 MB |
| Streamlit | 1.0 MB | 548 ms | 758 ms | 14.9 s | 15.3 s | 90 ms | 202 ms | 45.1 ms | 0.14 MB | 69 MB |
| Gradio | 348.4 KB | 261 ms | 387 ms | 2.8 s | 3.7 s | 60 ms | 588 ms | 13.4 ms | 0.07 MB | 155 MB |
| Dash | 254.2 KB | 194 ms | 347 ms | 7.3 s | 8.1 s | 50 ms | 570 ms | 7.8 ms | 0.03 MB | 56 MB |
| NiceGUI | 473.0 KB | 232 ms | 396 ms | 3.0 s | 3.5 s | 46 ms | 248 ms | 6.9 ms | 0.26 MB | 105 MB |
| Reflex | 345.7 KB | 118 ms | 533 ms | 306 ms | 3.1 s | 321 ms | 419 ms | 1.8 ms | 0.39 MB | 138 MB |

## Test 1: big list, 5,000 people

| Framework | Download (gzip) | Content, desktop | Usable, desktop | Search update, desktop | Content, phone | Usable, phone | Search update, phone |
|---|---|---|---|---|---|---|---|
| spidder | 24.9 KB | 217 ms | 364 ms | 36 ms | 2.6 s | 3.3 s | 123 ms |
| Pyodide (floor) | 6.1 MB | 2.5 s | 3.0 s | 91 ms | 83.8 s | 87.8 s | 740 ms |
| Streamlit | 1.4 MB | 1.0 s | 1.4 s | 469 ms | 14.9 s | 22.0 s | 2.1 s |
| Gradio | 373.6 KB | 1.3 s | 1.9 s | 428 ms | 9.2 s | 13.8 s | 3.6 s |
| Dash | 326.3 KB | 986 ms | 2.2 s | 957 ms | 14.5 s | 22.4 s | 8.9 s |
| NiceGUI | 1.1 MB | 657 ms | 1.4 s | 791 ms | 4.3 s | 11.4 s | 9.1 s |
| Reflex | 532.5 KB | 288 ms | 942 ms | 434 ms | 577 ms | 7.0 s | 2.6 s |

## Test 2: a 1,000-row table, with each framework's own table component

| Framework | Download (gzip) | Content, desktop | Usable, desktop | Search update, desktop | Content, phone | Usable, phone | Search update, phone |
|---|---|---|---|---|---|---|---|
| spidder | 24.5 KB | 65 ms | 129 ms | 9 ms | 1.2 s | 1.4 s | 40 ms |
| Pyodide (floor) | 6.1 MB | 2.7 s | 2.7 s | 8 ms | 79.0 s | 79.2 s | 32 ms |
| Streamlit | 1.5 MB | 783 ms | 967 ms | 83 ms | 25.4 s | 26.0 s | 212 ms |
| Gradio | 406.2 KB | 394 ms | 576 ms | 116 ms | 4.0 s | 5.2 s | 802 ms |
| Dash | 409.5 KB | 275 ms | 411 ms | 36 ms | 10.6 s | 11.4 s | 691 ms |
| NiceGUI | 791.9 KB | 293 ms | 459 ms | 39 ms | 3.1 s | 4.9 s | 828 ms |
| Reflex | 393.4 KB | 203 ms | 583 ms | 323 ms | 2.8 s | 3.8 s | 577 ms |

## Test 4: far from the server (300 ms away, 10 Mbps)

| Framework | Download (gzip) | Content, far | Usable, far | Search update, far |
|---|---|---|---|---|
| spidder | 8.5 KB | 690 ms | 757 ms | 4 ms |
| spidder `--prerender` | 9.8 KB | 352 ms | 790 ms | 8 ms |
| Pyodide (floor) | 6.1 MB | 14.5 s | 14.6 s | 9 ms |
| Streamlit | 1.0 MB | 4.8 s | 4.9 s | 71 ms |
| Gradio | 347.5 KB | 3.0 s | 3.7 s | 654 ms |
| Dash | 252.9 KB | 2.3 s | 2.8 s | 367 ms |
| NiceGUI | 451.3 KB | 1.4 s | 1.8 s | 45 ms |
| Reflex | 345.7 KB | 355 ms | 31.4 s | 327 ms |

## Test 5: SEO: is the content in the HTML, before any JavaScript runs?

| Framework | People's names in the HTML | Count in the HTML | HTML size | Page title |
|---|---|---|---|---|
| spidder | no | no | 0.4 KB | App |
| spidder `--prerender` | yes | yes | 17.7 KB | App |
| Pyodide (floor) | no | no | 0.8 KB | Team directory |
| Streamlit | no | no | 2.9 KB | Streamlit |
| Gradio | no | no | 17.8 KB |  |
| Dash | no | no | 4.3 KB | Team directory |
| NiceGUI | no | no | 21.7 KB | NiceGUI |
| Reflex | yes | yes | 23.7 KB | Team directory |

## Test 6: accessibility (axe-core, WCAG 2.1 A and AA)

| Framework | Rules failed | Elements affected (by impact) | Which rules |
|---|---|---|---|
| spidder | 0 | none | – |
| Pyodide (floor) | 0 | none | – |
| Streamlit | 1 | 1 serious | color-contrast |
| Gradio | 1 | 3 serious | color-contrast |
| Dash | 1 | 1 serious | html-has-lang |
| NiceGUI | 1 | 1 serious | html-has-lang |
| Reflex | 0 | none | – |

## Test 7: developer footprint

| Framework | Install size | Packages installed | Lines of code (main app) | Lines of code (table app) | Server start | Build |
|---|---|---|---|---|---|---|
| spidder | 17 MB + 104 MB on first build | 2 | 18 | 19 | 0.2 s | 0.2 s |
| Pyodide (floor) | 13 MB | 1 | 33 | 31 | 0.2 s | 0.0 s |
| Streamlit | 396 MB | 34 | 8 | 8 | 0.5 s | – |
| Gradio | 257 MB | 53 | 14 | 15 | 1.8 s | – |
| Dash | 101 MB | 29 | 16 | 17 | 0.4 s | – |
| NiceGUI | 84 MB | 49 | 17 | 16 | 0.6 s | – |
| Reflex | 56 MB | 41 | 27 | 25 | 3.2 s | – |

## Test 8: 30 users at once (on one 4-CPU machine, browsers included)

| Framework | Search changes | Median time per change | 95th percentile | Slowest | Server CPU used |
|---|---|---|---|---|---|
| spidder | 600 | 245 ms | 453 ms | 672 ms | 0.0 s (0% of a core) |
| spidder `--prerender` | 600 | 269 ms | 482 ms | 738 ms | 0.0 s (0% of a core) |
| Pyodide (floor) | 600 | 457 ms | 823 ms | 1.0 s | 0.0 s (0% of a core) |
| Streamlit | 600 | 1.8 s | 2.6 s | 3.0 s | 22.8 s (63% of a core) |
| Gradio | 600 | 1.1 s | 1.6 s | 1.9 s | 6.7 s (30% of a core) |
| Dash | 600 | 858 ms | 1.7 s | 2.6 s | 4.7 s (25% of a core) |
| NiceGUI | 600 | 496 ms | 1.2 s | 2.3 s | 4.8 s (39% of a core) |
| Reflex | 600 | 501 ms | 815 ms | 1.3 s | 1.0 s (9% of a core) |

