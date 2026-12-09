"""Append-only assurance records: verdicts and operations.

* **Verdict** — a person's adjudication of a subject (a finding or a failure mode), with one of four
  dispositions and the evidence it rests on. An agent may *propose* a verdict; it becomes a record
  only when a person accepts the proposal, and the record says so (``proposed_by``).
* **Operation** — every agent operation (CLI ``agent`` or MCP tool): what ran, by whom, whether it
  succeeded, how long it took. Arguments are not stored, only their digest.

Records are never updated or deleted: a changed mind is a new verdict, and the latest one stands.
They live in the installation's database (docs/STORAGE.md), filed under the project governed by
the repository they concern, with the actor and, for a verdict, the Git revision. Records written
before the database (``<project>/.conjecture/verdicts.jsonl`` and ``operations.jsonl``) are imported
on first use and the files left in place.
"""
from __future__ import annotations

import hashlib
import json
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional

__all__ = ["DISPOSITIONS", "SUBJECTS", "record_verdict", "verdicts", "latest_verdicts", "record_operation",
           "operations", "import_files"]

DISPOSITIONS = {
    "confirmed_weakness": "The weakness is real: the system fails this way",
    "false_positive": "Not a weakness: the signal was wrong",
    "inconclusive": "The evidence does not decide it yet",
    "verified_mitigation": "The weakness is mitigated, and a check proves it",
}
SUBJECTS = ("finding", "failure_mode", "rule")


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _dir(project: Optional[str] = None) -> Path:
    """The console's own state folder (the known projects, recorded test runs). Not where verdicts
    and operations are kept any more."""
    from conjecture_behaviour_runner.registry import load_project
    p = load_project(Path(project) if project else None)
    d = (p.root if p.file else Path.cwd()) / ".conjecture"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _root(project: Optional[str] = None) -> Path:
    """The repository the records concern: the project's root, or the working folder when there is
    no project. Nothing is created there."""
    from conjecture_behaviour_runner.registry import load_project, project_root
    if project and Path(project).is_file():
        # The root follows from where the file is; parsing it (every source it names) only to
        # learn that cost half a second a call, several times in one campaign read.
        return project_root(Path(project)).resolve()
    p = load_project(Path(project) if project else None)
    return (p.root if p.file else Path.cwd()).resolve()


def _when(at: Any) -> datetime:
    if isinstance(at, datetime):
        return at if at.tzinfo else at.replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(str(at).replace("Z", "+00:00"))


def _iso(at: datetime) -> str:
    return _when(at).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


_VERDICT_COLS = ("subject_type", "subject_key", "disposition", "note", "evidence", "decided_by", "proposed_by")
_OPERATION_COLS = ("operation", "door", "actor", "ok", "ms", "args_digest")


def _verdict_out(r) -> dict[str, Any]:
    return {**{k: getattr(r, k) for k in _VERDICT_COLS}, "at": _iso(r.at), "revision": r.revision}


def _operation_out(r) -> dict[str, Any]:
    return {**{k: getattr(r, k) for k in _OPERATION_COLS}, "at": _iso(r.at)}


def _add_verdict(s, pid: int, rec: dict[str, Any], revision: Optional[dict]) -> None:
    from conjecture_behaviour_runner.proposal_store import _actor
    from conjecture_behaviour_runner.store.models import VerdictEvent
    s.add(VerdictEvent(project_id=pid, **{k: rec.get(k) for k in _VERDICT_COLS}, at=_when(rec["at"]),
                       actor_id=_actor(s, rec.get("decided_by") or "person", "person"), revision=revision))


def _add_operation(s, pid: int, rec: dict[str, Any]) -> None:
    from conjecture_behaviour_runner.proposal_store import _actor
    from conjecture_behaviour_runner.store.models import OperationEvent
    s.add(OperationEvent(project_id=pid, **{k: rec.get(k) for k in _OPERATION_COLS}, at=_when(rec["at"]),
                         actor_id=_actor(s, rec["actor"], "agent") if rec.get("actor") else None))


# ── records written before the database ─────────────────────────────────────────────────

_imported: set[str] = set()


def _verdict_key(r: dict[str, Any]) -> tuple:
    return ("v", r.get("subject_type"), r.get("subject_key"), r.get("disposition"), r.get("decided_by"),
            _iso(_when(r["at"])))


def _operation_key(r: dict[str, Any]) -> tuple:
    return ("o", r.get("operation"), r.get("door"), r.get("args_digest"), int(r.get("ms") or 0),
            _iso(_when(r["at"])))


