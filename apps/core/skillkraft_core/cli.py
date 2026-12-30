"""Operator command: bring the database up to date, set the service passwords and create the first admin."""

import os
import sys

from skillkraft_core import accounts, db
from skillkraft_core import repositories as repo

SERVICE_ROLES = {"skillkraft_web": "WEB_DB_PASSWORD", "skillkraft_runner": "RUNNER_DB_PASSWORD"}


def setup(url: str, admin_name: str) -> None:
    db.migrate(url)
    with db.make_engine(url).begin() as conn:
        for role, variable in SERVICE_ROLES.items():
            repo.allow_login(conn, role, os.environ[variable])
        if repo.user_by_name(conn, admin_name) is None:
            accounts.create_user(conn, admin_name, "admin", os.environ["ADMIN_BOOTSTRAP_PASSWORD"])


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] != "setup":
        sys.stderr.write("usage: python -m skillkraft_core.cli setup ADMIN_NAME\n")
        return 2
    setup(os.environ["DATABASE_URL"], argv[1])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
