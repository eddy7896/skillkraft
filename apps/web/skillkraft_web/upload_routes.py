"""Uploading tool work for scoring. The web app stores the file and never runs it (rule 2)."""

from typing import Annotated

from fastapi import APIRouter, File, HTTPException, Request, Response, UploadFile

from skillkraft_core.content import UPLOAD_FILES, Upload
from skillkraft_web import security, services
from skillkraft_web.routes import module_or_404, page

router = APIRouter()


def upload_or_404(request: Request, slug: str) -> Upload:
    task: Upload | None = request.app.state.uploads.get(slug)
    if task is None:
        raise HTTPException(404, "There is no such task.")
    module_or_404(request, task.module)
    return task


@router.get("/uploads/{slug}")
def upload_page(request: Request, slug: str) -> Response:
    task = upload_or_404(request, slug)
    state = request.app.state
    user = security.current_user(request)
    _, _, latest = services.latest_run(state.engine, task.job, user["id"])
    result = services.submission(state.engine, state.scored, latest, user["id"]) if latest else None
    module = state.modules[task.module]
    siblings = [u.slug for u in state.uploads.values() if u.module == task.module]
    return page(
        request,
        "upload.html",
        task=task,
        module=module,
        extension=UPLOAD_FILES[task.tool],
        result=result,
        box=f"result-{slug}",
        step_number=len(module.labs) + siblings.index(slug) + 1,
    )


@router.post("/uploads/{slug}/submit")
def submit(request: Request, slug: str, upload: Annotated[UploadFile, File()]) -> Response:
    task = upload_or_404(request, slug)
    user = security.current_user(request)
    engine = request.app.state.engine
    try:
        text = upload.file.read(services.MAX_UPLOAD_CHARS * 4 + 1).decode("utf-8")
        run = services.submit(engine, user["id"], task.job, text)
    except UnicodeDecodeError:
        return page(request, "message.html", 422, message="That file is not text. Upload the exported file itself.")
    except services.CodeTooLong:
        return page(request, "message.html", 413, message="That file is too large. Export only what the task needs.")
    except services.AlreadyRunning:
        active = services.active_submission(engine, request.app.state.scored, user["id"])
        return page(request, "result.html", 409, result=active, note="Your last run has not finished yet.")
    return page(request, "result.html", result=services.submission(engine, request.app.state.scored, run, user["id"]))
