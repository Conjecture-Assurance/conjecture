from __future__ import annotations

import os
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from typing import Iterator, Optional


def database_url() -> Optional[str]:
    return os.getenv("CONJECTURE_DATABASE_URL") or None


@lru_cache(maxsize=4)
def _engine(url: str):
    from sqlalchemy import create_engine
    return create_engine(url, pool_pre_ping=True, future=True)


def engine(url: Optional[str] = None):
    url = url or database_url()
    if not url:
        raise RuntimeError("CONJECTURE_DATABASE_URL is not set")
    return _engine(url)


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
    cfg.set_main_option("sqlalchemy.url", (url or database_url() or "").replace("%", "%%"))
    command.upgrade(cfg, revision)
