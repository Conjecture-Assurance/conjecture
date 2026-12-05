"""The console's view of the project registry.

With ``CONJECTURE_DATABASE_URL`` set, the console reads the applied copy from the database;
without it, it reads the Git files directly (the open-source single-user mode). Either way the
payload names where it came from.
"""
from __future__ import annotations

from typing import Any, Optional


def registry(project: Optional[str] = None) -> dict[str, Any]:
    """``project`` is a slug (database) or a path to a conjecture.yaml (read from its files).
    Every failure mode carries its applicability: the system types it applies to and whether it
    applies to this system."""
    return _with_applicability(_registry(project))


def _with_applicability(d: dict[str, Any]) -> dict[str, Any]:
    from .registry import applicability, taxonomy
    if d.get("available"):
        for m in d.get("failure_modes") or []:
            m.update(applicability(m.get("requires") or [], d.get("profile")))
        d["taxonomy"] = taxonomy()
    return d


def _registry(project: Optional[str] = None) -> dict[str, Any]:
    from pathlib import Path

    from .store.db import database_url
    if project and Path(project).is_file():
        return _from_files(Path(project))
    if database_url():
        try:
            from .store import session
            from .store.sync import read_registry
            with session() as s:
                d = read_registry(s, project)
            d["store"] = "database"
            return d
        except Exception as e:  # the database is down or not migrated: say so, fall back to files
            fallback = _from_files()
            fallback["store_error"] = f"{e.__class__.__name__}: database unavailable, showing the Git files"
            return fallback
    return _from_files()


def _from_files(path=None) -> dict[str, Any]:
    from .registry import load_project
    p = load_project(path)
    if p.file is None:
        return {"available": False, "store": "files", "hint": " ".join(p.problems)}
    return {"available": True, "store": "files", "project": p.project, "projects": [p.project], "systems": [p.system], "profile": p.profile, "context_parts": p.context_parts,
            "failure_modes": [{k: m[k] for k in ("key", "name", "definition", "domain", "family", "context",
                                                  "provenance", "overrides", "override_reason", "specialises",
                                                  "attached", "source", "verified_by", "requires")} for m in p.modes],
            "exclusions": p.exclusions,
            "categories": [{"kind": c["kind"], "key": c["key"], "label": c["label"], "parent": c["parent"],
                            "provenance": c["provenance"]} for c in p.categories],
            "constitution": [{k: v for k, v in r.items()} for r in p.rules],
            "sources": [{**x, "present": True} for x in p.sources]
            + [{"kind": f"engineering_context:{c['kind']}", "ref": c["ref"], "digest": c.get("digest"),
                "entries": c.get("rules", 0), "present": c["exists"]} for c in p.context],
            "history": [], "last_sync": {"problems": p.problems}}


def sync() -> dict[str, Any]:
    from .registry import load_project
    from .store.db import database_url
    if not database_url():
        return {"ok": False, "error": "No database configured (CONJECTURE_DATABASE_URL); the console reads the files directly."}
    p = load_project()
    if p.file is None:
        return {"ok": False, "error": " ".join(p.problems)}
    from .store import session
    from .store.sync import sync_project
    with session() as s:
        out = sync_project(s, p)
    return {"ok": True, **{k: out.get(k) for k in ("failure_modes", "added", "updated", "removed", "rule_changes", "problems")}}


def packs() -> dict[str, Any]:
    from .registry import available_packs, find_project_file
    adopted: list[str] = []
    f = find_project_file()
    if f is not None:
        try:
            import yaml
            cfg = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
            adopted = [str(x.get("path") if isinstance(x, dict) else x) for x in cfg.get("packs") or []]
        except Exception:  # noqa: BLE001 -- the registry page reports a broken project file
            adopted = []
    return {"installed": available_packs(), "adopted": adopted}
