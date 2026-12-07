"""Initialize a new project, or register an existing one: one service for the console and the CLI.

Both doors call the same functions with the same validation and the same filesystem protections:

- **The user selects the repository.** The target is a directory the caller names; nothing is
  discovered and written on its own.
- **Inside the workspace.** The target must resolve inside one of the workspace roots
  (``CONJECTURE_WORKSPACE_ROOTS``, separated by ``os.pathsep``; by default the user's home
  directory). Symlinks are resolved first, so a link cannot lead a write outside.
- **In a repository.** The target, or a folder above it, holds a ``.git`` entry: a project may be
  a whole repository or one package of a monorepo.
- **Preview, then authorize.** ``plan_init`` renders every file it would write and a digest of
  them; ``initialize`` writes only when it is handed that digest and the plan it recomputes still
  has it. What is written is exactly what was previewed.
- **Never overwrite.** A repository that already has ``conjecture.yaml`` is registered, not
  initialized. A starter file that already exists is kept and the preview says so.
- **Schema-validated before writing.** The rendered ``conjecture.yaml`` is loaded the way every
  reader loads it, in a scratch copy, and any problem refuses the write.
- **Audited.** Each initialization and registration is recorded as an operation, with the door it
  came through. Nothing is committed or pushed: the files are left for a person to review in Git.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import time
from pathlib import Path
from typing import Any, Optional

import yaml

from .registry import PROJECT_FILE, _STARTER_REGISTRY, _system_scope, load_project, project_file_in

REGISTRY_FILE = "assurance/failure-modes.yaml"
STACK_FILE = "assurance/stack.cdx.json"
_SLUG = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
KNOWN_PROJECTS = "projects.json"


def workspace_roots() -> list[Path]:
    raw = os.environ.get("CONJECTURE_WORKSPACE_ROOTS")
    parts = [p for p in (raw.split(os.pathsep) if raw else [str(Path.home())]) if p.strip()]
    return [Path(p).expanduser().resolve() for p in parts]


def _target(directory: str) -> tuple[Optional[Path], list[str]]:
    """The repository the caller selected, or why it cannot be used."""
    if not str(directory or "").strip():
        return None, ["select a repository"]
    target = Path(directory).expanduser().resolve()
    roots = workspace_roots()
    if not any(target == r or r in target.parents for r in roots):
        return None, [f"{target} is outside the workspace roots ({', '.join(map(str, roots))}); "
                      "set CONJECTURE_WORKSPACE_ROOTS to allow it"]
    if not target.is_dir():
        return None, [f"{target} is not a directory"]
    # A project may sit at a repository's root or in a folder of it (a package in a monorepo).
    if not any((d / ".git").exists() for d in (target, *target.parents)):
        return None, [f"{target} is not in a repository (no .git here or above it)"]
    if ".git" in target.parts:
        return None, [f"{target} is inside a repository's .git directory"]
    return target, []


def _profile(capabilities: Optional[dict[str, Any]]) -> tuple[dict[str, bool], list[str]]:
    """The capabilities the person answered. Only true or false is written; an unanswered one is left
    out, so applicability stays undetermined rather than guessed."""
    from .registry import taxonomy
    known, out, problems = taxonomy()["capabilities"], {}, []
    for k, v in (capabilities or {}).items():
        if k not in known:
            problems.append(f"profile.capabilities: {k!r} is not a capability in the taxonomy")
        elif isinstance(v, bool):
            out[k] = v
        elif v not in (None, ""):
            problems.append(f"profile.capabilities.{k}: true, false or unanswered")
    return out, problems


def _render(project: str, system: str, scope: Optional[dict[str, Any]],
            capabilities: Optional[dict[str, bool]] = None, stack: Optional[dict[str, Any]] = None) -> str:
    doc: dict[str, Any] = {"project": project, "system": system, "packs": [],
                           "registries": [{"path": REGISTRY_FILE}],
                           "categories": {"domains": [{"key": k, "label": k.title()} for k in
                                                      ("cognition", "knowledge", "operations", "governance")],
                                          "families": []},
                           "engineering_context": []}
    if stack:
        doc["stack"] = stack
    if capabilities:
        doc["profile"] = {"capabilities": capabilities}
    if scope:
        sc = {k: v for k, v in scope.items() if v}
        if sc:
            doc["scope"] = sc
    head = ("# Conjecture project file. Git owns this; `conjecture registry sync` applies it to the database.\n"
            "# Created by Conjecture's project initialization; review it and commit it yourself.\n")
    return head + yaml.safe_dump(doc, sort_keys=False, allow_unicode=True)


def _validate(target: Path, files: dict[str, str], scope: Optional[dict[str, Any]]) -> list[str]:
    """Load the rendered project the way every reader loads it, in a scratch copy of the files."""
    with tempfile.TemporaryDirectory(prefix="conjecture-init-") as tmp:
        for rel, text in files.items():
            f = Path(tmp) / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text, encoding="utf-8")
        if REGISTRY_FILE not in files:  # an existing registry is validated as it is
            src = target / REGISTRY_FILE
            (Path(tmp) / REGISTRY_FILE).parent.mkdir(parents=True, exist_ok=True)
            (Path(tmp) / REGISTRY_FILE).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
        cfg = yaml.safe_load(files[PROJECT_FILE])
        cfg.pop("scope", None)  # scope paths are checked against the real repository below
        (Path(tmp) / PROJECT_FILE).write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
        problems = list(load_project(Path(tmp) / PROJECT_FILE).problems)
    if scope is not None:
        _system_scope(scope, target, problems)
    return problems


def plan_init(directory: str, project: str = "", system: str = "",
              scope: Optional[dict[str, Any]] = None,
              capabilities: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """What initializing ``directory`` would write, and the digest that authorizes it. Writes nothing."""
    target, problems = _target(directory)
    if target is None:
        return {"ok": False, "problems": problems}
    existing, why = project_file_in(target)
    if existing is not None or why:
        return {"ok": False, "existing": True, "repository": str(target),
                "problems": [why or f"{existing} already exists: register the existing project instead"]}
    project = (project or target.name).strip().lower()
    system = (system or project).strip()
    if not _SLUG.match(project):
        problems.append(f"project {project!r}: lowercase letters, digits, - and _, up to 64 characters")
    if not system:
        problems.append("system: a name is required")
    if scope and scope.get("surfaces"):
        # A surface named at initialization cites nothing yet; the file says so rather than leave it silent.
        scope = {**scope, "surfaces": [
            {**s, "unknowns": ["the paths that implement it are not stated yet"]}
            if isinstance(s, dict) and not (s.get("paths") or s.get("evidence") or s.get("unknowns")) else s
            for s in scope["surfaces"]]}
    caps, cap_problems = _profile(capabilities)
    problems += cap_problems
    # The stack, read from the repository's own manifests, so the project starts with its inventory.
    # The digest covers the stack by its serial number (its content without the time it was written).
    from . import stack as _stack
    exclude = [str(e) for e in ((scope or {}).get("exclude") or [])]
    bom = _stack.scan(target, system, exclude) if _stack.manifests(target, exclude) and not (target / STACK_FILE).exists() else None
    stack_cfg = {"path": STACK_FILE, **({"exclude": exclude} if exclude else {})} if bom else None
    files = {PROJECT_FILE: _render(project, system, scope, caps, stack_cfg)}
    if bom:
        files[STACK_FILE] = json.dumps(bom, indent=2) + "\n"
    kept = []
    if (target / REGISTRY_FILE).exists():
        kept.append(REGISTRY_FILE)
    else:
        files[REGISTRY_FILE] = _STARTER_REGISTRY
    for rel in files:  # a write that a symlink would carry outside the repository is refused
        dest = (target / rel).resolve()
        if target not in dest.parents:
            problems.append(f"{rel}: resolves outside the repository")
    if not problems:
        problems = _validate(target, files, scope)
    signed = {**files, **({STACK_FILE: bom["serialNumber"]} if bom else {})}
    digest = hashlib.sha256(json.dumps({"repository": str(target), "files": signed}, sort_keys=True).encode()).hexdigest()
    return {"ok": not problems, "repository": str(target), "project": project, "system": system,
            "files": [{"path": rel, "content": text} for rel, text in files.items()], "kept": kept,
            "problems": problems, "digest": digest}


def _remember(project: str, file: Path) -> None:
    """The projects this console knows, by slug: where each one's conjecture.yaml lives."""
    from .ledger import _dir
    f = _dir() / KNOWN_PROJECTS
    known = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    known[project] = str(file)
    f.write_text(json.dumps(known, indent=2, sort_keys=True), encoding="utf-8")


