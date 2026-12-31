"""Routes read the request, call a service and render a page. No queries here (ADR-0001)."""

from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Form, HTTPException, Request, Response
from fastapi.responses import PlainTextResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from skillkraft_core import accounts
from skillkraft_core.content import Exercise, Module
from skillkraft_web import dashboard, evaluation_service, security, services

router = APIRouter()
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


def page(request: Request, name: str, status: int = 200, **values: Any) -> Response:
    user = getattr(request.state, "user", None)
    hand_up = getattr(request.state, "hand_up", False)
    return templates.TemplateResponse(request, name, {"user": user, "hand_up": hand_up, **values}, status_code=status)


def module_or_404(request: Request, slug: str) -> Module:
    """A module the signed-in user may see. Unreleased looks the same as missing (C4)."""
    module: Module | None = request.app.state.modules.get(slug)
    is_admin = security.current_user(request)["role"] == "admin"
    if module is None or not (is_admin or services.is_released(request.app.state.engine, module.session)):
        raise HTTPException(404, "There is no such module.")
    return module


def exercise_or_404(request: Request, slug: str) -> Exercise:
    exercise: Exercise | None = request.app.state.exercises.get(slug)
    if exercise is None:
        raise HTTPException(404, "There is no such exercise.")
    module_or_404(request, exercise.module)
    return exercise


@router.get("/healthz")
def health() -> Response:
    return PlainTextResponse("ok")


@router.get("/login")
def login_form(request: Request) -> Response:
    return page(request, "login.html", message="", username="")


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
        return page(request, "login.html", 429, message="Too many wrong passwords. Wait 15 minutes.", username=username)
    if token is None:
        return page(request, "login.html", 401, message="That user ID and password do not match.", username=username)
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


COURSE = "software-testing"


def _board(request: Request) -> dashboard.Board:
    state = request.app.state
    user = security.current_user(request)
    see_all = user["role"] == "admin"
    results = evaluation_service.released_results(state.engine, state.modules, user["id"])
    return dashboard.build(state.engine, state.modules, state.exercises, state.uploads, user["id"], see_all, results)


@router.get("/")
def home(request: Request) -> Response:
    """The workspace: the courses a learner has. There is one."""
    board = _board(request)
    return page(request, "workspace.html", board=board, stages=dashboard.journey(board), course=COURSE)


def _course(request: Request, slug: str, tab: str) -> Response:
    if slug != COURSE:
        raise HTTPException(404, "There is no such course.")
    board = _board(request)
    return page(request, "course.html", board=board, stages=dashboard.journey(board), course=COURSE, tab=tab)


@router.get("/courses/{slug}")
def course_sessions(request: Request, slug: str) -> Response:
    return _course(request, slug, "sessions")


@router.get("/courses/{slug}/modules")
def course_modules(request: Request, slug: str) -> Response:
    return _course(request, slug, "modules")


def session_progress(request: Request, module_slug: str) -> dict[str, int]:
    """How much of this module's session the learner has done, to show right after a success."""
    number = request.app.state.modules[module_slug].session
    cards = [c for c in _board(request).cards if c.session == number]
    done, total = sum(c.practice_done for c in cards), sum(c.practice_total for c in cards)
    return {"session": number, "done": done, "total": total}


def result_page(request: Request, result: dict[str, Any] | None, status: int = 200, note: str = "") -> Response:
    progress = None
    if result and result["status"] == "done" and result["score"] == 100 and not result["playground"]:
        task = request.app.state.scored.get(result["exercise_slug"])
        progress = session_progress(request, task.module) if task else None
    return page(request, "result.html", status, result=result, note=note, progress=progress)


@router.post("/help")
def raise_hand(
    request: Request,
    up: Annotated[bool, Form()],
    place: Annotated[str, Form(max_length=100)] = "",
) -> Response:
    """A learner says they are stuck, or takes it back. Always about the signed-in learner."""
    user = security.current_user(request)
    services.set_hand(request.app.state.engine, user["id"], user["username"], place if up else None)
    request.state.hand_up = up
    if request.headers.get("hx-request"):
        return page(request, "_hand.html", place=place)
    return RedirectResponse(place if place.startswith("/") and not place.startswith("//") else "/", status_code=303)


@router.get("/exercises/{slug}")
def exercise_page(request: Request, slug: str) -> Response:
    exercise = exercise_or_404(request, slug)
    user = security.current_user(request)
    view, code, latest = services.open_exercise(request.app.state.engine, exercise, user["id"])
    state = request.app.state
    result = services.submission(state.engine, state.scored, latest, user["id"]) if latest else None
    tasks = [e.slug for e in state.exercises.values() if e.module == exercise.module]
    return page(
        request,
        "exercise.html",
        exercise=view,
        code=code,
        result=result,
        box=f"result-{slug}",
        module=state.modules[exercise.module],
        step_number=tasks.index(slug) + 1,
    )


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
        active = services.active_submission(engine, request.app.state.scored, user["id"])
        return result_page(request, active, 409, "Your last run has not finished yet.")
    found = services.submission(engine, request.app.state.scored, submission_id, user["id"])
    return result_page(request, found)


@router.get("/submissions/{submission_id}")
def result(request: Request, submission_id: int) -> Response:
    user = security.current_user(request)
    found = services.submission(request.app.state.engine, request.app.state.scored, submission_id, user["id"])
    if found is None:
        raise HTTPException(404, "There is no such result.")
    return result_page(request, found)


@router.get("/submissions/{submission_id}/sealed")
def sealed_result(request: Request, submission_id: int) -> Response:
    """The same page, at an address that stays open while an evaluation locks everything else."""
    return result(request, submission_id)


@router.post("/activity", status_code=204)
def activity(
    request: Request,
    slug: Annotated[str, Form(max_length=60)],
    stage: Annotated[Literal["learn", "practice"], Form()],
) -> None:
    module = module_or_404(request, slug)
    services.record_time(request.app.state.engine, security.current_user(request)["id"], module.slug, stage)
