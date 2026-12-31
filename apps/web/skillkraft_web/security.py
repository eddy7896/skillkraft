"""One place decides who may do what (SEC-1). Every route is private unless it is listed here."""

import secrets

from fastapi import HTTPException, Request
from sqlalchemy import RowMapping

from skillkraft_core import accounts
from skillkraft_core import repositories as repo

COOKIE = "sk_session"
PUBLIC_PATHS = frozenset({"/login", "/healthz"})
ADMIN_PREFIX = "/admin"
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
MAX_BODY_BYTES = 64_000
HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; "
        "form-action 'self'; base-uri 'none'; object-src 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
    "Strict-Transport-Security": "max-age=31536000",
}


class SignInRequired(Exception):
    pass


class InEvaluation(Exception):
    """An evaluation is running, so learning and practice are closed to learners."""


# What a learner can still reach while an evaluation is open.
EVALUATION_PATHS = ("/evaluation", "/logout", "/help", "/downloads", "/submissions/{submission_id}/sealed")


async def guard(request: Request) -> None:
    """Applied to the whole app, so a new route is protected without doing anything."""
    path = request.scope["route"].path
    if path in PUBLIC_PATHS:
        return
    token = request.cookies.get(COOKIE, "")
    with request.app.state.engine.connect() as conn:
        user = accounts.user_for_token(conn, token) if token else None
    if user is None:
        raise SignInRequired
    if path.startswith(ADMIN_PREFIX) and user["role"] != "admin":
        raise HTTPException(403, "Only the trainer can open this page.")
    if request.method not in SAFE_METHODS:
        sent = (await request.form()).get("csrf")
        if not isinstance(sent, str) or not secrets.compare_digest(sent.encode(), user["csrf"].encode()):
            raise HTTPException(403, "The page is out of date. Reload it and try again.")
    request.state.user = user
    if user["role"] == "learner":
        _learner(request, user["id"], path)


def _learner(request: Request, user_id: int, path: str) -> None:
    """Note whether their hand is up, and keep them in a running evaluation."""
    with request.app.state.engine.connect() as conn:
        request.state.hand_up = repo.hand_up(conn, user_id)
        if not path.startswith(EVALUATION_PATHS) and repo.open_evaluation(conn) is not None:
            raise InEvaluation


def current_user(request: Request) -> RowMapping:
    user: RowMapping = request.state.user
    return user
