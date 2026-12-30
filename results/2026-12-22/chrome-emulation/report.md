# Results

Medians; every run is in the JSON files next to this one. Main test: medians of 5 runs. Tests 1, 2 and 4: medians of 3.

## Main test: 200 people

| Framework | Download (gzip) | Content, desktop | Usable, desktop | Content, phone | Usable, phone | Search update, desktop | Search update, phone | Server CPU per search | Server memory per extra user | Server memory, idle |
|---|---|---|---|---|---|---|---|---|---|---|
| spidder | 8.5 KB | 59 ms | 153 ms | 483 ms | 691 ms | 6 ms | 30 ms | 0.0 ms | 0.00 MB | 19 MB |
| spidder `--prerender` | 9.8 KB | 49 ms | 99 ms | 270 ms | 688 ms | 9 ms | 18 ms | 0.0 ms | 0.00 MB | 19 MB |
| Pyodide (floor) | 6.1 MB | 3.1 s | 3.2 s | 43.6 s | 43.9 s | 9 ms | 47 ms | 0.0 ms | 0.00 MB | 20 MB |
| Streamlit | 1.0 MB | 495 ms | 663 ms | 5.9 s | 6.4 s | 105 ms | 350 ms | 34.3 ms | 0.11 MB | 70 MB |
| Gradio | 348.4 KB | 283 ms | 415 ms | 2.7 s | 3.6 s | 51 ms | 474 ms | 17.3 ms | 0.05 MB | 154 MB |
| Dash | 254.2 KB | 193 ms | 336 ms | 2.6 s | 3.2 s | 40 ms | 338 ms | 7.3 ms | 0.00 MB | 55 MB |
| NiceGUI | 473.0 KB | 240 ms | 406 ms | 3.1 s | 3.6 s | 42 ms | 215 ms | 7.1 ms | 0.30 MB | 104 MB |
| Reflex | 345.7 KB | 139 ms | 550 ms | 354 ms | 3.2 s | 317 ms | 412 ms | 2.0 ms | 0.20 MB | 147 MB |

## Test 1: big list, 5,000 people

| Framework | Download (gzip) | Content, desktop | Usable, desktop | Search update, desktop | Content, phone | Usable, phone | Search update, phone |
|---|---|---|---|---|---|---|---|
| spidder | 24.9 KB | 212 ms | 385 ms | 22 ms | 998 ms | 1.6 s | 116 ms |
| Pyodide (floor) | 6.1 MB | 3.2 s | 3.6 s | 89 ms | 45.8 s | 48.4 s | 529 ms |
| Streamlit | 1.4 MB | 1.3 s | 1.7 s | 393 ms | 6.0 s | 11.8 s | 2.5 s |
| Gradio | 363.6 KB | 1.3 s | 1.8 s | 465 ms | 8.1 s | 11.2 s | 3.1 s |
| Dash | 326.3 KB | 831 ms | 1.9 s | 665 ms | 5.2 s | 9.0 s | 3.7 s |
| NiceGUI | 1.1 MB | 530 ms | 1.3 s | 658 ms | 4.0 s | 10.1 s | 8.4 s |
| Reflex | 532.5 KB | 301 ms | 896 ms | 423 ms | 604 ms | 6.7 s | 2.2 s |

## Test 2: a 1,000-row table, with each framework's own table component

| Framework | Download (gzip) | Content, desktop | Usable, desktop | Search update, desktop | Content, phone | Usable, phone | Search update, phone |
|---|---|---|---|---|---|---|---|
| spidder | 24.5 KB | 53 ms | 108 ms | 9 ms | 560 ms | 745 ms | 27 ms |
| Pyodide (floor) | 6.1 MB | 3.2 s | 3.2 s | 7 ms | 43.8 s | 44.0 s | 19 ms |
| Streamlit | 1.5 MB | 604 ms | 788 ms | 73 ms | 9.3 s | 9.8 s | 178 ms |
| Gradio | 406.2 KB | 367 ms | 563 ms | 81 ms | 3.7 s | 4.9 s | 824 ms |
| Dash | 411.0 KB | 300 ms | 462 ms | 26 ms | 3.5 s | 4.0 s | 281 ms |
| NiceGUI | 791.9 KB | 288 ms | 434 ms | 38 ms | 3.1 s | 4.9 s | 817 ms |
| Reflex | 393.4 KB | 190 ms | 598 ms | 323 ms | 2.9 s | 3.9 s | 567 ms |

## Test 4: far from the server (300 ms away, 10 Mbps)

| Framework | Download (gzip) | Content, far | Usable, far | Search update, far |
|---|---|---|---|---|
| spidder | 8.5 KB | 643 ms | 725 ms | 4 ms |
| spidder `--prerender` | 9.8 KB | 343 ms | 705 ms | 9 ms |
| Pyodide (floor) | 6.1 MB | 8.3 s | 8.4 s | 8 ms |
| Streamlit | 1.0 MB | 3.3 s | 3.4 s | 115 ms |
| Gradio | 347.5 KB | 2.9 s | 3.7 s | 644 ms |
| Dash | 253.2 KB | 1.7 s | 2.2 s | 340 ms |
| NiceGUI | 451.3 KB | 1.4 s | 1.7 s | 54 ms |
| Reflex | 345.5 KB | 348 ms | 1.6 s | 326 ms |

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

