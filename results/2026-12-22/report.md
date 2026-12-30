# Results

Medians; every run is in the JSON files next to this one. Main test: medians of 5 runs. Tests 1, 2 and 4: medians of 3.

## Main test: 200 people

| Framework | Download (gzip) | Content, desktop | Usable, desktop | Content, phone | Usable, phone | Search update, desktop | Search update, phone | Server CPU per search | Server memory per extra user | Server memory, idle |
|---|---|---|---|---|---|---|---|---|---|---|
| spidder | 8.5 KB | 43 ms | 107 ms | 780 ms | 984 ms | 8 ms | 36 ms | 0.0 ms | 0.00 MB | 19 MB |
| spidder `--prerender` | 9.8 KB | 59 ms | 121 ms | 483 ms | 1.0 s | 8 ms | 45 ms | 0.0 ms | 0.00 MB | 19 MB |
| Pyodide (floor) | 6.1 MB | 3.5 s | 3.5 s | 44.5 s | 44.8 s | 8 ms | 56 ms | 0.0 ms | 0.00 MB | 20 MB |
| Streamlit | 1.0 MB | 513 ms | 713 ms | 8.1 s | 8.8 s | 88 ms | 311 ms | 45.3 ms | 0.11 MB | 70 MB |
| Gradio | 348.4 KB | 283 ms | 414 ms | 3.4 s | 4.3 s | 45 ms | 563 ms | 18.8 ms | 0.06 MB | 154 MB |
| Dash | 254.2 KB | 241 ms | 401 ms | 3.2 s | 3.8 s | 45 ms | 353 ms | 8.3 ms | 0.02 MB | 56 MB |
| NiceGUI | 473.0 KB | 266 ms | 423 ms | 3.3 s | 4.1 s | 44 ms | 308 ms | 7.3 ms | 0.33 MB | 104 MB |
| Reflex | 345.7 KB | 140 ms | 600 ms | 562 ms | 3.4 s | 319 ms | 544 ms | 2.1 ms | 0.27 MB | 149 MB |

## Test 1: big list, 5,000 people

| Framework | Download (gzip) | Content, desktop | Usable, desktop | Search update, desktop | Content, phone | Usable, phone | Search update, phone |
|---|---|---|---|---|---|---|---|
| spidder | 24.9 KB | 223 ms | 394 ms | 26 ms | 1.4 s | 2.1 s | 125 ms |
| Pyodide (floor) | 6.1 MB | 3.3 s | 3.6 s | 100 ms | 45.9 s | 48.9 s | 697 ms |
| Streamlit | 1.4 MB | 1.3 s | 1.9 s | 490 ms | 13.1 s | 14.3 s | 3.2 s |
| Gradio | 373.6 KB | 1.3 s | 1.9 s | 461 ms | 9.6 s | 13.2 s | 3.7 s |
| Dash | 326.3 KB | 1.1 s | 2.4 s | 795 ms | 7.1 s | 12.5 s | 3.4 s |
| NiceGUI | 1.1 MB | 643 ms | 1.5 s | 805 ms | 5.8 s | 9.9 s | 5.6 s |
| Reflex | 532.5 KB | 311 ms | 948 ms | 421 ms | 807 ms | 6.6 s | 1.8 s |

## Test 2: a 1,000-row table, with each framework's own table component

| Framework | Download (gzip) | Content, desktop | Usable, desktop | Search update, desktop | Content, phone | Usable, phone | Search update, phone |
|---|---|---|---|---|---|---|---|
| spidder | 24.5 KB | 73 ms | 153 ms | 8 ms | 953 ms | 1.2 s | 81 ms |
| Pyodide (floor) | 6.1 MB | 3.6 s | 3.6 s | 7 ms | 46.8 s | 47.1 s | 32 ms |
| Streamlit | 1.4 MB | 785 ms | 1.0 s | 164 ms | 10.7 s | 11.9 s | 333 ms |
| Gradio | 402.7 KB | 417 ms | 636 ms | 124 ms | 4.8 s | 6.0 s | 973 ms |
| Dash | 411.0 KB | 353 ms | 512 ms | 35 ms | 3.6 s | 4.2 s | 300 ms |
| NiceGUI | 791.9 KB | 357 ms | 527 ms | 26 ms | 3.4 s | 4.6 s | 253 ms |
| Reflex | 393.4 KB | 179 ms | 592 ms | 324 ms | 2.9 s | 4.1 s | 652 ms |

## Test 4: far from the server (300 ms away, 10 Mbps)

| Framework | Download (gzip) | Content, far | Usable, far | Search update, far |
|---|---|---|---|---|
| spidder | 8.5 KB | 1.3 s | 1.4 s | 8 ms |
| spidder `--prerender` | 9.8 KB | 658 ms | 1.4 s | 8 ms |
| Pyodide (floor) | 6.1 MB | 9.2 s | 9.3 s | 12 ms |
| Streamlit | 1.0 MB | 4.6 s | 5.1 s | 393 ms |
| Gradio | 347.5 KB | 3.9 s | 4.7 s | 644 ms |
| Dash | 254.2 KB | 2.3 s | 2.8 s | 351 ms |
| NiceGUI | 511.5 KB | 2.1 s | 3.3 s | 331 ms |
| Reflex | 351.9 KB | 654 ms | 3.0 s | 625 ms |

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

