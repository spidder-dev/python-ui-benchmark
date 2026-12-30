from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from data import PEOPLE

app = FastAPI()


@app.get("/api/people")
def people(q: str = "") -> list[dict[str, str]]:
    q = q.lower()
    return [p for p in PEOPLE if q in p["name"].lower() or q in p["role"].lower()]


app.mount("/", StaticFiles(directory="dist", html=True))   # the page `spidder build` made
