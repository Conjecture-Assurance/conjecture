"""Verification requests: a campaign asks for evidence it does not produce itself, and evidence comes
back under the request's correlation id (docs/console-assurance-lifecycle.md §7)."""
from datetime import datetime, timezone
from types import SimpleNamespace

from conjecture_behaviour_runner import campaigns as cp
from conjecture_behaviour_runner import verification_requests as vr

T0 = datetime(2026, 12, 1, tzinfo=timezone.utc)
REG = {"project": "demo",
       "failure_modes": [{"key": "a", "applicability_state": "applicable", "domain": "governance"},
                         {"key": "b", "applicability_state": "applicable", "domain": "cognition"},
                         {"key": "c", "applicability_state": "applicable", "domain": "cognition"}]}
JUNIT = ('<testsuite name="s" tests="1" failures="0" errors="0" timestamp="2026-12-01T00:00:00">'
         '<testcase classname="tests.test_a" name="test_x" file="tests/test_a.py"/></testsuite>')


def _assess(p):
    return {"policy": dict(p.assessment), "checks": [
        {"id": "ck_a", "lens": "security", "exercises": ["a"], "state": "passing"},
        {"id": "ck_b", "lens": "safety", "detects": ["b"], "state": "failing"}]}


def _setup(tmp_path, where=None):
    f = tmp_path / "conjecture.yaml"
    f.write_text("project: demo\nchecks: [{id: ck_a, test: tests/test_a.py}, {id: ck_b, test: tests/test_b.py}]\n")
    proj = SimpleNamespace(root=tmp_path, file=f, problems=[], categories=[], assessment={},
                           checks=[{"id": "ck_a"}, {"id": "ck_b"}])
    where = where or f
    cp.create(where, {"name": "Release"}, now=T0)
    # A plan is confirmed against an accepted baseline (stage dependency).
    assert cp.accept_baseline(where, proj, "A. Owner", now=T0)["ok"]
    return where, proj


def test_a_request_asks_for_what_the_confirmed_plan_has_not_established(tmp_path):
    where, proj = _setup(tmp_path)
    r = vr.create(where, "release", proj, REG, _assess, kind="penetration_test", by="A. Owner")
    assert not r["ok"] and "not confirmed" in r["error"]
    cp.confirm_plan(where, "release", "A. Maintainer", proj=proj, now=T0)
    r = vr.create(where, "release", proj, REG, _assess, kind="penetration_test", by="A. Owner",
                  assignee="External tester", due="2026-12-20", now=T0)
    q = r["request"]
    assert r["ok"] and vr.is_request_id(q["id"]) and q["status"] == "open" and q["plan_version"] == 1
    # a is established (ck_a passes) and b failed (ck_b fails): both have eligible evidence. Only c,
    # which no check binds, is outstanding.
    assert q["obligations"] == ["c"] and q["checks"] == [] and q["unbound_obligations"] == ["c"]
    again = vr.create(where, "release", proj, REG, _assess, kind="test", by="A", keys=["b", "c"])["request"]
    assert again["checks"] == ["ck_b"] and again["unbound_obligations"] == ["c"], "a failed obligation may be re-verified"
    assert q["assignee"] == "External tester" and q["due"] == "2026-12-20"
    assert set(q["scope"]) == {"commit", "baseline_version", "declaration_digest"}
    assert {x["id"] for x in vr.requests(where, "release")} == {q["id"], again["id"]}


def test_a_request_is_refused_what_the_campaign_does_not_hold(tmp_path):
    where, proj = _setup(tmp_path)
    cp.confirm_plan(where, "release", "A. Maintainer", proj=proj, now=T0)
    ask = lambda **kw: vr.create(where, "release", proj, REG, _assess, **{"kind": "test", "by": "A", **kw})  # noqa: E731
    assert "one of" in ask(kind="vibes")["error"]
    assert "Say who" in ask(by=" ")["error"]
    assert "YYYY-MM-DD" in ask(due="next week")["error"]
    assert "does not include z" in ask(keys=["z"])["error"]
    assert "does not use the check ck_z" in ask(keys=["b"], checks=["ck_z"])["error"]
    assert ask(keys=["a"])["request"]["checks"] == ["ck_a"], "a named obligation may be re-verified"


def test_evidence_returns_under_the_correlation_id_with_its_provenance(tmp_path):
    where, proj = _setup(tmp_path)
    cp.confirm_plan(where, "release", "A. Maintainer", proj=proj, now=T0)
    q = vr.create(where, "release", proj, REG, _assess, kind="penetration_test", by="A. Owner", keys=["b", "c"])["request"]
    assert "source" in vr.return_evidence(q["id"], provenance={}, where=where)["error"]
    assert "did not ask for a" in vr.return_evidence(
        q["id"], provenance={"source": "pentest"}, results=[{"obligation": "a", "outcome": "passed"}], where=where)["error"]
    assert "outcome" in vr.return_evidence(
        q["id"], provenance={"source": "pentest"}, results=[{"check": "ck_b", "outcome": "fine"}], where=where)["error"]
    r = vr.return_evidence(q["id"], provenance={"source": "pentest", "by": "Acme Security"}, commit="abc",
                           results=[{"check": "ck_b", "outcome": "failed", "detail": "tool call escaped its grant"}],
                           where=where, now=T0)
    ret = r["request"]["returned"][0]
    assert r["ok"] and r["request"]["status"] == "returned" and ret["provenance"]["by"] == "Acme Security"
    assert ret["about_requested_revision"] in (False, None), "a different commit is recorded, never assumed"
    other = tmp_path / "other"
    other.mkdir()
    o_where, _ = _setup(other, where="other")
    assert not vr.return_evidence(q["id"], provenance={"source": "x"}, where=o_where)["ok"], "only its own project"
    assert not vr.close(q["id"], "B", where=o_where)["ok"]
    assert "why" in vr.close(q["id"], "A. Owner", cancel=True, where=where)["error"]
    assert vr.close(q["id"], "A. Owner", where=where)["request"]["status"] == "closed"
    assert "closed" in vr.return_evidence(q["id"], provenance={"source": "late"}, where=where)["error"]


