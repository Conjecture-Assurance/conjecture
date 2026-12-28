"""Test & Eval: a person starts a project's own tests, and what comes back counts only when it should.
Each test runs the real engine on a real repository; the project's test command is a small script
unless the point is a real test runner."""
from __future__ import annotations

import http.client
import json
import shutil
import subprocess
import sys
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from conjecture_behaviour_runner import testeval as te
from conjecture_behaviour_runner import verification_requests as vr
from conjecture_behaviour_runner.assessment import assess_project
from conjecture_behaviour_runner.registry import load_project
from conjecture_behaviour_runner.run_records import record, runs

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
# Reads mode.txt, so a test decides what the project's command does.
FAKE = '''
import pathlib, sys, time
out, tests = sys.argv[1], sys.argv[2:]
mode = pathlib.Path("mode.txt").read_text().strip()
if mode == "hang":
    pathlib.Path(out + ".started").write_text("")
    time.sleep(60)
if mode == "silent":
    sys.exit(3)
if mode == "edits":
    pathlib.Path("app.py").write_text("changed = 1")
bad = "<failure message='no'/>" if mode == "fail" else ""
cases = "".join(f"<testcase classname='{t[:-3].replace('/', '.')}' name='test_x'>{bad}</testcase>" for t in tests)
if mode == "elsewhere":
    cases = "<testcase classname='tests.test_other' name='test_x'/>"
pathlib.Path(out).write_text(f"<testsuite name='s'>{cases}</testsuite>")
sys.exit(1 if mode in ("fail", "crash") else 0)
'''


def _git(repo, *a):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a], cwd=repo, check=True, capture_output=True)


def _commit(repo, msg="x"):
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", msg)


def _write(repo, seconds=30, command=None, checks="[{id: ck, lens: safety, test: tests/test_a.py}]"):
    cmd = json.dumps(command or [sys.executable, "fake.py", "{out}", "{tests}"])
    (repo / "conjecture.yaml").write_text(
        f"project: demo\nchecks: {checks}\ntest_eval:\n  - {{id: unit, kind: test, start: {{command: {cmd}}}, "
        f"returns: junit, limits: {{seconds: {seconds}}}}}\n")


@pytest.fixture()
def repo(tmp_path):
    r = tmp_path / "repo"
    (r / "tests").mkdir(parents=True)
    (r / "tests" / "test_a.py").write_text("def test_x(): pass\n")
    (r / "app.py").write_text("changed = 0")
    (r / "fake.py").write_text(FAKE)
    (r / "mode.txt").write_text("pass")
    _write(r)
    _git(r, "init", "-q")
    _commit(r)
    return r


@pytest.fixture()
def engine(repo):
    e = te.Engine(repo / "conjecture.yaml", say=lambda m: None)
    assert e.open()
    yield e
    e.close()


def _proj(repo):
    return load_project(repo / "conjecture.yaml")


def _accept(repo):
    p = _proj(repo)
    r = te.accept(p.file, p, "unit", p.test_eval[0]["digest"], "A. Owner")
    assert r["ok"], r


def _ask(repo, check="ck"):
    p = _proj(repo)
    r = te.request(p.file, p, check, "A. Owner")
    assert r["ok"], r
    return r["request"]["id"]


def _run(repo, engine, mode="pass", commit=True):
    if (repo / "mode.txt").read_text() != mode:
        (repo / "mode.txt").write_text(mode)
    if commit and subprocess.run(["git", "status", "--porcelain"], cwd=repo, capture_output=True).stdout:
        _commit(repo, mode)
    rid = _ask(repo)
    assert engine.run_next()
    return vr.get(rid)


def _standing(repo, check="ck"):
    return next(c for c in assess_project(_proj(repo), home=False)["checks"] if c["id"] == check)


# ── the declaration ──────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("change, says", [
    ({"start": {"command": "pytest {tests}"}}, "never a shell line"),
    ({"start": {"command": ["pytest", "{tests}"]}}, "{out}"),
    ({"start": {"command": ["pytest", "{out}"]}}, "{tests}"),
    ({"start": {"command": ["pytest", "-k{tests}", "{out}"]}}, "of its own"),
    ({"start": {"command": ["pytest", "{tests}", "{out}", "{branch}"]}}, "{branch}"),
    ({"limits": {}}, "limits"),
    ({"limits": {"seconds": True}}, "limits"),
    ({"kind": "eval"}, "kind"),
    ({"env": {"TOKEN": "x"}}, "'env'"),
])
def test_an_entry_that_is_not_understood_is_a_problem_and_never_runs(change, says):
    good = {"id": "unit", "kind": "test", "start": {"command": ["pytest", "{tests}", "--junitxml={out}"]},
            "returns": "junit", "limits": {"seconds": 5}}
    problems: list[str] = []
    assert len(te.parse_entries([good], [], problems)) == 1 and not problems
    assert te.parse_entries([{**good, **change}], [], problems) == []
    assert any(says in p for p in problems), problems


