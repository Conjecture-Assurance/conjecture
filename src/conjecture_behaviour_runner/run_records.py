"""A project's own records: the test runs it hands the console, and where its campaigns are kept.

The console's own project reads its test evidence from its host's run catalog. Another project the
console assures hands its evidence over itself: its pipeline runs its tests, writes JUnit, and
records the run here (``conjecture evidence record``). The record names every outcome, module by
module, the commit it ran at and what it covered, so each check bound to a test is judged on that
test's own outcome.

Nothing is written into the assured project's tree. Its records live in the console's state
folder, one folder per project:

    .conjecture/projects/<project>/test-runs/<stamp>.json   one recorded run each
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


def record(project: str, junit: Path, *, mode: str, root: Optional[Path] = None,
           commit: Optional[str] = None) -> tuple[Path, dict[str, Any]]:
    """Record one test run from its JUnit file. The commit is the one stated, or the repository's
    HEAD at ``root``; a run made on a tree with uncommitted changes says so."""
    from .registry import load_project
    home = load_project()
    if home.file is not None and home.project == project:
        raise ValueError(f"{project} is this console's own project, whose test evidence is its host's run catalog. "
                         "Record from the console's folder, or set CONJECTURE_PROJECT to its project file")
    root = Path(root or Path.cwd())
    sha = commit or _git(root, "rev-parse", "HEAD")
    status = None if commit else _git(root, "status", "--porcelain", "--", ".")
    src = read_junit(Path(junit), commit=sha, commit_label="explicit" if commit else "asserted")
    rec = run_record_from_junit(src, mode=mode, dirty=None if status is None else bool(status))
    rec["project"] = project
    d = records_dir(project) / "test-runs"
    d.mkdir(parents=True, exist_ok=True)
    stamp = re.sub(r"[^0-9T]", "", rec["ran_at"])[:15] or "run"
    f, n = d / f"{rec['mode']}-{stamp}.json", 1
    while f.exists():
        n += 1
        f = d / f"{rec['mode']}-{stamp}-{n}.json"
    f.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    return f, rec


def runs(project: str) -> list[dict[str, Any]]:
    """The project's recorded runs, newest first, each with the file it is kept in."""
    try:
        d = records_dir(project) / "test-runs"
    except ValueError:
        return []
    out = []
    for f in d.glob("*.json") if d.is_dir() else []:
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(r, dict) and r.get("format") == "conjecture-test-run/1":
            out.append({**r, "file": f.name})
    return sorted(out, key=lambda r: str(r.get("ran_at")), reverse=True)


def latest_full(project: str) -> Optional[dict[str, Any]]:
    """The newest run that covered the whole suite, or None."""
    return next((r for r in runs(project) if r.get("mode") == "full"), None)
