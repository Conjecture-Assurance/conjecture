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
    """The workspace directories (their access is ``workspaces.access_of``)."""
    from .workspaces import workspaces
    return [w.root for w in workspaces()[0]]


def _target(directory: str) -> tuple[Optional[Path], list[str]]:
    """The repository the caller selected, or why it cannot be used."""
    if not str(directory or "").strip():
        return None, ["select a repository"]
    from .workspaces import where_is
    problems = where_is(directory)
    if problems:
        return None, problems
    target = Path(directory).expanduser().resolve()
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


def pending_project_files(directory: str) -> dict[str, Any]:
    """The project files a coding agent proposed for ``directory`` before it had one, newest first.
    An agent files its first proposal in the repository's own ``.conjecture/proposals`` folder; this is
    how a person finds it, to initialize the project from it."""
    target, problems = _target(directory)
    if target is None:
        return {"ok": False, "problems": problems, "items": []}
    from . import proposal_store
    items = []
    for r in reversed(proposal_store.items(target, "proposed")):
        if r.get("kind") == "project_file":
            items.append({k: r.get(k) for k in ("id", "author", "proposed_at", "rationale", "evidence")}
                         | {"content": str((r.get("payload") or {}).get("content") or "")})
    return {"ok": True, "repository": str(target), "items": items}


def _proposal_file(target: Path, proposal: str) -> tuple[Optional[Path], Optional[dict[str, Any]], str]:
    """The proposed project file ``proposal`` for the repository ``target``: (its proposal folder,
    its record, why not)."""
    from . import proposal_store
    if not re.fullmatch(r"prop_[A-Za-z0-9_]+", proposal or ""):
        return None, None, "bad proposal id"
    f = target / ".conjecture" / "proposals"
    r = proposal_store.get(target, proposal)
    if r is None:
        return None, None, f"no proposal {proposal!r} in this repository"
    if r.get("kind") != "project_file":
        return None, None, f"{proposal} is not a project file proposal"
    if r.get("status") != "proposed":
        return None, None, f"{proposal} is {r.get('status')}, not waiting for a decision"
    return f, r, ""


def _plan_from_proposal(target: Path, proposal: str) -> dict[str, Any]:
    """Initializing from an agent's proposed project file: exactly its content, validated in place
    (every path it names resolved against the repository), and nothing else written."""
    f, r, why = _proposal_file(target, proposal)
    if f is None:
        return {"ok": False, "repository": str(target), "problems": [why]}
    content = str((r.get("payload") or {}).get("content") or "")
    if not content.strip():
        return {"ok": False, "repository": str(target), "problems": [f"{proposal} holds no content"]}
    p = load_project(target / PROJECT_FILE, text=content)
    problems = list(p.problems)
    if not _SLUG.match(p.project or ""):
        problems.append(f"project {p.project!r}: lowercase letters, digits, - and _, up to 64 characters")
    files = {PROJECT_FILE: content}
    digest = hashlib.sha256(json.dumps({"repository": str(target), "proposal": proposal, "files": files},
                                       sort_keys=True).encode()).hexdigest()
    return {"ok": not problems, "repository": str(target), "project": p.project, "system": p.system,
            "proposal": {k: r.get(k) for k in ("id", "author", "proposed_at", "rationale", "evidence")},
            "files": [{"path": PROJECT_FILE, "content": content}], "kept": [], "problems": problems, "digest": digest}


def plan_init(directory: str, project: str = "", system: str = "",
              scope: Optional[dict[str, Any]] = None,
              capabilities: Optional[dict[str, Any]] = None, proposal: str = "") -> dict[str, Any]:
    """What initializing ``directory`` would write, and the digest that authorizes it. Writes nothing.
    With ``proposal``, the file is the one a coding agent proposed, not the starter. Each file is
    checked against the workspace (``workspaces.check_write``): a readable or protected workspace,
    a link or a read-only filesystem is said here, before anything is authorized."""
    from .workspaces import check_write
    plan = _plan_init(directory, project, system, scope, capabilities, proposal)
    refused = [why for f in plan.get("files") or [] for _, why in [check_write(plan["repository"], f["path"])] if why]
    if refused:
        plan = {**plan, "ok": False, "problems": list(plan.get("problems") or []) + refused, "writable": False}
    return plan


