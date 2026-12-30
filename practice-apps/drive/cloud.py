"""The cloud-drive project: accounts, folders, sharing and administration, under /v1/api.

Practice data only, kept in memory. Every answer has the same shape: {"code", "message", "data"}.
"""

import re
import secrets
import time
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Form, Header, Request, Response, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

ADMIN = ("admin@drive.test", "admin-pass-1")
MAX_FILE_BYTES = 20_000_000
QUOTA_BYTES = 100_000_000
DAY_SECONDS = 86_400
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")

router = APIRouter(prefix="/v1/api")
users: dict[int, dict] = {}
tokens: dict[str, int] = {}
captchas: dict[str, str] = {}
nodes: dict[int, dict] = {}
shares: dict[int, dict] = {}
counter = [0]


class Refused(Exception):
    def __init__(self, status: int, message: str) -> None:
        self.status, self.message = status, message


class Captcha(BaseModel):
    captcha_id: str = ""
    code: str = ""


class Login(Captcha):
    email: str
    password: str


class Account(Login):
    nickname: str


class NewPassword(BaseModel):
    old_password: str
    new_password: str


class Folder(BaseModel):
    name: str
    parent: int = 0


class Name(BaseModel):
    name: str


class Parent(BaseModel):
    parent: int = 0


class NewShare(BaseModel):
    file_id: int
    days: int = 7
    access_code: str = ""


class Days(BaseModel):
    days: int


class Shared(BaseModel):
    code: str
    access_code: str = ""


class Save(Shared):
    parent: int = 0


class UserChange(BaseModel):
    disabled: bool | None = None
    quota: int | None = None


def answer(data: object = None, message: str = "Successful", status: int = 200) -> JSONResponse:
    return JSONResponse({"code": status, "message": message, "data": data}, status)


def install(app: FastAPI) -> None:
    async def refused(_: Request, error: Refused) -> JSONResponse:
        return answer(None, error.message, error.status)

    app.add_exception_handler(Refused, refused)
    app.include_router(router)
    app.add_api_route("/cloud", page, response_class=HTMLResponse, include_in_schema=False)


def page() -> str:
    return (Path(__file__).parent / "cloud.html").read_text()


def next_id() -> int:
    counter[0] += 1
    return counter[0]


def reset() -> None:
    for store in (users, tokens, captchas, nodes, shares):
        store.clear()
    counter[0] = 0
    add_user(ADMIN[0], "Admin", ADMIN[1], "admin")


def add_user(email: str, nickname: str, password: str, role: str = "user") -> None:
    number = next_id()
    users[number] = {"email": email, "nickname": nickname, "password": password, "role": role,
                     "disabled": False, "quota": QUOTA_BYTES}


def check_captcha(body: Captcha) -> None:
    expected = captchas.pop(body.captcha_id, None)
    if expected is None or body.code != expected:
        raise Refused(400, "Invalid verification code")


def check_password(password: str) -> None:
    if not 8 <= len(password) <= 32:
        raise Refused(400, "Password length must be between 8 and 32 characters")


def find_user(email: str) -> int | None:
    return next((i for i, u in users.items() if u["email"] == email.lower()), None)


def current(authorization: str = Header("")) -> int:
    number = tokens.get(authorization.removeprefix("Bearer "))
    if number is None or number not in users or users[number]["disabled"]:
        raise Refused(401, "Please sign in")
    return number


def administrator(number: int = Depends(current)) -> int:
    if users[number]["role"] != "admin":
        raise Refused(403, "Administrators only")
    return number


def public_user(number: int) -> dict:
    user = users[number]
    return {"id": number, "email": user["email"], "nickname": user["nickname"], "role": user["role"],
            "disabled": user["disabled"], "quota": user["quota"], "used": used(number)}


@router.get("/captcha")
def new_captcha() -> JSONResponse:
    captcha_id, code = secrets.token_hex(8), f"{secrets.randbelow(1_000_000):06d}"
    captchas[captcha_id] = code
    return answer({"captcha_id": captcha_id, "code": code})