def import_files(root: Path) -> dict[str, Any]:
    """Import ``<root>/.conjecture/verdicts.jsonl`` and ``operations.jsonl`` in one transaction.
    Repeatable: a record already held (same content, same second) is not added again. The files are
    not touched. Returns what was found, imported and could not be read."""
    from sqlalchemy import select

    from conjecture_behaviour_runner.proposal_store import _project
    from conjecture_behaviour_runner.store.db import operational
    from conjecture_behaviour_runner.store.models import OperationEvent, VerdictEvent

    d = root / ".conjecture"
    out = {"found": {"verdicts": 0, "operations": 0}, "imported": {"verdicts": 0, "operations": 0},
           "unreadable": [], "files_kept": True}
    rows: dict[str, list[dict]] = {}
    for kind, name in (("verdicts", "verdicts.jsonl"), ("operations", "operations.jsonl")):
        f = d / name
        rows[kind] = []
        if not f.is_file():
            continue
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
                _when(r["at"])
                rows[kind].append(r)
            except (ValueError, KeyError, TypeError):
                out["unreadable"].append(f"{name}:{i}")
        out["found"][kind] = len(rows[kind])
    if not rows["verdicts"] and not rows["operations"]:
        return out
    with operational() as s, s.begin():
        pid = _project(s, root)
        have = {_verdict_key(_verdict_out(r)) for r in s.scalars(select(VerdictEvent).where(VerdictEvent.project_id == pid))}
        have |= {_operation_key(_operation_out(r))
                 for r in s.scalars(select(OperationEvent).where(OperationEvent.project_id == pid))}
        for r in rows["verdicts"]:
            if _verdict_key(r) not in have:
                _add_verdict(s, pid, r, None)
                have.add(_verdict_key(r))
                out["imported"]["verdicts"] += 1
        for r in rows["operations"]:
            if _operation_key(r) not in have:
                _add_operation(s, pid, r)
                have.add(_operation_key(r))
                out["imported"]["operations"] += 1
    return out


def _ensure_imported(root: Path) -> None:
    key = str(root)
    if key not in _imported:
        _imported.add(key)
        import_files(root)


@contextmanager
def _session(project: Optional[str]) -> Iterator[tuple[Any, int, Path]]:
    """(an open transaction on the installation's database, the project's id, its root)."""
    from conjecture_behaviour_runner.proposal_store import _project
    from conjecture_behaviour_runner.store.db import operational

    root = _root(project)
    _ensure_imported(root)
    with operational() as s, s.begin():
        yield s, _project(s, root), root


# ── verdicts ─────────────────────────────────────────────────────────────────────────

def record_verdict(subject_type: str, subject_key: str, disposition: str, *, note: str = "",
                   evidence: Optional[list] = None, decided_by: str = "person",
                   proposed_by: Optional[str] = None, project: Optional[str] = None) -> dict[str, Any]:
    if subject_type not in SUBJECTS:
        return {"ok": False, "error": f"subject_type must be one of {', '.join(SUBJECTS)}"}
    if disposition not in DISPOSITIONS:
        return {"ok": False, "error": f"disposition must be one of {', '.join(DISPOSITIONS)}"}
    if not subject_key:
        return {"ok": False, "error": "subject_key is required"}
    rec = {"subject_type": subject_type, "subject_key": subject_key, "disposition": disposition,
           "note": note, "evidence": list(evidence or []), "decided_by": decided_by or "person",
           "proposed_by": proposed_by, "at": _now()}
    from conjecture_behaviour_runner.proposal_store import provenance
    with _session(project) as (s, pid, root):
        rec["revision"] = provenance(root)
        _add_verdict(s, pid, rec, rec["revision"])
    return {"ok": True, **rec, "store": "database"}


def verdicts(subject_type: str = "", subject_key: str = "", limit: int = 200,
             project: Optional[str] = None) -> list[dict[str, Any]]:
    """Newest first."""
    from sqlalchemy import select

    from conjecture_behaviour_runner.store.models import VerdictEvent
    with _session(project) as (s, pid, _):
        q = select(VerdictEvent).where(VerdictEvent.project_id == pid)
        if subject_type:
            q = q.where(VerdictEvent.subject_type == subject_type)
        if subject_key:
            q = q.where(VerdictEvent.subject_key == subject_key)
        return [_verdict_out(r) for r in s.scalars(q.order_by(VerdictEvent.at.desc(), VerdictEvent.id.desc()).limit(limit))]


def latest_verdicts(subject_type: str, project: Optional[str] = None) -> dict[str, dict[str, Any]]:
    """The verdict that stands for each subject: the newest one."""
    out: dict[str, dict[str, Any]] = {}
    for r in verdicts(subject_type=subject_type, limit=100000, project=project):
        out.setdefault(r["subject_key"], r)
    return out


# ── operations ───────────────────────────────────────────────────────────────────────

def record_operation(operation: str, args: dict[str, Any], ok: bool, ms: int, *, door: str,
                     actor: str = "", project: Optional[str] = None) -> None:
    """Best effort: an operation log failure never fails the operation."""
    digest = hashlib.sha256(json.dumps(args, sort_keys=True, default=str).encode()).hexdigest()[:16]
    rec = {"operation": operation, "door": door, "actor": actor or None, "ok": bool(ok), "ms": int(ms),
           "args_digest": digest, "at": _now()}
    try:
        with _session(project) as (s, pid, _):
            _add_operation(s, pid, rec)
    except Exception:  # noqa: BLE001
        pass


def operations(limit: int = 200, project: Optional[str] = None) -> list[dict[str, Any]]:
    """Newest first."""
    from sqlalchemy import select

    from conjecture_behaviour_runner.store.models import OperationEvent
    with _session(project) as (s, pid, _):
        q = select(OperationEvent).where(OperationEvent.project_id == pid)
        return [_operation_out(r) for r in s.scalars(q.order_by(OperationEvent.at.desc(), OperationEvent.id.desc()).limit(limit))]