def _plan_init(directory: str, project: str, system: str, scope: Optional[dict[str, Any]],
               capabilities: Optional[dict[str, Any]], proposal: str) -> dict[str, Any]:
    target, problems = _target(directory)
    if target is None:
        return {"ok": False, "problems": problems}
    existing, why = project_file_in(target)
    if existing is not None or why:
        out = {"ok": False, "existing": True, "repository": str(target),
               "problems": [why or f"{existing} already exists: register the existing project instead"]}
        if existing is not None:
            # Changes to a project that exists are reviewed in the inbox; say so here, where people look.
            try:
                from .agent_api import op_list_proposals
                from .registry import load_project
                n = op_list_proposals(status="proposed", project=str(existing))["count"]
                if n:
                    out["waiting"] = {"project": load_project(Path(existing)).project, "count": n}
            except Exception:  # a pointer, never a reason the preview fails
                pass
        return out
    if proposal:
        return _plan_from_proposal(target, proposal)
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
    # A project file an agent already proposed for this repository is offered in place of the starter.
    pending = [{k: x[k] for k in ("id", "author", "proposed_at")} for x in pending_project_files(str(target))["items"]]
    return {"ok": not problems, "repository": str(target), "project": project, "system": system,
            "files": [{"path": rel, "content": text} for rel, text in files.items()], "kept": kept,
            "problems": problems, "digest": digest, "pending_proposals": pending}


def _register(s, project: str, file: Path) -> None:
    """Mark ``project`` as one this console knows, governed by ``file``. Its row is found by name, or
    created; it takes the file's repository as its root unless another project's row holds it."""
    from sqlalchemy import select

    from .proposal_store import _now
    from .store.models import Project as Row
    row = s.scalar(select(Row).where(Row.slug == project))
    if row is None:
        row = Row(slug=project, name=project, root=None, created_at=_now())
        s.add(row)
    row.project_file = str(file)
    if row.root is None:
        try:
            root = str(load_project(Path(file)).root.resolve())
        except Exception:  # an unreadable file still registers; its root is learnt when it is read
            root = None
        if root and s.scalar(select(Row.id).where(Row.root == root, Row.slug != project)) is None:
            row.root = root
    s.flush()


def _remember(project: str, file: Path) -> None:
    """The projects this console knows, by slug: where each one's conjecture.yaml lives. Kept in the
    installation's database (``projects.project_file``)."""
    from .store.db import operational
    _ensure_known_imported()
    with operational() as s, s.begin():
        _register(s, project, file)


def known_projects() -> dict[str, str]:
    """Each project this console registered, by name, and the conjecture.yaml that governs it."""
    from sqlalchemy import select

    from .store.db import operational
    from .store.models import Project as Row
    _ensure_known_imported()
    with operational() as s:
        return dict(s.execute(select(Row.slug, Row.project_file).where(Row.project_file.is_not(None))
                              .order_by(Row.slug)).all())


_known_imported: set[str] = set()


def _ensure_known_imported() -> None:
    from .ledger import _dir
    key = str(_dir())
    if key not in _known_imported:
        _known_imported.add(key)
        if (_dir() / KNOWN_PROJECTS).is_file():
            import_known_file()


def import_known_file() -> dict[str, Any]:
    """Import the project list written before the database (``.conjecture/projects.json``) in one
    transaction. Repeatable: a project the database already registers keeps its entry. The file is
    not touched."""
    from sqlalchemy import select

    from .ledger import _dir
    from .store.db import operational
    from .store.models import Project as Row
    f = _dir() / KNOWN_PROJECTS
    out: dict[str, Any] = {"found": 0, "imported": 0, "unreadable": [], "files_kept": True}
    try:
        known = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    except (OSError, ValueError):
        out["unreadable"].append(str(f))
        return out
    if not isinstance(known, dict):
        out["unreadable"].append(str(f))
        return out
    with operational() as s, s.begin():
        for slug, path in sorted(known.items()):
            if not (isinstance(slug, str) and _SLUG.match(slug) and isinstance(path, str)):
                continue
            out["found"] += 1
            if s.scalar(select(Row.project_file).where(Row.slug == slug)) is None:
                _register(s, slug, Path(path))
                out["imported"] += 1
    return out


def _audit(operation: str, args: dict[str, Any], ok: bool, started: float, door: str) -> None:
    from .ledger import record_operation
    record_operation(operation, args, ok, int((time.monotonic() - started) * 1000), door=door)


