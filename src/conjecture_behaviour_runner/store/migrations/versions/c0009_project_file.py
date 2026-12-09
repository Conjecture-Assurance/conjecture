"""The console's list of projects lives in the installation's database: a project the console
registered names the conjecture.yaml that governs it (docs/STORAGE.md, slice 2).

Revision ID: c0009_project_file
"""
import sqlalchemy as sa
from alembic import op

revision = "c0009_project_file"
down_revision = "c0008_test_runs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("projects") as b:
        b.add_column(sa.Column("project_file", sa.String(1000), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("projects") as b:
        b.drop_column("project_file")
