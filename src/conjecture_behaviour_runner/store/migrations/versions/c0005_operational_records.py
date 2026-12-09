"""Operational records: actors, change sets, proposals and their append-only history; projects are
identified by the repository that governs them (docs/STORAGE.md, slice 1).

Revision ID: c0005_operational_records
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# JSONB on PostgreSQL, JSON elsewhere (SQLite): the same column on either engine.
JSONB = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
TS = sa.DateTime(timezone=True)

revision = "c0005_operational_records"
down_revision = "c0004_entry_types_family_detail"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # SQLite cannot add a UNIQUE column; a unique index does the same on both engines.
    op.add_column("projects", sa.Column("root", sa.String(1000), nullable=True))
    op.create_index("ix_projects_root", "projects", ["root"], unique=True)
    op.create_table("actors",
                    sa.Column("id", sa.String(200), primary_key=True),
                    sa.Column("kind", sa.String(20), nullable=False),
                    sa.Column("name", sa.String(200), nullable=False),
                    sa.Column("created_at", TS, nullable=False))
    op.create_table("change_sets",
                    sa.Column("seq", sa.Integer, primary_key=True, autoincrement=True),
                    sa.Column("id", sa.String(80), nullable=False, unique=True),
                    sa.Column("project_id", sa.Integer, sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
                    sa.Column("title", sa.String(300), nullable=False),
                    sa.Column("summary", sa.Text),
                    sa.Column("author_id", sa.String(200), sa.ForeignKey("actors.id"), nullable=False),
                    sa.Column("opened_at", TS, nullable=False),
                    sa.Column("revision", JSONB, nullable=False, server_default="{}"))
    op.create_table("proposals",
                    sa.Column("seq", sa.Integer, primary_key=True, autoincrement=True),
                    sa.Column("id", sa.String(80), nullable=False, unique=True),
                    sa.Column("project_id", sa.Integer, sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
                    sa.Column("kind", sa.String(40), nullable=False),
                    sa.Column("payload", JSONB, nullable=False, server_default="{}"),
                    sa.Column("rationale", sa.Text),
                    sa.Column("evidence", JSONB, nullable=False, server_default="[]"),
                    sa.Column("author_id", sa.String(200), sa.ForeignKey("actors.id"), nullable=False),
                    sa.Column("proposed_at", TS, nullable=False),
                    sa.Column("revision", JSONB, nullable=False, server_default="{}"),
                    sa.Column("change_set_id", sa.String(80), sa.ForeignKey("change_sets.id")),
                    sa.Column("after_id", sa.String(80), sa.ForeignKey("proposals.id")),
                    sa.Column("supersedes_id", sa.String(80), sa.ForeignKey("proposals.id")),
                    sa.Column("status", sa.String(20), nullable=False, server_default="proposed", index=True),
                    sa.Column("version", sa.Integer, nullable=False, server_default="1"),
                    sa.Column("detail", JSONB, nullable=False, server_default="{}"))
    op.create_table("proposal_events",
                    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
                    sa.Column("proposal_id", sa.String(80), sa.ForeignKey("proposals.id", ondelete="CASCADE"), nullable=False, index=True),
                    sa.Column("event", sa.String(20), nullable=False),
                    sa.Column("actor_id", sa.String(200), sa.ForeignKey("actors.id"), nullable=False),
                    sa.Column("authenticated", sa.Boolean, nullable=False, server_default=sa.false()),
                    sa.Column("at", TS, nullable=False),
                    sa.Column("note", sa.Text),
                    sa.Column("detail", JSONB, nullable=False, server_default="{}"),
                    sa.Column("revision", JSONB, nullable=False, server_default="{}"))


def downgrade() -> None:
    op.drop_table("proposal_events")
    op.drop_table("proposals")
    op.drop_table("change_sets")
    op.drop_table("actors")
    op.drop_index("ix_projects_root", table_name="projects")
    op.drop_column("projects", "root")
