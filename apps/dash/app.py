from dash import Dash, Input, Output, dcc, html

from data import PEOPLE

app = Dash(__name__, title="Team directory")
app.layout = html.Div([
    html.H1("Team directory"),
    dcc.Input(id="q", type="search", placeholder="Search by name or role", value="", debounce=False),
    html.P(id="count"),
    html.Ul(id="rows"),
])


@app.callback(Output("count", "children"), Output("rows", "children"), Input("q", "value"))
def search(query):
    q = (query or "").lower()
    found = [p for p in PEOPLE if q in p["name"].lower() or q in p["role"].lower()]
    return f"{len(found)} people", [html.Li([html.B(p["name"]), " · " + p["role"]]) for p in found]


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8503, debug=False)
