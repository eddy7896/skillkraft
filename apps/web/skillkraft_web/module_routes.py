"""The Learn and Practise pages of a module and the tool guides. This app never runs code."""

from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, Query, Request, Response
from fastapi.responses import RedirectResponse

from skillkraft_core.content import Tutorial
from skillkraft_web import dashboard, security, services
from skillkraft_web.routes import module_or_404, page, result_page, session_progress

router = APIRouter()


Step = Annotated[int | None, Query(ge=1, le=1000)]


@router.get("/modules/{slug}/learn")
def learn(request: Request, slug: str, step: Step = None) -> Response:
    """One concept or example per page."""
    module = module_or_404(request, slug)
    total = len(module.concepts) + len(module.examples)
    if step is None:
        user = security.current_user(request)
        step = dashboard.learn_step(request.app.state.engine, module, user["id"])
    number = min(step, total)
    index = number - 1 - len(module.concepts)
    return page(
        request,
        "module_learn.html",
        module=module,
        number=number,
        total=total,
        concept=module.concepts[number - 1] if index < 0 else None,
        example=module.examples[index] if index >= 0 else None,
        index=index,
    )


@router.get("/modules/{slug}/practise")
def practise(request: Request, slug: str, step: Step = None) -> Response:
    """One item per page: the test-writing tasks first, then the multiple-choice questions."""
    state = request.app.state
    module = module_or_404(request, slug)
    user = security.current_user(request)
    answers, tasks = services.practice_of(state.engine, module, state.exercises, state.uploads, user["id"])
    before = len(module.labs) + len(tasks)
    total = len(module.quiz) + before
    number = min(step or dashboard.practice_step(module, answers, tasks), total)
    index = number - 1 - before  # the question, once the labs and tasks are passed
    return page(
        request,
        "module_practise.html",
        module=module,
        number=number,
        total=total,
        index=index,
        question=module.quiz[index] if index >= 0 else None,
        chosen=answers.get(index),
        task=tasks[number - 1 - len(module.labs)] if len(module.labs) < number <= before else None,
        lab=module.labs[number - 1] if number <= len(module.labs) else None,
    )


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
    return result_page(request, services.submission(engine, request.app.state.scored, run, user["id"]))


@router.post("/modules/{slug}/questions/{number}")
def answer(request: Request, slug: str, number: int, choice: Annotated[int, Form(ge=0, le=3)]) -> Response:
    module = module_or_404(request, slug)
    if not 0 <= number < len(module.quiz):
        raise HTTPException(404, "There is no such question.")
    services.answer(request.app.state.engine, security.current_user(request)["id"], module.slug, number, choice)
    question = module.quiz[number]
    progress = session_progress(request, module.slug) if choice == question.answer else None
    return page(
        request, "_question.html", module_slug=module.slug, index=number, q=question, chosen=choice, progress=progress
    )


@router.get("/tools")
def tools(request: Request) -> Response:
    return page(request, "tools.html", tools=request.app.state.tools.values(), projects=request.app.state.projects)


@router.get("/tools/{slug}")
def tool(request: Request, slug: str) -> Response:
    found = request.app.state.tools.get(slug)
    if found is None:
        raise HTTPException(404, "There is no such guide.")
    tutorials = [t for t in request.app.state.tutorials.values() if t.tool == slug]
    return page(request, "tool.html", tool=found, tutorials=tutorials)


@router.get("/tutorials")
def tutorials(request: Request) -> Response:
    return page(request, "tutorials.html", tutorials=request.app.state.tutorials.values())


@router.get("/tutorials/{slug}")
def tutorial(request: Request, slug: str) -> Response:
    found = _tutorial_or_404(request, slug)
    user = security.current_user(request)
    done = services.ticked(request.app.state.engine, user["id"], slug)
    return page(request, "tutorial.html", tutorial=found, done=done)


def _tutorial_or_404(request: Request, slug: str) -> Tutorial:
    found: Tutorial | None = request.app.state.tutorials.get(slug)
    if found is None:
        raise HTTPException(404, "There is no such tutorial.")
    return found


@router.post("/tutorials/{slug}/steps/{number}")
def tick(request: Request, slug: str, number: int, done: Annotated[bool, Form()]) -> Response:
    found = _tutorial_or_404(request, slug)
    if not 1 <= number <= len(found.steps):
        raise HTTPException(404, "There is no such step.")
    user = security.current_user(request)
    services.tick(request.app.state.engine, user["id"], slug, number, done)
    if not request.headers.get("hx-request"):
        return RedirectResponse(f"/tutorials/{slug}#step-{number}", status_code=303)
    ticked = services.ticked(request.app.state.engine, user["id"], slug)
    return page(request, "_tick_reply.html", tutorial=found, number=number, done=ticked)
