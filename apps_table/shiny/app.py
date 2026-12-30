import pandas as pd
from shiny import reactive
from shiny.express import input, render, ui

from data import ROWS

TABLE = pd.DataFrame(ROWS)

ui.page_opts(title="Team table")
ui.input_text("q", None, placeholder="Search by name or role")


@reactive.calc
def found():
    q = input.q().lower()
    return TABLE[TABLE["name"].str.lower().str.contains(q, regex=False) | TABLE["role"].str.lower().str.contains(q, regex=False)]


@render.text
def count():
    return f"{len(found())} rows"


@render.data_frame
def table():
    return render.DataGrid(found())
