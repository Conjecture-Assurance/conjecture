"""Governance decisions: waivers, risk acceptances and release decisions are recorded with who had
the authority, and none of them changes an assurance result (docs/console-assurance-lifecycle.md §8)."""
from datetime import datetime, timezone

from conjecture_behaviour_runner import campaign_state as cs
from conjecture_behaviour_runner import campaigns as cp
from conjecture_behaviour_runner import governance as gv
from conjecture_behaviour_runner import verification_requests as vr
from test_verification_requests import REG, T0, _assess, _setup

BOSS = {"name": "R. Authority", "organisation": "Acme"}


def _ready(tmp_path):
    where, proj = _setup(tmp_path)
    cp.confirm_plan(where, "release", "A. Maintainer", proj=proj, now=T0)
    return where, proj


def _rec(where, proj, **kw):
    return gv.record(where, "release", proj, REG, _assess, **{"by": "A. Owner", "authority": BOSS,
                                                              "reason": "accepted for this release", "now": T0, **kw})


def test_a_waiver_or_acceptance_never_changes_the_assurance_result(tmp_path):
    where, proj = _ready(tmp_path)
    c = cp.load(where, "release")
    before = cp.obligations(REG, cp.campaign_assessment(proj, c, _assess), c)["assurance"]
    w = _rec(where, proj, kind="waiver", about=["b"])
    a = _rec(where, proj, kind="risk_acceptance", about=["c"], reference="bot0:treatment/42")
    assert w["ok"] and a["ok"] and gv.is_active(w["decision"])
    assert w["decision"]["at_decision"] == {"b": "failed"} and a["decision"]["at_decision"] == {"c": "unproven"}
    assert w["decision"]["authority"]["role"] == gv.AUTHORITY["waiver"]
    after = cp.obligations(REG, cp.campaign_assessment(proj, c, _assess), c)["assurance"]
    assert after == before and after["failed_keys"] == ["b"] and after["unproven_keys"] == ["c"]
    assert gv.responses(gv.decisions(where, "release")) == {"b": [{"id": w["decision"]["id"], "kind": "waiver"}],
                                                          "c": [{"id": a["decision"]["id"], "kind": "risk_acceptance"}]}


def test_a_decision_is_refused_without_its_authority_reason_or_subject(tmp_path):
    where, proj = _ready(tmp_path)
    assert "one of" in _rec(where, proj, kind="pardon", about=["b"])["error"]
    assert "Name who decided" in _rec(where, proj, kind="waiver", about=["b"], authority={})["error"]
    assert "why" in _rec(where, proj, kind="waiver", about=["b"], reason=" ")["error"]
    assert "Name the obligations" in _rec(where, proj, kind="waiver")["error"]
    assert "does not include z" in _rec(where, proj, kind="risk_acceptance", about=["z"])["error"]
    assert "nothing to waive" in _rec(where, proj, kind="waiver", about=["a"])["error"]
    assert "passed" in _rec(where, proj, kind="waiver", about=["b"], expires="2026-11-01")["error"]
    assert "execute the campaign first" in _rec(where, proj, kind="release_decision", decision="authorised")["error"].lower()


