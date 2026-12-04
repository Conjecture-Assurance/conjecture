"""Evidence — what a pipeline's tools observed, bound EXACTLY to the checks a project names (spec §38).

Conjecture runs nothing. A pipeline runs its tests, evals and scanners and hands over their output;
this module reads it into **sources** (one per file or run) of **observations** (one per test case),
and binds each named check to the observations that are about it.

Binding is exact, never by substring: a check ``path/test_x.py`` is the dotted module
``path.test_x``, and an observation binds when its dotted id IS that module or starts with it
followed by a dot (``path.test_x.Class.test``). ``path/test_x.py::Class::test`` binds one test.
A directory binds only observations whose ``file`` lies under it; a check nothing can name stays
missing — "nothing failed under that name" is never evidence.

Judging one check against a gate's evidence rules gives exactly one status, the first that
applies (§38.3): missing · other_commit · stale · incomplete · failed · inferred · passed.

Formats read here: JUnit XML (pytest, Playwright, Jest, most CI tools) and a host's run record
(the JSON catalog.py documents: a run that lists only its failures, so a check absent from a
complete full run's failure list is **inferred**, never passed).
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

__all__ = ["Source", "read_junit", "read_run_record", "judge", "parse_age", "STATUSES", "check_module"]

STATUSES = ("missing", "other_commit", "stale", "incomplete", "failed", "inferred", "passed")
_FAILED_TEST = re.compile(r"^unittest\.loader\._(?:FailedTest|LoadFailure)\.(.+)$")


@dataclass
class Source:
    """One evidence artifact: its provenance and what it observed."""
    path: str
    format: str                      # junit | run_record
    commit: Optional[str]            # the commit it was produced at, if known
    commit_label: str                # recorded (the artifact says) | explicit (file@sha) | asserted (--commit)
    produced_at: Optional[_dt.datetime]
    complete: bool
    observations: list[dict[str, Any]] = field(default_factory=list)  # {id, file, outcome, flaky}
    negative_only: bool = False      # lists only failures (a host run record)
    full: bool = False               # ran the whole suite (inference is allowed only then)
    sha256: str = ""

    def summary(self) -> dict[str, Any]:
        return {"path": self.path, "format": self.format, "commit": self.commit, "commit_label": self.commit_label,
                "produced_at": self.produced_at.isoformat() if self.produced_at else None,
                "complete": self.complete, "observations": len(self.observations),
                "negative_only": self.negative_only, "sha256": self.sha256[:16]}


def _when(text: Any) -> Optional[_dt.datetime]:
    """A timestamp the artifact states. Naive times are the producer's local time."""
    if not text:
        return None
    try:
        t = _dt.datetime.fromisoformat(str(text).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.astimezone()


def parse_age(text: Any) -> Optional[_dt.timedelta]:
    """``30m`` · ``36h`` · ``7d`` → a timedelta; empty → no limit. Anything else raises ValueError."""
    if text in (None, "", 0):
        return None
    m = re.fullmatch(r"\s*(\d+)\s*([mhd])\s*", str(text))
    if not m:
        raise ValueError(f"an age is a number and m, h or d (e.g. 36h), not {text!r}")
    n, unit = int(m.group(1)), m.group(2)
    return {"m": _dt.timedelta(minutes=n), "h": _dt.timedelta(hours=n), "d": _dt.timedelta(days=n)}[unit]


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def read_junit(path: Path, *, commit: Optional[str] = None, commit_label: str = "asserted") -> Source:
    """JUnit XML → one source. JUnit records no commit, so the commit is the caller's: ``explicit``
    (``file@sha``) or ``asserted`` (the gate's ``--commit``). Raises ValueError on an unreadable file."""
    raw = Path(path).read_bytes()
    if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
        raise ValueError(f"{path}: a JUnit file with a DOCTYPE or ENTITY is refused")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        raise ValueError(f"{path}: not XML ({e})") from e
    suites = [root] if root.tag == "testsuite" else root.findall(".//testsuite")
    if root.tag not in ("testsuite", "testsuites"):
        raise ValueError(f"{path}: not JUnit XML (root element <{root.tag}>)")
    times = [t for t in (_when(s.get("timestamp")) for s in suites) if t]
    obs = []
    for case in root.iter("testcase"):
        cls, name = (case.get("classname") or "").strip(), (case.get("name") or "").strip()
        tid = f"{cls}.{name}" if cls and name else (cls or name)
        outcome = "passed"
        if case.find("failure") is not None:
            outcome = "failed"
        elif case.find("error") is not None:
            outcome = "errored"
        elif case.find("skipped") is not None:
            outcome = "skipped"
        # pytest-rerunfailures / flaky reporters: a recorded earlier failure is an observed failure.
        # A retry that later passed never overturns it (§38.3).
        flaky = any(case.find(t) is not None for t in ("rerunFailure", "rerunError", "flakyFailure", "flakyError"))
        if flaky and outcome == "passed":
            outcome = "failed"
        m = _FAILED_TEST.match(tid) or _FAILED_TEST.match(name)
        if m:  # unittest reports an import failure as a test named after the module
            tid, outcome = m.group(1), "errored"
        obs.append({"id": tid, "file": (case.get("file") or "").strip(), "outcome": outcome, "flaky": flaky})
    return Source(path=str(path), format="junit", commit=(commit or None), commit_label=commit_label,
                  produced_at=min(times) if times else None, complete=True, observations=obs,
                  sha256=_sha256(raw))


def read_run_record(path: Path) -> Source:
    """A host run record (catalog.py's JSON): the run lists only what failed or errored."""
    raw = Path(path).read_bytes()
    try:
        d = json.loads(raw)
    except ValueError as e:
        raise ValueError(f"{path}: not JSON ({e})") from e
    if not isinstance(d, dict) or "failed" not in d and "errored" not in d:
        raise ValueError(f"{path}: not a run record (no failed / errored lists)")
    obs = []
    for key, outcome in (("failed", "failed"), ("errored", "errored")):
        for tid in d.get(key) or []:
            tid = str(tid)
            m = _FAILED_TEST.match(tid)
            obs.append({"id": m.group(1) if m else tid, "file": "", "outcome": outcome, "flaky": False})
    return Source(path=str(path), format="run_record", commit=(str(d.get("commit") or "") or None),
                  commit_label="recorded", produced_at=_when(d.get("ran_at")),
                  complete=d.get("complete") is not False and d.get("tests_run") is not None,
                  observations=obs, negative_only=True, full=d.get("mode") == "full", sha256=_sha256(raw))


def check_module(check: str) -> tuple[str, str]:
    """A check selector → (dotted module or "", node). ``a/b/test_x.py::C::t`` → ("a.b.test_x", "C.t")."""
    path, _, node = check.partition("::")
    if not path.endswith(".py"):
        return "", ""
    return path[:-3].replace("/", ".").strip("."), node.replace("::", ".")


def _binds(check: str, ob: dict[str, Any]) -> bool:
    mod, node = check_module(check)
    oid, ofile = ob["id"], ob.get("file") or ""
    if mod:
        want = f"{mod}.{node}" if node else mod
        if oid == want or oid.startswith(want + "."):
            return True
        # JUnit ``file`` + classname/name: pytest writes file="a/test_x.py", classname="a.test_x.C"
        path = check.partition("::")[0]
        return bool(ofile) and ofile == path and (not node or oid.endswith("." + node) or oid == node)
    # a directory: only observations that say they came from a file under it
    d = check.rstrip("/") + "/"
    return bool(ofile) and ofile.startswith(d)


def _same_commit(a: Optional[str], b: Optional[str]) -> bool:
    if not a or not b:
        return False
    a, b = a.lower(), b.lower()
    n = min(len(a), len(b))
    return n >= 7 and a[:n] == b[:n]


def _is_ancestor(older: str, newer: str, root: Path) -> Optional[bool]:
    try:
        r = subprocess.run(["git", "merge-base", "--is-ancestor", older, newer], cwd=root,
                           capture_output=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return {0: True, 1: False}.get(r.returncode)


def judge(check: str, sources: list[Source], *, commit: str, now: _dt.datetime, rules: dict[str, Any],
          root: Path) -> dict[str, Any]:
    """One check against the gate's evidence rules → its status, what it bound to, and what it needs.

    ``rules``: ``commit`` (same | ancestor), ``max_age`` (timedelta or None), ``accept_inferred``,
    ``accept_asserted``."""
    bound: list[tuple[Source, list[dict[str, Any]], bool]] = []  # (source, observations, inferred)
    for s in sources:
        obs = [o for o in s.observations if _binds(check, o)]
        inferred = (not obs and s.negative_only and s.full and s.complete and bool(check_module(check)[0]))
        if [o for o in obs if o["outcome"] != "skipped"] or inferred:
            bound.append((s, obs, inferred))
    if not bound:
        return {"check": check, "status": "missing", "bound": [],
                "needs": "evidence that names this check: a test report from a run that included it"}

    def ok_commit(s: Source) -> tuple[bool, str]:
        if s.commit_label == "asserted" and not rules.get("accept_asserted", True):
            return False, "its commit is only asserted, and this gate requires a recorded commit"
        if _same_commit(s.commit, commit):
            return True, ""
        if rules.get("commit") == "ancestor" and s.commit:
            anc = _is_ancestor(s.commit, commit, root)
            if anc:
                return True, ""
            return False, "ancestry unknown" if anc is None else f"{s.commit} is not an ancestor of {commit}"
        return False, f"produced at {s.commit or 'an unknown commit'}, not {commit}"

    acceptable, why_not = [], []
    for b in bound:
        good, why = ok_commit(b[0])
        (acceptable if good else why_not).append(b if good else why)
    desc = [{"source": s.path, "format": s.format, "commit": s.commit, "commit_label": s.commit_label,
             "produced_at": s.produced_at.isoformat() if s.produced_at else None,
             "cases": len(obs), "inferred": inf} for s, obs, inf in bound]
    if not acceptable:
        return {"check": check, "status": "other_commit", "bound": desc, "reason": "; ".join(sorted(set(why_not))),
                "needs": f"evidence produced at {commit}" + (" or an ancestor" if rules.get("commit") == "ancestor" else "")}
    max_age = rules.get("max_age")
    if max_age is not None:
        fresh = [b for b in acceptable if b[0].produced_at and now - b[0].produced_at <= max_age]
        if not fresh:
            return {"check": check, "status": "stale", "bound": desc,
                    "reason": "older than the gate allows, or the artifact states no time",
                    "needs": f"evidence produced within {max_age}"}
        acceptable = fresh
    # The newest commit's evidence decides; within one commit any observed failure stands.
    acceptable.sort(key=lambda b: b[0].produced_at or _dt.datetime.min.replace(tzinfo=_dt.timezone.utc), reverse=True)
    top_commit = acceptable[0][0].commit
    group = [b for b in acceptable if _same_commit(b[0].commit, top_commit) or b[0].commit == top_commit]
    if any(not b[0].complete for b in group) and not any(b[0].complete for b in group):
        return {"check": check, "status": "incomplete", "bound": desc, "needs": "a run that completed"}
    group = [b for b in group if b[0].complete]
    outs = [o for _, obs, _ in group for o in obs]
    bad = [o for o in outs if o["outcome"] in ("failed", "errored")]
    if bad:
        return {"check": check, "status": "failed", "bound": desc, "flaky": any(o.get("flaky") for o in bad),
                "failed_cases": sorted({o["id"] for o in bad})[:20],
                "needs": "the failing cases to pass (a retry does not overturn an observed failure)"}
    if not [o for o in outs if o["outcome"] == "passed"]:
        if rules.get("accept_inferred"):
            return {"check": check, "status": "passed", "bound": desc, "inferred": True}
        return {"check": check, "status": "inferred", "bound": desc,
                "needs": "a test report that names this check's cases (the run only lists failures)"}
    return {"check": check, "status": "passed", "bound": desc}
