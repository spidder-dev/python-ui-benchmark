from urllib.parse import quote

from spidder import component, fetch, state, div, h1, input, li, p, span, ul


@component
def App():
    query, set_query = state("")
    people, loading, error = fetch("/api/people?q=" + quote(query))
    found = people or []
    return div(
        h1("Team directory", className="text-2xl font-bold"),
        input(type="search", value=query, on_input=set_query, placeholder="Search by name or role",
              className="mt-4 w-full rounded border px-3 py-2"),
        p(error or f"{len(found)} people", className="mt-2 text-sm text-zinc-500"),
        ul((li(span(person["name"], className="font-medium"), " · " + person["role"], key=person["name"]) for person in found),
           className="mt-2 divide-y"),
        className="mx-auto max-w-xl p-6 font-sans",
    )
