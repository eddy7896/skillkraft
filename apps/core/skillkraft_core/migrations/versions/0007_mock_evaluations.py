"""An evaluation can mix several modules (ADR-0020)."""

from alembic import op

revision = "0007"
down_revision = "0006"


def upgrade() -> None:
    op.execute("ALTER TABLE evaluations ADD COLUMN modules text[] NOT NULL DEFAULT '{}'")


def downgrade() -> None:
    raise NotImplementedError("migrations only move forward (CI-5)")
