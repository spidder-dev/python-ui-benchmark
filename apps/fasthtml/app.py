from fasthtml.common import *

from data import PEOPLE

app, rt = fast_app()


def results(q: str):
    q = q.lower()
    found = [p for p in PEOPLE if q in p["name"].lower() or q in p["role"].lower()]
    return P(f"{len(found)} people"), Ul(*[Li(B(p["name"]), " · ", p["role"]) for p in found])


@rt
def index():
    # htmx's "active search": https://htmx.org/examples/active-search/. Its example waits 500 ms after the last
    # key; we leave that out, so that each key asks the server at once, as in the other apps. With hx-sync's "replace"
    # a newer search cancels the one before it, as htmx's documentation shows: by default the last key could be lost.
    box = Input(type="search", name="q", placeholder="Search by name or role",
                hx_get=search, hx_trigger="input changed", hx_sync="this:replace", hx_target="#results")
    return Titled("Team directory", box, Div(*results(""), id="results"))


@rt
def search(q: str = ""):
    return results(q)


serve(host="127.0.0.1", port=8509, reload=False)
