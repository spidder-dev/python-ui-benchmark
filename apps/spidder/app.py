from spidder import component, state, div, h1, input, li, p, span, ul

from data import PEOPLE


@component
def App():
    query, set_query = state("")
    q = query.lower()
    found = [person for person in PEOPLE if q in person["name"].lower() or q in person["role"].lower()]
    return div(
        className="mx-auto max-w-xl p-6 font-sans",
        children=[
            h1("Team directory", className="text-2xl font-bold"),
            input(type="search", value=query, on_input=set_query, placeholder="Search by name or role",
                  className="mt-4 w-full rounded border px-3 py-2"),
            p(f"{len(found)} people", id="count", className="mt-2 text-sm text-zinc-500"),
            ul([li(children=[span(person["name"], className="font-medium"), span(" · " + person["role"])], key=person["name"]) for person in found],
               className="mt-2 divide-y"),
        ],
    )
