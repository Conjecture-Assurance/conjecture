"""Test & Eval: starting a project's own tests when a person or their coding agent asks, and returning what they record.

The project says how its tests are started, in ``conjecture.yaml``:

    test_eval:
      - id: unit
        kind: test
        start: {command: [.venv/bin/python, -m, pytest, "{tests}", "--junitxml={out}"]}
        returns: junit
        limits: {seconds: 600}

A person accepts that entry in the console, then presses Run on a check. The console starts nothing
itself: it files a verification request (verification_requests.py) assigned to ``engine``, and the
engine, ``conjecture test-eval``, started by a person in the project's folder and environment, takes
it, runs the accepted command within its limit, and returns the JUnit report under the request's id.

The project's coding agent can ask for the same runs (agent_api.py: ``runnable_checks``,
``request_test_run``, ``get_test_run``, ``stop_test_run``). It is recorded as an agent, can stop only
what an agent asked for, and has no way to accept an entry or change its limit.

What the engine holds to:

* A command is a list of arguments and never goes through a shell. Only ``{tests}`` and ``{out}`` are
  filled in, and ``{tests}`` only with tests the project file already names for the check.
* It runs an entry only as a person accepted it. A changed entry has another digest and waits again.
  The project file is read afresh for every run, so what runs is what stands then.
* A run made on uncommitted code is kept and shown as the working copy's; it is not evidence.
* "Could not run" is neither a pass nor a failure, and leaves the check as it was.
* What the command prints stays in the engine's own window. It is never stored: it may hold secrets.

This is not the Runner (harness.py), which plays Conjecture's behavioural scripts through a driver.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import shlex
import signal
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

ENGINE = "engine"            # the assignee that names a project's Test & Eval engine
ACCEPTANCE = "test_eval_entry"  # the kind of decision that accepts an entry (governance_decisions)
KINDS, RETURNS = ("test",), ("junit",)
MAX_SECONDS = 6 * 3600
STALE_S = 20.0               # an engine that has not been heard from for this long is not connected
_BEAT_S, _POLL_S, _GRACE_S = 2.0, 1.0, 5.0
_SHOWN, _MESSAGE = 20, 1500   # how many tests that did not pass a run report shows, and how much of each message
_ID = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
_FILL = re.compile(r"\{[a-z_]+\}")
# A request's run, step by step. The last three are final.
RUN_STATES = {"queued": "Waiting for the engine", "running": "Running", "finished": "Finished",
              "could_not_run": "Could not run", "stopped": "Stopped"}


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ── the declaration ──────────────────────────────────────────────────────────────────────

def parse_entries(raw: Any, checks: list[dict[str, Any]], problems: list[str]) -> list[dict[str, Any]]:
    """The project's ``test_eval`` entries. An entry with a problem is left out, so it can never run."""
    out: list[dict[str, Any]] = []
    if raw is not None and not isinstance(raw, list):
        problems.append("test_eval: must be a list")
        raw = None
    for i, e in enumerate(raw or []):
        eid = str(e.get("id") or "") if isinstance(e, dict) else ""
        if not _ID.match(eid):
            problems.append(f"test_eval[{i}]: needs an id (lowercase letters, digits, - and _)")
            continue
        bad = _entry_problems(e)
        if any(x["id"] == eid for x in out):
            bad.append("is declared more than once")
        if bad:
            problems.extend(f"test_eval {eid}: {b}" for b in bad)
            continue
        entry = {"id": eid, "kind": e["kind"], "command": list(e["start"]["command"]), "returns": e["returns"],
                 "seconds": e["limits"]["seconds"]}
        entry["digest"] = hashlib.sha256(json.dumps(entry, sort_keys=True).encode()).hexdigest()[:16]
        out.append(entry)
    ids = {x["id"] for x in out}
    for c in checks:
        if c.get("test_eval") and c["test_eval"] not in ids:
            problems.append(f"checks {c['id']}: test_eval {c['test_eval']!r} is not a usable test_eval entry")
    return out


