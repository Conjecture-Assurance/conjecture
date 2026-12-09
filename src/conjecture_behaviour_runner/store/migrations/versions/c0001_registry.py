"""Projects, systems, categories, failure modes, sources, sync events.

Revision ID: c0001_registry
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# JSONB on PostgreSQL, JSON elsewhere (SQLite): the same column on either engine.
JSONB = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")

revision = "c0001_registry"
down_revision = None
branch_labels = None
depends_on = None


def _pid():
    return sa.Column("project_id", sa.Integer, sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)


def upgrade() -> None:
    op.create_table("projects",
                    sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("slug", sa.String(120), nullable=False, unique=True),
                    sa.Column("name", sa.String(200), nullable=False),
                    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("systems",
                    sa.Column("id", sa.Integer, primary_key=True), _pid(),
                    sa.Column("slug", sa.String(120), nullable=False),
                    sa.Column("name", sa.String(200), nullable=False),
                    sa.Column("profile", JSONB, nullable=False, server_default="{}"),
                    sa.Column("access", sa.String(20)),
                    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
                    sa.UniqueConstraint("project_id", "slug"))
    op.create_table("categories",
                    sa.Column("id", sa.Integer, primary_key=True), _pid(),
                    sa.Column("kind", sa.String(20), nullable=False),
                    sa.Column("key", sa.String(120), nullable=False),
                    sa.Column("label", sa.String(200), nullable=False),
                    sa.Column("parent_key", sa.String(120)),
                    sa.Column("description", sa.Text),
                    sa.Column("provenance", sa.String(80), nullable=False),
                    sa.UniqueConstraint("project_id", "kind", "key"))
    op.create_table("failure_modes",
                    sa.Column("id", sa.Integer, primary_key=True), _pid(),
                    sa.Column("key", sa.String(120), nullable=False),
                    sa.Column("name", sa.String(300), nullable=False),
                    sa.Column("definition", sa.Text),
                    sa.Column("domain_key", sa.String(120)),
                    sa.Column("family_key", sa.String(120)),
                    sa.Column("context", sa.String(120)),
                    sa.Column("provenance", sa.String(80), nullable=False),
                    sa.Column("overrides", sa.String(80)),
                    sa.Column("source", sa.String(500), nullable=False),
                    sa.Column("metadata", JSONB, nullable=False, server_default="{}"),
                    sa.Column("synced_at", sa.DateTime(timezone=True), nullable=False),
                    sa.UniqueConstraint("project_id", "key"))
    op.create_table("sources",
                    sa.Column("id", sa.Integer, primary_key=True), _pid(),
                    sa.Column("kind", sa.String(40), nullable=False),
                    sa.Column("ref", sa.String(500), nullable=False),
                    sa.Column("digest", sa.String(64)),
                    sa.Column("entries", sa.Integer, nullable=False, server_default="0"),
                    sa.Column("present", sa.Boolean, nullable=False, server_default=sa.true()),
                    sa.Column("synced_at", sa.DateTime(timezone=True), nullable=False),
                    sa.UniqueConstraint("project_id", "kind", "ref"))
    op.create_table("sync_events",
                    sa.Column("id", sa.Integer, primary_key=True), _pid(),
                    sa.Column("at", sa.DateTime(timezone=True), nullable=False),
                    sa.Column("summary", JSONB, nullable=False, server_default="{}"))


def downgrade() -> None:
    for t in ("sync_events", "sources", "failure_modes", "categories", "systems", "projects"):
        op.drop_table(t)
