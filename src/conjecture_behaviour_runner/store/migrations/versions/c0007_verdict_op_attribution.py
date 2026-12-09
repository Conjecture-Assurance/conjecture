"""Verdicts and operations live in the installation's database, attributed like proposals: who
(an actor) and, for a verdict, the Git revision it was made at (docs/STORAGE.md, slice 2).

Revision ID: c0007_verdict_op_attribution
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

JSONB = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")

revision = "c0007_verdict_op_attribution"
down_revision = "c0006_console_sign_in"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("verdict_events") as b:
        b.add_column(sa.Column("actor_id", sa.String(200), sa.ForeignKey("actors.id", name="fk_verdict_actor"),
                               nullable=True))
        b.add_column(sa.Column("revision", JSONB, nullable=True))
    with op.batch_alter_table("operation_events") as b:
        b.add_column(sa.Column("actor_id", sa.String(200), sa.ForeignKey("actors.id", name="fk_operation_actor"),
                               nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("operation_events") as b:
        b.drop_column("actor_id")
    with op.batch_alter_table("verdict_events") as b:
        b.drop_column("revision")
        b.drop_column("actor_id")
