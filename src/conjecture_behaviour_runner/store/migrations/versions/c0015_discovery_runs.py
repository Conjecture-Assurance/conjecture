"""Conjecture's own discovery agent (docs/discovery-agent.md): each run as a record (its mode, the
code-sharing policy in force, its limits and usage, why it stopped and what it filed), and each
project's code-sharing policy, which authorises agent-assisted runs and can be revoked.

Revision ID: c0015_discovery_runs
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

JSONB = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
TS = sa.DateTime(timezone=True)

revision = "c0015_discovery_runs"
down_revision = "c0014_baseline_config_revision"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("discovery_runs",
                    sa.Column("seq", sa.Integer, primary_key=True, autoincrement=True),
                    sa.Column("project_id", sa.Integer, sa.ForeignKey("projects.id", ondelete="CASCADE"),
                              nullable=False, index=True),
                    sa.Column("run_id", sa.String(40), nullable=False, unique=True),
                    sa.Column("status", sa.String(20), nullable=False),
                    sa.Column("created_at", TS, nullable=False),
                    sa.Column("updated_at", TS, nullable=False),
                    sa.Column("record", JSONB, nullable=False))
    op.create_table("discovery_policies",
                    sa.Column("seq", sa.Integer, primary_key=True, autoincrement=True),
                    sa.Column("project_id", sa.Integer, sa.ForeignKey("projects.id", ondelete="CASCADE"),
                              nullable=False, unique=True),
                    sa.Column("updated_at", TS, nullable=False),
                    sa.Column("record", JSONB, nullable=False))


def downgrade() -> None:
    op.drop_table("discovery_policies")
    op.drop_table("discovery_runs")
