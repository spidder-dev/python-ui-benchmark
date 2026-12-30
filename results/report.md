# Results

Medians; every run is in the JSON files next to this one. Main test: medians of 5 runs. Tests 1, 2 and 4: medians of 3. Test 9: medians of 10 saves.

**spidder** keeps the data in the page and searches there. **spidder + FastAPI** (test 3) leaves it on the server and asks for every search, as the server frameworks do.

## Main test: 200 people

| Framework | Download (gzip) | Content, desktop | Usable, desktop | Content, phone | Usable, phone | Search update, desktop | Search update, phone | Server CPU per search | Server memory per extra user | Server memory, idle |
|---|---|---|---|---|---|---|---|---|---|---|
| spidder | 11.5 KB | 37 ms | 81 ms | 473 ms | 611 ms | 3 ms | 13 ms | 0.0 ms | 0.00 MB | 20 MB |
| spidder + FastAPI | 11.0 KB | 33 ms | 136 ms | 598 ms | 1.0 s | 27 ms | 337 ms | 2.6 ms | 0.00 MB | 47 MB |
| FastHTML | 32.9 KB | 48 ms | 151 ms | 816 ms | 1.2 s | 28 ms | 204 ms | 10.0 ms | 0.00 MB | 43 MB |
| Shiny | 311.4 KB | 145 ms | 468 ms | 2.5 s | 3.1 s | 276 ms | 450 ms | 10.2 ms | 0.08 MB | 69 MB |
| Dash | 259.2 KB | 179 ms | 310 ms | 2.5 s | 3.1 s | 25 ms | 302 ms | 5.7 ms | 0.00 MB | 56 MB |
| NiceGUI | 462.1 KB | 208 ms | 357 ms | 3.0 s | 3.7 s | 26 ms | 252 ms (1 of 5 runs failed) | 6.2 ms | 0.28 MB | 105 MB |
| Gradio | 356.8 KB | 216 ms | 352 ms | 3.3 s | 4.0 s | 35 ms | 428 ms | 9.8 ms | 0.03 MB | 157 MB |
| Reflex | 363.9 KB | 104 ms | 505 ms | 463 ms | 3.3 s | 311 ms | 533 ms | 1.6 ms | 0.28 MB | 168 MB |
| Panel | 826.6 KB | 297 ms | 401 ms | 5.6 s | 6.0 s | 62 ms | 274 ms | 12.1 ms | 0.15 MB | 99 MB |
| Streamlit | 1.1 MB | 378 ms | 499 ms | 7.7 s | 8.1 s | 58 ms | 231 ms | 23.7 ms | 0.11 MB | 70 MB |
| Pyodide (no framework) | 6.4 MB | 2.4 s | 2.4 s | 40.0 s | 40.2 s | 7 ms | 40 ms | 0.0 ms | 0.00 MB | 20 MB |

The quickest and the slowest of the 5 runs:

| Framework | Usable, desktop | Usable, phone | Search update, desktop | Search update, phone |
|---|---|---|---|---|
| spidder | 81 ms to 92 ms | 573 ms to 687 ms | 3 ms to 4 ms | 7 ms to 16 ms |
| spidder + FastAPI | 130 ms to 152 ms | 1.0 s to 1.1 s | 24 ms to 28 ms | 333 ms to 339 ms |
| FastHTML | 133 ms to 156 ms | 1.2 s to 1.2 s | 26 ms to 29 ms | 201 ms to 206 ms |
| Shiny | 428 ms to 513 ms | 3.1 s to 3.1 s | 275 ms to 277 ms | 437 ms to 462 ms |
| Dash | 277 ms to 329 ms | 3.0 s to 3.1 s | 23 ms to 38 ms | 280 ms to 317 ms |
| NiceGUI | 347 ms to 372 ms | 3.7 s to 3.8 s | 25 ms to 61 ms | 247 ms to 255 ms |
| Gradio | 334 ms to 363 ms | 3.8 s to 4.0 s | 32 ms to 47 ms | 419 ms to 454 ms |
| Reflex | 495 ms to 510 ms | 3.2 s to 3.4 s | 311 ms to 312 ms | 521 ms to 536 ms |
| Panel | 393 ms to 435 ms | 6.0 s to 6.1 s | 61 ms to 63 ms | 272 ms to 276 ms |
| Streamlit | 496 ms to 525 ms | 8.0 s to 8.2 s | 52 ms to 62 ms | 214 ms to 251 ms |
| Pyodide (no framework) | 2.4 s to 2.4 s | 39.8 s to 40.4 s | 5 ms to 8 ms | 27 ms to 57 ms |

## Test 1: big list, 5,000 people