@router.post("/auth/register")
def register(body: Account) -> JSONResponse:
    check_captcha(body)
    if not EMAIL.fullmatch(body.email):
        raise Refused(400, "Please enter a valid email address")
    check_password(body.password)
    if not body.nickname.strip():
        raise Refused(400, "Please enter a nickname")
    if find_user(body.email) is not None:
        raise Refused(409, "The email address is already registered")
    add_user(body.email.lower(), body.nickname.strip(), body.password)
    return answer(None, "Registered successfully", 201)


@router.post("/auth/login")
def login(body: Login) -> JSONResponse:
    check_captcha(body)
    number = find_user(body.email)
    if number is None or users[number]["password"] != body.password:
        raise Refused(401, "Invalid email or password")
    if users[number]["disabled"]:
        raise Refused(403, "Account disabled")
    token = secrets.token_hex(16)
    tokens[token] = number
    return answer({"token": token, **public_user(number)}, "Login successful")


@router.post("/auth/password/reset")
def reset_password(body: Account) -> JSONResponse:
    check_captcha(body)
    number = find_user(body.email)
    if number is None or users[number]["nickname"] != body.nickname:
        raise Refused(404, "No account matches that email and nickname")
    check_password(body.password)
    users[number]["password"] = body.password
    return answer(None, "Password reset successful")


@router.put("/auth/password")
def change_password(body: NewPassword, number: int = Depends(current)) -> JSONResponse:
    if users[number]["password"] != body.old_password:
        raise Refused(400, "The current password is wrong")
    check_password(body.new_password)
    users[number]["password"] = body.new_password
    return answer(None, "Password changed")


@router.get("/auth/me")
def me(number: int = Depends(current)) -> JSONResponse:
    return answer(public_user(number))


@router.post("/auth/logout")
def logout(authorization: str = Header(""), _: int = Depends(current)) -> JSONResponse:
    tokens.pop(authorization.removeprefix("Bearer "), None)
    return answer(None, "Signed out")


# Folders and files. Parent 0 is the top, "My Files".


def owned(node_id: int, user: int, deleted: bool = False) -> dict:
    node = nodes.get(node_id)
    if node is None or node["deleted"] != deleted:
        raise Refused(404, "No such file or folder")
    if node["owner"] != user:
        raise Refused(403, "This is not your file")
    return node


def folder_or_top(parent: int, user: int) -> None:
    if parent and owned(parent, user)["type"] != "folder":
        raise Refused(400, "That is not a folder")


def children(user: int, parent: int) -> list[int]:
    return [i for i, n in nodes.items() if n["owner"] == user and n["parent"] == parent and not n["deleted"]]


def size_of(node_id: int) -> int:
    node = nodes[node_id]
    if node["type"] == "file":
        return len(node["content"])
    return sum(size_of(i) for i in children(node["owner"], node_id))


def used(user: int) -> int:
    return sum(len(n["content"]) for n in nodes.values() if n["owner"] == user)


def path_of(node_id: int) -> str:
    names = []
    while node_id:
        names.append(nodes[node_id]["name"])
        node_id = nodes[node_id]["parent"]
    return "/".join(["My Files", *reversed(names)])


def category(name: str) -> str:
    ending = name.rsplit(".", 1)[-1].lower()
    kinds = {"image": ("jpg", "jpeg", "png", "gif"), "video": ("mp4", "mov"), "document": ("txt", "pdf", "docx")}
    return next((kind for kind, endings in kinds.items() if ending in endings), "other")


def public(node_id: int) -> dict:
    node = nodes[node_id]
    kind = "folder" if node["type"] == "folder" else category(node["name"])
    return {"id": node_id, "name": node["name"], "type": node["type"], "category": kind,
            "parent": node["parent"], "size": size_of(node_id), "path": path_of(node_id)}


def clean_name(name: str, user: int, parent: int, skip: int = 0) -> str:
    name = name.strip()
    if not name or "/" in name:
        raise Refused(400, "Please enter a valid name")
    if any(i != skip and nodes[i]["name"].lower() == name.lower() for i in children(user, parent)):
        raise Refused(409, "A file or folder with this name already exists")
    return name


def add_node(user: int, parent: int, name: str, kind: str, content: bytes = b"") -> int:
    number = next_id()
    nodes[number] = {"owner": user, "parent": parent, "name": name, "type": kind,
                     "content": content, "deleted": False}
    return number


