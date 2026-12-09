"""Engineering-process rules measured from version history.

Some rules govern how a team works rather than what the system does: stop
patching the same area after the third fix and write a contract; pause after
the same reported symptom has been fixed twice. Neither can be read from the
code. Both leave a trace in the history, so they are measured there.

The measurement reads commit facts only: the commit type a team writes in its
subject (a conventional-commit prefix such as ``fix``), the files a commit
touched, and identifiers it cites that match a pattern the project supplies.
It decides nothing from the wording of a message.

* **Fix loop (three strikes).** Fix commits touching the same area within a
  window. A commit that adds a contract module in that area (a file matching the
  project's seal pattern; by default ``*_contract.py``) seals the loop and the
  count starts again. A regression test added with each fix does not seal it:
  that is the anchor every fix owes, not the contract the rule asks for. The third fix is the limit; a
  fourth with no seal since the first is a breach.
* **Repeated symptom (two-attempt pause).** A symptom identifier cited by two or
  more fix commits. The pause is evidenced when, strictly between the first and the
  second, a commit touched one of the project's record paths (its register or
  design documents). Without one, the second fix went in unpaused.

The result is evidence for a person's verdict, not a verdict: a fix commit can
be a real new bug in a busy area, and a record can be written outside version
history.
"""

from __future__ import annotations

import re
import subprocess
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import PurePosixPath
from . import yaml_io

# The measurements a constitution rule may name in ``measured_by``.
MEASURES = ("fix_loops", "repeated_symptoms")
REPORT_PREFIX = "process_measure_"

_FIX = re.compile(r"^fix(\([^)]*\))?!?:", re.I)
_TEST_FILE = re.compile(r"(^|/)(tests?/|test_[^/]*\.py$|[^/]*_test\.py$|[^/]*\.test\.[jt]sx?$|[^/]*\.spec\.[jt]sx?$)")
DEFAULT_SEAL = r"(^|/)[^/]*_contract\.py$"


@dataclass
class Commit:
    sha: str
    at: datetime
    subject: str
    body: str
    files: list[tuple[str, str]] = field(default_factory=list)  # (status, path)

    @property
    def is_fix(self) -> bool:
        return bool(_FIX.match(self.subject))


def read_history(repo: str, since_days: int, until: str = "") -> list[Commit]:
    """Commits in the window, oldest first, with the files each touched."""
    fmt = "%x1e%H%x1f%aI%x1f%s%x1f%b%x1f"
    cmd = ["git", "-C", repo, "log", "--no-merges", f"--since={since_days} days ago", "--name-status", f"--format={fmt}"]
    if until:
        cmd.append(until)
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    commits: list[Commit] = []
    for rec in out.split("\x1e"):
        if not rec.strip():
            continue
        parts = rec.split("\x1f")
        if len(parts) < 5:
            continue
        sha, at, subject, body, rest = parts[0], parts[1], parts[2], parts[3], parts[4]
        files = []
        for line in rest.strip().splitlines():
            cols = line.split("\t")
            if len(cols) >= 2:
                files.append((cols[0][:1], cols[-1]))
        commits.append(Commit(sha, datetime.fromisoformat(at), subject, body, files))
    commits.reverse()
    return commits


