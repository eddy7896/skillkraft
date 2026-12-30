"""Routes read the request, call a service and render a page. No queries here (ADR-0001)."""

from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Form, HTTPException, Request, Response
from fastapi.responses import PlainTextResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from skillkraft_core import accounts
from skillkraft_core import repositories as repo
from skillkraft_core.content import Exercise
from skillkraft_web import security, services

router = APIRouter()
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")
Csrf = Annotated[str, Form(max_length=100)]
MAX_BATCH = 40
MAX_PAGE = 1000


def page(request: Request, name: str, status: int = 200, **values: Any) -> Response:
    user = getattr(request.state, "user", None)
    return templates.TemplateResponse(request, name, {"user": user, **values}, status_code=status)


def exercise_or_404(request: Request, slug: str) -> Exercise:
    exercise: Exercise | None = request.app.state.exercises.get(slug)
    if exercise is None:
        raise HTTPException(404, "There is no such exercise.")
    return exercise


@router.get("/healthz")
def health() -> Response:
    return PlainTextResponse("ok")


@router.get("/login")
def login_form(request: Request) -> Response:
    return page(request, "login.html", message="")


@router.post("/login")
def login(
    request: Request,
    username: Annotated[str, Form(max_length=40)],
    password: Annotated[str, Form(max_length=200)],
) -> Response:
    address = request.client.host if request.client else ""
    try:
        token = services.sign_in(request.app.state.engine, username.strip().lower(), password, address)
    except accounts.TooManyAttempts:
        return page(request, "login.html", 429, message="Too many wrong passwords. Wait 15 minutes.")
    if token is None:
        return page(request, "login.html", 401, message="That user ID and password do not match.")
    response = RedirectResponse("/", status_code=303)
    secure = request.app.state.settings.cookie_secure
    response.set_cookie(
        security.COOKIE, token, max_age=accounts.SESSION_HOURS * 3600, httponly=True, secure=secure, samesite="strict"
    )
    return response


@router.post("/logout")
def logout(request: Request) -> Response:
    with request.app.state.engine.begin() as conn:
        accounts.sign_out(conn, request.cookies[security.COOKIE])
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(security.COOKIE)
    return response


@router.get("/")
def progress(request: Request) -> Response:
    user = security.current_user(request)
    rows = services.progress(request.app.state.engine, request.app.state.exercises, user["id"])
    return page(request, "progress.html", exercises=rows)


@router.get("/exercises/{slug}")
def exercise_page(request: Request, slug: str) -> Response:
    exercise = exercise_or_404(request, slug)
    user = security.current_user(request)
    view, code, latest = services.open_exercise(request.app.state.engine, exercise, user["id"])
    result = services.submission(request.app.state.engine, latest, user["id"]) if latest else None
    return page(request, "exercise.html", exercise=view, code=code, result=result)


@router.post("/exercises/{slug}/submit")
def submit(request: Request, slug: str, code: Annotated[str, Form()] = "") -> Response:
    exercise = exercise_or_404(request, slug)
    user = security.current_user(request)
    engine = request.app.state.engine
    try:
        submission_id = services.submit(engine, user["id"], exercise.slug, code)
    except services.CodeTooLong:
        return page(request, "message.html", 413, message="Your test file is too long to run.")
    except services.AlreadyRunning:
        active = services.active_submission(engine, user["id"])
        return page(request, "result.html", 409, result=active, note="Your last run has not finished yet.")
    return page(request, "result.html", result=services.submission(engine, submission_id, user["id"]))


@router.get("/submissions/{submission_id}")
def result(request: Request, submission_id: int) -> Response:
    user = security.current_user(request)
    found = services.submission(request.app.state.engine, submission_id, user["id"])
    if found is None:
        raise HTTPException(404, "There is no such result.")
    return page(request, "result.html", result=found)


def users_page(request: Request, number: int, created: list[tuple[str, str]]) -> Response:
    with request.app.state.engine.connect() as conn:
        users = repo.list_users(conn, number)
    more = len(users) == repo.PAGE_SIZE
    return page(request, "users.html", users=users, created=created, number=number, more=more)


@router.get("/admin/users")
def users(request: Request, number: int = 1) -> Response:
    return users_page(request, max(1, min(number, MAX_PAGE)), [])


@router.post("/admin/users")
def create_users(request: Request, count: Annotated[int, Form(ge=1, le=MAX_BATCH)]) -> Response:
    with request.app.state.engine.begin() as conn:
        created = accounts.create_learners(conn, count)
    return users_page(request, 1, created)


@router.post("/admin/users/{user_id}/reset")
def reset(request: Request, user_id: int) -> Response:
    with request.app.state.engine.begin() as conn:
        changed = accounts.reset_password(conn, user_id)
    if changed is None:
        raise HTTPException(404, "There is no such account.")
    return users_page(request, 1, [changed])


@router.post("/admin/users/{user_id}/disabled")
def disable(request: Request, user_id: int, disabled: Annotated[bool, Form()]) -> Response:
    if user_id == security.current_user(request)["id"]:
        raise HTTPException(409, "You cannot disable your own account.")
    with request.app.state.engine.begin() as conn:
        accounts.set_disabled(conn, user_id, disabled)
    return RedirectResponse("/admin/users", status_code=303)