def _entry_problems(e: dict[str, Any]) -> list[str]:
    bad = [f"{k!r} is not a key of an entry" for k in e if k not in ("id", "kind", "start", "returns", "limits")]
    if e.get("kind") not in KINDS:
        bad.append(f"kind must be {' or '.join(KINDS)} (nothing else can be started yet)")
    if e.get("returns") not in RETURNS:
        bad.append(f"returns must be {' or '.join(RETURNS)} (no other format can be returned yet)")
    start = e.get("start")
    cmd = start.get("command") if isinstance(start, dict) and set(start) == {"command"} else None
    if not isinstance(cmd, list) or not cmd or not all(isinstance(a, str) and a for a in cmd):
        bad.append("start must be {command: [program, argument, ...]}, a list and never a shell line")
    else:
        if unknown := sorted({f for a in cmd for f in _FILL.findall(a)} - {"{tests}", "{out}"}):
            bad.append(f"only {{tests}} and {{out}} are filled in, not {', '.join(unknown)}")
        if cmd.count("{tests}") != 1 or sum("{tests}" in a for a in cmd) != 1:
            bad.append('the command needs "{tests}" once, as an argument of its own')
        if not any("{out}" in a for a in cmd[1:]):
            bad.append("the command needs {out}, where its report is written")
        if _FILL.search(cmd[0]):
            bad.append("the program itself cannot be filled in")
    limits = e.get("limits")
    s = limits.get("seconds") if isinstance(limits, dict) and set(limits) == {"seconds"} else None
    if not isinstance(s, int) or isinstance(s, bool) or not 0 < s <= MAX_SECONDS:
        bad.append(f"limits must be {{seconds: n}}, a whole number from 1 to {MAX_SECONDS}")
    return bad


def entry_for(proj: Any, check: dict[str, Any]) -> tuple[Optional[dict[str, Any]], str]:
    """The entry that starts a check's tests, or None and why there is none."""
    entries = [e for e in getattr(proj, "test_eval", []) or [] if e["kind"] == check.get("kind")]
    if named := check.get("test_eval"):
        e = next((x for x in entries if x["id"] == named), None)
        return e, "" if e else f"The check names the entry {named}, which cannot be used."
    if len(entries) == 1:
        return entries[0], ""
    if not entries:
        return None, "The project does not say how this kind of check is started."
    return None, f"{' and '.join(e['id'] for e in entries)} could each start it. Name one in the check (test_eval: {entries[0]['id']})."


def _unsafe(tests: list[str]) -> list[str]:
    """Test names that could be read as an option, or that lie outside the project."""
    return [t for t in tests if not t or t.startswith("-") or t.startswith("/") or ".." in t.split("::")[0].split("/")]


# ── acceptance: a person's decision, kept with the project's other decisions ─────────────

def accepted(where: Any) -> dict[tuple[str, str], dict[str, Any]]:
    """The entries a person accepted, by id and digest: an entry changed since is not among them."""
    from . import governance as gv
    return {(d["about"][0], d["digest"]): d["recorded"] for d in reversed(gv.decisions(where))
            if d.get("kind") == ACCEPTANCE and d["active"]}


def accept(where: Any, proj: Any, entry_id: str, digest: str, by: str) -> dict[str, Any]:
    """A person accepts an entry as it was shown to them (``digest``)."""
    from . import campaigns as cp
    from .store.db import operational
    from .store.models import GovernanceDecision
    by = (by or "").strip()
    if not by:
        return {"ok": False, "error": "Say who accepts it."}
    e = next((x for x in getattr(proj, "test_eval", []) or [] if x["id"] == entry_id), None)
    if e is None:
        return {"ok": False, "error": "The project declares no usable entry with that id."}
    if e["digest"] != digest:
        return {"ok": False, "error": "The entry changed after it was shown. Read it again before accepting it."}
    if (entry_id, digest) in accepted(where):
        return {"ok": True, "already": True}
    at = _now()
    rec = {"format": "conjecture-governance-decision/1", "id": "gd-" + secrets.token_hex(6), "kind": ACCEPTANCE,
           "campaign": None, "about": [entry_id], "digest": digest, "entry": e, "status": "active",
           "recorded": {"by": by[:120], "at": at.isoformat()}}
    with operational() as s, s.begin():
        s.add(GovernanceDecision(project_id=cp._pid(s, where, create=True), campaign_id="", decision_id=rec["id"],
                                 kind=ACCEPTANCE, status="active", created_at=at, updated_at=at, record=rec))
    return {"ok": True, "decision": rec}


