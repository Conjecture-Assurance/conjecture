"""Evidence — what a pipeline's tools observed, bound EXACTLY to the checks a project names.

Conjecture runs nothing. A pipeline runs its tests, evals and scanners and hands over their output;
this module reads it into **sources** (one per file or run) of **observations** (one per test case),
and binds each named check to the observations that are about it.

Binding is exact, never by substring: a check ``path/test_x.py`` is the dotted module
``path.test_x``, and an observation binds when its dotted id IS that module or starts with it
followed by a dot (``path.test_x.Class.test``). ``path/test_x.py::Class::test`` binds one test.
A directory binds only observations whose ``file`` lies under it; a check nothing can name stays
missing — "nothing failed under that name" is never evidence.

Judging one check against a gate's evidence rules gives exactly one status, the first that
applies: missing · other_commit · stale · incomplete · failed · inferred · passed.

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

__all__ = ["Source", "read_junit", "read_run_record", "run_record_from_junit", "judge", "parse_age", "STATUSES", "check_module"]

STATUSES = ("missing", "other_commit", "stale", "incomplete", "failed", "inferred", "passed")
_FAILED_TEST = re.compile(r"^unittest\.loader\._(?:FailedTest|LoadFailure)\.(.+)$")
# unittest reports a failing class or module fixture as "setUpClass (pkg.mod.Class)": the error belongs
# to the named holder, so it binds there (as errored) instead of to nothing.
_FIXTURE_ERROR = re.compile(r"^(?:setUp|tearDown)(?:Class|Module)\s*\((.+)\)$")


def _case_id(raw: str) -> tuple[str, bool, bool]:
    """A reported test id → (id, errored by its shape, an import failure). An import failure names a
    module or package that did not load, so every check under it is errored."""
    raw = raw.strip()
    m = _FAILED_TEST.match(raw)
    if m:
        return m.group(1), True, True
    m = _FIXTURE_ERROR.match(raw)
    if m:
        return m.group(1).strip(), True, False
    return raw, False, False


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
    attributable: bool = True        # every failure it reports names a test module (inference needs this)
    sha256: str = ""

    def summary(self) -> dict[str, Any]:
        return {"path": self.path, "format": self.format, "commit": self.commit, "commit_label": self.commit_label,
                "produced_at": self.produced_at.isoformat() if self.produced_at else None,
                "complete": self.complete, "attributable": self.attributable, "observations": len(self.observations),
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
    if text is None or text == "":
        return None
    if isinstance(text, bool):
        raise ValueError(f"an age is a number and m, h or d (e.g. 36h), not {text!r}")
    m = re.fullmatch(r"\s*(\d+)\s*([mhd])\s*", str(text))
    if not m:
        raise ValueError(f"an age is a number and m, h or d (e.g. 36h), not {text!r}")
    n, unit = int(m.group(1)), m.group(2)
    if n == 0:
        raise ValueError("an age of zero would make every piece of evidence stale; omit max_age for no limit")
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
        # A retry that later passed never overturns it.
        flaky = any(case.find(t) is not None for t in ("rerunFailure", "rerunError", "flakyFailure", "flakyError"))
        if flaky and outcome == "passed":
            outcome = "failed"
        import_failure = False
        for reported in (tid, name):
            cid, errored, import_failure = _case_id(reported)
            if errored:  # an import or fixture failure, reported as a test named after what failed
                tid, outcome = cid, "errored"
                break
        obs.append({"id": tid, "classname": cls, "name": name, "file": (case.get("file") or "").strip(),
                    "outcome": outcome, "flaky": flaky, "import_failure": import_failure})
    return Source(path=str(path), format="junit", commit=(commit or None), commit_label=commit_label,
                  produced_at=min(times) if times else None, complete=True, observations=obs,
                  sha256=_sha256(raw))


def _module_of(ob: dict[str, Any]) -> str:
    """The test module an observation belongs to: its class path without the test classes in it
    (``tests.test_x.TestY`` → ``tests.test_x``). A test that is not Python has no module name: when
    the report names its file, that is what a check binds."""
    if (f := ob.get("file") or "") and not f.endswith(".py"):
        return f
    parts = [x for x in (ob.get("classname") or ob.get("id") or "").split(".") if x]
    while len(parts) > 1 and parts[-1][:1].isupper():
        parts.pop()
    return ".".join(parts)


def run_record_from_junit(src: Source, *, mode: str, ran_at: Optional[str] = None,
                          dirty: Optional[bool] = None) -> dict[str, Any]:
    """A JUnit source as a run record that names every outcome, module by module and case by case, so each bound
    test is judged on its own record and a pass is never inferred from a missing failure. ``mode``
    says what the run covered: ``full`` (the whole suite) or ``scoped``; the caller states it, since
    JUnit does not."""
    if mode not in ("full", "scoped"):
        raise ValueError("mode is full or scoped")
    mods: dict[str, dict[str, int]] = {}
    for ob in src.observations:
        c = mods.setdefault(_module_of(ob), {"passed": 0, "failed": 0, "errors": 0, "skipped": 0})
        c[{"passed": "passed", "failed": "failed", "errored": "errors", "skipped": "skipped"}[ob["outcome"]]] += 1
    when = ran_at or (src.produced_at.isoformat() if src.produced_at else _dt.datetime.now(_dt.timezone.utc).isoformat())
    return {"format": "conjecture-test-run/1", "mode": mode, "source": "junit", "ran_at": when,
            "commit": src.commit, "worktree_dirty": dirty, "complete": True, "junit_sha256": src.sha256,
            "tests_run": len(src.observations),
            "failures": sum(c["failed"] for c in mods.values()), "errors": sum(c["errors"] for c in mods.values()),
            "failed": sorted(m for m, c in mods.items() if c["failed"]),
            "errored": sorted(m for m, c in mods.items() if c["errors"]),
            "outcomes": mods,
            # each case's own outcome, so a check bound to one case is judged on that case
            "cases": {ob["id"]: ob["outcome"] for ob in src.observations if ob.get("id")},
            "passed": sorted(m for m, c in mods.items() if c["passed"] and not c["failed"] and not c["errors"]),
            "skipped": sorted(m for m, c in mods.items() if c["skipped"] and not c["passed"])}


def read_run_record(path: Path) -> Source:
    """A host run record (catalog.py's JSON): the run lists only what failed or errored."""
    raw = Path(path).read_bytes()
    try:
        d = json.loads(raw)
    except ValueError as e:
        raise ValueError(f"{path}: not JSON ({e})") from e
    if not isinstance(d, dict) or "failed" not in d and "errored" not in d:
        raise ValueError(f"{path}: not a run record (no failed / errored lists)")
    obs, attributable = [], True
    for key, outcome in (("failed", "failed"), ("errored", "errored")):
        ids = d.get(key)
        if ids is None:
            ids = []
        if not isinstance(ids, list) or not all(isinstance(t, str) and t.strip() for t in ids):
            raise ValueError(f"{path}: {key} must be a list of test ids")
        count = d.get("failures" if key == "failed" else "errors")
        if isinstance(count, int) and not isinstance(count, bool) and count > len(ids):
            attributable = False  # the run counted more than it listed
        for tid in ids:
            cid, errored, import_failure = _case_id(tid)
            if not import_failure and "." not in cid:
                attributable = False  # a failure that names no module could be in any of them
            obs.append({"id": cid, "file": "", "outcome": "errored" if errored else outcome, "flaky": False,
                        "import_failure": import_failure})
    return Source(path=str(path), format="run_record", commit=(str(d.get("commit") or "") or None),
                  commit_label="recorded", produced_at=_when(d.get("ran_at")),
                  complete=d.get("complete") is not False and d.get("tests_run") is not None,
                  observations=obs, negative_only=True, full=d.get("mode") == "full",
                  attributable=attributable, sha256=_sha256(raw))


def check_path(check: str) -> str:
    """The repository path a check selector names (``a/test_x.py::C::t`` → ``a/test_x.py``)."""
    return check.partition("::")[0]


def check_exists(root: Path, check: str) -> bool:
    """Whether the file or folder a check names exists. One answer for the registry and the gate."""
    return (Path(root) / check_path(check)).exists()


def check_module(check: str) -> tuple[str, str]:
    """A check selector → (dotted module or "", node). ``a/b/test_x.py::C::t`` → ("a.b.test_x", "C.t")."""
    path, _, node = check.partition("::")
    if not path.endswith(".py"):
        return "", ""
    return path[:-3].replace("/", ".").strip("."), node.replace("::", ".")


def ids_bound(check: str, sorted_ids: list[str]) -> list[str]:
    """The ids in ``sorted_ids`` (sorted) that ``check`` binds when an outcome is known by its id
    alone: found by bisection on the module's dotted name, then judged by ``_binds`` itself."""
    import bisect
    mod, node = check_module(check)
    if not mod:
        return []
    want = f"{mod}.{node}" if node else mod
    i, out = bisect.bisect_left(sorted_ids, want), []
    while i < len(sorted_ids) and sorted_ids[i].startswith(want):
        if _binds(check, {"id": sorted_ids[i]}):
            out.append(sorted_ids[i])
        i += 1
    return out


def _binds(check: str, ob: dict[str, Any]) -> bool:
    """Exact binding, never by substring or suffix. A Python module binds its dotted id and anything
    under it (and is errored by an import failure of a package above it); any check binds a report's
    ``file`` attribute when the file is the check's, or lies in the check's folder."""
    mod, node = check_module(check)
    oid, ofile = ob["id"], ob.get("file") or ""
    if mod:
        want = f"{mod}.{node}" if node else mod
        if oid == want or oid.startswith(want + ".") or (node and oid.startswith(want + "[")):
            return True  # a test function binds each of its parametrized cases
        if ob.get("import_failure") and want.startswith(oid + "."):
            return True  # the package above it did not import, so it never ran
    path = check_path(check).rstrip("/")
    if not ofile or not path:
        return False
    node = node if mod else check.partition("::")[2]
    if ofile == path:
        if not node:
            return True
        if mod:
            # pytest writes file="pkg/test_x.py" with a classname that may be rooted elsewhere
            # ("test_x.C"); the case is what follows the module's own name, compared exactly.
            parts, stem = oid.split("."), Path(path).stem
            return stem in parts and ".".join(parts[parts.index(stem) + 1:]) == node
        return ob.get("name") == node  # a JS/TS spec: the case title, exactly
    return not node and ofile.startswith(path + "/")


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
    bound: list[dict[str, Any]] = []
    for s in sources:
        obs = [o for o in s.observations if _binds(check, o)]
        # A complete full run that lists only failures says nothing directly about a check it does not
        # name; it supports "inferred" only when every failure it lists is attributable to a module.
        candidate = not obs and s.negative_only and s.full and bool(check_module(check)[0])
        if [o for o in obs if o["outcome"] != "skipped"] or candidate:
            bound.append({"s": s, "obs": obs, "inferred": candidate and s.complete and s.attributable,
                          "complete": s.complete and (not candidate or s.attributable)})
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
        good, why = ok_commit(b["s"])
        (acceptable if good else why_not).append(b if good else why)
    desc = [{"source": b["s"].path, "format": b["s"].format, "commit": b["s"].commit,
             "commit_label": b["s"].commit_label,
             "produced_at": b["s"].produced_at.isoformat() if b["s"].produced_at else None,
             "cases": len(b["obs"]), "inferred": b["inferred"]} for b in bound]
    if not acceptable:
        return {"check": check, "status": "other_commit", "bound": desc, "reason": "; ".join(sorted(set(why_not))),
                "needs": f"evidence produced at {commit}" + (" or an ancestor" if rules.get("commit") == "ancestor" else "")}

    def failed(group: list[dict[str, Any]]) -> Optional[dict[str, Any]]:
        bad = [o for b in group for o in b["obs"] if o["outcome"] in ("failed", "errored")]
        if not bad:
            return None
        return {"check": check, "status": "failed", "bound": desc, "flaky": any(o.get("flaky") for o in bad),
                "failed_cases": sorted({o["id"] for o in bad})[:20],
                "needs": "the failing cases to pass (a retry does not overturn an observed failure)"}

    # A failure observed at the commit being judged stands: no retry, later run, older run or
    # ancestor's pass overturns it, however old or incomplete the run that observed it.
    here = [b for b in acceptable if _same_commit(b["s"].commit, commit)]
    refuted = failed(here)
    if refuted:
        return refuted
    max_age = rules.get("max_age")
    if max_age is not None:
        fresh = [b for b in acceptable if b["s"].produced_at and now - b["s"].produced_at <= max_age]
        if not fresh:
            return {"check": check, "status": "stale", "bound": desc,
                    "reason": "older than the gate allows, or the artifact states no time",
                    "needs": f"evidence produced within {max_age}"}
        acceptable = fresh
    # The deciding commit is the judged one if any evidence was produced there; otherwise the nearest
    # ancestor — by ancestry, never by which run happens to be newer. Ancestors whose order is unknown
    # (a merge's two sides, or git cannot say) are all kept, so a failure in any of them counts.
    group = [b for b in acceptable if _same_commit(b["s"].commit, commit)]
    if not group:
        shas = sorted({b["s"].commit for b in acceptable if b["s"].commit})
        nearest = [c for c in shas if not any(o != c and _is_ancestor(c, o, root) for o in shas)]
        group = [b for b in acceptable if b["s"].commit in nearest]
    refuted = failed(group)
    if refuted:
        return refuted
    group = [b for b in group if b["complete"]]
    if not group:
        return {"check": check, "status": "incomplete", "bound": desc,
                "needs": "a run that completed and attributes every failure it reports to a test module"}
    if not [o for b in group for o in b["obs"] if o["outcome"] == "passed"]:
        if rules.get("accept_inferred"):
            return {"check": check, "status": "passed", "bound": desc, "inferred": True}
        return {"check": check, "status": "inferred", "bound": desc,
                "needs": "a test report that names this check's cases (the run only lists failures)"}
    return {"check": check, "status": "passed", "bound": desc}
