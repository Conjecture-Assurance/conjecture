"""Apply a project's Git sources to the store. The files are the authority: a mode or category
that left the files leaves the project's rows; each sync is recorded as an event."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import delete, select

from ..registry import ENTRY_FIELDS, ENTRY_META_FIELDS, FAMILY_FIELDS
from ..registry import Project as Files
from .models import Category, ConstitutionRule, FailureMode, Project, Source, SyncEvent, System


def sync_project(s, files: Files) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    proj = s.scalar(select(Project).where(Project.slug == files.project))
    if proj is None:
        proj = Project(slug=files.project, name=files.project)
        s.add(proj)
        s.flush()
    system = s.scalar(select(System).where(System.project_id == proj.id, System.slug == files.system))
    if system is None:
        system = System(project_id=proj.id, slug=files.system, name=files.system)
        s.add(system)
    system.profile = {**files.profile, "_context_parts": files.context_parts}
    system.access = files.profile.get("access")

    entries = [*files.modes, *files.knowledge]  # every knowledge entry; its type says which are failure modes
    keys = {m["key"] for m in entries}
    removed = s.execute(delete(FailureMode).where(FailureMode.project_id == proj.id,
                                                  FailureMode.key.notin_(keys) if keys else True)).rowcount
    existing = {fm.key: fm for fm in s.scalars(select(FailureMode).where(FailureMode.project_id == proj.id))}
    added = 0
    for m in entries:
        fm = existing.get(m["key"])
        if fm is None:
            fm = FailureMode(project_id=proj.id, key=m["key"])
            s.add(fm)
            added += 1
        fm.entry_type, fm.name, fm.definition = m["type"], m["name"], m["definition"]
        fm.domain_key, fm.family_key, fm.context = m["domain"], m["family"], m["context"]
        fm.provenance, fm.overrides, fm.source = m["provenance"], m["overrides"], m["source"]
        # the classification, who placed it, the relations both ways and the declared relation to a pack
        fm.meta, fm.synced_at = {**m["metadata"], **{k: m.get(k) for k in ENTRY_META_FIELDS}}, now

    s.execute(delete(Category).where(Category.project_id == proj.id))
    for c in files.categories:
        s.add(Category(project_id=proj.id, kind=c["kind"], key=c["key"], label=c["label"],
                       parent_key=c["parent"], description=c["description"], provenance=c["provenance"],
                       detail={k: c[k] for k in FAMILY_FIELDS if k in c}))

    prior = {r.key: r.version for r in s.scalars(select(ConstitutionRule).where(ConstitutionRule.project_id == proj.id))}
    s.execute(delete(ConstitutionRule).where(ConstitutionRule.project_id == proj.id))
    for r in files.rules:
        s.add(ConstitutionRule(project_id=proj.id, key=r["key"], version=r["version"], domain_key=r["domain"],
                               section=r["section"], principle=r["principle"], enforcement=r["enforcement"],
                               status=r["status"], source=r["source"], synced_at=now,
                               detail={k: r.get(k) for k in ("applicability", "verification", "enforced_by", "measured_by", "guards", "source_section", "from",
                                                               "related_domains", "scope", "properties", "placement", "relations")}))
    rule_changes = [{"key": r["key"], "from": prior.get(r["key"]), "to": r["version"]} for r in files.rules
                    if prior.get(r["key"]) != r["version"]]
    rule_changes += [{"key": k, "from": v, "to": None} for k, v in prior.items() if k not in {r["key"] for r in files.rules}]

    s.execute(delete(Source).where(Source.project_id == proj.id))
    for src in files.sources:
        s.add(Source(project_id=proj.id, kind=src["kind"], ref=src["ref"], digest=src["digest"],
                     entries=src["entries"], present=True, synced_at=now))
    for c in files.context:
        s.add(Source(project_id=proj.id, kind=f"engineering_context:{c['kind']}", ref=c["ref"],
                     digest=c.get("digest"), entries=0, present=c["exists"], synced_at=now))

    summary = {**files.summary(), "added": added, "removed": removed, "updated": len(entries) - added,
               "rule_changes": rule_changes}
    s.add(SyncEvent(project_id=proj.id, at=now, summary=summary))
    s.commit()
    return summary


def read_registry(s, project: str | None = None) -> dict[str, Any]:
    """What the console shows: one project's applied registry, categories and sources."""
    q = select(Project).order_by(Project.id)
    proj = s.scalar(q.where(Project.slug == project)) if project else s.scalar(q)
    if proj is None:
        return {"available": False, "hint": "No project synced yet (conjecture registry sync)."}
    pid = proj.id
    modes = s.scalars(select(FailureMode).where(FailureMode.project_id == pid).order_by(FailureMode.key)).all()
    cats = s.scalars(select(Category).where(Category.project_id == pid).order_by(Category.kind, Category.label)).all()
    srcs = s.scalars(select(Source).where(Source.project_id == pid).order_by(Source.kind, Source.ref)).all()
    last = s.scalar(select(SyncEvent).where(SyncEvent.project_id == pid).order_by(SyncEvent.id.desc()))
    rules = s.scalars(select(ConstitutionRule).where(ConstitutionRule.project_id == pid)
                      .order_by(ConstitutionRule.section, ConstitutionRule.key)).all()
    history = s.scalars(select(SyncEvent).where(SyncEvent.project_id == pid).order_by(SyncEvent.id.desc()).limit(30)).all()
    projects = [p.slug for p in s.scalars(select(Project).order_by(Project.slug))]
    sys_rows = s.scalars(select(System).where(System.project_id == pid).order_by(System.id)).all()
    systems = [x.slug for x in sys_rows]
    return {
        "available": True, "project": proj.slug, "projects": projects, "systems": systems,
        "profile": {k: v for k, v in ((sys_rows[0].profile if sys_rows else {}) or {}).items() if k != "_context_parts"},
        "context_parts": ((sys_rows[0].profile if sys_rows else {}) or {}).get("_context_parts") or [],
        "failure_modes": [_entry(m) for m in modes if m.entry_type == "failure_mode"],
        # knowledge of its own: invariants, anti-patterns, accepted behaviour; never counted as failures
        "knowledge": [_entry(m) for m in modes if m.entry_type != "failure_mode"],
        "categories": [{"kind": c.kind, "key": c.key, "label": c.label, "parent": c.parent_key,
                        "provenance": c.provenance, "description": c.description, **(c.detail or {})} for c in cats],
        "constitution": [{"key": r.key, "version": r.version, "domain": r.domain_key, "section": r.section,
                          "principle": r.principle, "enforcement": r.enforcement, "status": r.status,
                          "source": r.source, **(r.detail or {})} for r in rules],
        "history": [{"at": h.at.isoformat(), "rule_changes": (h.summary or {}).get("rule_changes") or [],
                     "sources": [{"ref": x.get("ref"), "digest": x.get("digest")} for x in
                                 ((h.summary or {}).get("sources") or []) + ((h.summary or {}).get("engineering_context") or [])],
                     "added": (h.summary or {}).get("added"), "removed": (h.summary or {}).get("removed")}
                    for h in history],
        "sources": [{"kind": x.kind, "ref": x.ref, "digest": x.digest, "entries": x.entries, "present": x.present,
                     "synced_at": x.synced_at.isoformat() if x.synced_at else None} for x in srcs],
        "exclusions": (last.summary or {}).get("exclusions") or [] if last else [],
        "last_sync": {"at": last.at.isoformat(), "problems": (last.summary or {}).get("problems", []),
                      "added": (last.summary or {}).get("added"), "removed": (last.summary or {}).get("removed")}
        if last else None,
    }


def _entry(m: FailureMode) -> dict[str, Any]:
    meta = m.meta or {}
    row = {"key": m.key, "type": m.entry_type, "name": m.name, "definition": m.definition, "domain": m.domain_key,
           "family": m.family_key, "context": m.context, "provenance": m.provenance, "overrides": m.overrides,
           "source": m.source, **{k: meta.get(k) for k in ENTRY_META_FIELDS}}
    for k in ("related_domains", "attached", "verified_by", "requires", "requires_any", "relations", "related_from"):
        row[k] = row.get(k) or []
    row["placement"] = row.get("placement") or {}
    return {k: row.get(k) for k in ENTRY_FIELDS}
