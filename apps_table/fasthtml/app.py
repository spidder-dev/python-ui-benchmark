from fasthtml.common import *

from data import ROWS

SIZE = 25
app, rt = fast_app()


def results(q: str, page: int):
    # FastHTML has no table component, so this is an HTML table with pages of 25, asked from the server
    found = [r for r in ROWS if q.lower() in r["name"].lower() or q.lower() in r["role"].lower()]
    pages = max(1, -(-len(found) // SIZE))
    head = Thead(Tr(*[Th(c) for c in ("Name", "Role", "Team")]))
    body = Tbody(*[Tr(Td(r["name"]), Td(r["role"]), Td(r["team"])) for r in found[page * SIZE:(page + 1) * SIZE]])
    turn = lambda label, to: Button(label, hx_get=search.to(q=q, page=to), hx_target="#results", disabled=not 0 <= to < pages)
    return P(f"{len(found)} rows"), Table(head, body), Div(turn("Previous", page - 1), turn("Next", page + 1), role="group")


@rt
def index():
    box = Input(type="search", name="q", placeholder="Search by name or role",
                hx_get=search, hx_trigger="input changed", hx_sync="this:replace", hx_target="#results")
    return Titled("Team table", box, Div(*results("", 0), id="results"))


@rt
def search(q: str = "", page: int = 0):
    return results(q, page)


serve(host="127.0.0.1", port=8509, reload=False)
