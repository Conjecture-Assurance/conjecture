"""Recorded test runs live in the installation's database; the JUnit file each was read from is
kept in the installation's artifact store, referenced by path and digest (docs/STORAGE.md, slice 2).

Revision ID: c0008_test_runs
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

JSONB = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
TS = sa.DateTime(timezone=True)

revision = "c0008_test_runs"
down_revision = "c0007_verdict_op_attribution"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("test_runs",
                    sa.Column("seq", sa.Integer, primary_key=True, autoincrement=True),
                    sa.Column("project_id", sa.Integer, sa.ForeignKey("projects.id", ondelete="CASCADE"),
                              nullable=False, index=True),
                    sa.Column("name", sa.String(120), nullable=False),
                    sa.Column("mode", sa.String(20), nullable=False),
                    sa.Column("ran_at", sa.String(40)),
                    sa.Column("recorded_at", TS, nullable=False),
                    sa.Column("commit", sa.String(80)),
                    sa.Column("record", JSONB, nullable=False),
                    sa.Column("artifact_path", sa.String(300)),
                    sa.Column("artifact_sha256", sa.String(64)),
                    sa.UniqueConstraint("project_id", "name", name="uq_test_run_name"))


def downgrade() -> None:
    op.drop_table("test_runs")
