"""Which sessions learners can see (SSOT C4). Session 2, the first with an exercise, starts released."""

from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE releases (
            session integer PRIMARY KEY CHECK (session BETWEEN 1 AND 30),
            released_at timestamptz NOT NULL DEFAULT now()
        );
        INSERT INTO releases (session) VALUES (2);
        GRANT SELECT, INSERT, DELETE ON releases TO skillkraft_web;
        """
    )


def downgrade() -> None:
    raise NotImplementedError("migrations only move forward (CI-5)")
