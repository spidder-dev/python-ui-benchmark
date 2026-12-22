import js
from pyodide.ffi import create_proxy

from data import PEOPLE

doc = js.document
app = doc.getElementById("app")
app.innerHTML = '<h1>Team directory</h1><input id="q" type="search" placeholder="Search by name or role"><p id="count"></p><ul id="rows"></ul>'
box, count, rows = doc.getElementById("q"), doc.getElementById("count"), doc.getElementById("rows")


def render(*_):
    q = box.value.lower()
    found = [p for p in PEOPLE if q in p["name"].lower() or q in p["role"].lower()]
    count.textContent = f"{len(found)} people"
    rows.innerHTML = "".join(f"<li><b>{p['name']}</b> · {p['role']}</li>" for p in found)


render()
box.addEventListener("input", create_proxy(render))
