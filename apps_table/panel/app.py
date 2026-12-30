import pandas as pd
import panel as pn

from data import ROWS

pn.extension("tabulator")

TABLE = pd.DataFrame(ROWS)
box = pn.widgets.TextInput(placeholder="Search by name or role")


def search(query):
    q = query.lower()
    return TABLE[TABLE["name"].str.lower().str.contains(q, regex=False) | TABLE["role"].str.lower().str.contains(q, regex=False)]


found = pn.bind(search, box.param.value_input)
pn.Column("# Team table", box, pn.bind(lambda f: f"{len(f)} rows", found),
          pn.widgets.Tabulator(found, show_index=False, disabled=True, pagination="remote", page_size=25)).servable(title="Team table")
