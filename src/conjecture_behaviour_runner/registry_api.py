"""The console's view of the project registry.

With ``CONJECTURE_DATABASE_URL`` set, the console reads the applied copy from the database;
without it, it reads the Git files directly (the open-source single-user mode). Either way the
payload names where it came from.
"""
from __future__ import annotations

from typing import Any, Optional
from . import yaml_io


def registry(project: Optional[str] = None) -> dict[str, Any]:
    """``project`` is a slug (database) or a path to a conjecture.yaml (read from its files).
    Every failure mode carries its applicability: the system types it applies to and whether it
    applies to this system."""
    return _with_applicability(_registry(project))


def _with_applicability(d: dict[str, Any]) -> dict[str, Any]:
    from .registry import applicability, surface_applicability, taxonomy
    if d.get("available"):
        # Every entry is resolved, not only failure modes: an unresolved entry would read as unknown.
        surfaces = ((d.get("scope") or {}).get("surfaces")) or []
        for m in (d.get("failure_modes") or []) + (d.get("knowledge") or []):
            m.update(applicability(m.get("requires") or [], d.get("profile"), m.get("requires_any")))
            # Where it applies: each declared surface, by that surface's own capabilities.
            if surfaces:
                m["surface_applicability"] = {sf["name"]: surface_applicability(m.get("requires") or [], sf, d.get("profile"), m.get("requires_any"))["applicability_state"]
                                              for sf in surfaces}
        # Installed packs the project has not adopted: browsable and referenceable, not adopted.
        from .registry import installed_unadopted_entries
        adopted = {str(m.get("provenance") or "")[5:] for m in (d.get("failure_modes") or []) + (d.get("knowledge") or [])
                   if str(m.get("provenance") or "").startswith("pack:")}
        excluded = {str(x.get("key")): str(x.get("reason") or "") for x in d.get("exclusions") or [] if x.get("key")}
        d["installed_knowledge"] = installed_unadopted_entries(adopted, excluded=excluded)
        for m in d["installed_knowledge"]:
            m.update(applicability(m.get("requires") or [], d.get("profile"), m.get("requires_any")))
        d["taxonomy"] = taxonomy()
    return d


def _registry(project: Optional[str] = None) -> dict[str, Any]:
    """One project's registry, with every project this console knows listed beside it: those in
    the database and those initialized or registered here (project_init's known projects). The
    console's home project, the one its host snapshot describes, is named too."""
    from pathlib import Path

    from .project_init import known_projects
    from .registry import load_project
    known = known_projects()
    d = _registry_one(project, known)
    if d.get("available"):
        home = load_project()
        # A project is offered only while the console can read its project file: the home project, or
        # one initialized or registered here whose file is still there. A database row whose project
        # file was deleted is left out rather than shown as a project with nothing behind it.
        readable = {k for k, f in known.items() if Path(f).is_file()}
        if home.file is not None:
            readable.add(home.project)
        d["projects"] = sorted(readable)
        d["home"] = home.project if home.file is not None else None
        # The database holds the declaration; what discovery established is read from the project.
        own = Path(known[d["project"]]) if d.get("project") in known else (home.file if home.project == d.get("project") else None)
        if own is not None and Path(own).is_file() and isinstance(d.get("profile"), dict):
            own_prof = load_project(Path(own)).profile
            if own_prof.get("observed_present"):
                d["profile"] = {**d["profile"], **{k: own_prof[k] for k in ("observed_present", "observed_present_at") if k in own_prof}}
        # The scope and the agents are Git's: read from the project's own conjecture.yaml.
        if "scope" not in d or "agents" not in d:
            f = Path(known[d["project"]]) if d.get("project") in known else (home.file if home.project == d.get("project") else None)
            if f is not None and Path(f).is_file():
                p = load_project(Path(f))
                d.setdefault("scope", p.scope)
                d.setdefault("repository", _repository_name(p.root))
                d.setdefault("agents", p.agents)
        # The programs and the formations are declared in Git, like the scope.
        if "programs" not in d or "formations" not in d:
            f = Path(known[d["project"]]) if d.get("project") in known else (home.file if home.project == d.get("project") else None)
            own_p = load_project(Path(f)) if f is not None and Path(f).is_file() else None
            d.setdefault("programs", own_p.programs if own_p else [])
            d.setdefault("formations", own_p.formations if own_p else [])
            d.setdefault("risk_registries", own_p.risk_registries if own_p else [])
        # The packs adopted, as pointers, and which the project file names itself (docs/adr/0002).
        if "packs" not in d:
            f = Path(known[d["project"]]) if d.get("project") in known else (home.file if home.project == d.get("project") else None)
            own_p = load_project(Path(f)) if f is not None and Path(f).is_file() else None
            d["packs"] = own_p.packs if own_p else []
            d["standing_packs"] = own_p.standing_packs if own_p else []
    return d


def _registry_one(project: Optional[str], known: dict[str, str]) -> dict[str, Any]:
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
        except Exception as e:  # the database is down or not migrated: say so, fall back to files
            fallback = _from_files(Path(known[project]) if project in known else None)
            fallback["store_error"] = f"{e.__class__.__name__}: database unavailable, showing the Git files"
            return fallback
        # A project known here but never synced is read from its files, never shown as another.
        if project in known and (not d.get("available") or d.get("project") != project):
            return _from_files(Path(known[project]))
        return d
    return _from_files(Path(known[project]) if project in known else None)


def _repository_name(root) -> str:
    """The repository's own name: its origin remote's last segment when it has one (a mounted
    checkout's directory name says nothing), else the directory name. Read from .git/config, so it
    needs no git binary; never returns the remote's URL."""
    import configparser
    from pathlib import Path
    cfg = Path(root) / ".git" / "config"
    url = ""
    if cfg.is_file():
        cp = configparser.ConfigParser(strict=False, interpolation=None)
        try:
            cp.read(cfg, encoding="utf-8")
            url = cp.get('remote "origin"', "url", fallback="").strip()
        except configparser.Error:
            url = ""
    name = url.rstrip("/").rsplit("/", 1)[-1].rsplit(":", 1)[-1].removesuffix(".git") if url else ""
    return name or Path(root).name


def _from_files(path=None) -> dict[str, Any]:
    from .registry import category_row, entry_row, load_project
    p = load_project(path)
    if p.file is None:
        return {"available": False, "store": "files", "hint": " ".join(p.problems)}
    return {"available": True, "store": "files", "project": p.project, "projects": [p.project], "systems": [p.system], "profile": p.profile, "scope": p.scope, "agents": p.agents, "programs": p.programs, "formations": p.formations, "risk_registries": p.risk_registries,
            "repository": _repository_name(p.root), "context_parts": p.context_parts,
            "failure_modes": [entry_row(m) for m in p.modes],
            "knowledge": [entry_row(m) for m in p.knowledge],
            "exclusions": p.exclusions, "packs": p.packs, "standing_packs": p.standing_packs,
            "categories": [category_row(c) for c in p.categories],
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
            cfg = yaml_io.safe_load(f.read_text(encoding="utf-8")) or {}
            # Read a pack entry as the loader does (registry.py, the packs list): path or name.
            adopted = [str(x.get("path") or x.get("name") or "") if isinstance(x, dict) else str(x) for x in cfg.get("packs") or []]
        except Exception:  # noqa: BLE001 -- the registry page reports a broken project file
            adopted = []
    return {"installed": available_packs(), "adopted": adopted}
