from nicegui import ui

from data import PEOPLE


@ui.page("/")
def index():
    ui.label("Team directory").classes("text-2xl font-bold")
    box = ui.input(placeholder="Search by name or role")

    @ui.refreshable
    def results():
        q = (box.value or "").lower()
        found = [p for p in PEOPLE if q in p["name"].lower() or q in p["role"].lower()]
        ui.label(f"{len(found)} people")
        with ui.column():
            for p in found:
                ui.label(f"{p['name']} · {p['role']}")

    results()
    box.on_value_change(results.refresh)


ui.run(host="127.0.0.1", port=8504, reload=False, show=False)
