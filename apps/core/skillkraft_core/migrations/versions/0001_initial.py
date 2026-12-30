"""Accounts, login sessions, submissions (also the run queue) and audit events."""

from alembic import op

revision = "0001"
down_revision = None

TABLES = """
CREATE TABLE users (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username text NOT NULL UNIQUE,
    password_hash text NOT NULL,
    role text NOT NULL CHECK (role IN ('learner', 'admin')),
    disabled boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE sessions (
    token_hash text PRIMARY KEY,
    user_id integer NOT NULL REFERENCES users ON DELETE CASCADE,
    csrf text NOT NULL,
    expires_at timestamptz NOT NULL
);
CREATE TABLE submissions (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id integer NOT NULL REFERENCES users ON DELETE CASCADE,
    exercise_slug text NOT NULL,
    code text NOT NULL,
    status text NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'running', 'done', 'failed')),
    attempts integer NOT NULL DEFAULT 0,
    score integer CHECK (score BETWEEN 0 AND 100),
    survived integer,
    output text NOT NULL DEFAULT '',
    created_at timestamptz NOT NULL DEFAULT now(),
    started_at timestamptz,
    finished_at timestamptz
);
CREATE UNIQUE INDEX one_active_run_per_user ON submissions (user_id) WHERE status IN ('queued', 'running');
CREATE INDEX submissions_by_user ON submissions (user_id, exercise_slug, id DESC);
CREATE INDEX submissions_queue ON submissions (status, id);
CREATE TABLE audit_events (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    kind text NOT NULL,
    username text NOT NULL,
    address text NOT NULL DEFAULT '',
    at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX audit_recent ON audit_events (username, kind, at);
"""

ROLES = """
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'skillkraft_web')
    THEN CREATE ROLE skillkraft_web NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'skillkraft_runner')
    THEN CREATE ROLE skillkraft_runner NOLOGIN;
    END IF;
END $$;
GRANT SELECT, INSERT, UPDATE ON users TO skillkraft_web;
GRANT SELECT, INSERT, UPDATE, DELETE ON sessions TO skillkraft_web;
GRANT SELECT, INSERT ON audit_events TO skillkraft_web;
-- Only the runner may set a status or a score: the web role can insert these three columns and nothing else.
GRANT SELECT, INSERT (user_id, exercise_slug, code) ON submissions TO skillkraft_web;
GRANT SELECT, UPDATE ON submissions TO skillkraft_runner;
"""


def upgrade() -> None:
    op.execute(TABLES)
    op.execute(ROLES)


def downgrade() -> None:
    raise NotImplementedError("migrations only move forward (CI-5)")