| Framework | Download (gzip) | Content, desktop | Usable, desktop | Search update, desktop | Content, phone | Usable, phone | Search update, phone |
|---|---|---|---|---|---|---|---|
| spidder | 45.9 KB | 185 ms | 255 ms | 8 ms | 913 ms | 1.8 s | 61 ms |
| spidder + FastAPI | 35.8 KB | 114 ms | 225 ms | 41 ms | 1.0 s | 1.7 s | 453 ms |
| FastHTML | 58.4 KB | 304 ms | 720 ms | 297 ms | 1.1 s | 2.8 s | 879 ms |
| Shiny | 814.7 KB | 464 ms | 1.0 s | 492 ms | 3.4 s | 4.8 s | 1.1 s |
| Dash | 334.1 KB | 647 ms | 1.4 s | 449 ms | 4.2 s | 7.5 s | 2.9 s |
| NiceGUI | 1.2 MB | 431 ms | 1.0 s | 457 ms | 3.9 s | 6.4 s | 2.4 s |
| Gradio | 372.3 KB | 835 ms | 1.3 s | 324 ms | 7.0 s | 9.5 s | 2.4 s |
| Reflex | 555.2 KB | 237 ms | 815 ms | 387 ms | 734 ms | 5.2 s | 1.8 s |
| Panel | 1.5 MB | 697 ms | 992 ms | 227 ms | 8.7 s | 10.8 s | 2.0 s |
| Streamlit | 1.4 MB | 915 ms | 1.4 s | 342 ms | 10.8 s | 11.4 s | 1.7 s |
| Pyodide (no framework) | 6.4 MB | 2.4 s | 2.7 s | 65 ms | 40.9 s | 42.4 s | 438 ms |

## Test 2: a 1,000-row table, with each framework's own table component

| Framework | Download (gzip) | Content, desktop | Usable, desktop | Search update, desktop | Content, phone | Usable, phone | Search update, phone |
|---|---|---|---|---|---|---|---|
| spidder | 30.3 KB | 52 ms | 110 ms | 5 ms | 457 ms | 797 ms | 24 ms |
| spidder + FastAPI | 49.3 KB | 90 ms | 399 ms | 263 ms | 1.0 s | 1.6 s | 449 ms |
| FastHTML | 32.1 KB | 45 ms | 143 ms | 24 ms | 792 ms | 1.1 s | 194 ms |
| Shiny | 412.2 KB | 171 ms | 517 ms | 267 ms | 2.8 s | 3.4 s | 487 ms |
| Dash | 876.2 KB | 382 ms | 499 ms | 25 ms | 6.1 s | 6.6 s | 273 ms |
| NiceGUI | 624.8 KB | 217 ms | 358 ms | 25 ms | 3.0 s | 4.2 s | 220 ms (1 of 3 runs failed) |
| Gradio | 412.3 KB | 287 ms | 441 ms | 68 ms | 3.9 s | 4.8 s | 664 ms |
| Reflex | 412.7 KB | 114 ms | 509 ms | 310 ms | 2.8 s | 3.7 s | 633 ms |
| Panel | 952.0 KB | 368 ms | 474 ms | 74 ms | 6.6 s | 7.0 s | 266 ms |
| Streamlit | 1.5 MB | 483 ms | 598 ms | 61 ms | 10.3 s | 10.9 s | 261 ms |
| Pyodide (no framework) | 6.4 MB | 2.4 s | 2.4 s | 4 ms | 40.7 s | 40.8 s | 14 ms |

## Test 4: far from the server (300 ms away, 10 Mbps)

| Framework | Download (gzip) | Content, far | Usable, far | Search update, far |
|---|---|---|---|---|
| spidder | 11.5 KB | 649 ms | 702 ms | 3 ms |
| spidder + FastAPI | 11.0 KB | 939 ms | 1.6 s | 626 ms |
| FastHTML | 32.9 KB | 1.3 s | 1.7 s | 327 ms |
| Shiny | 311.4 KB | 2.8 s | 3.5 s | 577 ms |
| Dash | 259.2 KB | 2.3 s | 2.7 s | 346 ms |
| NiceGUI | 475.0 KB | 2.0 s | 3.2 s | 328 ms |
| Gradio | 355.8 KB | 3.9 s | 4.6 s | 646 ms |
| Reflex | 363.9 KB | 649 ms | 2.9 s | 628 ms |
| Panel | 826.6 KB | 3.2 s | 3.6 s | 361 ms |
| Streamlit | 1.1 MB | 4.6 s | 5.0 s | 367 ms |
| Pyodide (no framework) | 6.4 MB | 8.6 s | 8.7 s | 8 ms |

## Test 5: SEO: is the content in the HTML, before any JavaScript runs?

| Framework | People's names in the HTML | Count in the HTML | HTML size | Page title |
|---|---|---|---|---|
| spidder | yes | yes | 53.2 KB | App |
| spidder + FastAPI | no | no | 27.9 KB | App |
| FastHTML | yes | yes | 15.1 KB | Team directory |
| Shiny | no | no | 2.4 KB | Team directory |
| Dash | no | no | 4.4 KB | Team directory |
| NiceGUI | no | no | 22.3 KB | NiceGUI |
| Gradio | no | no | 18.2 KB |  |
| Reflex | yes | yes | 24.3 KB | Team directory |
| Panel | no | no | 8.3 KB | Team directory |
| Streamlit | no | no | 2.9 KB | Streamlit |
| Pyodide (no framework) | no | no | 0.8 KB | Team directory |