# ── the engine's presence: whether one is running, not a record of anything ──────────────

def _presence(project: str) -> Path:
    from .installation import home
    from .run_records import _SLUG
    if not _SLUG.match(project or ""):
        raise ValueError(f"{project!r} is not a project name")
    return home() / "test-eval" / f"{project}.json"


def engine_state(proj: Any) -> dict[str, Any]:
    """Whether an engine is running for the project now, and how a person starts one."""
    start = f"cd {shlex.quote(str(proj.root))} && conjecture test-eval"
    try:
        d = json.loads(_presence(proj.project).read_text(encoding="utf-8"))
        up = -5 < time.time() - float(d["at"]) < STALE_S
    except (OSError, ValueError, KeyError, TypeError):
        d, up = {}, False
    return {"connected": up, "since": d.get("since") if up else None, "start": start}


# ── requests ─────────────────────────────────────────────────────────────────────────────

def _requests(where: Any) -> list[dict[str, Any]]:
    from . import verification_requests as vr
    return [r for r in vr.requests(where) if r.get("assignee") == ENGINE and isinstance(r.get("run"), dict)]


def _live(r: dict[str, Any]) -> bool:
    return r["run"]["state"] in ("queued", "running")


def request(where: Any, proj: Any, check_id: str, by: str, *, agent: bool = False) -> dict[str, Any]:
    """Ask for one check's tests to be run: a person, or the project's coding agent (``agent``).
    Refused, with the reason, when it could not be."""
    from sqlalchemy import select

    from . import campaigns as cp
    from . import verification_requests as vr
    from .store.db import operational
    from .store.models import VerificationRequest
    by = (by or "").strip()
    if not by:
        return {"ok": False, "error": "Say who asks for the run."}
    c = next((x for x in getattr(proj, "checks", []) or [] if x["id"] == check_id), None)
    if c is None:
        return {"ok": False, "error": "The project declares no check with that id."}
    e, why = _startable(proj, c, accepted(where))
    if e is None:
        return {"ok": False, "error": why}
    if not engine_state(proj)["connected"]:
        return {"ok": False, "error": "No Test & Eval engine is running for this project."}
    at, rid = _now(), "vr-" + secrets.token_hex(6)
    rec = {"format": vr.FORMAT, "id": rid, "campaign": None, "obligations": [], "checks": [check_id], "kind": "test",
           "unbound_obligations": [], "scope": {"commit": cp._git_commit(Path(proj.root))}, "assignee": ENGINE,
           "due": None, "note": "", "requested": {"by": by[:120], "at": at.isoformat(), **({"agent": True} if agent else {})}, "status": "open", "returned": [],
           "run": {"state": "queued", "entry": e["id"], "digest": e["digest"], "tests": list(c["test"]), "seconds": e["seconds"]}}
    with operational() as s:
        pid = cp._pid(s, where, create=True)
        s.add(VerificationRequest(project_id=pid, campaign_id="", request_id=rid, status="open",
                                  created_at=at, updated_at=at, record=rec))
        s.flush()  # the write lock is held from here: two presses cannot both find none waiting
        others = s.scalars(select(VerificationRequest.record).where(
            VerificationRequest.project_id == pid, VerificationRequest.status == "open", VerificationRequest.request_id != rid))
        if any(o.get("assignee") == ENGINE and check_id in o["checks"] and _live(o) for o in others):
            s.rollback()
            return {"ok": False, "error": "This check is already waiting or running."}
        s.commit()
    return {"ok": True, "request": rec}


