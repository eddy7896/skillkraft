"""Time on the platform for each day, for the trainer's daily tracking (ADR-0018)."""

from alembic import op

revision = "0005"
down_revision = "0004"


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE daily_time (
            user_id integer NOT NULL REFERENCES users ON DELETE CASCADE,
            day date NOT NULL,
            seconds integer NOT NULL DEFAULT 0,
            first_at timestamptz NOT NULL DEFAULT now(),
            last_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (user_id, day)
        );
        CREATE INDEX audit_by_time ON audit_events (at);
        CREATE INDEX submissions_by_time ON submissions (created_at);
        GRANT SELECT, INSERT, UPDATE ON daily_time TO skillkraft_web;
        """
    )


def downgrade() -> None:
    raise NotImplementedError("migrations only move forward (CI-5)")
