"""A project's baseline versions: each one a person's acceptance of the declaration in its
conjecture.yaml (docs/console-assurance-lifecycle.md §4). A version points at the declaration it
accepted, by digest; it copies nothing, so the project file stays the only declaration. Its binding
engineering documents are part of it by digest; its context documents are recorded beside it, so a
later change to one is context drift, not baseline drift. ``changed`` says what the acceptance was:
the baseline established (its initial contents) or revised (what was added, changed and removed).

Revision ID: c0011_baseline_versions
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

JSONB = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
TS = sa.DateTime(timezone=True)

revision = "c0011_baseline_versions"
down_revision = "c0010_campaigns"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("baseline_versions",
                    sa.Column("seq", sa.Integer, primary_key=True, autoincrement=True),
                    sa.Column("project_id", sa.Integer, sa.ForeignKey("projects.id", ondelete="CASCADE"),
                              nullable=False, index=True),
                    sa.Column("version", sa.Integer, nullable=False),
                    sa.Column("declaration_digest", sa.String(64), nullable=False),
                    sa.Column("project_file_digest", sa.String(64)),
                    sa.Column("key_digests", JSONB, nullable=False),
                    sa.Column("context_digests", JSONB, nullable=False),
                    sa.Column("changed", JSONB, nullable=False),
                    sa.Column("accepted_by", sa.String(120), nullable=False),
                    sa.Column("accepted_at", TS, nullable=False),
                    sa.UniqueConstraint("project_id", "version", name="uq_baseline_version"))


def downgrade() -> None:
    op.drop_table("baseline_versions")