def stop(where: Any, rid: str, by: str, *, agent: bool = False) -> dict[str, Any]:
    """Stop a run. One that has not started is stopped here; the engine stops one that has. A person
    may stop any run; an agent, only one an agent asked for."""
    from . import verification_requests as vr
    r = vr.get(rid)
    if r is None or r.get("assignee") != ENGINE or not vr._belongs(r, where, None):
        return {"ok": False, "error": "No run of this project has that id."}
    if agent and not r["requested"].get("agent"):
        return {"ok": False, "error": f"{r['requested']['by']} asked for this run, so a person stops it."}

    def apply(rec: dict[str, Any]) -> Optional[str]:
        if not _live(rec):
            return f"The run is already over ({RUN_STATES[rec['run']['state']].lower()})."
        rec["run"]["stop"] = {"by": (by or "").strip()[:120], "at": _now().isoformat()}
        if rec["run"]["state"] == "queued":
            _end(rec, "stopped", "Stopped before it started.")
        return None
    return vr._update(rid, apply)


def run_report(where: Any, project: str, rid: str) -> Optional[dict[str, Any]]:
    """One run as recorded: where it stands, what it established of its check, and each test that did
    not pass, with what its report says about it. None when the project has no such run."""
    from . import artifacts, run_records
    r = next((x for x in _requests(where) if x["id"] == rid), None)
    if r is None:
        return None
    run = r["run"]
    out = {"id": rid, "check": r["checks"][0], "requested": r["requested"], **run, "says": RUN_STATES[run["state"]],
           "over": not _live(r), "counts_as_evidence": run["state"] == "finished" and run.get("dirty") is False and bool(run.get("commit"))}
    if run.get("record"):
        rec = next((x for x in run_records.runs(project, mode="scoped") if x["file"] == run["record"]), None)
        try:
            out["not_passed"], out["not_shown"] = _not_passed(artifacts.read(rec["junit"])) if rec and rec["junit"] else ([], 0)
        except (OSError, ValueError, ET.ParseError):
            out["not_passed_unreadable"] = "The run's own report can no longer be read."
    return out


def _not_passed(raw: bytes) -> tuple[list[dict[str, str]], int]:
    """The cases of a kept report that failed, errored or were skipped, failures first, each with its
    message, cut to a size an agent can read; and how many are left out."""
    found = []
    for case in ET.fromstring(raw).iter("testcase"):
        for tag in ("failure", "error", "rerunFailure", "rerunError", "flakyFailure", "flakyError", "skipped"):
            if (e := case.find(tag)) is not None:
                text = "\n".join(x for x in ((e.get("message") or "").strip(), (e.text or "").strip()) if x)
                # The end of a traceback says what went wrong, so the end is what is kept.
                found.append({"test": ".".join(x for x in (case.get("classname"), case.get("name")) if x), "file": case.get("file") or "",
                              "outcome": "skipped" if tag == "skipped" else "errored" if tag == "error" else "failed",
                              "message": text if len(text) <= _MESSAGE else "…" + text[-_MESSAGE:]})
                break
    found.sort(key=lambda x: x["outcome"] == "skipped")
    return found[:_SHOWN], max(0, len(found) - _SHOWN)


def _end(rec: dict[str, Any], state: str, why: str = "") -> None:
    """The run is over. A run that returned nothing closes its request, saying why."""
    at = _now().isoformat()
    rec["run"].update(state=state, ended_at=at, **({"why": why} if why else {}))
    if state != "finished" and rec["status"] == "open":
        rec["status"] = "cancelled" if state == "stopped" else "closed"
        rec["closed"] = {"by": (rec["run"].get("stop") or {}).get("by") or ENGINE, "at": at, "reason": why}


