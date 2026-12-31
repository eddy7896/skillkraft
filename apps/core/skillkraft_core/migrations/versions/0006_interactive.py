"""Where a learner is now, raised hands and ticked tutorial steps."""

from alembic import op

revision = "0006"
down_revision = "0005"


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE beats ADD COLUMN slug text, ADD COLUMN stage text;
        CREATE TABLE help_requests (
            user_id integer PRIMARY KEY REFERENCES users ON DELETE CASCADE,
            place text NOT NULL,
            asked_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE TABLE tutorial_steps (
            user_id integer NOT NULL REFERENCES users ON DELETE CASCADE,
            tutorial text NOT NULL,
            step integer NOT NULL,
            done_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (user_id, tutorial, step)
        );
        GRANT SELECT, INSERT, UPDATE, DELETE ON help_requests TO skillkraft_web;
        GRANT SELECT, INSERT, DELETE ON tutorial_steps TO skillkraft_web;
        """
    )


def downgrade() -> None:
    raise NotImplementedError("migrations only move forward (CI-5)")
