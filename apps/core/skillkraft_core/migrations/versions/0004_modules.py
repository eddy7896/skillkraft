"""Playground runs, multiple-choice answers, and evaluations tied to a module."""

from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    op.execute(
        """
        -- A playground run carries the learner's own "solution" beside their test. It is never scored.
        ALTER TABLE submissions ADD COLUMN source text;
        GRANT INSERT (source) ON submissions TO skillkraft_web;
        ALTER TABLE evaluations ADD COLUMN module text NOT NULL DEFAULT '';
        -- Only the choice is stored. Whether it is right is worked out from the content when it is read.
        CREATE TABLE quiz_answers (
            user_id integer NOT NULL REFERENCES users ON DELETE CASCADE,
            module text NOT NULL,
            question integer NOT NULL,
            choice integer NOT NULL CHECK (choice BETWEEN 0 AND 3),
            evaluation_id integer REFERENCES evaluations ON DELETE CASCADE
        );
        CREATE UNIQUE INDEX one_answer_per_question
            ON quiz_answers (user_id, module, question, (coalesce(evaluation_id, 0)));
        GRANT SELECT, INSERT, UPDATE ON quiz_answers TO skillkraft_web;
        """
    )


def downgrade() -> None:
    raise NotImplementedError("migrations only move forward (CI-5)")