def _startable(proj: Any, c: dict[str, Any], ok: dict[tuple[str, str], Any]) -> tuple[Optional[dict[str, Any]], str]:
    e, why = entry_for(proj, c)
    if e is None:
        return None, why
    if bad := _unsafe(c.get("test") or []):
        return None, f"{', '.join(map(repr, bad))} cannot be given to a command."
    if (e["id"], e["digest"]) not in ok:
        return None, f"How {e['id']} is started has not been accepted yet."
    return e, ""


def view(where: Any, proj: Any) -> dict[str, Any]:
    """What the console shows: each entry and whether it is accepted, the engine, and per check
    whether it can be run, why not, and its latest run."""
    ok = accepted(where)
    known = {i for i, _ in ok}
    latest: dict[str, dict[str, Any]] = {}
    for r in _requests(where):  # newest first
        for cid in r["checks"]:
            latest.setdefault(cid, {"request": r["id"], "requested": r["requested"], **r["run"]})
    eng, checks = engine_state(proj), {}
    for c in getattr(proj, "checks", []) or []:
        if c["kind"] in KINDS:
            e, why = _startable(proj, c, ok)
            checks[c["id"]] = {"entry": e and e["id"], "can_run": bool(e and eng["connected"]),
                               "why": why or ("" if eng["connected"] else "No Test & Eval engine is running."),
                               "run": latest.get(c["id"])}
    return {"entries": [{**e, "accepted": ok.get((e["id"], e["digest"])), "changed": e["id"] in known} for e in
                        getattr(proj, "test_eval", []) or []],
            "engine": eng, "checks": checks, "states": RUN_STATES}


# ── one run ──────────────────────────────────────────────────────────────────────────────

class CouldNotRun(Exception):
    """The tests gave no result that can be read as a pass or a failure."""


class Stopped(Exception):
    """A person, or the engine closing, stopped the run."""


def _argv(entry: dict[str, Any], tests: list[str], out: Path, root: Path) -> list[str]:
    argv: list[str] = []
    for a in entry["command"]:
        argv += tests if a == "{tests}" else [a.replace("{out}", str(out))]
    if "/" in argv[0] and not os.path.isabs(argv[0]):
        argv[0] = str(root / argv[0])  # the program is found from the project's folder
    return argv


def _batches(tests: list[str]) -> list[list[str]]:
    """The invocations a check needs. pytest's report says which module each case is in, so Python
    tests run together. Other reports often do not name the file, so each file runs on its own and its
    cases are known to be that file's; a case selector there (``file::title``) runs its whole file."""
    py = [t for t in dict.fromkeys(tests) if t.split("::")[0].endswith(".py")]
    rest = dict.fromkeys(t.split("::")[0] for t in tests if not t.split("::")[0].endswith(".py"))
    return ([py] if py else []) + [[t] for t in rest]


def _kill(p: subprocess.Popen) -> None:
    """End the command and everything it started: ask first, then force."""
    for sig, wait in ((signal.SIGTERM, _GRACE_S), (signal.SIGKILL, _GRACE_S)):
        try:
            os.killpg(p.pid, sig)
        except (ProcessLookupError, PermissionError):
            pass
        try:
            p.wait(wait)
        except subprocess.TimeoutExpired:
            continue
        if sig == signal.SIGKILL:
            return


