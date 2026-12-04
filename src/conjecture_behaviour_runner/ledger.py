"""Append-only assurance records (spec §31 P5): verdicts and operations.

* **Verdict** — a person's adjudication of a subject (a finding or a failure mode), with one of four
  dispositions and the evidence it rests on. An agent may *propose* a verdict; it becomes a record
  only when a person accepts the proposal, and the record says so (``proposed_by``).
* **Operation** — every agent operation (CLI ``agent`` or MCP tool): what ran, by whom, whether it
  succeeded, how long it took. Arguments are not stored, only their digest.

Records are never updated or deleted: a changed mind is a new verdict, and the latest one stands.
Stored in Conjecture's own database when ``CONJECTURE_DATABASE_URL`` is set, otherwise in JSONL files
under ``<project>/.conjecture/``.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Optional

__all__ = ["DISPOSITIONS", "SUBJECTS", "record_verdict", "verdicts", "latest_verdicts", "record_operation",
           "operations"]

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
    from conjecture_behaviour_runner.registry import load_project
    p = load_project(Path(project) if project else None)
    d = (p.root if p.file else Path.cwd()) / ".conjecture"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _project_slug(project: Optional[str] = None) -> str:
    from conjecture_behaviour_runner.registry import load_project
    return load_project(Path(project) if project else None).project


def _db():
    from conjecture_behaviour_runner.store.db import database_url
    return database_url()


def _append(name: str, rec: dict[str, Any], project: Optional[str]) -> None:
    with (_dir(project) / name).open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, default=str) + "\n")


def _read(name: str, project: Optional[str]) -> list[dict[str, Any]]:
    f = _dir(project) / name
    if not f.is_file():
        return []
    out = []
    for line in f.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def _project_id(s, slug: str) -> int:
    from conjecture_behaviour_runner.store.models import Project
    row = s.query(Project).filter_by(slug=slug).one_or_none()
    if row is None:
        row = Project(slug=slug, name=slug)
        s.add(row)
        s.flush()
    return row.id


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
    if _db():
        from conjecture_behaviour_runner.store import session
        from conjecture_behaviour_runner.store.models import VerdictEvent
        with session() as s:
            s.add(VerdictEvent(project_id=_project_id(s, _project_slug(project)), **{
                k: rec[k] for k in ("subject_type", "subject_key", "disposition", "note", "evidence",
                                    "decided_by", "proposed_by")}))
            s.commit()
        rec["store"] = "database"
    else:
        _append("verdicts.jsonl", rec, project)
        rec["store"] = "file"
    return {"ok": True, **rec}


def verdicts(subject_type: str = "", subject_key: str = "", limit: int = 200,
             project: Optional[str] = None) -> list[dict[str, Any]]:
    """Newest first."""
    if _db():
        from conjecture_behaviour_runner.store import session
        from conjecture_behaviour_runner.store.models import Project, VerdictEvent
        with session() as s:
            q = s.query(VerdictEvent).join(Project, Project.id == VerdictEvent.project_id).filter(
                Project.slug == _project_slug(project))
            if subject_type:
                q = q.filter(VerdictEvent.subject_type == subject_type)
            if subject_key:
                q = q.filter(VerdictEvent.subject_key == subject_key)
            rows = q.order_by(VerdictEvent.id.desc()).limit(limit).all()
            return [{"subject_type": r.subject_type, "subject_key": r.subject_key, "disposition": r.disposition,
                     "note": r.note, "evidence": r.evidence, "decided_by": r.decided_by,
                     "proposed_by": r.proposed_by, "at": r.at.isoformat()} for r in rows]
    rows = [r for r in _read("verdicts.jsonl", project)
            if (not subject_type or r.get("subject_type") == subject_type)
            and (not subject_key or r.get("subject_key") == subject_key)]
    return list(reversed(rows))[:limit]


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
        if _db():
            from conjecture_behaviour_runner.store import session
            from conjecture_behaviour_runner.store.models import OperationEvent
            with session() as s:
                s.add(OperationEvent(project_id=_project_id(s, _project_slug(project)),
                                     **{k: rec[k] for k in ("operation", "door", "actor", "ok", "ms", "args_digest")}))
                s.commit()
        else:
            _append("operations.jsonl", rec, project)
    except Exception:  # noqa: BLE001
        pass


def operations(limit: int = 200, project: Optional[str] = None) -> list[dict[str, Any]]:
    if _db():
        from conjecture_behaviour_runner.store import session
        from conjecture_behaviour_runner.store.models import OperationEvent, Project
        with session() as s:
            rows = (s.query(OperationEvent).join(Project, Project.id == OperationEvent.project_id)
                    .filter(Project.slug == _project_slug(project)).order_by(OperationEvent.id.desc()).limit(limit).all())
            return [{"operation": r.operation, "door": r.door, "actor": r.actor, "ok": r.ok, "ms": r.ms,
                     "args_digest": r.args_digest, "at": r.at.isoformat()} for r in rows]
    return list(reversed(_read("operations.jsonl", project)))[:limit]