def initialize(directory: str, digest: str, project: str = "", system: str = "",
               scope: Optional[dict[str, Any]] = None, capabilities: Optional[dict[str, Any]] = None,
               *, door: str, proposal: str = "", decided_by: str = "") -> dict[str, Any]:
    """Write the previewed files, only if ``digest`` is the preview's. Never overwrites; never commits.
    From a proposal, the person who authorizes is named, and the proposal is recorded as accepted by
    them and applied: an agent's project file never takes effect without a named decision."""
    started = time.monotonic()
    if proposal and not str(decided_by or "").strip():
        return {"ok": False, "problems": ["name the person who accepts the proposed project file"]}
    plan = plan_init(directory, project, system, scope, capabilities, proposal=proposal)
    if not plan["ok"]:
        _audit("project_initialize", {"repository": plan.get("repository") or directory, "refused": plan["problems"]}, False, started, door)
        return plan
    if not digest or digest != plan["digest"]:
        out = {**plan, "ok": False, "problems": ["the files changed since the preview, or none was authorized: preview again"]}
        _audit("project_initialize", {"repository": plan["repository"], "refused": out["problems"]}, False, started, door)
        return out
    target = Path(plan["repository"])
    written = []
    from .workspaces import write_new
    for f in plan["files"]:
        write_new(target, f["path"], f["content"])  # checked again at the write; never overwrites
        written.append(f["path"])
    if proposal:
        pf, rec, _ = _proposal_file(target, proposal)
        if pf is not None and rec is not None:
            from . import proposal_store
            from .agent_api import mark_superseded
            who = str(decided_by).strip()
            v = proposal_store.transition(target, proposal, "accepted", "accepted", by=who, expected_version=rec["version"],
                                          note="accepted by initializing the project from it")["version"]
            proposal_store.transition(target, proposal, "applied", "applied", by=who, expected_version=v,
                                      detail={"file": PROJECT_FILE})
            mark_superseded(pf, rec, who)
    _remember(plan["project"], target / PROJECT_FILE)
    _audit("project_initialize", {"repository": str(target), "project": plan["project"], "written": written,
                                  "digest": plan["digest"], **({"proposal": proposal, "decided_by": decided_by} if proposal else {})},
           True, started, door)
    return {"ok": True, "repository": str(target), "project": plan["project"], "written": written, "kept": plan["kept"],
            "note": "Nothing was committed: review the files and commit them yourself."}


def plan_register(directory: str) -> dict[str, Any]:
    """An existing project, validated as every reader loads it. Writes nothing."""
    target, problems = _target(directory)
    if target is None:
        return {"ok": False, "problems": problems}
    f, why = project_file_in(target)
    if f is None:
        pending = [{k: x[k] for k in ("id", "author", "proposed_at")} for x in pending_project_files(str(target))["items"]] if not why else []
        return {"ok": False, "repository": str(target), "missing": not why, "pending_proposals": pending,
                "problems": [why or (f"{target / PROJECT_FILE} does not exist yet; a project file was proposed for it: "
                                     "review the proposal to accept it" if pending else
                                     f"{target / PROJECT_FILE} does not exist: initialize a new project instead")]}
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
    if not problems:
        from sqlalchemy import select

        from .store.db import operational
        from .store.models import Project as Row
        with operational() as s:
            if s.scalar(select(Row.id).where(Row.slug == to)) is not None:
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
    from .workspaces import check_write
    if check_write(f.parent, f.name)[1]:
        out = {**plan, "ok": False, "problems": [check_write(f.parent, f.name)[1]]}
        _audit("project_rename", {"project": project, "to": to, "refused": out["problems"]}, False, started, door)
        return out
    f.write_text(_PROJECT_LINE.sub(f"project: {plan['to']}", f.read_text(encoding="utf-8"), count=1), encoding="utf-8")
    from sqlalchemy import select

    from .store.db import operational
    from .store.models import Project as Row
    _ensure_known_imported()
    with operational() as s, s.begin():
        row = s.scalar(select(Row).where(Row.slug == plan["project"]))
        renamed_row = row is not None
        if row is not None:
            row.slug = row.name = plan["to"]
            s.flush()
        _register(s, plan["to"], f)
    _audit("project_rename", {"project": plan["project"], "to": plan["to"], "file": str(f), "digest": digest}, True, started, door)
    return {"ok": True, "project": plan["to"], "was": plan["project"], "file": str(f), "database_row": renamed_row,
            "note": "conjecture.yaml changed: review it and commit it yourself."}


