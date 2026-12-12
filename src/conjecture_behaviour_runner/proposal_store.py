"""Proposals, decisions and change sets, in the installation's operational database.

What happened to a proposal is an append-only history (``ProposalEvent``): proposed, grouped,
accepted, rejected, reopened, superseded, withdrawn, applied. Its current ``status`` and ``version`` are kept on
the proposal for queries and for optimistic concurrency: a transition names the version it was
decided on, and one taken on a proposal that changed since is refused, never merged.

A project is identified by the repository that governs it (``root``), so an agent can propose a
project file for a repository before it has one. Every record carries the actor who did it and the
Git revision and knowledge digests it was done on.

Records are returned in the shape the proposal files had, so readers do not change. Files written
before the database (``<root>/.conjecture/proposals``) are imported on first use and left in place.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from sqlalchemy import select, update

from conjecture_behaviour_runner.store.db import operational
from conjecture_behaviour_runner.store.models import Actor, ChangeSet, Project, Proposal, ProposalEvent
from . import yaml_io

__all__ = ["actor_id", "create", "get", "items", "transition", "group", "open_set", "get_set", "sets",
           "provenance", "import_files", "StaleProposal"]

# The record keys a proposal file carried that are columns or events here; anything else a file held
# is kept in ``detail`` so an import loses nothing.
_COLUMNS = {"id", "kind", "payload", "rationale", "evidence", "author", "status", "proposed_at", "supersedes",
            "change_set", "after", "note", "decided_at", "decided_by", "applied_at", "applied_to", "superseded_by",
            "superseded_at", "history", "reopened_at", "reopened_by", "reopen_note", "revision", "version"}


class StaleProposal(Exception):
    """The proposal changed since it was read: the decision is refused, not merged."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(t: Optional[datetime]) -> Optional[str]:
    if t is None:
        return None
    if t.tzinfo is None:  # SQLite returns naive datetimes; they were written in UTC
        t = t.replace(tzinfo=timezone.utc)
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(s: Any) -> Optional[datetime]:
    if not s:
        return None
    try:
        return datetime.strptime(str(s), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


# ── actors ──────────────────────────────────────────────────────────────────────────────────────

def actor_id(who: str, kind: str) -> tuple[str, str, str]:
    """(id, kind, name) for an actor as a record names it. ``person`` (or nothing) is the local
    operator until sign-in exists; ``kind:name`` is taken as given."""
    who = " ".join(str(who or "").split())
    if ":" in who and who.split(":", 1)[0] in ("person", "agent", "mechanism"):
        k, n = who.split(":", 1)
        return who, k, n
    if kind == "person" and who in ("", "person"):
        return "person:local-operator", "person", "Local operator"
    if kind == "agent" and who in ("", "agent"):
        return "agent:unnamed", "agent", "Unnamed agent"
    return f"{kind}:{who}", kind, who


def _actor(s, who: str, kind: str) -> str:
    aid, k, n = actor_id(who, kind)
    if s.get(Actor, aid) is None:
        s.add(Actor(id=aid, kind=k, name=n, created_at=_now()))
        s.flush()
    return aid


def _actor_label(aid: str) -> str:
    """How a record names its actor: the name, as the files did (``person`` for the local operator)."""
    if aid == "person:local-operator":
        return "person"
    if aid == "agent:unnamed":
        return "agent"
    return aid.split(":", 1)[1] if ":" in aid else aid


# ── provenance ──────────────────────────────────────────────────────────────────────────────────

def provenance(root: Path) -> dict[str, Any]:
    """The Git revision ``root`` is at, whether its tree is dirty, and the digest of each knowledge
    file its project declares. What cannot be read is recorded as unknown, never guessed."""
    out: dict[str, Any] = {"commit": None, "dirty": None, "digests": {}}
    try:
        head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=5)
        if head.returncode == 0:
            out["commit"] = head.stdout.strip()
            st = subprocess.run(["git", "-C", str(root), "status", "--porcelain"], capture_output=True, text=True, timeout=10)
            out["dirty"] = bool(st.stdout.strip()) if st.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        pass
    try:
        from conjecture_behaviour_runner.registry import load_project
        files = [root / "conjecture.yaml", root / ".conjecture" / "conjecture.yaml"]
        proj = next((load_project(f) for f in files if f.is_file()), None)
        if proj is not None and proj.file is not None:
            refs = [proj.file, *(proj.root / c["ref"] for c in proj.context if c.get("exists")),
                    *(proj.root / s["ref"] for s in proj.sources if s.get("ref"))]
            for f in refs:
                if f.is_file():
                    rel = str(f.relative_to(root)) if f.is_relative_to(root) else str(f)
                    out["digests"][rel] = hashlib.sha256(f.read_bytes()).hexdigest()[:16]
    except Exception:  # noqa: BLE001 — provenance never stops a record being written
        pass
    return out