@router.get("/files")
def listing(parent: int = 0, q: str = "", kind: str = "", user: int = Depends(current)) -> JSONResponse:
    folder_or_top(parent, user)
    everywhere = bool(q or kind)
    found = [i for i, n in nodes.items() if n["owner"] == user and not n["deleted"]] if everywhere else children(
        user, parent)
    shown = [public(i) for i in found if q.lower() in nodes[i]["name"].lower()]
    return answer([item for item in shown if not kind or item["category"] == kind])


@router.post("/files/folder")
def new_folder(body: Folder, user: int = Depends(current)) -> JSONResponse:
    folder_or_top(body.parent, user)
    name = clean_name(body.name, user, body.parent)
    return answer(public(add_node(user, body.parent, name, "folder")), "Operate successfully", 201)


@router.post("/files/upload")
def upload(file: UploadFile, parent: Annotated[int, Form()] = 0, user: int = Depends(current)) -> JSONResponse:
    folder_or_top(parent, user)
    content = file.file.read(MAX_FILE_BYTES + 1)
    if len(content) > MAX_FILE_BYTES:
        raise Refused(413, "The file is too large")
    if used(user) + len(content) > users[user]["quota"]:
        raise Refused(413, "Not enough space")
    name = clean_name(file.filename or "", user, parent)
    return answer(public(add_node(user, parent, name, "file", content)), "Upload successful", 201)


@router.get("/files/{node_id}")
def details(node_id: int, user: int = Depends(current)) -> JSONResponse:
    owned(node_id, user)
    inside = [nodes[i]["type"] for i in children(user, node_id)]
    return answer({**public(node_id), "folders": inside.count("folder"), "files": inside.count("file")})


@router.get("/files/{node_id}/download")
def download(node_id: int, user: int = Depends(current)) -> Response:
    node = owned(node_id, user)
    if node["type"] != "file":
        raise Refused(400, "Folders cannot be downloaded")
    return Response(node["content"], media_type="application/octet-stream")


@router.put("/files/{node_id}")
def rename(node_id: int, body: Name, user: int = Depends(current)) -> JSONResponse:
    node = owned(node_id, user)
    node["name"] = clean_name(body.name, user, node["parent"], skip=node_id)
    return answer(public(node_id), "Operate successfully")


@router.put("/files/{node_id}/move")
def move(node_id: int, body: Parent, user: int = Depends(current)) -> JSONResponse:
    node = owned(node_id, user)
    folder_or_top(body.parent, user)
    above = body.parent
    while above:
        if above == node_id:
            raise Refused(400, "A folder cannot be moved into itself")
        above = nodes[above]["parent"]
    clean_name(node["name"], user, body.parent, skip=node_id)
    node["parent"] = body.parent
    return answer(public(node_id), "Operate successfully")


def mark(node_id: int, deleted: bool) -> None:
    nodes[node_id]["deleted"] = deleted


@router.delete("/files/{node_id}")
def delete(node_id: int, user: int = Depends(current)) -> JSONResponse:
    owned(node_id, user)
    mark(node_id, True)
    return answer(None, "Moved to the recycle bin")


@router.get("/recycle")
def recycle(user: int = Depends(current)) -> JSONResponse:
    return answer([public(i) for i, n in nodes.items() if n["owner"] == user and n["deleted"]])


@router.post("/recycle/{node_id}/restore")
def restore(node_id: int, user: int = Depends(current)) -> JSONResponse:
    node = owned(node_id, user, deleted=True)
    clean_name(node["name"], user, node["parent"], skip=node_id)
    mark(node_id, False)
    return answer(public(node_id), "Restored")


def destroy(node_id: int) -> None:
    for child in [i for i, n in nodes.items() if n["parent"] == node_id]:
        destroy(child)
    for share_id in [i for i, s in shares.items() if s["file_id"] == node_id]:
        del shares[share_id]
    nodes.pop(node_id, None)


@router.delete("/recycle/{node_id}")
def delete_forever(node_id: int, user: int = Depends(current)) -> JSONResponse:
    owned(node_id, user, deleted=True)
    destroy(node_id)
    return answer(None, "Deleted permanently")


# Sharing. days 0 means the share never expires.


def expiry(days: int) -> float | None:
    if days not in (0, 1, 7, 30):
        raise Refused(400, "Choose 1, 7 or 30 days, or 0 for never")
    return time.time() + days * DAY_SECONDS if days else None


