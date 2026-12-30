from spidder import component, div, h1
from spidder.ui import DataTable


@component
def App():
    return div(
        h1("Team table", className="text-2xl font-bold"),
        DataTable("/api/team", label="Team", search=True, page_size=25),
        className="mx-auto flex max-w-3xl flex-col gap-4 p-6",
    )