# ── projects ────────────────────────────────────────────────────────────────────────────────────

def _find(s, root: Path) -> Optional[int]:
    """The project governed by ``root`` if it is registered; reading never registers one."""
    row = s.scalar(select(Project).where(Project.root == str(root.resolve())))
    if row is not None:
        return row.id
    slug = _slug(root)
    row = s.scalar(select(Project).where(Project.slug == slug, Project.root.is_(None))) if slug else None
    return row.id if row is not None else None


def _project(s, root: Path) -> int:
    """The project governed by ``root``: found by its repository, or, for a row recorded before
    projects carried one, by its slug; created otherwise."""
    root_s = str(root.resolve())
    row = s.scalar(select(Project).where(Project.root == root_s))
    if row is not None:
        return row.id
    slug = _slug(root)
    if slug:
        row = s.scalar(select(Project).where(Project.slug == slug))
        if row is not None and row.root is None:
            row.root = root_s
            s.flush()
            return row.id
        if row is not None:
            raise ValueError(f"project {slug!r} is already registered for {row.root}, not {root_s}")
    row = Project(slug=slug or f"unnamed:{root_s}", name=slug or root.name, root=root_s, created_at=_now())
    s.add(row)
    s.flush()
    return row.id


def _slug(root: Path) -> str:
    """The project's name from its file, read directly: loading the whole project would read
    discovery's accepted observations, which are kept here, and come back round."""
    import yaml
    for f in (root / "conjecture.yaml", root / ".conjecture" / "conjecture.yaml"):
        if f.is_file():
            try:
                doc = yaml_io.safe_load(f.read_text(encoding="utf-8")) or {}
            except (OSError, yaml.YAMLError):
                return ""
            return str(doc.get("project") or "") if isinstance(doc, dict) else ""
    return ""


# ── records ─────────────────────────────────────────────────────────────────────────────────────

def _record(s, p: Proposal, evs: Optional[list] = None) -> dict[str, Any]:
    """The proposal as the files had it: its fields, its current decision, and the decisions it
    had before a reopening. ``evs`` are its events when the caller read them for many at once."""
    if evs is None:
        evs = s.scalars(select(ProposalEvent).where(ProposalEvent.proposal_id == p.id).order_by(ProposalEvent.id)).all()
    r: dict[str, Any] = {"id": p.id, "kind": p.kind, "payload": p.payload, "rationale": p.rationale or "",
                         "evidence": list(p.evidence or []), "author": _actor_label(p.author_id),
                         "status": p.status, "proposed_at": _iso(p.proposed_at), "version": p.version,
                         "revision": p.revision or {}, **(p.detail or {})}
    for k, v in (("supersedes", p.supersedes_id), ("change_set", p.change_set_id), ("after", p.after_id)):
        if v:
            r[k] = v
    history: list[dict[str, Any]] = []
    decision: Optional[dict[str, Any]] = None
    for e in evs:
        if e.event in ("accepted", "rejected"):
            decision = {"status": e.event, "decided_at": _iso(e.at), "decided_by": _actor_label(e.actor_id), "note": e.note or ""}
        elif e.event == "reopened":
            if decision:
                history.append(decision)
            decision = None
            r.update(reopened_at=_iso(e.at), reopened_by=_actor_label(e.actor_id), reopen_note=e.note or "")
        elif e.event == "applied":
            r.update(applied_at=_iso(e.at), applied_to=(e.detail or {}).get("file", ""))
        elif e.event == "superseded":
            r.update(superseded_by=(e.detail or {}).get("by", ""), superseded_at=_iso(e.at), note=e.note or "")
    if decision:
        r.update(decided_at=decision["decided_at"], decided_by=decision["decided_by"], note=decision["note"])
    if history:
        r["history"] = history
    return r


