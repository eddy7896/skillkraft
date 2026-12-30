"""SkillKraft Drive: a small file app to practise interface, web, speed and mobile testing against.

Runs on the learner's own laptop with made-up data. Never put it on a public address.
Start:  uvicorn app:app --port 8000        With planted defects:  DRIVE_BUGS=1 uvicorn app:app --port 8000
"""

import os
import secrets
import time
from pathlib import Path

import cloud
from fastapi import Depends, FastAPI, Header, HTTPException, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

USERS = {"ana": "ana-pass-1", "bo": "bo-pass-1"}
BUGS = os.environ.get("DRIVE_BUGS") == "1"
PAGE = Path(__file__).with_name("index.html")

app = FastAPI(title="SkillKraft Drive")
cloud.install(app)
tokens: dict[str, str] = {}
files: dict[int, dict] = {}
counter = [0]


class Login(BaseModel):
    username: str
    password: str


class NewFile(BaseModel):
    name: str
    content: str = ""


class Rename(BaseModel):
    name: str


def user(authorization: str = Header("")) -> str:
    name = tokens.get(authorization.removeprefix("Bearer "))
    if name is None:
        raise HTTPException(401, "sign in first")
    return name


def owned(number: int, name: str, check_owner: bool = True) -> dict:
    item = files.get(number)
    if item is None:
        raise HTTPException(404, "no such file")
    if check_owner and item["owner"] != name:
        raise HTTPException(403, "not your file")
    return item


def public(number: int, item: dict) -> dict:
    return {"id": number, "name": item["name"], "content": item["content"]}


def clean_name(name: str, owner: str, skip: int = 0) -> str:
    name = name.strip()
    if not name:
        raise HTTPException(400, "name required")
    same = (lambda other: other == name) if BUGS else (lambda other: other.lower() == name.lower())
    if any(i != skip and f["owner"] == owner and same(f["name"]) for i, f in files.items()):
        raise HTTPException(409, "name already used")
    return name


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return PAGE.read_text()


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/login")
def login(body: Login) -> dict:
    if USERS.get(body.username) != body.password:
        raise HTTPException(401, "wrong name or password")
    token = secrets.token_hex(16)
    tokens[token] = body.username
    return {"token": token}


@app.get("/api/files")
def listing(q: str = "", name: str = Depends(user)) -> list:
    def matches(text: str) -> bool:
        return q in text if BUGS else q.lower() in text.lower()

    return [public(i, f) for i, f in files.items() if f["owner"] == name and matches(f["name"])]


@app.post("/api/files", status_code=201)
def create(body: NewFile, name: str = Depends(user)) -> dict:
    file_name = clean_name(body.name, name)
    counter[0] += 1
    files[counter[0]] = {"owner": name, "name": file_name, "content": body.content}
    return public(counter[0], files[counter[0]])


@app.get("/api/files/{number}")
def read(number: int, name: str = Depends(user)) -> dict:
    return public(number, owned(number, name))


@app.put("/api/files/{number}")
def rename(number: int, body: Rename, name: str = Depends(user)) -> dict:
    item = owned(number, name)
    item["name"] = clean_name(body.name, name, skip=number)
    return public(number, item)


@app.delete("/api/files/{number}", status_code=204)
def delete(number: int, name: str = Depends(user)) -> Response:
    owned(number, name, check_owner=not BUGS)
    del files[number]
    return Response(status_code=204)


@app.post("/api/reset", status_code=204)
def reset() -> Response:
    files.clear()
    counter[0] = 0
    return Response(status_code=204)


@app.get("/api/slow")
def slow(ms: int = 200) -> dict:
    waited = max(0, min(ms, 2000))
    time.sleep(waited / 1000)
    return {"waited_ms": waited}
