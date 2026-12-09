"""Append-only verdict and operation events.

Revision ID: c0003_verdicts_operations
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# JSONB on PostgreSQL, JSON elsewhere (SQLite): the same column on either engine.
JSONB = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")

revision = "c0003_verdicts_operations"
down_revision = "c0002_constitution_rules"
branch_labels = None
depends_on = None


def _project_fk():
    return sa.Column("project_id", sa.Integer, sa.ForeignKey("projects.id", ondelete="CASCADE"),
                     nullable=False, index=True)


def upgrade() -> None:
    op.create_table("verdict_events",
                    sa.Column("id", sa.Integer, primary_key=True), _project_fk(),
                    sa.Column("subject_type", sa.String(20), nullable=False),
                    sa.Column("subject_key", sa.String(200), nullable=False, index=True),
                    sa.Column("disposition", sa.String(40), nullable=False),
                    sa.Column("note", sa.Text),
                    sa.Column("evidence", JSONB, nullable=False, server_default="[]"),
                    sa.Column("decided_by", sa.String(120), nullable=False),
                    sa.Column("proposed_by", sa.String(120)),
                    sa.Column("at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("operation_events",
                    sa.Column("id", sa.Integer, primary_key=True), _project_fk(),
                    sa.Column("operation", sa.String(80), nullable=False),
                    sa.Column("door", sa.String(20), nullable=False),
                    sa.Column("actor", sa.String(120)),
                    sa.Column("ok", sa.Boolean, nullable=False),
                    sa.Column("ms", sa.Integer, nullable=False),
                    sa.Column("args_digest", sa.String(32), nullable=False),
                    sa.Column("at", sa.DateTime(timezone=True), nullable=False))


def downgrade() -> None:
    op.drop_table("operation_events")
    op.drop_table("verdict_events")