def run_tests(entry: dict[str, Any], tests: list[str], root: Path, folder: Path, tick: Any = lambda: None) -> Path:
    """Run the entry's command on ``tests`` and return its report. ``tick`` is called while it runs
    and raises to stop it. Raises CouldNotRun when there is no report that can be trusted."""
    from .evidence import read_junit
    deadline, reports = time.monotonic() + entry["seconds"], []
    for n, batch in enumerate(_batches(tests)):
        out = folder / f"report-{n}.xml"
        try:
            p = subprocess.Popen(_argv(entry, batch, out, root), cwd=root, stdin=subprocess.DEVNULL, start_new_session=True)
        except OSError as e:
            raise CouldNotRun(f"The command did not start: {e.strerror or type(e).__name__}.") from e
        try:
            while p.poll() is None:
                tick()
                if time.monotonic() > deadline:
                    raise CouldNotRun(f"It was stopped at its limit of {entry['seconds']} seconds.")
                try:
                    p.wait(0.25)
                except subprocess.TimeoutExpired:
                    pass
        finally:
            _kill(p)  # also what a finished command left running
        if not out.is_file():
            raise CouldNotRun(f"The command ended with code {p.returncode} and wrote no report. Its output is in the engine's window.")
        try:
            obs = read_junit(out).observations
        except ValueError as e:
            raise CouldNotRun("The command's report is not JUnit XML that can be read.") from e
        if not obs:
            raise CouldNotRun(f"The report names no test (the command ended with code {p.returncode}).")
        if p.returncode != 0 and not any(o["outcome"] in ("failed", "errored") for o in obs):
            raise CouldNotRun(f"The command ended with code {p.returncode}, though its report shows no failure.")
        reports.append((batch, out))
    return _one_report(reports, root, folder)


def _one_report(reports: list[tuple[list[str], Path]], root: Path, folder: Path) -> Path:
    if len(reports) == 1 and reports[0][0][0].split("::")[0].endswith(".py"):
        return reports[0][1]
    top = ET.Element("testsuites")
    for batch, f in reports:
        doc = ET.fromstring(f.read_bytes())
        if not batch[0].split("::")[0].endswith(".py"):
            for case in doc.iter("testcase"):  # the one file this invocation was given
                case.set("file", batch[0])
        top.append(doc) if doc.tag == "testsuite" else top.extend(list(doc))
    out = folder / "report.xml"
    ET.ElementTree(top).write(out, encoding="utf-8", xml_declaration=True)
    return out


def _tree(root: Path) -> tuple[Optional[str], Optional[bool], Optional[str]]:
    """The commit checked out, whether anything is uncommitted, and the changes to tracked files."""
    from .run_records import _git
    st = _git(root, "status", "--porcelain")
    return _git(root, "rev-parse", "HEAD"), None if st is None else bool(st), _git(root, "status", "--porcelain", "-uno")


def _outcome(check: dict[str, Any], rec: dict[str, Any]) -> tuple[str, str]:
    """What the run says of the check itself, whatever code it ran on: passed, failed or inconclusive."""
    from .assessment import check_status
    st = check_status(check, rec, rec["failed"] + rec["errored"], [])
    if st["state"] == "failing":
        return "failed", st["basis"]
    ok = (st["evidence"].get("sufficiency") or {}).get("ok")
    return ("passed" if ok else "inconclusive"), st["basis"]


# ── the engine ───────────────────────────────────────────────────────────────────────────