def public_share(share_id: int) -> dict:
    share = shares[share_id]
    expires = share["expires"]
    when = "never" if expires is None else time.strftime("%Y-%m-%d %H:%M", time.localtime(expires))
    return {"id": share_id, "file_id": share["file_id"], "name": nodes[share["file_id"]]["name"],
            "code": share["code"], "access_code": share["access_code"], "expires": when}


def open_share(body: Shared) -> int:
    for share in shares.values():
        alive = share["expires"] is None or share["expires"] > time.time()
        if share["code"] == body.code and alive and not nodes[share["file_id"]]["deleted"]:
            if share["access_code"] != body.access_code:
                raise Refused(403, "Wrong access code")
            return share["file_id"]
    raise Refused(404, "This share does not exist or has expired")


def own_share(share_id: int, user: int) -> dict:
    share = shares.get(share_id)
    if share is None:
        raise Refused(404, "No such share")
    if share["owner"] != user:
        raise Refused(403, "This is not your share")
    return share


@router.post("/shares")
def new_share(body: NewShare, user: int = Depends(current)) -> JSONResponse:
    if owned(body.file_id, user)["type"] != "file":
        raise Refused(400, "Only files can be shared")
    if body.access_code and not re.fullmatch(r"[A-Za-z0-9]{4}", body.access_code):
        raise Refused(400, "The access code is 4 letters or digits")
    number = next_id()
    shares[number] = {"owner": user, "file_id": body.file_id, "code": secrets.token_hex(4),
                      "access_code": body.access_code or secrets.token_hex(2), "expires": expiry(body.days)}
    return answer(public_share(number), "Shared", 201)


@router.get("/shares")
def my_shares(user: int = Depends(current)) -> JSONResponse:
    return answer([public_share(i) for i, s in shares.items() if s["owner"] == user])


@router.put("/shares/{share_id}")
def change_share(share_id: int, body: Days, user: int = Depends(current)) -> JSONResponse:
    own_share(share_id, user)["expires"] = expiry(body.days)
    return answer(public_share(share_id), "Operate successfully")


@router.delete("/shares/{share_id}")
def cancel_share(share_id: int, user: int = Depends(current)) -> JSONResponse:
    own_share(share_id, user)
    del shares[share_id]
    return answer(None, "Share cancelled")


@router.post("/shares/check")
def check_share(body: Shared, _: int = Depends(current)) -> JSONResponse:
    node_id = open_share(body)
    return answer({"name": nodes[node_id]["name"], "size": size_of(node_id)})


@router.post("/shares/save")
def save_share(body: Save, user: int = Depends(current)) -> JSONResponse:
    source = nodes[open_share(body)]
    folder_or_top(body.parent, user)
    if used(user) + len(source["content"]) > users[user]["quota"]:
        raise Refused(413, "Not enough space")
    name = clean_name(source["name"], user, body.parent)
    return answer(public(add_node(user, body.parent, name, "file", source["content"])), "Saved", 201)


# Administration.


def other_user(number: int, admin: int) -> dict:
    if number not in users:
        raise Refused(404, "No such user")
    if number == admin:
        raise Refused(400, "You cannot change your own account here")
    return users[number]


@router.get("/admin/users")
def all_users(_: int = Depends(administrator)) -> JSONResponse:
    return answer([public_user(i) for i in users])


@router.put("/admin/users/{number}")
def change_user(number: int, body: UserChange, admin: int = Depends(administrator)) -> JSONResponse:
    user = other_user(number, admin)
    if body.disabled is not None:
        user["disabled"] = body.disabled
    if body.quota is not None:
        if body.quota < 0:
            raise Refused(400, "Space cannot be negative")
        user["quota"] = body.quota
    return answer(public_user(number), "Operate successfully")


@router.delete("/admin/users/{number}")
def delete_user(number: int, admin: int = Depends(administrator)) -> JSONResponse:
    other_user(number, admin)
    for node_id in [i for i, n in nodes.items() if n["owner"] == number]:
        destroy(node_id)
    del users[number]
    return answer(None, "User deleted")


@router.post("/reset/system")
def reset_system() -> JSONResponse:
    reset()
    return answer(None, "System reset")


reset()
