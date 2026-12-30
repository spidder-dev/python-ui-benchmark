import panel as pn

from data import PEOPLE

pn.extension()

box = pn.widgets.TextInput(placeholder="Search by name or role")


def results(query):
    q = query.lower()
    found = [p for p in PEOPLE if q in p["name"].lower() or q in p["role"].lower()]
    return f"{len(found)} people\n\n" + "\n".join(f"- **{p['name']}** · {p['role']}" for p in found)


pn.Column("# Team directory", box, pn.pane.Markdown(pn.bind(results, box.param.value_input))).servable(title="Team directory")
