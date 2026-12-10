"""Console roles (console_auth.ROLES): what each person who signs in may decide. Every person who
could sign in before keeps every role, so nobody loses a decision they could make; an admin narrows
them on the Account page.

Revision ID: c0017_console_user_roles
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

JSONB = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
ALL = ["admin", "reviewer", "assurance_owner", "verifier", "release_authority"]

revision = "c0017_console_user_roles"
down_revision = "c0016_alignment_assessments"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("console_users") as b:
        b.add_column(sa.Column("roles", JSONB, nullable=True))
    users = sa.table("console_users", sa.column("roles", JSONB))
    op.execute(users.update().values(roles=ALL))


def downgrade() -> None:
    with op.batch_alter_table("console_users") as b:
        b.drop_column("roles")