def test_assess_is_answered_by_responses_and_decide_by_a_release_decision_on_the_current_execution(tmp_path):
    where, proj = _ready(tmp_path)
    # c, which no check binds, is verified by request; b stays failed.
    q = vr.create(where, "release", proj, REG, _assess, kind="human_assessment", by="A. Owner")["request"]
    vr.return_evidence(q["id"], provenance={"source": "review"}, results=[{"obligation": "c", "outcome": "passed"}], where=where)
    cp.execute(where, "release", proj, REG, _assess)
    st = cs.state(where, "release", proj, REG, _assess)
    assert st["stage"] == "assess" and st["next"]["action"] == "Review the 1 failed obligation"
    _rec(where, proj, kind="waiver", about=["b"])
    st = cs.state(where, "release", proj, REG, _assess)
    assert st["counts"]["assurance"] == {"established": 2, "failed": 1, "unproven": 0}, "the count is unchanged"
    assert st["stage"] == "decide" and st["next"]["owner"] == "release_authority"
    assert "1 failed with a governance response" in {s["key"]: s["summary"] for s in st["stages"]}["assess"]
    # A waived failure does not authorise release unless the campaign's exception policy says so.
    refused = _rec(where, proj, kind="release_decision", decision="authorised")
    assert not refused["ok"] and refused["blocking"] == ["b"] and "no exception policy" in refused["error"]
    c = cp.load(where, "release")
    c["acceptance"] = {**(c.get("acceptance") or {}), "release_exceptions": ["waived"]}
    cp.save(where, c)
    assert cp.confirm_plan(where, "release", "A. Maintainer", proj=proj, now=T0)["ok"]
    cp.execute(where, "release", proj, REG, _assess)
    r = _rec(where, proj, kind="release_decision", decision="authorised", conditions="monitor b in production")
    d = r["decision"]
    assert r["ok"] and d["at_decision"]["failed_keys"] == ["b"] and d["at_decision"]["execution_current"]
    assert d["exceptions_relied_on"] == {"b": "waiver"}
    assert d["scope"]["execution_id"] == cp.executions(where, "release")[0]["id"]
    st = cs.state(where, "release", proj, REG, _assess)
    assert st["stage"] is None and st["next"] is None and st["release"]["decision"] == "authorised"
    assert st["counts"]["governance"] == {"waiver": 1, "risk_acceptance": 0, "release_decision": 1}
    # Revoking the release decision reopens Decide; the record stays.
    assert "why" in gv.revoke(d["id"], "R. Authority", "", where=where)["error"]
    assert gv.revoke(d["id"], "R. Authority", "new finding", where=where)["ok"]
    assert "already revoked" in gv.revoke(d["id"], "R. Authority", "again", where=where)["error"]
    assert cs.state(where, "release", proj, REG, _assess)["stage"] == "decide"
    assert [x["status"] for x in gv.decisions(where, "release") if x["kind"] == "release_decision"] == ["revoked"]


def test_an_expired_decision_is_no_longer_in_force(tmp_path):
    where, proj = _ready(tmp_path)
    w = _rec(where, proj, kind="waiver", about=["b"], expires="2026-12-05")["decision"]
    assert gv.is_active(w, datetime(2026, 12, 5, tzinfo=timezone.utc).date())
    assert not gv.is_active(w, datetime(2026, 12, 6, tzinfo=timezone.utc).date())
    assert gv.responses(gv.decisions(where, "release"), datetime(2026, 12, 6, tzinfo=timezone.utc).date()) == {}


def test_a_decision_belongs_to_its_project(tmp_path):
    where, proj = _ready(tmp_path)
    d = _rec(where, proj, kind="waiver", about=["b"])["decision"]
    (tmp_path / "o").mkdir()
    other, _ = _setup(tmp_path / "o", where="other")
    assert "No governance decision of this project" in gv.revoke(d["id"], "X", "why", where=other)["error"]
    assert gv.decisions(other) == []


def test_release_can_always_be_withheld_or_deferred_but_authorised_only_when_nothing_is_open(tmp_path):
    where, proj = _ready(tmp_path)
    cp.execute(where, "release", proj, REG, _assess)
    # b failed and c unproven, with no response at all.
    r = _rec(where, proj, kind="release_decision", decision="authorised")
    assert not r["ok"] and r["blocking"] == ["b", "c"] and "failed or unproven" in r["error"]
    assert "withheld or deferred" in r["error"]
    d = _rec(where, proj, kind="release_decision", decision="deferred", reason="evidence for c not in yet")
    assert d["ok"] and d["decision"]["decision"] == "deferred"
    st = cs.state(where, "release", proj, REG, _assess)
    assert st["release"]["decision"] == "deferred"
    assert _rec(where, proj, kind="release_decision", decision="withheld", reason="b fails")["ok"]
    assert "one of authorised, withheld, deferred" in _rec(where, proj, kind="release_decision", decision="maybe")["error"]


def test_an_exception_policy_is_checked():
    assert cp.check_definition({"id": "release", "name": "R", "acceptance": {"release_exceptions": ["waived", "risk_accepted"]}}) == []
    assert any("release_exceptions" in p for p in cp.check_definition({"id": "release", "name": "R", "acceptance": {"release_exceptions": ["ignored"]}}))
