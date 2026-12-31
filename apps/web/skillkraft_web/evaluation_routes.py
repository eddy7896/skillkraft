"""The evaluation pages for learners and for the trainer."""

from typing import Annotated, Literal

from fastapi import APIRouter, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import RedirectResponse

from skillkraft_web import evaluation_service, results_service, security, services
from skillkraft_web.routes import page

router = APIRouter()


@router.get("/evaluation")
def evaluation_page(request: Request) -> Response:
    state = request.app.state
    user = security.current_user(request)
    evaluation = evaluation_service.current(state.engine)
    if evaluation is None:
        results = evaluation_service.released_results(state.engine, state.modules, user["id"])
        return page(request, "evaluation_closed.html", results=results)
    return page(
        request,
        "evaluation.html",
        evaluation=evaluation,
        tasks=evaluation_service.tasks(state.engine, evaluation, state.papers, user["id"]),
        questions=[q for _, _, q in evaluation_service.paper(state.modules, evaluation)],
        chosen=evaluation_service.chosen_answers(state.engine, state.modules, evaluation, user["id"]),
        tools=evaluation_service.uses_tools(evaluation),
    )


@router.get("/evaluation/results/{evaluation_id}")
def my_feedback(request: Request, evaluation_id: int) -> Response:
    state = request.app.state
    user = security.current_user(request)
    found = evaluation_service.feedback(state.engine, state.modules, state.papers, evaluation_id, user["id"])
    if found is None:
        raise HTTPException(404, "There is no feedback to show for that evaluation.")
    title, answered, attempts = found
    return page(request, "evaluation_feedback.html", title=title, answered=answered, attempts=attempts)


@router.post("/evaluation/answers", status_code=204)
def answer(
    request: Request,
    question: Annotated[int, Form(ge=0, le=500)],
    choice: Annotated[int, Form(ge=0, le=3)],
) -> None:
    state = request.app.state
    user = security.current_user(request)
    try:
        evaluation_service.answer(state.engine, state.modules, user["id"], question, choice)
    except evaluation_service.NotOpen as error:
        raise HTTPException(409, "No evaluation is running.") from error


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
    if evaluation is None or slug != evaluation["module"]:
        raise HTTPException(404, "That is not part of a running evaluation.")
    services.record_time(request.app.state.engine, security.current_user(request)["id"], slug, "evaluate")


@router.post("/evaluation/uploads/{name}/submit")
def upload(request: Request, name: str, upload: Annotated[UploadFile, File()]) -> Response:
    state = request.app.state
    user = security.current_user(request)
    evaluation = evaluation_service.current(state.engine)
    task = state.sealed_uploads.get(name)
    if evaluation is None or task is None or task.job not in evaluation["slugs"]:
        return page(request, "message.html", 409, message="The evaluation is over. Nothing more can be sent.")
    try:
        text = upload.file.read(services.MAX_UPLOAD_CHARS * 4 + 1).decode("utf-8")
        number = services.submit(state.engine, user["id"], task.job, text, evaluation["id"])
    except UnicodeDecodeError:
        return page(request, "message.html", 422, message="That file is not text. Upload the exported file itself.")
    except services.CodeTooLong:
        return page(request, "message.html", 413, message="That file is too large. Export only what the task needs.")
    except services.AlreadyRunning:
        return page(request, "message.html", 409, message="Your last run has not finished. Send again in a moment.")
    return page(request, "result.html", result=services.submission(state.engine, state.scored, number, user["id"]))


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
    return page(request, "admin_evaluations.html", evaluations=found, modules=request.app.state.modules)


@router.post("/admin/evaluations")
def create(
    request: Request,
    title: Annotated[str, Form(min_length=1, max_length=80)],
    minutes: Annotated[int, Form(ge=5, le=180)],
    module: Annotated[list[str], Form(max_length=40)],
) -> Response:
    state = request.app.state
    if any(name not in state.modules or not state.modules[name].exam for name in module):
        raise HTTPException(404, "There is no such module.")
    chosen = [name for name in state.modules if name in module]  # course order, each once
    slugs = [e.slug for e in state.unseen.values() if e.module in chosen]
    slugs += [u.job for u in state.sealed_uploads.values() if u.module in chosen]
    evaluation_service.create(state.engine, title, minutes, chosen, slugs)
    return RedirectResponse("/admin/evaluations", status_code=303)


@router.get("/admin/results")
def results(request: Request) -> Response:
    learners, sittings = results_service.sittings(request.app.state.engine, request.app.state.modules)
    return page(request, "admin_results.html", learners=learners, sittings=sittings)


@router.get("/admin/results.csv")
def results_file(request: Request) -> Response:
    found = results_service.sittings(request.app.state.engine, request.app.state.modules)
    disposition = 'attachment; filename="evaluation-results.csv"'
    return Response(results_service.as_csv(*found), media_type="text/csv", headers={"Content-Disposition": disposition})


@router.get("/admin/evaluations/{evaluation_id}/report")
def report(request: Request, evaluation_id: int) -> Response:
    state = request.app.state
    found = results_service.report(state.engine, state.modules, state.papers, evaluation_id)
    if found is None:
        raise HTTPException(404, "There is no such evaluation.")
    evaluation, questions, tasks = found
    return page(request, "admin_report.html", evaluation=evaluation, questions=questions, tasks=tasks)


@router.get("/admin/evaluations/{evaluation_id}")
def watch(request: Request, evaluation_id: int) -> Response:
    state = request.app.state
    found = evaluation_service.watch(state.engine, state.modules, evaluation_id)
    if found is None:
        raise HTTPException(404, "There is no such evaluation.")
    evaluation, rows = found
    return page(
        request,
        "admin_watch.html",
        evaluation=evaluation,
        rows=rows,
        papers=state.papers,
        questions=len(evaluation_service.paper(state.modules, evaluation)),
    )


@router.post("/admin/evaluations/{evaluation_id}/{action}")
def change(request: Request, evaluation_id: int, action: Literal["start", "close", "release"]) -> Response:
    if not evaluation_service.change(request.app.state.engine, evaluation_id, action):
        raise HTTPException(404, "There is no such evaluation.")
    return RedirectResponse("/admin/evaluations", status_code=303)
