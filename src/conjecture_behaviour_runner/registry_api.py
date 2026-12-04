"""The console's view of the project registry (spec §28, §31).

With ``CONJECTURE_DATABASE_URL`` set, the console reads the applied copy from the database;
without it, it reads the Git files directly (the open-source single-user mode). Either way the
payload names where it came from.
"""
from __future__ import annotations

from typing import Any, Optional


def registry(project: Optional[str] = None) -> dict[str, Any]:
    from .store.db import database_url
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


def _from_files() -> dict[str, Any]:
    from .registry import load_project
    p = load_project()
    if p.file is None:
        return {"available": False, "store": "files", "hint": " ".join(p.problems)}
    return {"available": True, "store": "files", "project": p.project, "projects": [p.project], "systems": [p.system], "profile": p.profile,
            "failure_modes": [{k: m[k] for k in ("key", "name", "definition", "domain", "family", "context",
                                                  "provenance", "overrides", "source")} for m in p.modes],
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
