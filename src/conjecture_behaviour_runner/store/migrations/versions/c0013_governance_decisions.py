"""Governance decisions: waivers, risk acceptances and release decisions about a campaign, each
naming who had the authority (docs/console-assurance-lifecycle.md §8). None changes an assurance
result.

Revision ID: c0013_governance_decisions
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

JSONB = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
TS = sa.DateTime(timezone=True)

revision = "c0013_governance_decisions"
down_revision = "c0012_verification_requests"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("governance_decisions",
                    sa.Column("seq", sa.Integer, primary_key=True, autoincrement=True),
                    sa.Column("project_id", sa.Integer, sa.ForeignKey("projects.id", ondelete="CASCADE"),
                              nullable=False, index=True),
                    sa.Column("campaign_id", sa.String(64), nullable=False),
                    sa.Column("decision_id", sa.String(40), nullable=False, unique=True),
                    sa.Column("kind", sa.String(30), nullable=False),
                    sa.Column("status", sa.String(20), nullable=False),
                    sa.Column("created_at", TS, nullable=False),
                    sa.Column("updated_at", TS, nullable=False),
                    sa.Column("record", JSONB, nullable=False))


def downgrade() -> None:
    op.drop_table("governance_decisions")
