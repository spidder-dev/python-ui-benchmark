from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from spidder.server import table_route

from data import ROWS

app = FastAPI()
table_route(app, "/api/team", ROWS, columns=["name", "role", "team"])
app.mount("/", StaticFiles(directory="dist", html=True))   # the page `spidder build` made