def test_two_entries_need_the_check_to_name_one():
    class P:
        test_eval = [{"id": "a", "kind": "test"}, {"id": "b", "kind": "test"}]
    e, why = te.entry_for(P, {"kind": "test"})
    assert e is None and "a and b" in why
    assert te.entry_for(P, {"kind": "test", "test_eval": "b"})[0]["id"] == "b"


# ── who may start what ───────────────────────────────────────────────────────────────────

def test_nothing_runs_until_a_person_accepts_the_entry_and_a_changed_one_waits_again(repo, engine):
    p = _proj(repo)
    assert "not been accepted" in te.request(p.file, p, "ck", "A. Owner")["error"]
    assert "changed after it was shown" in te.accept(p.file, p, "unit", "0" * 16, "A. Owner")["error"]
    _accept(repo)
    rid = _ask(repo)
    _write(repo, seconds=31)  # changed between asking and running
    engine.run_next()
    r = vr.get(rid)
    assert r["run"]["state"] == "could_not_run" and "not been accepted" in r["run"]["why"] and not runs("demo")


def test_a_run_needs_a_running_engine_and_one_project_has_one(repo):
    _accept(repo)
    p = _proj(repo)
    assert "No Test & Eval engine" in te.request(p.file, p, "ck", "A. Owner")["error"]
    first, second = (te.Engine(p.file, say=lambda m: None) for _ in range(2))
    assert first.open() and not second.open()
    assert te.view(p.file, p)["checks"]["ck"]["can_run"]
    _ask(repo)
    assert "already waiting" in te.request(p.file, p, "ck", "A. Owner")["error"]
    first.close()
    v = te.view(p.file, p)
    assert not v["engine"]["connected"] and not v["checks"]["ck"]["can_run"] and "conjecture test-eval" in v["engine"]["start"]


@pytest.mark.parametrize("name", ["--rootdir=/", "/etc/x.py", "../other/test_a.py"])
def test_a_test_name_that_is_an_option_or_outside_the_project_is_refused(repo, engine, name):
    _write(repo, checks=f"[{{id: ck, lens: safety, test: '{name}'}}]")
    _accept(repo)
    p = _proj(repo)
    assert "cannot be given to a command" in te.request(p.file, p, "ck", "A. Owner")["error"]


def test_arguments_reach_the_command_as_written_never_through_a_shell(repo, engine, tmp_path):
    code = "import sys,runpy; open('args.txt','w').write(repr(sys.argv[1])); sys.argv=['fake.py']+sys.argv[2:]; runpy.run_path('fake.py', run_name='__main__')"
    _write(repo, command=[sys.executable, "-c", code, "$(touch hacked); *", "{out}", "{tests}"])
    _accept(repo)
    _run(repo, engine)
    assert (repo / "args.txt").read_text() == repr("$(touch hacked); *") and not (repo / "hacked").exists()


# ── what counts ──────────────────────────────────────────────────────────────────────────

def test_a_run_on_committed_code_establishes_its_own_check_only(repo, engine):
    _write(repo, checks="[{id: ck, lens: safety, test: tests/test_a.py}, {id: other, lens: safety, test: tests/test_a.py}]")
    _accept(repo)
    assert _standing(repo)["state"] == "not_run"
    r = _run(repo, engine)
    assert (r["status"], r["run"]["state"], r["run"]["outcome"], r["run"]["dirty"]) == ("returned", "finished", "passed", False)
    assert r["returned"][0]["results"][0]["outcome"] == "passed" and r["returned"][0]["about_requested_revision"]
    c = _standing(repo)
    assert c["state"] == "passing" and "own tests" in c["evidence"]["scope"]["says"]
    assert _standing(repo, "other")["state"] == "not_run", "a partial run updates only the check it was asked for"
    assert assess_project(_proj(repo), home=False)["check_runs"]["ck"]["commit"] == r["run"]["commit"]


def test_a_run_on_uncommitted_code_is_shown_and_is_not_evidence(repo, engine):
    _accept(repo)
    (repo / "app.py").write_text("changed = 2")
    r = _run(repo, engine, commit=False)
    assert r["run"]["outcome"] == "passed" and r["run"]["dirty"] is True
    assert _standing(repo)["state"] == "not_run"