def _event(s, pid: str, event: str, by: str, kind: str, *, note: str = "", detail: Optional[dict] = None,
           revision: Optional[dict] = None, at: Optional[datetime] = None, authenticated: bool = False) -> None:
    s.add(ProposalEvent(proposal_id=pid, event=event, actor_id=_actor(s, by, kind), authenticated=authenticated,
                        at=at or _now(), note=note or None, detail=detail or {}, revision=revision or {}))


def _new_id(prefix: str, kind: str = "") -> str:
    stamp = _now().strftime("%Y%m%d%H%M%S")
    return f"{prefix}_{stamp}_{kind + '_' if kind else ''}{uuid.uuid4().hex[:6]}"


def create(root: Path, kind: str, payload: dict[str, Any], *, rationale: str = "", evidence: Optional[list] = None,
           author: str = "agent", supersedes: str = "", change_set: str = "", after: str = "",
           detail: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """File a proposal. Its id is allocated here, never by counting anything. ``detail``: fields the
    record carries beyond its columns (the typed claims a claim proposal stores)."""
    _ensure_imported(root)
    rev = provenance(root)
    with operational() as s, s.begin():
        pid = _project(s, root)
        aid = _actor(s, author, "agent")
        p = Proposal(id=_new_id("prop", kind), project_id=pid, kind=kind, payload=payload, rationale=rationale or None,
                     evidence=list(evidence or []), author_id=aid, proposed_at=_now(), revision=rev,
                     change_set_id=change_set or None, after_id=after or None, supersedes_id=supersedes or None,
                     status="proposed", version=1, detail=dict(detail or {}))
        s.add(p)
        s.flush()
        _event(s, p.id, "proposed", author, "agent", revision=rev, at=p.proposed_at)
        s.flush()
        return _record(s, p)


def _owned(s, root: Path, pid: str) -> Optional[Proposal]:
    p = s.scalar(select(Proposal).where(Proposal.id == pid))
    if p is None or p.project_id != _find(s, root):
        return None  # an id is not a credential: another project's proposal is not found here
    return p


def get(root: Path, pid: str) -> Optional[dict[str, Any]]:
    _ensure_imported(root)
    with operational() as s, s.begin():
        p = _owned(s, root, pid)
        return _record(s, p) if p is not None else None


def change_marker() -> tuple:
    """Moves whenever a proposal is filed, decided, revised or applied anywhere: the newest proposal,
    the newest event, and the sum of every proposal's version. A kept project build is reused only
    while this is unchanged (registry._kept_or_built)."""
    from sqlalchemy import func
    with operational() as s:
        return (s.scalar(select(func.max(Proposal.seq))), s.scalar(select(func.max(ProposalEvent.id))),
                s.scalar(select(func.coalesce(func.sum(Proposal.version), 0))))


def items(root: Path, status: str = "") -> list[dict[str, Any]]:
    """The project's proposals, in order (only those at ``status`` when given). Read once per
    console read (request_scope): several parts of one page ask for them."""
    from .request_scope import once
    return once(("proposal_items", str(Path(root).resolve()), status), lambda: _items(root, status))


def _items(root: Path, status: str = "") -> list[dict[str, Any]]:
    _ensure_imported(root)
    with operational() as s, s.begin():
        pid = _find(s, root)
        if pid is None:
            return []
        q = select(Proposal).where(Proposal.project_id == pid).order_by(Proposal.seq)
        if status:
            q = q.where(Proposal.status == status)
        rows = s.scalars(q).all()
        # Every proposal's events in one query, not one query per proposal.
        events: dict[Any, list] = {}
        if rows:
            ids = [p.id for p in rows]
            for e in s.scalars(select(ProposalEvent).where(ProposalEvent.proposal_id.in_(ids)).order_by(ProposalEvent.id)).all():
                events.setdefault(e.proposal_id, []).append(e)
        return [_record(s, p, events.get(p.id, [])) for p in rows]


def transition(root: Path, pid: str, event: str, new_status: str, *, by: str, by_kind: str = "person",
               note: str = "", detail: Optional[dict] = None, expected_version: Optional[int] = None,
               authenticated: bool = False) -> dict[str, Any]:
    """Record what happened to a proposal and move it to ``new_status``, only if it is still at the
    version it was read at (``expected_version``, or the version found when this began)."""
    rev = provenance(root)
    with operational() as s, s.begin():
        p = _owned(s, root, pid)
        if p is None:
            raise KeyError(pid)
        seen = p.version if expected_version is None else expected_version
        done = s.execute(update(Proposal).where(Proposal.id == pid, Proposal.version == seen)
                         .values(status=new_status, version=Proposal.version + 1)).rowcount
        if done != 1:
            raise StaleProposal(f"{pid} changed since it was read (version {seen}, now {p.version}): read it again")
        _event(s, pid, event, by, by_kind, note=note, detail=detail, revision=rev, authenticated=authenticated)
        s.flush()
        s.expire(p)
        return _record(s, p)


def group(root: Path, pid: str, change_set: str, after: str, *, by: str = "agent") -> dict[str, Any]:
    """Put a waiting proposal into a change set after the step it follows: order only."""
    with operational() as s, s.begin():
        p = _owned(s, root, pid)
        if p is None:
            raise KeyError(pid)
        p.change_set_id, p.after_id = change_set, (after or None)
        _event(s, pid, "grouped", by, "agent", detail={"change_set": change_set, "after": after or None})
        s.flush()
        return _record(s, p)


# ── change sets ─────────────────────────────────────────────────────────────────────────────────

def _set_record(c: ChangeSet) -> dict[str, Any]:
    return {"id": c.id, "title": c.title, "summary": c.summary or "", "author": _actor_label(c.author_id),
            "opened_at": _iso(c.opened_at), "revision": c.revision or {}}


def open_set(root: Path, title: str, summary: str = "", author: str = "agent") -> dict[str, Any]:
    _ensure_imported(root)
    with operational() as s, s.begin():
        c = ChangeSet(id=_new_id("set"), project_id=_project(s, root), title=title, summary=summary or None,
                      author_id=_actor(s, author, "agent"), opened_at=_now(), revision=provenance(root))
        s.add(c)
        s.flush()
        return _set_record(c)


def get_set(root: Path, sid: str) -> Optional[dict[str, Any]]:
    _ensure_imported(root)
    with operational() as s, s.begin():
        c = s.scalar(select(ChangeSet).where(ChangeSet.id == sid))
        return _set_record(c) if c is not None and c.project_id == _find(s, root) else None


def sets(root: Path) -> list[dict[str, Any]]:
    _ensure_imported(root)
    with operational() as s, s.begin():
        pid = _find(s, root)
        if pid is None:
            return []
        q = select(ChangeSet).where(ChangeSet.project_id == pid).order_by(ChangeSet.seq)
        return [_set_record(c) for c in s.scalars(q).all()]


# ── importing the files written before the database ────────────────────────────────────────────

_imported: set[str] = set()


def _ensure_imported(root: Path) -> None:
    key = str(root.resolve())
    if key not in _imported:
        _imported.add(key)
        if (root / ".conjecture" / "proposals").is_dir():
            import_files(root)


def import_files(root: Path) -> dict[str, Any]:
    """Import ``<root>/.conjecture/proposals`` (proposals and change sets written as files) in one
    transaction, keeping every id, relationship, timestamp and actor. Repeatable: a record already
    in the database is left as it is. The files are not touched. Returns the counts found and
    imported per record type, and any file that could not be read."""
    d = root / ".conjecture" / "proposals"
    found = {"proposals": 0, "change_sets": 0}
    added = {"proposals": 0, "change_sets": 0, "events": 0}
    unreadable: list[str] = []

    def read(f: Path) -> Optional[dict[str, Any]]:
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            unreadable.append(str(f))
            return None

    set_files = sorted((d / "sets").glob("set_*.json")) if (d / "sets").is_dir() else []
    prop_files = sorted(d.glob("prop_*.json")) if d.is_dir() else []
    seq = lambda f: int(f.stem.rsplit("_", 1)[-1]) if f.stem.rsplit("_", 1)[-1].isdigit() else 0  # noqa: E731
    with operational() as s, s.begin():
        pid = _project(s, root)
        for f in set_files:
            r = read(f)
            if not r or not r.get("id"):
                continue
            found["change_sets"] += 1
            if s.scalar(select(ChangeSet).where(ChangeSet.id == r["id"])) is None:
                s.add(ChangeSet(id=r["id"], project_id=pid, title=r.get("title") or r["id"], summary=r.get("summary") or None,
                                author_id=_actor(s, r.get("author") or "", "agent"),
                                opened_at=_parse(r.get("opened_at")) or _now(), revision={}))
                added["change_sets"] += 1
        s.flush()
        recs = [r for r in (read(f) for f in sorted(prop_files, key=seq)) if r and r.get("id")]
        found["proposals"] = len(recs)
        known = {r["id"] for r in recs}
        new = [r for r in recs if s.scalar(select(Proposal).where(Proposal.id == r["id"])) is None]
        # First the rows (references between them may point either way), then their histories.
        for r in new:
            s.add(Proposal(id=r["id"], project_id=pid, kind=r.get("kind") or "", payload=r.get("payload") or {},
                           rationale=r.get("rationale") or None, evidence=list(r.get("evidence") or []),
                           author_id=_actor(s, r.get("author") or "", "agent"),
                           proposed_at=_parse(r.get("proposed_at")) or _now(), revision={},
                           status=r.get("status") or "proposed", version=1,
                           detail={k: v for k, v in r.items() if k not in _COLUMNS}))
        s.flush()
        for r in new:
            p = s.scalar(select(Proposal).where(Proposal.id == r["id"]))
            p.change_set_id = r.get("change_set") or None
            p.after_id = r.get("after") if r.get("after") in known else None
            p.supersedes_id = r.get("supersedes") if r.get("supersedes") in known else None
            evs = _events_from_file(r)
            for e in evs:
                _event(s, r["id"], e["event"], e["by"], e["kind"], note=e.get("note", ""), detail=e.get("detail"),
                       at=e["at"])
            p.version = 1 + sum(1 for e in evs if e["event"] != "proposed")
            added["events"] += len(evs)
        added["proposals"] = len(new)
        s.flush()
    return {"ok": not unreadable, "root": str(root), "found": found, "imported": added,
            "already_present": {"proposals": found["proposals"] - added["proposals"],
                                "change_sets": found["change_sets"] - added["change_sets"]},
            "unreadable": unreadable, "files_kept": True}


def _events_from_file(r: dict[str, Any]) -> list[dict[str, Any]]:
    """A proposal file's history as events, in the order they happened."""
    evs = [{"event": "proposed", "by": r.get("author") or "", "kind": "agent", "at": _parse(r.get("proposed_at")) or _now()}]
    for h in r.get("history") or []:
        if h.get("status") in ("accepted", "rejected"):
            evs.append({"event": h["status"], "by": h.get("decided_by") or "", "kind": "person",
                        "at": _parse(h.get("decided_at")) or evs[-1]["at"], "note": h.get("note") or ""})
    if r.get("reopened_at"):
        evs.append({"event": "reopened", "by": r.get("reopened_by") or "", "kind": "person",
                    "at": _parse(r.get("reopened_at")) or evs[-1]["at"], "note": r.get("reopen_note") or ""})
    st = r.get("status")
    # A superseded file kept the state it was superseded from as its last history entry, so its
    # top-level decision is already there; only a live decision is read from the top level.
    if r.get("decided_at") and st in ("accepted", "applied", "rejected"):
        evs.append({"event": "rejected" if st == "rejected" else "accepted", "by": r.get("decided_by") or "",
                    "kind": "person", "at": _parse(r.get("decided_at")) or evs[-1]["at"], "note": r.get("note") or ""})
    if r.get("applied_at"):
        evs.append({"event": "applied", "by": r.get("decided_by") or "", "kind": "person",
                    "at": _parse(r.get("applied_at")) or evs[-1]["at"], "detail": {"file": r.get("applied_to") or ""}})
    if st == "superseded":
        evs.append({"event": "superseded", "by": r.get("decided_by") or "", "kind": "person",
                    "at": _parse(r.get("superseded_at")) or evs[-1]["at"], "note": r.get("note") or "",
                    "detail": {"by": r.get("superseded_by") or ""}})
    # In the order they happened (a stable sort keeps "proposed" first on equal times).
    return [evs[0], *sorted(evs[1:], key=lambda e: e["at"])]
