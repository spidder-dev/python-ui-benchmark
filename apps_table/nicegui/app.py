from nicegui import ui

from data import ROWS

COLUMNS = [{"name": c, "label": c.title(), "field": c, "sortable": True} for c in ["name", "role", "team"]]


@ui.page("/")
def index():
    ui.label("Team table").classes("text-2xl font-bold")
    box = ui.input(placeholder="Search by name or role")
    count = ui.label(f"{len(ROWS)} rows")
    table = ui.table(columns=COLUMNS, rows=ROWS, row_key="name", pagination=25)

    def search():
        q = (box.value or "").lower()
        found = [r for r in ROWS if q in r["name"].lower() or q in r["role"].lower()]
        count.text = f"{len(found)} rows"
        table.rows = found

    box.on_value_change(search)


ui.run(host="127.0.0.1", port=8504, reload=False, show=False)