class Engine:
    """Takes a project's requests one at a time, runs them, and returns what they recorded."""

    def __init__(self, project_file: Path, say: Any = print):
        self.file, self.say, self.closing = Path(project_file).resolve(), say, False
        proj = self._load()
        self.project, self.root = proj.project, Path(proj.root)
        self.since, self._beat_at, self._lock = _now().isoformat(), 0.0, None

    def _load(self) -> Any:
        from .registry import load_project
        return load_project(self.file)

    # presence
    def open(self) -> bool:
        """Become the project's engine; False when another one already is."""
        import fcntl
        f = _presence(self.project)
        f.parent.mkdir(parents=True, exist_ok=True)
        self._lock = open(f.with_suffix(".lock"), "w")
        try:
            fcntl.flock(self._lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self._lock.close()
            self._lock = None
            return False
        self.beat(force=True)
        self._recover()
        return True

    def close(self) -> None:
        if self._lock is not None:
            _presence(self.project).unlink(missing_ok=True)
            self._lock.close()
            self._lock = None

    def beat(self, force: bool = False) -> None:
        if not force and time.monotonic() - self._beat_at < _BEAT_S:
            return
        self._beat_at = time.monotonic()
        f = _presence(self.project)
        tmp = f.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps({"at": time.time(), "since": self.since, "pid": os.getpid()}), encoding="utf-8")
        os.replace(tmp, f)

    def _recover(self) -> None:
        """A run an earlier engine left unfinished is over: this one holds the project now."""
        from . import verification_requests as vr
        for r in _requests(self.file):
            if r["run"]["state"] == "running":
                vr._update(r["id"], lambda rec: _end(rec, "finished") if rec["returned"] else
                           _end(rec, "could_not_run", "The engine stopped before the run finished."))

    # work
    def serve(self) -> None:
        while not self.closing:
            self.beat()
            if not self.run_next():
                time.sleep(_POLL_S)

    def run_next(self) -> bool:
        """Run the oldest waiting request. False when none waits."""
        from . import verification_requests as vr
        waiting = [r for r in _requests(self.file) if r["run"]["state"] == "queued" and r["status"] == "open"]
        if not waiting:
            return False
        r = waiting[-1]

        def claim(rec: dict[str, Any]) -> Optional[str]:
            if rec["run"]["state"] != "queued":
                return "stopped"
            rec["run"].update(state="running", started_at=_now().isoformat())
            return None
        if not vr._update(r["id"], claim)["ok"]:
            return True
        self.say(f"{r['checks'][0]}: running ({r['id']}, asked for by {r['requested']['by']}{' (agent)' if r['requested'].get('agent') else ''})")
        try:
            result = self._execute(r)
            state, why = "finished", ""
        except CouldNotRun as e:
            result, state, why = {}, "could_not_run", str(e)
        except Stopped as e:
            result, state, why = {}, "stopped", str(e)
        except Exception as e:  # noqa: BLE001 -- the run is over either way, and its request says so
            result, state, why = {}, "could_not_run", f"The engine could not complete it ({type(e).__name__})."
            self.say(f"  {type(e).__name__}: {e}")

        def finish(rec: dict[str, Any]) -> None:
            rec["run"].update(result)
            _end(rec, state, why)
        vr._update(r["id"], finish)
        self.say(f"{r['checks'][0]}: {result.get('outcome') or RUN_STATES[state].lower()}" + (f". {why}" if why else "")
                 + (" (uncommitted changes: shown as your working copy, not evidence)" if result.get("dirty") else ""))
        return True

    def _tick(self, rid: str) -> Any:
        from . import verification_requests as vr
        last = [time.monotonic()]

        def tick() -> None:
            self.beat()
            if self.closing:
                raise Stopped("The engine was closed.")
            if time.monotonic() - last[0] >= _POLL_S:
                last[0] = time.monotonic()
                by = (((vr.get(rid) or {}).get("run") or {}).get("stop") or {}).get("by")
                if by is not None:
                    raise Stopped(f"Stopped by {by}." if by else "Stopped.")
        return tick

    def _execute(self, r: dict[str, Any]) -> dict[str, Any]:
        """The accepted command, run on the tests the project file names now."""
        from .run_records import record
        proj = self._load()
        c = next((x for x in proj.checks if x["id"] == r["checks"][0]), None)
        if c is None:
            raise CouldNotRun("The project no longer declares this check.")
        e, why = _startable(proj, c, accepted(self.file))
        if e is None:
            raise CouldNotRun(why)
        if e["digest"] != r["run"]["digest"]:
            raise CouldNotRun("How it is started changed after the run was asked for. Ask again.")
        commit, dirty, tracked = _tree(self.root)
        with tempfile.TemporaryDirectory(prefix="conjecture-test-eval-") as d:
            report = run_tests(e, c["test"], self.root, Path(d), self._tick(r["id"]))
            after, _, tracked_after = _tree(self.root)
            # Evidence is of one known commit: code changed during the run is not that.
            dirty = dirty is not False or after != commit or tracked_after != tracked
            about = {"request": r["id"], "entry": e["id"], "digest": e["digest"], "check": c["id"], "tests": list(c["test"])}
            name, rec = record(self.project, report, mode="scoped", root=self.root, commit=commit, correlation=r["id"],
                               dirty=dirty, test_eval=about, judge=lambda rr: _outcome(c, rr))
        outcome, basis = _outcome(c, {**rec, "file": name})
        return {"record": name, "commit": commit, "dirty": dirty, "outcome": outcome, "basis": basis,
                "tests_run": rec["tests_run"], "failures": rec["failures"] + rec["errors"]}