def test_code_that_changed_during_the_run_is_not_evidence_of_the_commit(repo, engine):
    _accept(repo)
    assert _run(repo, engine, "edits")["run"]["dirty"] is True
    assert _standing(repo)["state"] == "not_run"


def test_a_failure_cannot_be_repeated_away_but_a_fix_replaces_it(repo, engine):
    _accept(repo)
    (repo / ".gitignore").write_text("mode.txt\n")
    _git(repo, "rm", "-q", "--cached", "mode.txt")
    assert _run(repo, engine, "fail")["run"]["outcome"] == "failed"
    assert _standing(repo)["state"] == "failing"
    assert _run(repo, engine, "pass")["run"]["outcome"] == "passed"
    c = _standing(repo)
    assert c["state"] == "failing" and "not dependable" in c["basis"] and len(runs("demo")) == 2
    (repo / "app.py").write_text("changed = 3")
    _run(repo, engine, "pass")
    assert _standing(repo)["state"] == "passing"


def test_a_newer_full_run_decides_over_an_older_run_of_the_check(repo, engine, tmp_path):
    _accept(repo)
    _run(repo, engine)
    (repo / "app.py").write_text("changed = 4")
    _commit(repo)
    x = tmp_path / "full.xml"
    x.write_text("<testsuite><testcase classname='tests.test_a' name='test_x'><failure/></testcase></testsuite>")
    record("demo", x, mode="full", root=repo)
    assert _standing(repo)["state"] == "failing"


# ── could not run ────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("mode, says", [("silent", "code 3 and wrote no report"), ("crash", "shows no failure")])
def test_no_trustworthy_report_is_neither_a_pass_nor_a_failure(repo, engine, mode, says):
    _accept(repo)
    _run(repo, engine)
    r = _run(repo, engine, mode)
    assert r["run"]["state"] == "could_not_run" and says in r["run"]["why"] and r["status"] == "closed"
    assert _standing(repo)["state"] == "passing", "the check is as it was"


def test_a_report_about_other_tests_establishes_nothing(repo, engine):
    _accept(repo)
    assert _run(repo, engine, "elsewhere")["run"]["outcome"] == "inconclusive"
    assert _standing(repo)["state"] == "insufficient"


def test_a_run_ends_at_its_limit(repo, engine):
    _write(repo, seconds=1)
    _accept(repo)
    t = time.monotonic()
    r = _run(repo, engine, "hang")
    assert r["run"]["state"] == "could_not_run" and "limit of 1 seconds" in r["run"]["why"] and time.monotonic() - t < 10


def test_a_person_stops_a_run_and_one_that_waits(repo, engine):
    _accept(repo)
    p = _proj(repo)
    rid = _ask(repo)
    assert te.stop(p.file, rid, "A. Owner")["ok"] and vr.get(rid)["run"]["state"] == "stopped"
    assert not engine.run_next()
    (repo / "mode.txt").write_text("hang")
    rid = _ask(repo)
    t = threading.Thread(target=engine.run_next)
    t.start()
    while vr.get(rid)["run"]["state"] != "running":
        time.sleep(0.05)
    assert te.stop(p.file, rid, "A. Owner")["ok"]
    t.join(15)
    r = vr.get(rid)
    assert r["run"]["state"] == "stopped" and r["status"] == "cancelled" and "A. Owner" in r["run"]["why"]
    assert "already over" in te.stop(p.file, rid, "A. Owner")["error"]


def test_a_run_its_engine_abandoned_is_closed_by_the_next_engine(repo):
    _accept(repo)
    e = te.Engine(repo / "conjecture.yaml", say=lambda m: None)
    e.open()
    rid = _ask(repo)
    vr._update(rid, lambda rec: rec["run"].update(state="running"))
    e.close()
    e = te.Engine(repo / "conjecture.yaml", say=lambda m: None)
    e.open()
    e.close()
    assert "engine stopped" in vr.get(rid)["run"]["why"]


def test_only_the_engine_answers_its_request(repo, engine, tmp_path):
    _accept(repo)
    rid = _ask(repo)
    x = tmp_path / "r.xml"
    x.write_text("<testsuite><testcase classname='tests.test_a' name='test_x'/></testsuite>")
    with pytest.raises(ValueError, match="engine's to answer"):
        record("demo", x, mode="scoped", root=repo, correlation=rid)
    assert vr.for_assignee(repo / "conjecture.yaml", "admin", roles=["verifier"]) == [], "nobody else is asked for it"


