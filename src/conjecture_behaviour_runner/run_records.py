"""A project's own records: the test runs it hands the console, and where its campaigns are kept.

The console's own project reads its test evidence from its host's run catalog. Another project the
console assures hands its evidence over itself: its pipeline runs its tests, writes JUnit, and
records the run here (``conjecture evidence record``). The record names every outcome, module by
module, the commit it ran at and what it covered, so each check bound to a test is judged on that
test's own outcome.

Nothing is written into the assured project's tree. A recorded run is kept by the console's
installation: the run in its database (``test_runs``), the JUnit it was read from in its artifact
store (docs/STORAGE.md). Runs recorded as files before the database
(``.conjecture/projects/<project>/test-runs/<stamp>.json``) are imported the first time the
project's runs are read; the files are left in place.

    .conjecture/projects/<project>/campaigns/               its campaigns (see campaigns.py)
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any, Optional

from .evidence import read_junit, run_record_from_junit

_SLUG = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


def records_dir(project: str) -> Path:
    """The folder the console keeps a project's own records in."""
    from .ledger import _dir
    if not _SLUG.match(project or ""):
        raise ValueError(f"{project!r} is not a project name")
    return _dir() / "projects" / project


def _git(root: Path, *args: str) -> Optional[str]:
    try:
        out = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def _project_id(s, project: str) -> int:
    """The project named ``project``, created with no repository yet if the console has not met it;
    the proposal store adopts the row when the project's repository is first seen."""
    from sqlalchemy import select

    from .proposal_store import _now
    from .store.models import Project
    row = s.scalar(select(Project).where(Project.slug == project))
    if row is None:
        row = Project(slug=project, name=project, root=None, created_at=_now())
        s.add(row)
        s.flush()
    return row.id


def record(project: str, junit: Path, *, mode: str, root: Optional[Path] = None,
           commit: Optional[str] = None, correlation: Optional[str] = None, dirty: Optional[bool] = None,
           test_eval: Optional[dict[str, Any]] = None, judge: Any = None) -> tuple[str, dict[str, Any]]:
    """Record one test run from its JUnit file: the run in the installation's database, the JUnit
    file in its artifact store. The commit is the one stated, or the repository's HEAD at ``root``;
    a run made on a tree with uncommitted changes says so. With ``correlation``, the run is the
    evidence returned to that verification request, which must be the project's own and still
    open. The Test & Eval engine also states what it found of the tree (``dirty``) and what it ran and
    for which check (``test_eval``), and gives the outcome per check (``judge``). Returns the run's name
    and its record."""
    from sqlalchemy import select

    from . import artifacts
    from .proposal_store import _now
    from .registry import load_project
    from .store.db import operational
    from .store.models import TestRun
    if not _SLUG.match(project or ""):
        raise ValueError(f"{project!r} is not a project name")
    home = load_project()
    # The engine runs one check's tests for a request; the home project's full runs stay its host's.
    if test_eval is None and home.file is not None and home.project == project:
        raise ValueError(f"{project} is this console's own project, whose test evidence is its host's run catalog. "
                         "Record from the console's folder, or set CONJECTURE_PROJECT to its project file")
    if correlation:
        from . import verification_requests as vr
        err = vr.check_return(correlation, project)
        if not err and test_eval is None and (vr.get(correlation) or {}).get("assignee") == "engine":
            err = f"Request {correlation} is the Test & Eval engine's to answer."
        if err:
            raise ValueError(err)
    root = Path(root or Path.cwd())
    sha = commit or _git(root, "rev-parse", "HEAD")
    status = None if commit or test_eval else _git(root, "status", "--porcelain", "--", ".")
    src = read_junit(Path(junit), commit=sha, commit_label="explicit" if commit else "asserted")
    rec = run_record_from_junit(src, mode=mode, dirty=dirty if status is None else bool(status))
    rec["project"] = project
    if test_eval:
        rec["test_eval"] = test_eval
    if correlation:
        rec["correlation_id"] = correlation
    art = artifacts.put(Path(junit), "junit")
    _ensure_imported(project)
    stamp = re.sub(r"[^0-9T]", "", rec["ran_at"])[:15] or "run"
    with operational() as s, s.begin():
        pid = _project_id(s, project)
        taken = set(s.scalars(select(TestRun.name).where(TestRun.project_id == pid)))
        name, n = f"{rec['mode']}-{stamp}", 1
        while name in taken:
            n += 1
            name = f"{rec['mode']}-{stamp}-{n}"
        s.add(TestRun(project_id=pid, name=name, mode=rec["mode"], ran_at=str(rec.get("ran_at") or ""),
                      recorded_at=_now(), commit=rec.get("commit"), record=rec,
                      artifact_path=art["path"], artifact_sha256=art["sha256"]))
    if correlation:
        from . import verification_requests as vr
        results = []
        if test_eval and judge:
            outcome, detail = judge({**rec, "file": name})
            results = [{"check": test_eval["check"], "outcome": outcome, "detail": detail}]
        vr.return_evidence(correlation, project=project, commit=rec.get("commit"), results=results,
                           provenance={"source": "test_run", "run": name, "mode": rec["mode"],
                                       "recorded_by": "conjecture test-eval" if test_eval else "conjecture evidence record",
                                       "worktree_dirty": rec.get("worktree_dirty"), "junit_sha256": art["sha256"],
                                       "tests_run": rec.get("tests_run"), "failures": rec.get("failures"),
                                       "errors": rec.get("errors")})
    return name, rec