def try_entries(project_file: Path, say: Any = print) -> bool:
    """One test per accepted entry, to see that its command starts and its report comes back. Nothing
    is recorded. True when every entry worked."""
    from .evidence import read_junit, run_record_from_junit
    from .registry import load_project
    proj = load_project(Path(project_file).resolve())
    ok, good = accepted(proj.file), bool(proj.test_eval)
    for e in proj.test_eval:
        c = next((x for x in proj.checks if x["test"] and _startable(proj, x, ok)[0] == e), None)
        if (e["id"], e["digest"]) not in ok:
            good, says = False, "not accepted yet: a person accepts it in the console"
        elif c is None:
            good, says = False, "no check uses it, so there is no test to try"
        else:
            one = {**c, "test": c["test"][:1]}
            try:
                with tempfile.TemporaryDirectory(prefix="conjecture-test-eval-") as d:
                    src = read_junit(run_tests(e, one["test"], Path(proj.root), Path(d)))
                rec = {**run_record_from_junit(src, mode="scoped"), "test_eval": {"check": c["id"]}, "file": "this run"}
                outcome, basis = _outcome(one, rec)
                named = outcome != "inconclusive" or "skipped" in basis
                good = good and named
                says = f"works: {one['test'][0]} {outcome}" if named else f"the report does not name {one['test'][0]}"
            except CouldNotRun as x:
                good, says = False, str(x)
        say(f"{e['id']}: {says}")
    return good


def main(action: str = "", project_file: Optional[str] = None) -> int:
    """``conjecture test-eval``: be the project's engine until interrupted; ``check``: try each entry."""
    from .project_init import known_projects
    from .registry import find_project_file, load_project
    f = Path(project_file) if project_file else find_project_file()
    if f is None or not f.is_file():
        print("No conjecture.yaml here. Run this in the project's folder.", file=sys.stderr)
        return 2
    proj = load_project(f)
    if mine := [p for p in proj.problems if "test_eval" in p]:
        print("The declaration has problems:\n  " + "\n  ".join(mine), file=sys.stderr)
        return 2
    if not proj.test_eval:
        print("conjecture.yaml does not say how the project's tests are started (test_eval).", file=sys.stderr)
        return 2
    if action == "check":
        return 0 if try_entries(f) else 1
    eng = Engine(f, say=lambda m: print(m, flush=True))
    if not eng.open():
        print(f"An engine is already running for {eng.project}.", file=sys.stderr)
        return 2

    def close(*_: Any) -> None:
        eng.closing = True
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, close)
    try:
        eng.say(f"Test & Eval engine for {eng.project}, in {eng.root}. Runs asked for by a person in the console, or by the project's coding agent, start here. Ctrl-C ends it.")
        ok = accepted(eng.file)
        for e in proj.test_eval:
            state = "accepted" if (e["id"], e["digest"]) in ok else "waits for a person to accept it in the console"
            eng.say(f"  {e['id']}: {shlex.join(e['command'])}  [{state}]")
        if proj.project not in known_projects():
            eng.say("  A console shows this project once it is registered there (conjecture project register), or when it is the console's own.")
        eng.serve()
    finally:
        eng.close()
    return 0


__all__ = ["Engine", "accept", "accepted", "engine_state", "entry_for", "main", "parse_entries", "request", "run_report", "run_tests",
           "stop", "try_entries", "view"]
