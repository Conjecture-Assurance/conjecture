"""A baseline version names the Git revision its declaration was committed at, when it was, so the
accepted declaration can be read back from Git after the project file changes. Git keeps the
history; Conjecture records which revision was accepted (docs/console-assurance-lifecycle.md §4).

Revision ID: c0014_baseline_config_revision
"""
import sqlalchemy as sa
from alembic import op

revision = "c0014_baseline_config_revision"
down_revision = "c0013_governance_decisions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("baseline_versions") as b:
        b.add_column(sa.Column("config_revision", sa.String(64), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("baseline_versions") as b:
        b.drop_column("config_revision")
