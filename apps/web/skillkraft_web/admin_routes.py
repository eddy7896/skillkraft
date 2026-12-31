"""The trainer's pages. Every path starts with /admin, which the guard keeps for the admin role."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, Query, Request, Response
from fastapi.responses import RedirectResponse

from skillkraft_web import admin_service, security, tracking
from skillkraft_web.routes import page

router = APIRouter()
PageNumber = Annotated[int, Query(ge=1, le=1000)]


def _titles(request: Request) -> dict[str, str]:
    """A readable name for every kind of run: practice task, evaluation task or playground example."""
    state = request.app.state
    titles = {slug: e.title for slug, e in {**state.exercises, **state.unseen}.items()}
    for slug, module in state.modules.items():
        titles.update({f"example:{slug}:{i}": f"Example: {x.title}" for i, x in enumerate(module.examples)})
    titles.update({u.job: u.title for u in [*state.uploads.values(), *state.sealed_uploads.values()]})
    return titles


@router.get("/admin/today")
def today(request: Request, day: date | None = None) -> Response:
    view = tracking.day_view(request.app.state.engine, day, request.app.state.modules)
    steps = sum(len(t.steps) for t in request.app.state.tutorials.values())
    return page(request, "admin_today.html", view=view, all_steps=steps)


@router.post("/admin/help/{user_id}/clear")
def clear_help(request: Request, user_id: int) -> Response:
    admin_service.lower_hand(request.app.state.engine, user_id)
    if request.headers.get("hx-request"):
        return today(request)
    return RedirectResponse("/admin/today", status_code=303)


@router.get("/admin/log")
def activity_log(
    request: Request,
    day: date | None = None,
    learner: Annotated[str, Query(max_length=40)] = "",
    number: PageNumber = 1,
) -> Response:
    name = learner.strip().lower()
    shown, rows, more = tracking.log(request.app.state.engine, day, name, number)
    return page(
        request,
        "admin_log.html",
        day=shown,
        rows=rows,
        more=more,
        number=number,
        learner=name,
        words=tracking.WORDS,
        titles=_titles(request),
    )


@router.get("/admin/progress")
def progress(request: Request, number: PageNumber = 1) -> Response:
    state = request.app.state
    totals, rows, more = admin_service.overview(state.engine, state.modules, state.exercises, state.uploads, number)
    return page(
        request,
        "admin_progress.html",
        totals=totals,
        rows=rows,
        more=more,
        number=number,
        modules=list(state.modules.values()),
    )


@router.get("/admin/learners/{user_id}")
def learner(request: Request, user_id: int, number: PageNumber = 1) -> Response:
    found = admin_service.learner(request.app.state.engine, user_id, number)
    if found is None:
        raise HTTPException(404, "There is no such account.")
    person, history, more = found
    exercises = _titles(request)
    times = admin_service.time_spent(request.app.state.engine, user_id, request.app.state.modules)
    days, recent = tracking.history(request.app.state.engine, user_id, person["username"])
    return page(
        request,
        "admin_learner.html",
        days=days,
        tutorials=tracking.tutorial_progress(request.app.state.engine, user_id, request.app.state.tutorials),
        rows=recent,
        words=tracking.WORDS,
        person=person,
        history=history,
        more=more,
        number=number,
        titles=exercises,
        times=times,
    )


@router.get("/admin/submissions/{submission_id}")
def submission(request: Request, submission_id: int) -> Response:
    found = admin_service.submission(request.app.state.engine, submission_id)
    if found is None:
        raise HTTPException(404, "There is no such submission.")
    return page(request, "admin_submission.html", item=found, titles=_titles(request))


@router.get("/admin/sessions")
def sessions(request: Request) -> Response:
    found = admin_service.sessions(request.app.state.engine, request.app.state.modules)
    return page(request, "admin_sessions.html", sessions=found)


@router.post("/admin/sessions/{number}")
def release(request: Request, number: int, released: Annotated[bool, Form()]) -> Response:
    if number not in {m.session for m in request.app.state.modules.values()}:
        raise HTTPException(404, "That session has no exercises.")
    admin_service.set_released(request.app.state.engine, number, released)
    return RedirectResponse("/admin/sessions", status_code=303)


def users_page(
    request: Request,
    number: int = 1,
    search: str = "",
    created: list[tuple[str, str]] | None = None,
    error: str = "",
) -> Response:
    found, more = admin_service.users(request.app.state.engine, number, search)
    status = 422 if error else 200
    return page(
        request,
        "users.html",
        status,
        users=found,
        more=more,
        number=number,
        search=search,
        created=created,
        error=error,
    )


@router.get("/admin/users")
def users(request: Request, number: PageNumber = 1, q: Annotated[str, Query(max_length=30)] = "") -> Response:
    return users_page(request, number, q.strip().lower())


@router.post("/admin/users")
def create_users(
    request: Request,
    count: Annotated[int | None, Form(ge=1, le=admin_service.MAX_BATCH)] = None,
    names: Annotated[str, Form(max_length=2000)] = "",
) -> Response:
    try:
        created = admin_service.create_accounts(request.app.state.engine, count, names)
    except admin_service.BadUserIds as error:
        return users_page(request, error=str(error))
    return users_page(request, created=created)


@router.post("/admin/users/{user_id}/reset")
def reset(request: Request, user_id: int) -> Response:
    changed = admin_service.reset_password(request.app.state.engine, user_id)
    if changed is None:
        raise HTTPException(404, "There is no such account.")
    return users_page(request, created=[changed])


@router.post("/admin/users/{user_id}/disabled")
def disable(request: Request, user_id: int, disabled: Annotated[bool, Form()]) -> Response:
    if user_id == security.current_user(request)["id"]:
        raise HTTPException(409, "You cannot disable your own account.")
    admin_service.set_disabled(request.app.state.engine, user_id, disabled)
    return RedirectResponse("/admin/users", status_code=303)
