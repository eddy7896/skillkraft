"""Database engine and migrations."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, make_url

CONNECT_TIMEOUT_SECONDS = 5
STATEMENT_TIMEOUT_MS = 10_000


def make_engine(url: str) -> Engine:
    parsed = make_url(url)
    options = f"-c statement_timeout={STATEMENT_TIMEOUT_MS} -c timezone=UTC"
    if "options" in parsed.query:
        options = f"{options} {parsed.query['options']}"
        parsed = parsed.difference_update_query(["options"])
    connect_args = {"connect_timeout": CONNECT_TIMEOUT_SECONDS, "options": options}
    return create_engine(parsed, connect_args=connect_args, pool_pre_ping=True, pool_size=10)


def with_role(url: str, role: str) -> str:
    """The same database, acting as a least-privilege role (SEC-2)."""
    return make_url(url).update_query_dict({"options": f"-c role={role}"}).render_as_string(hide_password=False)


def migrate(url: str) -> None:
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).parent / "migrations"))
    config.attributes["url"] = url
    command.upgrade(config, "head")
