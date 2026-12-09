"""Assurance campaigns: several independent undertakings against one system. Each has its own plan,
versioned by content and confirmed by a named person; an execution reads the evidence through the
confirmed plan, records the versions it ran against, and is compared with the one before."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from conjecture_behaviour_runner import campaigns as cp

T0 = datetime(2026, 12, 1, tzinfo=timezone.utc)

REG = {"project": "demo", "exclusions": [{"key": "c"}],
       "failure_modes": [{"key": "a", "applicability_state": "applicable", "domain": "governance"},
                         {"key": "b", "applicability_state": "applicable", "domain": "cognition"},
                         {"key": "c", "applicability_state": "applicable", "domain": "governance"},
                         {"key": "d", "applicability_state": "undetermined"}],
       "knowledge": [{"key": "e", "applicability_state": "not_applicable"}]}


def _assess(states):
    def fn(p):
        return {"policy": dict(p.assessment), "checks": [
            {"id": "ck_a", "lens": "security", "exercises": ["a"], "state": states.get("ck_a", "passing")},
            {"id": "ck_b", "lens": "safety", "detects": ["b"], "state": states.get("ck_b", "failing")}]}
    return fn


def _proj(tmp_path):
    f = tmp_path / "conjecture.yaml"
    f.write_text("project: demo\n")
    return f, SimpleNamespace(root=tmp_path, assessment={"accept_inferred": False},
                              checks=[{"id": "ck_a", "max_age_stated": False}, {"id": "ck_b", "max_age_stated": True, "max_age_days": 3}])


def test_obligations_are_counted_once_for_project_and_campaign():
    ob = cp.obligations(REG, _assess({})(SimpleNamespace(assessment={})))
    assert (ob["applicable"], ob["included"], ob["covered"], ob["established"]) == (3, 2, 2, 1)
    assert ob["left_out_by_project"] == ["c"] and ob["failing_checks"] == ["ck_b"]
    camp = {"scope": {"domains": ["governance"]}, "knowledge": {"exclude": []}, "verification": {"checks": ["ck_a"]}}
    ob = cp.obligations(REG, _assess({})(SimpleNamespace(assessment={})), camp)
    assert (ob["in_scope"], ob["included"], ob["checks"], ob["established"]) == (2, 1, 1, 1)


def test_a_campaign_names_what_it_includes_and_the_checks_it_uses():
    # Posture reads its sections through these, so what a campaign leaves out is never counted.
    camp = {"knowledge": {"exclude": [{"id": "b", "reason": "not this release"}]}, "verification": {"checks": ["ck_a"]}}
    ob = cp.obligations(REG, _assess({})(SimpleNamespace(assessment={})), camp)
    assert ob["included_keys"] == ["a"] and ob["checks_used"] == ["ck_a"]
    ob = cp.obligations(REG, _assess({})(SimpleNamespace(assessment={})))
    assert ob["included_keys"] == ["a", "b"] and ob["checks_used"] == ["ck_a", "ck_b"]


def test_two_campaigns_against_one_system_are_independent(tmp_path):
    f, _ = _proj(tmp_path)
    assert cp.create(f, {"name": "Release Assurance", "policy": {"rigor": "strict"}}, now=T0)["ok"]
    assert cp.create(f, {"name": "Nightly Assurance", "schedule": {"trigger": "nightly"}}, now=T0)["ok"]
    rows = {c["id"]: c for c in cp.list_campaigns(f)}
    assert set(rows) == {"release_assurance", "nightly_assurance"}
    assert rows["release_assurance"]["policy"]["rigor"] == "strict" and rows["nightly_assurance"]["schedule"]["trigger"] == "nightly"
    assert not cp.create(f, {"name": "Release Assurance"})["ok"]


def test_a_plan_is_confirmed_by_a_person_and_a_change_is_a_new_version(tmp_path):
    f, _ = _proj(tmp_path)
    cp.create(f, {"name": "Release"}, now=T0)
    assert not cp.confirm_plan(f, "release", " ")["ok"]
    r = cp.confirm_plan(f, "release", "A. Maintainer", now=T0)
    assert r["ok"] and r["campaign"]["status"] == "active"
    st = cp.plan_state(cp.load(f, "release"))
    assert st["plan_version"] == 1 and st["plan_confirmed"]["by"] == "A. Maintainer"
    c = cp.load(f, "release")
    c["policy"] = {"rigor": "strict", "max_evidence_age_days": 7}
    cp.save(f, c)
    st = cp.plan_state(cp.load(f, "release"))
    assert st["plan_version"] == 2 and st["plan_confirmed"] is None and st["plan_changed_since_confirmed"]
    c = cp.load(f, "release")
    c["purpose"] = "not part of the plan"
    cp.save(f, c)
    assert cp.plan_state(cp.load(f, "release"))["plan_version"] == 2


def test_an_unconfirmed_plan_is_not_executed(tmp_path):
    f, proj = _proj(tmp_path)
    cp.create(f, {"name": "Release"}, now=T0)
    r = cp.execute(f, "release", proj, REG, _assess({}), now=T0)
    assert not r["ok"] and "not confirmed" in r["error"]


def test_executions_record_their_versions_and_are_compared(tmp_path):
    f, proj = _proj(tmp_path)
    cp.create(f, {"name": "Release", "policy": {"rigor": "strict", "max_evidence_age_days": 5},
                  "acceptance": {"established_min_pct": 50}}, now=T0)
    cp.confirm_plan(f, "release", "A. Maintainer", now=T0)
    first = cp.execute(f, "release", proj, REG, _assess({"ck_b": "passing"}), now=T0)["execution"]
    assert first["plan_version"] == 1 and first["system"]["project_file_digest"]
    assert first["policy"]["max_evidence_age_days"] == 5 and first["posture"]["established_pct"] == 100
    assert first["posture"]["acceptance"] == "met" and first["compared"] is None
    second = cp.execute(f, "release", proj, REG, _assess({"ck_a": "stale", "ck_b": "failing"}), now=T0 + timedelta(days=1))["execution"]
    cmp = second["compared"]
    assert cmp["no_longer_established"] == ["a", "b"] and cmp["newly_failing_checks"] == ["ck_b"]
    assert cmp["newly_stale_checks"] == ["ck_a"] and cmp["plan_changed"] is False
    assert second["posture"]["acceptance"] == "not_met"
    assert [e["id"] for e in cp.executions(f, "release")] == [second["id"], first["id"]]


def test_the_campaign_policy_age_applies_where_a_check_states_none(tmp_path):
    _, proj = _proj(tmp_path)
    seen = {}

    def fn(p):
        seen.update({c["id"]: c.get("max_age_days") for c in p.checks})
        return {"policy": p.assessment, "checks": []}
    out = cp.campaign_assessment(proj, {"policy": {"max_evidence_age_days": 9, "rigor": "strict"}}, fn)
    assert seen == {"ck_a": 9, "ck_b": 3} and out["policy"]["max_evidence_age_days"] == 9
    assert "rigor" not in out["policy"] and proj.assessment == {"accept_inferred": False}


def test_a_definition_is_checked():
    bad = {"id": "Bad Id", "name": "", "policy": {"rigor": "lax", "independent_evidence": "yes"},
           "schedule": {"trigger": "hourly"}, "knowledge": {"exclude": [{"id": "x"}]}}
    assert len(cp.check_definition(bad)) == 6


def test_an_execution_records_the_system_it_read_and_the_next_names_its_drift(tmp_path):
    f, proj = _proj(tmp_path)
    proj.profile = {"capabilities": {"conversational_interaction": True, "modifies_source_code": False}}
    cp.create(f, {"name": "Release"}, now=T0)
    cp.confirm_plan(f, "release", "A. Maintainer", now=T0)
    first = cp.execute(f, "release", proj, REG, _assess({}), now=T0)["execution"]
    assert first["system"]["capabilities"]["modifies_source_code"] is False
    assert first["system"]["archetypes"]["coding_agents"] == "not_this_type"
    proj.profile = {"capabilities": {"conversational_interaction": True, "modifies_source_code": True}}
    cmp = cp.execute(f, "release", proj, REG, _assess({}), now=T0 + timedelta(days=1))["execution"]["compared"]
    assert cmp["capability_drift"] == [{"key": "modifies_source_code", "before": False, "after": True}]
    assert {"key": "coding_agents", "before": "not_this_type", "after": "implied"} in cmp["archetype_drift"]
    assert cmp["applicability_drift"] == {"before": 3, "after": 3}


def test_campaigns_written_as_files_are_imported_once_and_the_files_kept(tmp_path):
    import json

    import yaml
    f, proj = _proj(tmp_path)
    d = tmp_path / "campaigns" / "release"
    (d / "executions").mkdir(parents=True)
    old = {"format": cp.FORMAT, "id": "release", "name": "Release", "status": "active", "plan_versions": []}
    (d / "campaign.yaml").write_text(yaml.safe_dump(old))
    ex = {"format": cp.EXECUTION_FORMAT, "campaign": "release", "id": "20261101T000000Z",
          "started_at": "2026-11-01T00:00:00+00:00"}
    (d / "executions" / "20261101T000000Z.json").write_text(json.dumps(ex))
    (tmp_path / "campaigns" / "broken").mkdir()
    (tmp_path / "campaigns" / "broken" / "campaign.yaml").write_text("{")
    assert [c["id"] for c in cp.list_campaigns(f)] == ["release"]
    assert cp.executions(f, "release") == [ex]
    assert cp.import_files(f)["imported"] == {"campaigns": 0, "executions": 0}, "repeatable"
    assert (d / "campaign.yaml").is_file(), "the files are kept"
    assert cp.save(f, {**cp.load(f, "release"), "name": "Release 2"})["ok"]
    assert yaml.safe_load((d / "campaign.yaml").read_text())["name"] == "Release", "a change is not written back"
    assert cp.load(f, "release")["name"] == "Release 2"
