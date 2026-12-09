"""Verification requests: a campaign asking for evidence it does not produce itself
(docs/console-assurance-lifecycle.md §7). Each carries a correlation id, its request id, returned
with the evidence; the request is kept as its record.

Revision ID: c0012_verification_requests
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

JSONB = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
TS = sa.DateTime(timezone=True)

revision = "c0012_verification_requests"
down_revision = "c0011_baseline_versions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("verification_requests",
                    sa.Column("seq", sa.Integer, primary_key=True, autoincrement=True),
                    sa.Column("project_id", sa.Integer, sa.ForeignKey("projects.id", ondelete="CASCADE"),
                              nullable=False, index=True),
                    sa.Column("campaign_id", sa.String(64), nullable=False),
                    sa.Column("request_id", sa.String(40), nullable=False, unique=True),
                    sa.Column("status", sa.String(20), nullable=False),
                    sa.Column("created_at", TS, nullable=False),
                    sa.Column("updated_at", TS, nullable=False),
                    sa.Column("record", JSONB, nullable=False))


def downgrade() -> None:
    op.drop_table("verification_requests")
