"""The installation: where Conjecture keeps its operational records, the same for every door.

One installation serves an organization: one operational database for every project it knows
(docs/STORAGE.md). The CLI, the console and an agent resolve the same installation whatever their
working directory, so a command never creates a database because of where it was run.

* ``home()`` is the installation's application data directory: ``CONJECTURE_HOME`` when set,
  otherwise the operating system's place for application data. In a container it is a volume.
* ``database_url()`` is ``CONJECTURE_DATABASE_URL`` when set (PostgreSQL, or SQLite elsewhere),
  otherwise the embedded SQLite database ``<home>/conjecture.db``.

The governed knowledge never lives here: it stays in each project's Git repository.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

__all__ = ["home", "database_url", "describe"]


def home(create: bool = False) -> Path:
    """The application data directory. Created only when something is about to be written there:
    naming it never needs a writable disk (a container whose database is configured may have none)."""
    env = os.environ.get("CONJECTURE_HOME", "").strip()
    if env:
        d = Path(env).expanduser()
    elif sys.platform == "darwin":
        d = Path.home() / "Library" / "Application Support" / "Conjecture"
    elif os.name == "nt":
        d = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / "Conjecture"
    else:
        d = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "conjecture"
    d = d.resolve()
    if create:
        d.mkdir(parents=True, exist_ok=True)
    return d


def database_url() -> str:
    """The operational database: configured, or the embedded SQLite file in ``home()``."""
    return os.environ.get("CONJECTURE_DATABASE_URL", "").strip() or f"sqlite:///{home(create=True) / 'conjecture.db'}"


def describe() -> dict[str, str]:
    """Where this installation is, for ``conjecture status`` and the console: never the password."""
    url = database_url()
    engine = url.split(":", 1)[0].split("+", 1)[0]
    shown = url if engine == "sqlite" else engine + "://…" + url.rsplit("@", 1)[-1]
    return {"home": str(home()), "engine": engine, "database": shown,
            "configured_by": "CONJECTURE_DATABASE_URL" if os.environ.get("CONJECTURE_DATABASE_URL") else "default"}
