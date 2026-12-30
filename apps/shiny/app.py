from shiny.express import input, render, ui

from data import PEOPLE

ui.page_opts(title="Team directory")
ui.input_text("q", None, placeholder="Search by name or role")


@render.ui
def results():
    q = input.q().lower()
    found = [p for p in PEOPLE if q in p["name"].lower() or q in p["role"].lower()]
    return ui.TagList(ui.p(f"{len(found)} people"), ui.tags.ul([ui.tags.li(ui.tags.b(p["name"]), " · " + p["role"]) for p in found]))
