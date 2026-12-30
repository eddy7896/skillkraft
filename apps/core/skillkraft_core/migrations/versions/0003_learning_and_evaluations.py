"""Surviving bugs, time spent on each step, and official evaluations."""

from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE evaluations (
            id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            title text NOT NULL,
            minutes integer NOT NULL CHECK (minutes BETWEEN 5 AND 180),
            slugs text[] NOT NULL,
            started_at timestamptz,
            closed_at timestamptz,
            released boolean NOT NULL DEFAULT false
        );
        CREATE TABLE evaluation_events (
            id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            evaluation_id integer NOT NULL REFERENCES evaluations ON DELETE CASCADE,
            user_id integer NOT NULL REFERENCES users ON DELETE CASCADE,
            kind text NOT NULL CHECK (kind IN ('joined', 'hidden', 'blur', 'fullscreen', 'paste', 'copy')),
            at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX events_by_evaluation ON evaluation_events (evaluation_id, user_id);
        ALTER TABLE submissions ADD COLUMN survivors integer[] NOT NULL DEFAULT '{}';
        ALTER TABLE submissions ADD COLUMN evaluation_id integer REFERENCES evaluations ON DELETE CASCADE;
        -- Practice keeps one run at a time; an evaluation allows one per task, so no task blocks another.
        DROP INDEX one_active_run_per_user;
        CREATE UNIQUE INDEX one_active_run_per_user ON submissions (
            user_id,
            coalesce(evaluation_id, 0),
            (CASE WHEN evaluation_id IS NULL THEN '' ELSE exercise_slug END)
        ) WHERE status IN ('queued', 'running');
        CREATE TABLE time_spent (
            user_id integer NOT NULL REFERENCES users ON DELETE CASCADE,
            exercise_slug text NOT NULL,
            stage text NOT NULL CHECK (stage IN ('learn', 'practice', 'evaluate')),
            seconds integer NOT NULL DEFAULT 0,
            PRIMARY KEY (user_id, exercise_slug, stage)
        );
        CREATE TABLE beats (user_id integer PRIMARY KEY REFERENCES users ON DELETE CASCADE, at timestamptz NOT NULL);
        GRANT SELECT, INSERT, UPDATE ON evaluations, time_spent, beats TO skillkraft_web;
        GRANT SELECT, INSERT ON evaluation_events TO skillkraft_web;
        GRANT INSERT (evaluation_id) ON submissions TO skillkraft_web;
        """
    )


def downgrade() -> None:
    raise NotImplementedError("migrations only move forward (CI-5)")
