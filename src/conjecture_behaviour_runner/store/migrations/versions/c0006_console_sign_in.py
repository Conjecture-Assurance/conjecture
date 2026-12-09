"""Console sign-in: the people who may sign in, and their sessions (docs/STORAGE.md, slice 3).

A user is a person actor (``person:<username>``), so what they decide is attributed to them. A
session keeps only a hash of its token: the database never holds a credential that signs anyone in.

Revision ID: c0006_console_sign_in
"""
import sqlalchemy as sa
from alembic import op

TS = sa.DateTime(timezone=True)

revision = "c0006_console_sign_in"
down_revision = "c0005_operational_records"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("console_users",
                    sa.Column("username", sa.String(100), primary_key=True),
                    sa.Column("actor_id", sa.String(200), sa.ForeignKey("actors.id"), nullable=False),
                    sa.Column("password_hash", sa.String(300), nullable=False),
                    sa.Column("created_at", TS, nullable=False),
                    sa.Column("password_changed_at", TS, nullable=False))
    op.create_table("console_sessions",
                    sa.Column("token_hash", sa.String(64), primary_key=True),
                    sa.Column("username", sa.String(100),
                              sa.ForeignKey("console_users.username", ondelete="CASCADE"), nullable=False, index=True),
                    sa.Column("created_at", TS, nullable=False),
                    sa.Column("expires_at", TS, nullable=False))


def downgrade() -> None:
    op.drop_table("console_sessions")
    op.drop_table("console_users")
