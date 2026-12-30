"""The evaluation pages for learners and for the trainer."""

from typing import Annotated, Literal

from fastapi import APIRouter, Form, HTTPException, Request, Response
from fastapi.responses import RedirectResponse

from skillkraft_web import evaluation_service, security, services
from skillkraft_web.routes import page

router = APIRouter()


@router.get("/evaluation")
def evaluation_page(request: Request) -> Response:
    state = request.app.state
    user = security.current_user(request)
    evaluation = evaluation_service.current(state.engine)
    if evaluation is None:
        results = evaluation_service.released_results(state.engine, state.unseen, user["id"])
        return page(request, "evaluation_closed.html", results=results)
    tasks = evaluation_service.tasks(state.engine, evaluation, state.unseen, user["id"])
    return page(request, "evaluation.html", evaluation=evaluation, tasks=tasks)


@router.post("/evaluation/events", status_code=204)
def event(
    request: Request,
    kind: Annotated[Literal["joined", "hidden", "blur", "fullscreen", "paste", "copy"], Form()],
) -> None:
    try:
        evaluation_service.record(request.app.state.engine, security.current_user(request)["id"], kind)
    except evaluation_service.NotOpen as error:
        raise HTTPException(409, "No evaluation is running.") from error


@router.post("/evaluation/activity", status_code=204)
def activity(request: Request, slug: Annotated[str, Form(max_length=60)]) -> None:
    evaluation = evaluation_service.current(request.app.state.engine)
    if evaluation is None or slug not in evaluation["slugs"]:
        raise HTTPException(404, "That is not part of a running evaluation.")
    services.record_time(request.app.state.engine, security.current_user(request)["id"], slug, "evaluate")


@router.post("/evaluation/{slug}/submit")
def submit(request: Request, slug: str, code: Annotated[str, Form()] = "") -> Response:
    state = request.app.state
    user = security.current_user(request)
    evaluation = evaluation_service.current(state.engine)
    if evaluation is None or slug not in evaluation["slugs"]:
        return page(request, "message.html", 409, message="The evaluation is over. Nothing more can be sent.")
    try:
        number = services.submit(state.engine, user["id"], slug, code, evaluation["id"])
    except services.CodeTooLong:
        return page(request, "message.html", 413, message="Your test file is too long to run.")
    except services.AlreadyRunning:
        return page(request, "message.html", 409, message="Your last run has not finished. Send again in a moment.")
    return page(request, "result.html", result=services.submission(state.engine, state.unseen, number, user["id"]))


@router.get("/admin/evaluations")
def evaluations(request: Request) -> Response:
    found = evaluation_service.listing(request.app.state.engine)
    return page(request, "admin_evaluations.html", evaluations=found, unseen=request.app.state.unseen.values())


@router.post("/admin/evaluations")
def create(
    request: Request,
    title: Annotated[str, Form(min_length=1, max_length=80)],
    minutes: Annotated[int, Form(ge=5, le=180)],
    slugs: Annotated[list[str], Form(max_length=20)],
) -> Response:
    if not set(slugs) <= set(request.app.state.unseen):
        raise HTTPException(404, "There is no such exercise.")
    evaluation_service.create(request.app.state.engine, title, minutes, slugs)
    return RedirectResponse("/admin/evaluations", status_code=303)


@router.get("/admin/evaluations/{evaluation_id}")
def watch(request: Request, evaluation_id: int) -> Response:
    found = evaluation_service.watch(request.app.state.engine, evaluation_id)
    if found is None:
        raise HTTPException(404, "There is no such evaluation.")
    evaluation, rows = found
    return page(request, "admin_watch.html", evaluation=evaluation, rows=rows, unseen=request.app.state.unseen)


@router.post("/admin/evaluations/{evaluation_id}/{action}")
def change(request: Request, evaluation_id: int, action: Literal["start", "close", "release"]) -> Response:
    if not evaluation_service.change(request.app.state.engine, evaluation_id, action):
        raise HTTPException(404, "There is no such evaluation.")
    return RedirectResponse("/admin/evaluations", status_code=303)