## Test 6: accessibility (axe-core, WCAG 2.1 A and AA)

| Framework | Rules failed | Elements affected (by impact) | Which rules |
|---|---|---|---|
| spidder | 0 | none | – |
| spidder + FastAPI | 0 | none | – |
| FastHTML | 1 | 1 serious | html-has-lang |
| Shiny | 1 | 1 serious | html-has-lang |
| Dash | 1 | 1 serious | html-has-lang |
| NiceGUI | 1 | 1 serious | html-has-lang |
| Gradio | 1 | 3 serious | color-contrast |
| Reflex | 0 | none | – |
| Panel | 0 | none | – |
| Streamlit | 1 | 1 serious | color-contrast |
| Pyodide (no framework) | 0 | none | – |

## Test 7: developer footprint

| Framework | Install size | Packages installed | Lines of code (main app) | Lines of code (table app) | Server start | Build |
|---|---|---|---|---|---|---|
| spidder | 14 MB | 2 | 16 | 17 | 0.2 s | 0.6 s |
| spidder + FastAPI | 30 MB | 16 | 25 | 16 | 0.4 s | 0.7 s |
| FastHTML | 33 MB | 25 | 16 | 20 | 0.2 s | – |
| Shiny | 47 MB | 31 | 9 | 17 | 0.4 s | – |
| Dash | 106 MB | 29 | 16 | 18 | 0.4 s | – |
| NiceGUI | 87 MB | 49 | 17 | 16 | 0.4 s | – |
| Gradio | 275 MB | 53 | 14 | 15 | 1.4 s | – |
| Reflex | 60 MB + 118 MB in the project | 41 | 27 | 25 | 3.2 s | – |
| Panel | 213 MB | 27 | 9 | 12 | 0.9 s | – |
| Streamlit | 420 MB | 34 | 8 | 8 | 0.5 s | – |
| Pyodide (no framework) | 14 MB | 1 | 33 | 31 | 0.2 s | 0.0 s |

## Test 8: 30 users at once (on one 4-CPU machine, browsers included)

The 30 browsers fill the machine themselves, so the times say more about them than about a server, and they move between runs. Compare the server CPU.

| Framework | Search changes | Median time per change | 95th percentile | Slowest | Server CPU used |
|---|---|---|---|---|---|
| spidder | 600 | 177 ms | 266 ms | 323 ms | 0.0 s (0% of a core) |
| spidder + FastAPI | 600 | 258 ms | 377 ms | 463 ms | 1.1 s (19% of a core) |
| FastHTML | 600 | 409 ms | 551 ms | 783 ms | 6.2 s (73% of a core) |
| Shiny | 600 | 449 ms | 614 ms | 681 ms | 5.1 s (53% of a core) |
| Dash | 600 | 613 ms | 1.0 s | 1.3 s | 3.5 s (26% of a core) |
| NiceGUI | 600 | 365 ms | 746 ms | 1.4 s | 3.9 s (45% of a core) |
| Gradio | 600 | 663 ms | 1.1 s | 1.5 s | 4.2 s (29% of a core) |
| Reflex | 600 | 411 ms | 556 ms | 650 ms | 0.6 s (7% of a core) |
| Panel | 600 | 466 ms | 1.0 s | 1.2 s | 10.4 s (92% of a core) |
| Streamlit | 600 | 1.1 s | 1.4 s | 1.6 s | 12.7 s (58% of a core) |
| Pyodide (no framework) | 600 | 284 ms | 536 ms | 645 ms | 0.0 s (0% of a core) |

## Test 9: save to screen (development mode, on this machine)

From saving a change in the app's file to seeing it in the open page. Medians of 10 saves: 5 that change what the page looks like, and 5 that change what the code works out.

| Framework | All 10 saves | Quickest and slowest | A change of looks | A change of code | Second pass |
|---|---|---|---|---|---|
| spidder | 209 ms | 159 ms to 273 ms | 234 ms | 184 ms | 210 ms |
| FastHTML | 1.3 s | 1.2 s to 1.3 s | 1.3 s | 1.3 s | 1.3 s |
| Shiny | 663 ms | 600 ms to 722 ms | 633 ms | 671 ms | 674 ms |
| Dash | 2.6 s | 2.2 s to 2.9 s | 2.6 s | 2.6 s | 2.5 s |
| NiceGUI | 1.3 s | 842 ms to 1.8 s | 1.6 s | 1.1 s | 1.3 s |
| Gradio | 262 ms | 214 ms to 360 ms | 259 ms | 275 ms | 265 ms |
| Reflex | 822 ms | 621 ms to 1.0 s | 993 ms | 659 ms | 848 ms |
| Panel | 260 ms | 239 ms to 297 ms | 247 ms | 267 ms | 272 ms |
| Streamlit | 55 ms | 47 ms to 69 ms | 50 ms | 56 ms | 57 ms |

