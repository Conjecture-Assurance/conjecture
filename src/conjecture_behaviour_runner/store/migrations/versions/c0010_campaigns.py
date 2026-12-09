"""Campaigns and their executions live in the installation's database (docs/STORAGE.md, slice 2).

A campaign is kept as its definition (with its confirmed plan versions) under its id within the
project; an execution as its record under its id within the campaign.

Revision ID: c0010_campaigns
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

JSONB = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
TS = sa.DateTime(timezone=True)

revision = "c0010_campaigns"
down_revision = "c0009_project_file"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("campaigns",
                    sa.Column("seq", sa.Integer, primary_key=True, autoincrement=True),
                    sa.Column("project_id", sa.Integer, sa.ForeignKey("projects.id", ondelete="CASCADE"),
                              nullable=False, index=True),
                    sa.Column("campaign_id", sa.String(64), nullable=False),
                    sa.Column("definition", JSONB, nullable=False),
                    sa.Column("created_at", TS, nullable=False),
                    sa.Column("updated_at", TS, nullable=False),
                    sa.UniqueConstraint("project_id", "campaign_id", name="uq_campaign_id"))
    op.create_table("campaign_executions",
                    sa.Column("seq", sa.Integer, primary_key=True, autoincrement=True),
                    sa.Column("project_id", sa.Integer, sa.ForeignKey("projects.id", ondelete="CASCADE"),
                              nullable=False, index=True),
                    sa.Column("campaign_id", sa.String(64), nullable=False),
                    sa.Column("execution_id", sa.String(40), nullable=False),
                    sa.Column("started_at", sa.String(40)),
                    sa.Column("record", JSONB, nullable=False),
                    sa.UniqueConstraint("project_id", "campaign_id", "execution_id", name="uq_campaign_execution"))


def downgrade() -> None:
    op.drop_table("campaign_executions")
    op.drop_table("campaigns")