CODE_SUFFIXES = (".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".java", ".kt", ".rb", ".cs")


def area_of(path: str, depth: int) -> str:
    """The area a source file belongs to. Depth 0 (the default) is the file itself, the closest
    stand-in history offers for one subsystem; a positive depth groups by directory instead."""
    if depth <= 0:
        return path
    parent = PurePosixPath(path).parent.parts
    return "/".join(parent[:depth]) or "."


def _is_test(path: str) -> bool:
    return bool(_TEST_FILE.search(path))


def _areas(c: Commit, depth: int) -> set[str]:
    return {area_of(p, depth) for s, p in c.files if s != "D" and p.endswith(CODE_SUFFIXES) and not _is_test(p)}


def _seals(c: Commit, area: str, depth: int, seal: re.Pattern) -> bool:
    """A commit seals an area when it adds a contract module and changes the area in the same commit
    (for a directory area, a contract added inside it is enough)."""
    added = [p for s, p in c.files if s == "A" and seal.search(p)]
    return bool(added) and (area in _areas(c, depth) or any(area_of(p, depth) == area for p in added))


def fix_loops(commits: list[Commit], *, depth: int = 0, window_days: int = 14, limit: int = 3,
              seal_pattern: str = DEFAULT_SEAL) -> list[dict]:
    """Areas whose unsealed fix count within the window reached the limit."""
    seal = re.compile(seal_pattern)
    chains: dict[str, list[Commit]] = defaultdict(list)
    found: dict[str, dict] = {}
    for c in commits:
        for area in _areas(c, depth) if c.is_fix else set():
            chain = [x for x in chains[area] if c.at - x.at <= timedelta(days=window_days)]
            if _seals(c, area, depth, seal):
                chains[area] = []
                continue
            chain.append(c)
            chains[area] = chain
            if len(chain) >= limit:
                rec = found.setdefault(area, {"area": area, "most": 0, "chain": [], "state": "at_limit"})
                if len(chain) > rec["most"]:
                    rec["most"] = len(chain)
                    rec["chain"] = [{"sha": x.sha[:9], "at": x.at.date().isoformat(), "subject": x.subject} for x in chain]
                    rec["state"] = "breach" if len(chain) > limit else "at_limit"
        # a sealing commit that is not itself a fix also resets the areas it seals
        if not c.is_fix:
            for area in list(chains):
                if chains[area] and _seals(c, area, depth, seal):
                    chains[area] = []
    return sorted(found.values(), key=lambda r: (r["state"] != "breach", -r["most"], r["area"]))


def repeated_symptoms(commits: list[Commit], *, symptom_pattern: str, record_paths: list[str]) -> list[dict]:
    """Symptom ids cited by two or more fix commits, and whether a record was written between the first two."""
    if not symptom_pattern:
        return []
    rx = re.compile(symptom_pattern)
    cites: dict[str, list[int]] = defaultdict(list)
    for i, c in enumerate(commits):
        if c.is_fix:
            for sym in set(rx.findall(c.subject + "\n" + c.body)):
                cites[sym].append(i)
    out = []
    for sym, idx in cites.items():
        if len(idx) < 2:
            continue
        first, second = idx[0], idx[1]
        # Strictly between the two fixes: a record written inside a fix commit is that fix's own note.
        between = commits[first + 1 : second]
        recorded = next((x for x in between if any(any(p.startswith(r) for r in record_paths) for _, p in x.files)), None)
        out.append({
            "symptom": sym,
            "fixes": [{"sha": commits[i].sha[:9], "at": commits[i].at.date().isoformat(), "subject": commits[i].subject} for i in idx],
            "paused": recorded is not None,
            "record": {"sha": recorded.sha[:9], "subject": recorded.subject} if recorded else None,
        })
    return sorted(out, key=lambda r: (r["paused"], -len(r["fixes"]), r["symptom"]))


def measure(repo: str, *, since_days: int = 90, depth: int = 0, window_days: int = 14, limit: int = 3,
            symptom_pattern: str = "", record_paths: list[str] | None = None, seal_pattern: str = DEFAULT_SEAL) -> dict:
    commits = read_history(repo, since_days)
    fixes = sum(1 for c in commits if c.is_fix)
    loops = fix_loops(commits, depth=depth, window_days=window_days, limit=limit, seal_pattern=seal_pattern)
    reps = repeated_symptoms(commits, symptom_pattern=symptom_pattern, record_paths=record_paths or [])
    return {
        "window": {"since_days": since_days, "commits": len(commits), "fix_commits": fixes,
                   "area_depth": depth, "loop_window_days": window_days, "limit": limit},
        "fix_loops": loops,
        "fix_loop_breaches": sum(1 for r in loops if r["state"] == "breach"),
        "repeated_symptoms": reps,
        "unpaused_repeats": sum(1 for r in reps if not r["paused"]),
        "seal_pattern": seal_pattern,
        "symptom_pattern": symptom_pattern or None,
        "record_paths": record_paths or [],
    }


def config_from_project(repo: str) -> dict:
    """The project's measurement settings: ``process_measures`` in its conjecture.yaml, if any."""
    from pathlib import Path


    from .registry import project_file_in

    f, _ = project_file_in(Path(repo))
    if f is None:
        return {}
    doc = yaml_io.safe_load(f.read_text(encoding="utf-8")) or {}
    cfg = doc.get("process_measures") or {}
    return cfg if isinstance(cfg, dict) else {}


def write_report(out: dict, directory: str) -> str:
    """File a measurement where the console reads it, as a dated JSON report."""
    import json
    from datetime import timezone
    from pathlib import Path

    d = Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    out = {**out, "created_at": now.isoformat(timespec="seconds")}
    path = d / f"{REPORT_PREFIX}{now.strftime('%Y%m%dT%H%M%SZ')}.json"
    path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return str(path)


def latest_report(directory) -> dict | None:
    """The newest filed measurement, or None."""
    import json
    from pathlib import Path

    if directory is None or not Path(directory).is_dir():
        return None
    files = sorted(Path(directory).glob(f"{REPORT_PREFIX}*.json"))
    if not files:
        return None
    try:
        data = json.loads(files[-1].read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    data["file"] = files[-1].name
    return data