def test_a_recorded_test_run_answers_the_request_it_names(tmp_path):
    from conjecture_behaviour_runner import run_records
    where, proj = _setup(tmp_path, where="acme")
    cp.confirm_plan(where, "release", "A. Maintainer", proj=proj, now=T0)
    q = vr.create(where, "release", proj, REG, _assess, kind="test", by="CI")["request"]
    j = tmp_path / "junit.xml"
    j.write_text(JUNIT)
    try:
        run_records.record("other", j, mode="full", root=tmp_path, commit="abc", correlation=q["id"])
        raise AssertionError("another project's run must not answer the request")
    except ValueError as e:
        assert "No verification request of this project" in str(e)
    name, rec = run_records.record("acme", j, mode="full", root=tmp_path, commit="abc", correlation=q["id"])
    assert rec["correlation_id"] == q["id"]
    got = vr.get(q["id"])
    assert got["status"] == "returned" and got["returned"][0]["provenance"]["run"] == name
    assert got["returned"][0]["provenance"]["source"] == "test_run" and got["returned"][0]["commit"] == "abc"


def test_returned_evidence_is_judged_present_and_eligible_and_counts_in_assurance(tmp_path):
    where, proj = _setup(tmp_path)
    cp.confirm_plan(where, "release", "A. Maintainer", proj=proj, now=T0)
    c = cp.load(where, "release")
    ob = cp.obligations(REG, _assess(proj), c, vr.requests(where, "release"))
    assert ob["evidence"] == {**ob["evidence"], "required": 3, "present": 2, "eligible": 2, "outstanding": 1}
    assert (ob["assurance"]["established"], ob["assurance"]["failed"], ob["assurance"]["unproven"]) == (1, 1, 1)
    q = vr.create(where, "release", proj, REG, _assess, kind="manual_inspection", by="A")["request"]
    vr.return_evidence(q["id"], provenance={"source": "QA"}, results=[{"obligation": "c", "outcome": "inconclusive"}], where=where)
    ob = cp.obligations(REG, _assess(proj), c, vr.requests(where, "release"))
    assert ob["evidence"]["present"] == 3 and ob["evidence"]["eligible"] == 2, "present is not eligible"
    # Each ineligible record also names its cause (campaigns: evidence readiness); the reason is what is held here.
    assert [{k: x[k] for k in ("key", "source", "reason")} for x in ob["evidence"]["ineligible"]] == [
        {"key": "c", "source": f"request:{q['id']} (QA)", "reason": "the result is inconclusive"}]
    vr.return_evidence(q["id"], provenance={"source": "QA"}, results=[{"obligation": "c", "outcome": "passed"}], where=where)
    ob = cp.obligations(REG, _assess(proj), c, vr.requests(where, "release"))
    assert ob["evidence"]["outstanding"] == 0 and ob["assurance"]["established"] == 2 and ob["assurance"]["unproven"] == 0


def test_a_failing_check_fails_an_obligation_another_check_passes(tmp_path):
    def both(p):
        return {"policy": {}, "checks": [{"id": "ck_a", "exercises": ["a"], "state": "passing"},
                                         {"id": "ck_x", "detects": ["a"], "state": "failing"},
                                         {"id": "ck_s", "detects": ["b"], "state": "stale", "basis": "passing 40 days old; allowed 7"}]}
    ob = cp.obligations(REG, both(None))
    assert ob["assurance"]["failed_keys"] == ["a"] and "a" not in ob["established_keys"]
    assert [{k: x[k] for k in ("key", "source", "reason")} for x in ob["evidence"]["ineligible"]] == [
        {"key": "b", "source": "check:ck_s", "reason": "passing 40 days old; allowed 7"}]


def test_a_request_reaches_whoever_does_the_work(tmp_path, monkeypatch):
    """A request is not a note to ourselves: one addressed to the project's coding agent is what the
    agent operation lists, with how to return the evidence; one addressed to a person is theirs; one
    addressed to nobody in particular is every verifier's."""
    from conjecture_behaviour_runner import agent_api
    where, proj = _setup(tmp_path)
    cp.confirm_plan(where, "release", "A. Maintainer", proj=proj, now=T0)
    to_agent = vr.create(where, "release", proj, REG, _assess, kind="test", by="A", keys=["b"], assignee="agent")["request"]
    to_ana = vr.create(where, "release", proj, REG, _assess, kind="human_assessment", by="A", keys=["c"], assignee="ana")["request"]
    to_any = vr.create(where, "release", proj, REG, _assess, kind="scan", by="A", keys=["a"])["request"]
    assert [q["id"] for q in vr.for_assignee(where, vr.AGENT)] == [to_agent["id"]]
    assert {q["id"] for q in vr.for_assignee(where, "ana")} == {to_ana["id"]}
    assert {q["id"] for q in vr.for_assignee(where, "bo", roles=["verifier"])} == {to_any["id"]}
    assert vr.for_assignee(where, "bo", roles=[]) == []
    monkeypatch.setattr(agent_api, "_project", lambda project=None: proj)
    out = agent_api.call("verification_requests", {})
    assert out["ok"] and out["count"] == 1 and out["requests"][0]["id"] == to_agent["id"]
    assert f"--correlation {to_agent['id']}" in out["requests"][0]["how_to_return"]
