"""The Learn and Practise pages of a module. The playground queues runs; this app never executes them."""

from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, Request, Response

from skillkraft_web import security, services
from skillkraft_web.routes import module_or_404, page

router = APIRouter()


@router.get("/modules/{slug}/learn")
def learn(request: Request, slug: str) -> Response:
    return page(request, "module_learn.html", module=module_or_404(request, slug))


@router.get("/modules/{slug}/practise")
def practise(request: Request, slug: str) -> Response:
    state = request.app.state
    module = module_or_404(request, slug)
    user = security.current_user(request)
    answers, tasks = services.practice_of(state.engine, module, state.exercises, user["id"])
    return page(request, "module_practise.html", module=module, answers=answers, tasks=tasks)


@router.post("/modules/{slug}/examples/{number}/run")
def run_example(
    request: Request,
    slug: str,
    number: int,
    source: Annotated[str, Form()] = "",
    test: Annotated[str, Form()] = "",
) -> Response:
    module = module_or_404(request, slug)
    if not 0 <= number < len(module.examples):
        raise HTTPException(404, "There is no such example.")
    engine = request.app.state.engine
    user = security.current_user(request)
    name = f"{services.PLAYGROUND_PREFIX}{module.slug}:{number}"
    try:
        run = services.submit(engine, user["id"], name, test, source=source)
    except services.CodeTooLong:
        return page(request, "message.html", 413, message="That is too long to run.")
    except services.AlreadyRunning:
        return page(request, "message.html", 409, message="Your last run has not finished. Try again in a moment.")
    return page(
        request, "result.html", result=services.submission(engine, request.app.state.exercises, run, user["id"])
    )


@router.post("/modules/{slug}/questions/{number}")
def answer(request: Request, slug: str, number: int, choice: Annotated[int, Form(ge=0, le=3)]) -> Response:
    module = module_or_404(request, slug)
    if not 0 <= number < len(module.quiz):
        raise HTTPException(404, "There is no such question.")
    services.answer(request.app.state.engine, security.current_user(request)["id"], module.slug, number, choice)
    return page(request, "_question.html", module_slug=module.slug, number=number, q=module.quiz[number], chosen=choice)
