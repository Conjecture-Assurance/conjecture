from alembic import context
from sqlalchemy import engine_from_config, pool

from conjecture_behaviour_runner.store.models import Base

config = context.config
# Conjecture's own version table: it may share a server with other applications, never their history.
VERSION_TABLE = "conjecture_alembic_version"


def run_migrations_online() -> None:
    connectable = engine_from_config(config.get_section(config.config_ini_section) or {}, prefix="sqlalchemy.",
                                     poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata, version_table=VERSION_TABLE)
        with context.begin_transaction():
            context.run_migrations()


run_migrations_online()
