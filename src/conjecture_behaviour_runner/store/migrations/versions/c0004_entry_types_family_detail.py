"""Knowledge entries carry their type; families carry their own definition and boundary.

A failure mode is one kind of knowledge entry among several (an invariant, an anti-pattern, an
accepted behaviour, ...), so the entry table records each row's type, and a reader asking for
failure modes asks for that type. A family is knowledge of its own: its definition, boundary,
status and computed measures are kept on the category row.

Revision ID: c0004_entry_types_family_detail
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# JSONB on PostgreSQL, JSON elsewhere (SQLite): the same column on either engine.
JSONB = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")

revision = "c0004_entry_types_family_detail"
down_revision = "c0003_verdicts_operations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("failure_modes", sa.Column("entry_type", sa.String(40), nullable=False, server_default="failure_mode"))
    op.add_column("categories", sa.Column("detail", JSONB, nullable=False, server_default="{}"))


def downgrade() -> None:
    op.drop_column("categories", "detail")
    op.drop_column("failure_modes", "entry_type")
