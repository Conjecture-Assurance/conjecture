"""Workspaces: the repositories Conjecture may read or write, and how much. Deployment-independent.

Every operation that writes into a repository (initializing a project, applying an accepted proposal,
installing skills, accepting a journey) asks this module first, whether it runs natively, in a
container or in CI. Filesystem permission is necessary but never sufficient: a writable mount, or a
home directory, is not authorization to change a repository.

A workspace is a directory and its access, declared once in ``CONJECTURE_WORKSPACE_ROOTS``: entries
separated by ``os.pathsep``, each ``PATH`` or ``PATH=ACCESS``. ``ACCESS`` is

- ``writable``: projects may be initialized here and accepted changes written;
- ``readable``: projects may be registered and read; nothing is written into the repository;
- ``protected``: nothing is written, whatever else is declared around it.

An entry without an access is ``writable`` (what a root meant before access was declared). With
nothing declared, the user's home directory is the one workspace, writable: the native install.
The most specific entry containing a path decides its access.

The code this process runs is always protected, wherever it is reached from: a development checkout
of Conjecture may be a workspace while the console runs from it, so the package directory is
recognised by identity (the same directory on disk), not by its path.

A write target is refused when it is not relative, climbs out with ``..``, passes through a symbolic
link, resolves outside its repository, lies in ``.git``, or lies in a workspace that is not writable.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

ACCESS = ("writable", "readable", "protected")
ENV = "CONJECTURE_WORKSPACE_ROOTS"


@dataclass(frozen=True)
class Workspace:
    root: Path
    access: str


def runtime_dir() -> Path:
    """The package this process runs: never written to."""
    return Path(__file__).resolve().parent


def workspaces() -> tuple[list[Workspace], list[str]]:
    """The declared workspaces, and any problem with the declaration (an unknown access is refused
    for that entry, not guessed)."""
    raw = os.environ.get(ENV)
    parts = [p for p in (raw.split(os.pathsep) if raw else [str(Path.home())]) if p.strip()]
    out, problems = [], []
    for p in parts:
        path, _, access = p.partition("=")
        access = (access or "writable").strip().lower()
        if access not in ACCESS:
            problems.append(f"{ENV}: {p!r}: access must be one of {', '.join(ACCESS)}")
            continue
        out.append(Workspace(Path(path.strip()).expanduser().resolve(), access))
    return out, problems


def _same_dir(a: Path, b: Path) -> bool:
    try:
        return a.exists() and b.exists() and os.path.samefile(a, b)
    except OSError:
        return False


def _in_runtime(p: Path) -> bool:
    rt = runtime_dir()
    return any(_same_dir(anc, rt) for anc in (p, *p.parents))


def access_of(path: str | Path) -> tuple[Optional[str], Optional[Workspace], str]:
    """How much may be done at ``path``: ``(access, workspace, reason)``. ``access`` is None when the
    path is in no workspace."""
    p = Path(path).expanduser().resolve()
    if _in_runtime(p):
        return "protected", None, "it is the code this Conjecture runs"
    found = [w for w in workspaces()[0] if p == w.root or w.root in p.parents]
    if not found:
        return None, None, "it is in no workspace"
    w = max(found, key=lambda x: len(x.root.parts))
    reason = {"writable": "", "readable": "its workspace is readable: Conjecture reads it and writes nothing into it",
              "protected": "its workspace is protected"}[w.access]
    return w.access, w, reason


def describe() -> list[dict]:
    """The workspaces as a person sees them: path, access, and whether this process can reach it."""
    ws, problems = workspaces()
    rows = [{"path": str(w.root), "access": w.access, "present": w.root.is_dir(),
             "filesystem_writable": w.root.is_dir() and os.access(w.root, os.W_OK)} for w in ws]
    return rows + [{"problem": p} for p in problems]


def summary() -> str:
    ws = workspaces()[0]
    return ", ".join(f"{w.root} ({w.access})" for w in ws) or "none"


def where_is(directory: str) -> list[str]:
    """Why ``directory`` cannot be used as a repository here, said so a person can act on it."""
    p = Path(directory).expanduser()
    if not p.is_absolute():
        return [f"{directory}: give the repository's full path"]
    p = p.resolve()
    access, _, reason = access_of(p)
    if access is None:
        msg = f"{p} is not in a workspace this Conjecture may use. Workspaces: {summary()}."
        if Path("/.dockerenv").exists():
            msg += (" This console runs in a container: a repository is reachable only where the container"
                    " mounts it, and is declared in " + ENV + ".")
        else:
            msg += f" Add it to {ENV} to allow it."
        return [msg]
    if not p.is_dir():
        hint = " (this console runs in a container, so the repository must be mounted into it)" if Path("/.dockerenv").exists() else ""
        return [f"{p} is in the workspace but is not a directory this Conjecture can see{hint}"]
    return []


def check_write(repo: str | Path, rel: str) -> tuple[Optional[Path], Optional[str]]:
    """The file ``rel`` in repository ``repo`` if it may be written, else why not. Writes nothing."""
    root = Path(repo).expanduser()
    if not root.is_absolute():
        return None, f"{repo}: not a full path"
    root = root.resolve()
    r = Path(rel)
    if r.is_absolute() or not r.parts or ".." in r.parts:
        return None, f"{rel}: a write must name a path inside the repository"
    if ".git" in r.parts:
        return None, f"{rel}: Conjecture never writes into .git"
    cur = root
    for part in r.parts:
        cur = cur / part
        if cur.is_symlink():
            return None, f"{rel}: passes through a symbolic link ({cur.relative_to(root)}); Conjecture does not write through links"
    target = (root / r).resolve()
    if root not in target.parents:
        return None, f"{rel}: resolves outside the repository"
    access, _, reason = access_of(target)
    if access != "writable":
        return None, f"{rel}: not written, because {reason or 'it is in no workspace'}"
    probe = next((a for a in (target.parent, *target.parent.parents) if a.exists()), None)
    if probe is None or not os.access(probe, os.W_OK):
        return None, (f"{rel}: the workspace allows it, but the filesystem refuses writes at {probe}"
                      + (" (a read-only container mount)" if Path("/.dockerenv").exists() else ""))
    return target, None


def write_new(repo: str | Path, rel: str, content: str) -> Path:
    """Create ``rel`` (never overwrite) after ``check_write``. Raises on refusal."""
    target, why = check_write(repo, rel)
    if target is None:
        raise PermissionError(why)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf-8") as fh:  # "x": fails rather than overwrite, even in a race
        fh.write(content)
    return target


def write_replace(repo: str | Path, rel: str, content: str) -> Path:
    """Create or replace ``rel`` after ``check_write``. Raises on refusal."""
    target, why = check_write(repo, rel)
    if target is None:
        raise PermissionError(why)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".conjecture-tmp")
    tmp.write_text(content, encoding="utf-8")
    os.replace(tmp, target)
    return target
