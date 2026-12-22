import js
from pyodide.ffi import create_proxy

from data import ROWS

doc = js.document
doc.getElementById("app").innerHTML = ('<h1>Team table</h1><input id="q" type="search" placeholder="Search by name or role">'
                                       '<p id="count"></p><table><thead><tr><th>Name</th><th>Role</th><th>Team</th></tr></thead><tbody id="rows"></tbody></table>')
box, count, rows = doc.getElementById("q"), doc.getElementById("count"), doc.getElementById("rows")


def render(*_):
    q = box.value.lower()
    found = [r for r in ROWS if q in r["name"].lower() or q in r["role"].lower()]
    count.textContent = f"{len(found)} rows"
    rows.innerHTML = "".join(f"<tr><td>{r['name']}</td><td>{r['role']}</td><td>{r['team']}</td></tr>" for r in found[:25])


render()
box.addEventListener("input", create_proxy(render))