def known_projects() -> dict[str, str]:
    from .ledger import _dir
    f = _dir() / KNOWN_PROJECTS
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    except (OSError, ValueError):
        return {}


def _audit(operation: str, args: dict[str, Any], ok: bool, started: float, door: str) -> None:
    from .ledger import record_operation
    record_operation(operation, args, ok, int((time.monotonic() - started) * 1000), door=door)


def initialize(directory: str, digest: str, project: str = "", system: str = "",
               scope: Optional[dict[str, Any]] = None, capabilities: Optional[dict[str, Any]] = None,
               *, door: str) -> dict[str, Any]:
    """Write the previewed files, only if ``digest`` is the preview's. Never overwrites; never commits."""
    started = time.monotonic()
    plan = plan_init(directory, project, system, scope, capabilities)
    if not plan["ok"]:
        _audit("project_initialize", {"repository": plan.get("repository") or directory, "refused": plan["problems"]}, False, started, door)
        return plan
    if not digest or digest != plan["digest"]:
        out = {**plan, "ok": False, "problems": ["the files changed since the preview, or none was authorized: preview again"]}
        _audit("project_initialize", {"repository": plan["repository"], "refused": out["problems"]}, False, started, door)
        return out
    target = Path(plan["repository"])
    written = []
    for f in plan["files"]:
        dest = target / f["path"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("x", encoding="utf-8") as fh:  # "x": fails rather than overwrite, even in a race
            fh.write(f["content"])
        written.append(f["path"])
    _remember(plan["project"], target / PROJECT_FILE)
    _audit("project_initialize", {"repository": str(target), "project": plan["project"], "written": written,
                                  "digest": plan["digest"]}, True, started, door)
    return {"ok": True, "repository": str(target), "project": plan["project"], "written": written, "kept": plan["kept"],
            "note": "Nothing was committed: review the files and commit them yourself."}


def plan_register(directory: str) -> dict[str, Any]:
    """An existing project, validated as every reader loads it. Writes nothing."""
    target, problems = _target(directory)
    if target is None:
        return {"ok": False, "problems": problems}
    f, why = project_file_in(target)
    if f is None:
        return {"ok": False, "repository": str(target), "missing": not why,
                "problems": [why or f"{target / PROJECT_FILE} does not exist: initialize a new project instead"]}
    p = load_project(f)
    digest = hashlib.sha256(f.read_bytes()).hexdigest()
    return {"ok": not p.problems, "repository": str(target), "project": p.project, "system": p.system,
            "summary": p.summary(), "scope": p.scope, "problems": p.problems, "digest": digest,
            "files": [{"path": str(f.relative_to(target)), "content": f.read_text(encoding="utf-8")}]}


def register(directory: str, digest: str, *, door: str) -> dict[str, Any]:
    """Make an existing project known to this console (and, with a database, sync it). Writes nothing
    into the repository."""
    started = time.monotonic()
    plan = plan_register(directory)
    if not plan["ok"] or not digest or digest != plan["digest"]:
        out = plan if not plan["ok"] else {**plan, "ok": False, "problems": ["conjecture.yaml changed since the preview, or none was authorized: preview again"]}
        _audit("project_register", {"repository": plan.get("repository") or directory, "refused": out["problems"]}, False, started, door)
        return out
    f = project_file_in(Path(plan["repository"]))[0]
    synced = None
    from .store.db import database_url
    if database_url():
        from .store import session
        from .store.sync import sync_project
        with session() as s:
            synced = sync_project(s, load_project(f))["project"]
    _remember(plan["project"], f)
    _audit("project_register", {"repository": plan["repository"], "project": plan["project"], "digest": digest}, True, started, door)
    return {"ok": True, "repository": plan["repository"], "project": plan["project"], "synced": bool(synced)}


# ── rename ───────────────────────────────────────────────────────────────────────────

_PROJECT_LINE = re.compile(r"^project:[ \t]*(\S.*?)[ \t]*$", re.M)


def _rename_target(project: str) -> tuple[Optional[Path], list[str]]:
    """The conjecture.yaml of a project this console knows, by its current name."""
    known = known_projects()
    if project in known:
        return Path(known[project]), []
    home = load_project()
    if home.file is not None and home.project == project:
        return home.file, []
    return None, [f"{project!r} is not a project this console knows"]


def plan_rename(project: str, to: str) -> dict[str, Any]:
    """What renaming a project would change, and the digest that authorizes it. Writes nothing.

    A name is the project's handle in three places, kept in step: the ``project:`` line of its
    conjecture.yaml, the console's list of known projects, and the database row its verdicts and
    operations hang from (they follow the row, not the name, so nothing is re-keyed)."""
    project, to = (project or "").strip(), (to or "").strip().lower()
    f, problems = _rename_target(project)
    if f is None:
        return {"ok": False, "problems": problems}
    if not _SLUG.match(to):
        problems.append(f"new name {to!r}: lowercase letters, digits, - and _, up to 64 characters")
    if to == project:
        problems.append("the new name is the current name")
    if to in known_projects():
        problems.append(f"{to!r} is already a project this console knows")
    if not os.access(f, os.W_OK):
        problems.append(f"{f} cannot be written from here (a read-only checkout or mount): rename it where "
                        "the repository is writable, with: conjecture registry rename")
    text = f.read_text(encoding="utf-8")
    lines = _PROJECT_LINE.findall(text)
    if len(lines) != 1 or lines[0].strip("'\"") != project:
        problems.append(f"{f}: expected one 'project: {project}' line to change")
    from .store.db import database_url
    if database_url() and not problems:
        from .store import session
        from .store.models import Project as Row
        with session() as s:
            if s.query(Row).filter_by(slug=to).one_or_none() is not None:
                problems.append(f"the database already holds a project named {to!r}")
    new_text = _PROJECT_LINE.sub(f"project: {to}", text, count=1)
    digest = hashlib.sha256(json.dumps({"file": str(f), "from": project, "to": to, "text": new_text}, sort_keys=True).encode()).hexdigest()
    return {"ok": not problems, "project": project, "to": to, "file": str(f), "problems": problems, "digest": digest,
            "changes": [f"{f.name}: project: {project} → project: {to}", f"known projects: {project} → {to}",
                        "database: the project row is renamed; its verdicts and operations follow it"]}


def rename(project: str, to: str, digest: str, *, door: str) -> dict[str, Any]:
    """Rename a project: only with the preview's digest. The file change is left for review in Git."""
    started = time.monotonic()
    plan = plan_rename(project, to)
    if not plan["ok"] or not digest or digest != plan["digest"]:
        out = plan if not plan["ok"] else {**plan, "ok": False, "problems": ["the project changed since the preview, or none was authorized: preview again"]}
        _audit("project_rename", {"project": project, "to": to, "refused": out["problems"]}, False, started, door)
        return out
    f = Path(plan["file"])
    f.write_text(_PROJECT_LINE.sub(f"project: {plan['to']}", f.read_text(encoding="utf-8"), count=1), encoding="utf-8")
    from .store.db import database_url
    renamed_row = False
    if database_url():
        from .store import session
        from .store.models import Project as Row
        with session() as s:
            row = s.query(Row).filter_by(slug=plan["project"]).one_or_none()
            if row is not None:
                row.slug = row.name = plan["to"]
                s.commit()
                renamed_row = True
    from .ledger import _dir
    kf = _dir() / KNOWN_PROJECTS
    known = known_projects()
    known.pop(plan["project"], None)
    known[plan["to"]] = str(f)
    kf.write_text(json.dumps(known, indent=2, sort_keys=True), encoding="utf-8")
    _audit("project_rename", {"project": plan["project"], "to": plan["to"], "file": str(f), "digest": digest}, True, started, door)
    return {"ok": True, "project": plan["to"], "was": plan["project"], "file": str(f), "database_row": renamed_row,
            "note": "conjecture.yaml changed: review it and commit it yourself."}
