import reflex as rx

from .data import ROWS


class State(rx.State):
    query: str = ""

    @rx.var
    def found(self) -> list[list[str]]:
        q = self.query.lower()
        return [[r["name"], r["role"], r["team"]] for r in ROWS if q in r["name"].lower() or q in r["role"].lower()]

    @rx.var
    def count(self) -> str:
        return f"{len(self.found)} rows"

    @rx.event
    def set_query(self, value: str):
        self.query = value


def index() -> rx.Component:
    return rx.container(
        rx.heading("Team table"),
        rx.input(placeholder="Search by name or role", value=State.query, on_change=State.set_query),
        rx.text(State.count),
        rx.data_table(data=State.found, columns=["name", "role", "team"], sort=True, pagination=True),
    )


app = rx.App()
app.add_page(index, title="Team table")