def _project_rows(s, project_id: int) -> dict[str, int]:
    """How many rows each table holds for the project: everything a delete removes with it."""
    from sqlalchemy import func, select

    out: dict[str, int] = {}
    for table, where in _owned(project_id):
        n = s.scalar(select(func.count()).select_from(table).where(where)) or 0
        if n:
            out[table.name] = int(n)
    return out


def _owned(project_id: int) -> list[tuple[Any, Any]]:
    """Each table holding rows of the project, with the condition that selects them, children first:
    a table with a ``project_id``, and a table that hangs from one by a cascading foreign key
    (``proposal_events`` from ``proposals``)."""
    from sqlalchemy import select

    from .store.models import Base
    out: list[tuple[Any, Any]] = []
    for table in reversed(Base.metadata.sorted_tables):
        if "project_id" in table.c:
            out.append((table, table.c.project_id == project_id))
            continue
        for col in table.c:
            for fk in col.foreign_keys:
                parent = fk.column.table
                if fk.ondelete == "CASCADE" and "project_id" in parent.c:
                    out.append((table, col.in_(select(fk.column).where(parent.c.project_id == project_id))))
    return out


def plan_delete(project: str) -> dict[str, Any]:
    """What deleting a project would remove, and the digest that authorizes it. Removes nothing.

    A delete removes the project's database row and every row that hangs from it (campaigns,
    proposals, runs, verdicts, decisions, ...), and forgets the project in this console. Its
    conjecture.yaml and the rest of its repository are Git's and are left as they are; registering
    that file again brings the project back, empty."""
    from sqlalchemy import select

    from .store.db import operational
    from .store.models import Project as Row
    project = (project or "").strip()
    problems: list[str] = []
    home = load_project()
    if home.file is not None and home.project == project:
        problems.append(f"{project!r} is the console's own project and cannot be deleted here")
    with operational() as s:
        row = s.scalar(select(Row).where(Row.slug == project))
        if row is None:
            return {"ok": False, "project": project, "problems": [f"{project!r} is not a project in this console's database"]}
        rows = _project_rows(s, row.id)
        file = row.project_file
    digest = hashlib.sha256(json.dumps({"delete": project, "rows": rows}, sort_keys=True).encode()).hexdigest()
    changes = [f"database: the project {project!r} and its rows" + (": " + ", ".join(f"{n} {t}" for t, n in sorted(rows.items())) if rows else " (it holds none)"),
               f"known projects: {project} is forgotten"]
    if file:
        changes.append(f"kept: {file} (the repository's file is not touched)")
    return {"ok": not problems, "project": project, "file": file, "rows": rows, "problems": problems,
            "digest": digest, "changes": changes}


def _forget_in_known_file(project: str) -> None:
    """Drop ``project`` from the pre-database project list, so a restart does not import it again."""
    from .ledger import _dir
    f = _dir() / KNOWN_PROJECTS
    try:
        known = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None
    except (OSError, ValueError):
        return
    if isinstance(known, dict) and project in known:
        del known[project]
        f.write_text(json.dumps(known, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def delete(project: str, digest: str, *, door: str) -> dict[str, Any]:
    """Delete a project and everything recorded for it: only with the preview's digest. Irreversible."""
    from sqlalchemy import delete as sql_delete
    from sqlalchemy import select

    from .store.db import operational
    from .store.models import Project as Row
    started = time.monotonic()
    plan = plan_delete(project)
    if not plan["ok"] or not digest or digest != plan["digest"]:
        out = plan if not plan["ok"] else {**plan, "ok": False, "problems": ["the project changed since the preview, or none was authorized: preview again"]}
        _audit("project_delete", {"project": project, "refused": out["problems"]}, False, started, door)
        return out
    _ensure_known_imported()
    with operational() as s, s.begin():
        row_id = s.scalar(select(Row.id).where(Row.slug == plan["project"]))
        for table, where in _owned(row_id):  # explicit, so a database without ON DELETE CASCADE removes them too
            s.execute(sql_delete(table).where(where))
        s.execute(sql_delete(Row).where(Row.id == row_id))
    _forget_in_known_file(plan["project"])
    _audit("project_delete", {"project": plan["project"], "rows": plan["rows"], "digest": digest}, True, started, door)
    return {"ok": True, "project": plan["project"], "rows": plan["rows"], "file": plan["file"],
            "note": "Deleted. Its conjecture.yaml, if any, is still in its repository: remove it there if the project is gone for good."}
