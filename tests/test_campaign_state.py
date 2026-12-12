"""A campaign's stage, counts and next action come from one server function, read from its records
(docs/console-assurance-lifecycle.md §5). The walk below takes one campaign through every stage."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from conjecture_behaviour_runner import campaign_state as cs
from conjecture_behaviour_runner import campaigns as cp
from conjecture_behaviour_runner import verification_requests as vr

T0 = datetime(2026, 12, 1, tzinfo=timezone.utc)
REG = {"project": "demo",
       "failure_modes": [{"key": "a", "applicability_state": "applicable", "domain": "governance"},
                         {"key": "b", "applicability_state": "applicable", "domain": "cognition"}]}
STATES = {"ck_a": "passing", "ck_b": "not_run"}


def _assess(p):
    return {"policy": dict(p.assessment), "checks": [
        {"id": "ck_a", "exercises": ["a"], "state": STATES["ck_a"]},
        {"id": "ck_b", "detects": ["b"], "state": STATES["ck_b"]}]}


def _st(f, proj):
    return cs.state(f, "release", proj, REG, _assess)


def test_a_campaign_walks_the_six_stages_and_says_who_owes_the_next_action(tmp_path):
    STATES.update(ck_a="passing", ck_b="not_run")
    f = tmp_path / "conjecture.yaml"
    f.write_text("project: demo\nchecks: [{id: ck_a, test: t_a.py}, {id: ck_b, test: t_b.py}]\n")
    proj = SimpleNamespace(root=tmp_path, file=f, problems=[], categories=[], assessment={},
                           checks=[{"id": "ck_a"}, {"id": "ck_b"}])
    cp.create(f, {"name": "Release", "acceptance": {"established_min_pct": 100}}, now=T0)
    s = _st(f, proj)
    assert s["stage"] == "baseline" and s["next"]["owner"] == "assurance_owner"
    cp.accept_baseline(f, proj, "A. Owner", now=T0)
    s = _st(f, proj)
    assert s["stage"] == "plan" and s["next"]["action"] == "Confirm the plan"
    assert s["identities"]["baseline_version"] == 1
    cp.confirm_plan(f, "release", "A. Maintainer", proj=proj, now=T0)
    s = _st(f, proj)
    assert s["stage"] == "evidence" and s["next"]["action"] == "Request verification of 1 outstanding obligation"
    q = vr.create(f, "release", proj, REG, _assess, kind="test", by="A", assignee="QA team")["request"]
    s = _st(f, proj)
    assert s["next"]["owner"] == "verifier" and s["next"]["assignee"] == "QA team" and s["next"]["ref"] == q["id"]
    STATES["ck_b"] = "failing"  # the evidence comes back, and it fails b
    s = _st(f, proj)
    assert s["stage"] == "execute" and "not been executed" in s["next"]["why"]
    cp.execute(f, "release", proj, REG, _assess, now=T0)
    s = _st(f, proj)
    assert s["stage"] == "assess" and s["next"]["action"] == "Review the 1 failed obligation"
    assert [x["status"] for x in s["stages"]] == ["done", "done", "done", "done", "current", "upcoming"]
    STATES["ck_b"] = "passing"  # remediated: the re-run returns to Execute
    s = _st(f, proj)
    assert s["stage"] == "execute" and "evidence now changes the outcome of b" in s["next"]["why"]
    cp.execute(f, "release", proj, REG, _assess, now=T0 + timedelta(days=1))
    s = _st(f, proj)
    assert s["stage"] == "decide" and s["next"]["owner"] == "release_authority" and "met" in s["next"]["why"]
    assert s["identities"]["execution"] == 2 and s["counts"]["assurance"] == {"established": 2, "failed": 0, "unproven": 0}
    # A declaration change the plan does not use leaves it confirmed, and the execution still speaks
    # for the campaign: the baseline asks for a look, nothing is re-executed over it.
    f.write_text(f.read_text() + "agents: []\n")
    s = _st(f, proj)
    assert s["stages"][0]["status"] == "attention" and s["stage"] == "decide"
    assert s["execution_drift"] == {"current": True, "reasons": [], "changed": {}}


def test_a_retired_campaign_has_no_next_action(tmp_path):
    f = tmp_path / "conjecture.yaml"
    f.write_text("project: demo\n")
    proj = SimpleNamespace(root=tmp_path, file=f, problems=[], categories=[], assessment={}, checks=[])
    cp.create(f, {"name": "Release"}, now=T0)
    c = cp.load(f, "release")
    cp.save(f, {**c, "status": "retired"})
    assert _st(f, proj)["next"] is None and cs.state(f, "nope", proj, REG, _assess) is None


def test_an_execution_goes_out_of_date_only_when_something_relevant_changes(tmp_path):
    STATES.update(ck_a="passing", ck_b="passing")
    f = tmp_path / "conjecture.yaml"
    f.write_text("project: demo\nchecks: [{id: ck_a, test: t_a.py}, {id: ck_b, test: t_b.py}]\n")
    proj = SimpleNamespace(root=tmp_path, file=f, problems=[], categories=[], assessment={},
                           checks=[{"id": "ck_a"}, {"id": "ck_b"}])
    cp.create(f, {"name": "Release"}, now=T0)
    cp.accept_baseline(f, proj, "A. Owner", now=T0)
    cp.confirm_plan(f, "release", "A. Maintainer", proj=proj, now=T0)
    cp.execute(f, "release", proj, REG, _assess, now=T0)
    assert _st(f, proj)["execution_drift"]["current"]
    # New evidence that changes no outcome: a later passing run of ck_a, a result returned for a.
    q = vr.create(f, "release", proj, REG, _assess, kind="test", by="A", keys=["a"])["request"]
    vr.return_evidence(q["id"], provenance={"source": "ci"}, results=[{"check": "ck_a", "outcome": "passed"}], where=f)
    assert _st(f, proj)["execution_drift"]["current"], "unrelated evidence does not call for another execution"
    # An outcome that moves does.
    STATES["ck_b"] = "failing"
    d = _st(f, proj)["execution_drift"]
    assert not d["current"] and d["changed"] == {"no_longer_established": ["b"], "now_failed": ["b"]}
    STATES["ck_b"] = "passing"
    # So does a change to the obligations in scope (applicability).
    reg = {**REG, "failure_modes": [*REG["failure_modes"], {"key": "c", "applicability_state": "applicable", "domain": "cognition"}]}
    d = cs.state(f, "release", proj, reg, _assess)["execution_drift"]
    assert not d["current"] and d["changed"]["entered_scope"] == ["c"] and "the obligations in scope changed" in d["reasons"]


def test_a_stage_never_reads_done_ahead_of_what_it_rests_on(tmp_path):
    STATES.update(ck_a="passing", ck_b="passing")
    f = tmp_path / "conjecture.yaml"
    f.write_text("project: demo\nchecks: [{id: ck_a, test: t_a.py}, {id: ck_b, test: t_b.py}]\n")
    proj = SimpleNamespace(root=tmp_path, file=f, problems=[], categories=[], assessment={},
                           checks=[{"id": "ck_a"}, {"id": "ck_b"}])
    cp.create(f, {"name": "Release"}, now=T0)
    st = _st(f, proj)
    by = {s["key"]: s for s in st["stages"]}
    # No baseline: Baseline is the current stage and nothing after it is done.
    assert st["stage"] == "baseline"
    assert not [k for k, s in by.items() if k != "baseline" and s["status"] in ("done", "attention")]
    assert by["plan"]["waits_for"] == "baseline" and by["decide"]["waits_for"] == "assess"
    cp.accept_baseline(f, proj, "A. Owner", now=T0)
    cp.confirm_plan(f, "release", "A. Maintainer", proj=proj, now=T0)
    cp.execute(f, "release", proj, REG, _assess, now=T0)
    by = {s["key"]: s for s in _st(f, proj)["stages"]}
    assert by["plan"]["status"] == "done" and by["execute"]["status"] == "done" and "waits_for" not in by["assess"]


def test_an_unconfirmed_plan_names_the_step_that_comes_first(tmp_path):
    """Proposals that would change the plan, then a changed baseline, then the plan itself: the next
    action is never "Confirm the plan" while confirm_plan would refuse it."""
    STATES.update(ck_a="passing", ck_b="not_run")
    f = tmp_path / "conjecture.yaml"
    f.write_text("project: demo\nchecks: [{id: ck_a, test: t_a.py}, {id: ck_b, test: t_b.py}]\n")
    proj = SimpleNamespace(root=tmp_path, file=f, problems=[], categories=[], assessment={},
                           checks=[{"id": "ck_a"}, {"id": "ck_b"}])
    cp.create(f, {"name": "Release"}, now=T0)
    cp.accept_baseline(f, proj, "A. Owner", now=T0)
    f.write_text(f.read_text() + "agents: []\n")  # the declaration moves past Baseline v1
    bearing = [{"id": "p1", "kind": "guards"}, {"id": "p2", "kind": "verified_by"}]
    s = cs.state(f, "release", proj, REG, _assess, review_bearing=bearing)
    assert s["next"]["action"] == "Decide the 2 proposals in Review" and s["next"]["owner"] == "reviewer"
    assert s["stage"] == "plan"
    # Decided: the changed declaration is accepted next, and the plan waits for it.
    s = _st(f, proj)
    assert s["next"]["action"] == "Accept the baseline change" and s["next"]["owner"] == "assurance_owner"
    assert "Baseline v1" in s["next"]["why"] and s["stage"] == "baseline"
    assert {x["key"]: x for x in s["stages"]}["plan"]["waits_for"] == "baseline"
    assert not cp.confirm_plan(f, "release", "A. Maintainer", proj=proj, now=T0)["ok"]
    cp.accept_baseline(f, proj, "A. Owner", now=T0)
    s = _st(f, proj)
    assert s["next"]["action"] == "Confirm the plan" and s["identities"]["baseline_version"] == 2