# ── real test runners, and two unrelated projects ────────────────────────────────────────

def test_a_pytest_project_round_trip_including_the_consoles_own_project(repo, engine, monkeypatch):
    monkeypatch.setenv("CONJECTURE_PROJECT", str(repo / "conjecture.yaml"))
    (repo / ".gitignore").write_text("__pycache__/\n.pytest_cache/\n")
    _write(repo, command=[sys.executable, "-m", "pytest", "-q", "{tests}", "--junitxml={out}"])
    _accept(repo)
    said: list[str] = []
    assert te.try_entries(repo / "conjecture.yaml", said.append) and "works" in said[0] and not runs("demo")
    assert _run(repo, engine)["run"]["outcome"] == "passed"
    assert next(c for c in assess_project(load_project(), home=True)["checks"])["state"] == "passing"


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node 20 or later")
def test_a_javascript_project_connects_without_code(tmp_path):
    r = tmp_path / "js"
    shutil.copytree(EXAMPLES / "javascript", r)
    _git(r, "init", "-q")
    _commit(r)
    _accept(r)
    e = te.Engine(r / "conjecture.yaml", say=lambda m: None)
    assert e.open()
    try:
        _ask(r, "refund_within_payment")
        e.run_next()
        assert _standing(r, "refund_within_payment")["state"] == "passing"
        assert _standing(r, "approval_enforced")["state"] == "not_run"
        src = r / "src" / "refund.mjs"
        src.write_text(src.read_text().replace("asked > APPROVAL_LIMIT", "asked > 100000"))
        _commit(r)
        _ask(r, "approval_enforced")
        e.run_next()
        assert _standing(r, "approval_enforced")["state"] == "failing"
        assert _standing(r, "refund_within_payment")["state"] == "passing"
    finally:
        e.close()


# ── through the agent's door ─────────────────────────────────────────────────────────────

def _agent(repo, op, **args):
    from conjecture_behaviour_runner import agent_api
    return agent_api.call(op, {**args, "project": str(repo / "conjecture.yaml")}, door="mcp")


def test_an_agent_asks_for_a_run_and_reads_what_failed(repo, engine):
    _accept(repo)
    (repo / "mode.txt").write_text("fail")
    _commit(repo)
    seen = _agent(repo, "runnable_checks")
    assert seen["ok"] and seen["engine"]["connected"]
    assert [(c["id"], c["can_run"], c["test"]) for c in seen["checks"]] == [("ck", True, ["tests/test_a.py"])]
    asked = _agent(repo, "request_test_run", check="ck", author="person:claude")
    assert asked["ok"], asked
    waiting = _agent(repo, "get_test_run", id=asked["id"])
    assert (waiting["state"], waiting["over"], waiting["counts_as_evidence"]) == ("queued", False, False)
    assert waiting["requested"]["agent"] and waiting["requested"]["by"] == "claude", "an agent is on record as one"
    assert engine.run_next()
    r = _agent(repo, "get_test_run", id=asked["id"])
    assert (r["state"], r["outcome"], r["over"], r["counts_as_evidence"]) == ("finished", "failed", True, True)
    assert [(x["test"], x["outcome"], x["message"]) for x in r["not_passed"]] == [("tests.test_a.test_x", "failed", "no")]
    assert _agent(repo, "runnable_checks")["checks"][0]["run"]["outcome"] == "failed"


def test_an_agents_run_on_uncommitted_code_does_not_count(repo, engine):
    _accept(repo)
    (repo / "app.py").write_text("changed = 2")
    rid = _agent(repo, "request_test_run", check="ck", author="claude")["id"]
    engine.run_next()
    r = _agent(repo, "get_test_run", id=rid)
    assert r["outcome"] == "passed" and r["counts_as_evidence"] is False and r["not_passed"] == []


def test_an_agent_cannot_have_an_unaccepted_command_run(repo, engine):
    r = _agent(repo, "request_test_run", check="ck", author="claude")
    assert not r["ok"] and "not been accepted" in r["error"]
    assert not engine.run_next()
    # Nothing it can send stands in for the acceptance, or changes the command or its limit.
    r = _agent(repo, "request_test_run", check="ck", author="claude", digest=_proj(repo).test_eval[0]["digest"], seconds=9999, command=["x"])
    assert not r["ok"] and not te.accepted(repo / "conjecture.yaml")
    assert not _agent(repo, "request_test_run", check="ck", author="")["ok"], "an unnamed agent is refused"


