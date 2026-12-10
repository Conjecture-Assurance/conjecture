"""Alignment assessments (alignment.py, docs/alignment.md): each consolidated assessment of how a
project's knowledge corresponds to the foundation obligations that apply, as recorded by the observer
who made it — every obligation's outcome with its grounds, and the change set that carries what
needed a person's judgment. A record of observations, never accepted knowledge.

Revision ID: c0016_alignment_assessments
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

JSONB = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
TS = sa.DateTime(timezone=True)

revision = "c0016_alignment_assessments"
down_revision = "c0015_discovery_runs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("alignment_assessments",
                    sa.Column("seq", sa.Integer, primary_key=True, autoincrement=True),
                    sa.Column("project_id", sa.Integer, sa.ForeignKey("projects.id", ondelete="CASCADE"),
                              nullable=False, index=True),
                    sa.Column("created_at", TS, nullable=False),
                    sa.Column("record", JSONB, nullable=False))


def downgrade() -> None:
    op.drop_table("alignment_assessments")
