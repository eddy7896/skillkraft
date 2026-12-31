"""Application factory."""

from collections.abc import Awaitable, Callable
from pathlib import Path

from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from skillkraft_core import db
from skillkraft_core.content import (
    load_evaluation_uploads,
    load_evaluations,
    load_exercises,
    load_modules,
    load_projects,
    load_tools,
    load_tutorials,
    load_uploads,
)
from skillkraft_core.settings import Settings, from_environment
from skillkraft_web import (
    admin_routes,
    download_routes,
    evaluation_routes,
    module_routes,
    routes,
    security,
    upload_routes,
)

HERE = Path(__file__).parent


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or from_environment()
    app = FastAPI(dependencies=[Depends(security.guard)], docs_url=None, redoc_url=None, openapi_url=None)
    app.state.settings = settings
    app.state.engine = db.make_engine(settings.database_url)
    app.state.exercises = load_exercises(settings.content_dir)
    app.state.unseen = load_evaluations(settings.content_dir)
    app.state.modules = load_modules(settings.content_dir)
    app.state.uploads = load_uploads(settings.content_dir)
    app.state.tools = load_tools(settings.content_dir)
    app.state.projects = load_projects(settings.content_dir)
    app.state.tutorials = load_tutorials(settings.content_dir)
    app.state.sealed_uploads = load_evaluation_uploads(settings.content_dir)
    # What an evaluation can hold, by the name its runs are kept under.
    app.state.papers = {**app.state.unseen, **{u.job: u for u in app.state.sealed_uploads.values()}}
    # Everything a run can be scored against, by the name it is queued under. Used for clues.
    every_upload = [*app.state.uploads.values(), *app.state.sealed_uploads.values()]
    app.state.scored = {**app.state.exercises, **{u.job: u for u in every_upload}}
    app.include_router(routes.router)
    app.include_router(admin_routes.router)
    app.include_router(evaluation_routes.router)
    app.include_router(module_routes.router)
    app.include_router(upload_routes.router)
    app.include_router(download_routes.router)
    # Mounted files are style, script and fonts only; they hold nothing about any learner or answer.
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")

    @app.exception_handler(security.SignInRequired)
    async def to_sign_in(_: Request, __: Exception) -> Response:
        return RedirectResponse("/login", status_code=303)

    @app.exception_handler(security.InEvaluation)
    async def to_evaluation(_: Request, __: Exception) -> Response:
        return RedirectResponse("/evaluation", status_code=303)

    @app.exception_handler(StarletteHTTPException)
    async def explain(request: Request, error: StarletteHTTPException) -> Response:
        return routes.page(request, "message.html", error.status_code, message=str(error.detail))

    @app.middleware("http")
    async def protect(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        length = request.headers.get("content-length", "0")
        chunked = "transfer-encoding" in request.headers
        if chunked or not length.isdigit() or int(length) > security.MAX_BODY_BYTES:
            response: Response = PlainTextResponse("That is too large to send.", status_code=413)
        else:
            response = await call_next(request)
        response.headers.update(security.HEADERS)
        if not request.url.path.startswith("/static"):
            response.headers["Cache-Control"] = "no-store"
        return response

    return app