def test_an_agent_stops_its_own_run_and_not_a_persons(repo, engine):
    _accept(repo)
    theirs = _ask(repo)
    r = _agent(repo, "stop_test_run", id=theirs, author="claude")
    assert not r["ok"] and "A. Owner" in r["error"] and vr.get(theirs)["run"]["state"] == "queued"
    assert engine.run_next()
    mine = _agent(repo, "request_test_run", check="ck", author="claude")["id"]
    assert _agent(repo, "stop_test_run", id=mine, author="claude")["ok"]
    assert _agent(repo, "get_test_run", id=mine)["state"] == "stopped" and not engine.run_next()


def test_a_run_is_read_only_from_its_own_project(repo, engine, tmp_path):
    _accept(repo)
    rid = _agent(repo, "request_test_run", check="ck", author="claude")["id"]
    other = tmp_path / "other"
    other.mkdir()
    (other / "conjecture.yaml").write_text("project: other\n")
    for op, more in (("get_test_run", {}), ("stop_test_run", {"author": "claude"})):
        assert not _agent(other, op, id=rid, **more)["ok"], op


def test_a_long_report_reaches_an_agent_cut_to_size_failures_first():
    cases = "".join(f"<testcase classname='t' name='s{i}'><skipped message='later'/></testcase>" for i in range(te._SHOWN))
    long = "x" * 5000 + " AssertionError: the end"
    shown, left = te._not_passed(f"<testsuite><testcase name='ok'/>{cases}<testcase classname='t' name='bad'><failure>{long}</failure></testcase></testsuite>".encode())
    assert (shown[0]["test"], shown[0]["outcome"]) == ("t.bad", "failed") and shown[0]["message"].endswith("the end")
    assert len(shown[0]["message"]) == te._MESSAGE + 1 and (len(shown), left) == (te._SHOWN, 1)


def test_the_skill_names_only_operations_that_exist():
    import re

    from conjecture_behaviour_runner import agent_api, skills
    s = skills.get_skill("conjecture-test-and-eval")
    assert s and s["problems"] == []
    named = set(re.findall(r"`([a-z]+(?:_[a-z]+)+)`", s["body"])) - {"test_eval", "project_file", "not_passed", "could_not_run", "counts_as_evidence"}
    assert named >= {"runnable_checks", "request_test_run", "get_test_run", "stop_test_run"} and named <= set(agent_api.OPERATIONS), named


# ── through the console ──────────────────────────────────────────────────────────────────

def test_the_console_accepts_and_asks_for_a_signed_in_person_with_the_role(repo, engine, monkeypatch):
    from conjecture_behaviour_runner import console_auth as ca
    from conjecture_behaviour_runner.ui_server import _make_handler
    monkeypatch.setenv("CONJECTURE_PROJECT", str(repo / "conjecture.yaml"))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler())
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    port = httpd.server_address[1]

    def call(method, path, body=None, cookie=""):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
        c.request(method, path, json.dumps(body) if body is not None else None,
                  {"Host": f"127.0.0.1:{port}", "Origin": f"http://127.0.0.1:{port}", "Cookie": cookie, "Content-Type": "application/json"})
        r = c.getresponse()
        return r.status, json.loads(r.read())
    roles = ["verifier"]
    monkeypatch.setattr(ca, "roles_of", lambda u: roles)
    try:
        assert call("POST", "/api/test-eval/run", {"check": "ck"})[0] == 401
        me = f"{ca.SESSION_COOKIE}={ca.sign_in('admin', 'admin')}"
        entry = call("GET", "/api/test-eval", cookie=me)[1]["entries"][0]
        assert entry["accepted"] is None
        accept = ("POST", "/api/test-eval/accept", {"entry": "unit", "digest": entry["digest"]}, me)
        assert call(*accept)[0] == 403
        roles.append("assurance_owner")
        assert call(*accept)[0] == 200
        assert call("GET", "/api/test-eval", cookie=me)[1]["entries"][0]["accepted"]["by"] == "admin"
        assert call("GET", "/api/governance", cookie=me)[1]["items"] == [], "it is no waiver, risk acceptance or release"
        st, r = call("POST", "/api/test-eval/run", {"check": "ck"}, me)
        assert st == 200 and r["request"]["requested"]["by"] == "admin"
        engine.run_next()
        assert call("GET", "/api/test-eval", cookie=me)[1]["checks"]["ck"]["run"]["outcome"] == "passed"
        # A generic verdict cannot stand in for the acceptance.
        assert call("POST", "/api/verdicts", {"subject_type": te.ACCEPTANCE, "subject_key": "unit"}, me)[0] == 400
    finally:
        httpd.shutdown()
        httpd.server_close()