def check_runs(project: str) -> dict[str, list[dict[str, Any]]]:
    """Per check, the runs of its own tests the Test & Eval engine made on committed code. A run on
    uncommitted changes is on record and is not among them: it is no evidence about any commit."""
    out: dict[str, list[dict[str, Any]]] = {}
    for r in runs(project, mode="scoped"):
        about = r.get("test_eval")
        if isinstance(about, dict) and r.get("worktree_dirty") is False and r.get("commit"):
            out.setdefault(str(about.get("check")), []).append(r)
    return out


def runs(project: str, mode: Optional[str] = None) -> list[dict[str, Any]]:
    """The project's recorded runs, newest first. ``file`` is the run's name (kept for readers that
    knew runs as files); ``junit`` references the JUnit it was read from, when it was kept."""
    from sqlalchemy import select

    from .store.db import operational
    from .store.models import Project, TestRun
    if not _SLUG.match(project or ""):
        return []
    _ensure_imported(project)
    with operational() as s:
        q = (select(TestRun).join(Project, Project.id == TestRun.project_id)
             .where(Project.slug == project))
        if mode:
            q = q.where(TestRun.mode == mode)
        out = [{**r.record, "file": r.name,
                "junit": {"path": r.artifact_path, "sha256": r.artifact_sha256} if r.artifact_path else None}
               for r in s.scalars(q).all()]
    return sorted(out, key=lambda r: str(r.get("ran_at")), reverse=True)


def latest_full(project: str) -> Optional[dict[str, Any]]:
    """The newest run that covered the whole suite, or None."""
    return next(iter(runs(project, mode="full")), None)


# ── importing the runs recorded as files before the database ─────────────────────────────────────

_imported: set[str] = set()


def _ensure_imported(project: str) -> None:
    from .ledger import _dir
    key = f"{_dir()}::{project}"
    if key not in _imported:
        _imported.add(key)
        if (records_dir(project) / "test-runs").is_dir():
            import_files(project)


def import_files(project: str) -> dict[str, Any]:
    """Import ``.conjecture/projects/<project>/test-runs/*.json`` in one transaction, each under its
    file's name. Repeatable: a run already held under that name is not added again. The files are
    not touched; they carried no JUnit, so an imported run references none."""
    from sqlalchemy import select

    from .proposal_store import _now
    from .store.db import operational
    from .store.models import TestRun
    d = records_dir(project) / "test-runs"
    out = {"found": 0, "imported": 0, "unreadable": [], "files_kept": True}
    files = sorted(d.glob("*.json")) if d.is_dir() else []
    if not files:
        return out
    with operational() as s, s.begin():
        pid = _project_id(s, project)
        held = set(s.scalars(select(TestRun.name).where(TestRun.project_id == pid)))
        for f in files:
            try:
                r = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                out["unreadable"].append(str(f))
                continue
            if not (isinstance(r, dict) and r.get("format") == "conjecture-test-run/1"):
                continue
            out["found"] += 1
            if f.stem in held:
                continue
            s.add(TestRun(project_id=pid, name=f.stem, mode=str(r.get("mode") or ""),
                          ran_at=str(r.get("ran_at") or ""), recorded_at=_now(),
                          commit=r.get("commit"), record=r))
            held.add(f.stem)
            out["imported"] += 1
    return out
