"""The installation's artifact store: large evidence (JUnit, SARIF, transcripts, logs) kept as files
under ``<CONJECTURE_HOME>/artifacts``, addressed by content, and referenced from database records by
path and SHA-256 (docs/STORAGE.md). The same content is stored once; a stored file is never changed.
"""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path
from typing import Any

_KIND = re.compile(r"^[a-z][a-z0-9_-]{0,31}$")


def _root() -> Path:
    from conjecture_behaviour_runner.installation import home
    return home(create=True) / "artifacts"


def put(src: Path, kind: str) -> dict[str, Any]:
    """Store a copy of ``src``. Returns ``{"path", "sha256", "bytes"}``; ``path`` is relative to the
    installation's home, so the reference survives the home moving."""
    if not _KIND.match(kind):
        raise ValueError(f"{kind!r} is not an artifact kind")
    data = Path(src).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    rel = Path("artifacts") / kind / digest[:2] / (digest + Path(src).suffix.lower()[:10])
    dest = _root().parent / rel
    if not dest.is_file():
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(dest.name + f".{os.getpid()}.tmp")
        tmp.write_bytes(data)
        os.replace(tmp, dest)
    return {"path": rel.as_posix(), "sha256": digest, "bytes": len(data)}


def read(ref: dict[str, Any]) -> bytes:
    """An artifact's content, checked against its digest."""
    rel = Path(str(ref.get("path") or ""))
    if rel.is_absolute() or ".." in rel.parts or rel.parts[:1] != ("artifacts",):
        raise ValueError("not an artifact path")
    data = (_root().parent / rel).read_bytes()
    if hashlib.sha256(data).hexdigest() != ref.get("sha256"):
        raise ValueError(f"{rel} does not match its digest")
    return data
