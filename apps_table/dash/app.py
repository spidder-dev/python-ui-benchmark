import dash_ag_grid as dag
from dash import Dash, Input, Output, dcc, html

from data import ROWS

app = Dash(__name__, title="Team table")
app.layout = html.Div([
    html.H1("Team table"),
    dcc.Input(id="q", type="search", placeholder="Search by name or role", value="", debounce=False),
    html.P(id="count"),
    # Dash's own DataTable is deprecated; its documentation recommends AG Grid
    dag.AgGrid(id="table", columnDefs=[{"field": c} for c in ["name", "role", "team"]],
               dashGridOptions={"pagination": True, "paginationPageSize": 25, "paginationPageSizeSelector": False}),
])


@app.callback(Output("count", "children"), Output("table", "rowData"), Input("q", "value"))
def search(query):
    q = (query or "").lower()
    found = [r for r in ROWS if q in r["name"].lower() or q in r["role"].lower()]
    return f"{len(found)} rows", found


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8503, debug=False)
