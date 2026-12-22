from spidder import component, state, div, h1, input, p
from spidder.ui import Table

from data import ROWS

COLUMNS = [{"key": "name", "label": "Name"}, {"key": "role", "label": "Role"}, {"key": "team", "label": "Team"}]


@component
def App():
    query, set_query = state("")
    q = query.lower()
    found = [row for row in ROWS if q in row["name"].lower() or q in row["role"].lower()]
    return div(
        className="mx-auto max-w-3xl p-6",
        children=[
            h1("Team table", className="text-2xl font-bold"),
            input(type="search", value=query, on_input=set_query, placeholder="Search by name or role",
                  className="mt-4 w-full rounded border px-3 py-2"),
            p(f"{len(found)} rows", className="mt-2 text-sm text-zinc-500"),
            Table(COLUMNS, found, page_size=25),
        ],
    )
