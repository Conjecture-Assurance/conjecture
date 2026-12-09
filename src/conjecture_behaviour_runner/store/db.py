from __future__ import annotations

import os
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from typing import Iterator, Optional


def database_url() -> Optional[str]:
    """The URL when one is configured, else None. Verdicts and the operation log still use this as
    their switch between the database and files, until they move into the database (STORAGE.md,
    slice 2). Everything else uses the installation's database (``_installation_url``)."""
    return os.getenv("CONJECTURE_DATABASE_URL") or None


def _installation_url() -> str:
    from conjecture_behaviour_runner.installation import database_url as installation_url
    return installation_url()


@lru_cache(maxsize=4)
def _engine(url: str):
    from sqlalchemy import create_engine, event
    if not url.startswith("sqlite"):
        return create_engine(url, pool_pre_ping=True, future=True)
    # SQLite, embedded: write-ahead logging (readers never block the writer), foreign keys
    # enforced, and a busy timeout, so a second writer waits its turn instead of failing.
    eng = create_engine(url, future=True, connect_args={"timeout": 15})

    @event.listens_for(eng, "connect")
    def _pragmas(dbapi_conn, _record):  # noqa: ANN001
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute("PRAGMA busy_timeout=15000")
        cur.close()
    return eng


def engine(url: Optional[str] = None):
    return _engine(url or _installation_url())


@contextmanager
def session(url: Optional[str] = None) -> Iterator["object"]:
    from sqlalchemy.orm import Session
    with Session(engine(url)) as s:
        yield s


def upgrade(url: Optional[str] = None, revision: str = "head") -> None:
    """Apply Conjecture's own migrations (its own alembic_version table: conjecture_alembic_version)."""
    from alembic import command
    from alembic.config import Config
    cfg = Config()
    cfg.set_main_option("script_location", str(Path(__file__).parent / "migrations"))
    cfg.set_main_option("sqlalchemy.url", (url or _installation_url()).replace("%", "%%"))
    command.upgrade(cfg, revision)


_ready: set[str] = set()


@contextmanager
def operational(url: Optional[str] = None) -> Iterator["object"]:
    """A session on the installation's operational database (``installation.database_url``),
    migrated to the current schema on first use in this process."""
    from sqlalchemy.orm import Session
    url = url or _installation_url()
    if url not in _ready:
        upgrade(url)
        _ready.add(url)
    with Session(_engine(url)) as s:
        yield s
