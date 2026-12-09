"""Engineering-constitution rules, applied from Git.

Revision ID: c0002_constitution_rules
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# JSONB on PostgreSQL, JSON elsewhere (SQLite): the same column on either engine.
JSONB = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")

revision = "c0002_constitution_rules"
down_revision = "c0001_registry"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("constitution_rules",
                    sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("project_id", sa.Integer, sa.ForeignKey("projects.id", ondelete="CASCADE"),
                              nullable=False, index=True),
                    sa.Column("key", sa.String(120), nullable=False),
                    sa.Column("version", sa.String(40), nullable=False),
                    sa.Column("domain_key", sa.String(120)),
                    sa.Column("section", sa.String(40), nullable=False),
                    sa.Column("principle", sa.Text, nullable=False),
                    sa.Column("enforcement", sa.String(20), nullable=False),
                    sa.Column("status", sa.String(20), nullable=False),
                    sa.Column("detail", JSONB, nullable=False, server_default="{}"),
                    sa.Column("source", sa.String(500), nullable=False),
                    sa.Column("synced_at", sa.DateTime(timezone=True), nullable=False),
                    sa.UniqueConstraint("project_id", "key"))


def downgrade() -> None:
    op.drop_table("constitution_rules")
