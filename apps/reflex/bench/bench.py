import reflex as rx

from .data import PEOPLE


class State(rx.State):
    query: str = ""

    @rx.var
    def found(self) -> list[dict[str, str]]:
        q = self.query.lower()
        return [p for p in PEOPLE if q in p["name"].lower() or q in p["role"].lower()]

    @rx.var
    def count(self) -> str:
        return f"{len(self.found)} people"

    @rx.event
    def set_query(self, value: str):
        self.query = value


def row(p: dict) -> rx.Component:
    return rx.list_item(rx.text.strong(p["name"]), " · ", p["role"])


def index() -> rx.Component:
    return rx.container(
        rx.heading("Team directory"),
        rx.input(placeholder="Search by name or role", value=State.query, on_change=State.set_query),
        rx.text(State.count),
        rx.unordered_list(rx.foreach(State.found, row)),
    )


app = rx.App()
app.add_page(index, title="Team directory")
