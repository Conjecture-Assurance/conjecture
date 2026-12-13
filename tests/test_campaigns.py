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
    return f, SimpleNamespace(root=tmp_path, file=f, problems=[], categories=[], assessment={"accept_inferred": False},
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


def test_a_named_scope_uses_the_same_obligations_for_the_plan_and_execution(tmp_path):
    where, proj = _proj(tmp_path)
    c = cp.create(where, {"name": "Focused change", "scope": {"obligations": ["a"]},
                         "acceptance": {"established_min_pct": 100, "no_failing_checks": True}})["campaign"]
    cp.accept_baseline(where, proj, "Owner", now=T0)
    assert cp.confirm_plan(where, c["id"], "Owner", proj=proj, reg=REG)["ok"]
    assessment = _assess({})(proj)
    current = cp.obligations(REG, assessment, c)
    assert current["included_keys"] == ["a"]
    assert current["checks_used"] == ["ck_a"] and current["failing_checks"] == []
    assert current["acceptance"] == {"established_pct": 100, "verdict": "met"}
    assert cp.obligations(REG, assessment)["included_keys"] == ["a", "b"]
    execution = cp.execute(where, c["id"], proj, REG, _assess({}), now=T0)["execution"]
    assert execution["obligations"]["included_keys"] == ["a"]
    assert execution["posture"]["acceptance"] == current["acceptance"]["verdict"]

    unknown = cp.create(where, {"name": "Missing obligation", "scope": {"obligations": ["gone"]}})["campaign"]
    assert "gone" in cp.confirm_plan(where, unknown["id"], "Owner", proj=proj, reg=REG)["error"]


def test_two_campaigns_against_one_system_are_independent(tmp_path):
    f, _ = _proj(tmp_path)
    assert cp.create(f, {"name": "Release Assurance", "policy": {"rigor": "strict"}}, now=T0)["ok"]
    assert cp.create(f, {"name": "Nightly Assurance", "schedule": {"trigger": "nightly"}}, now=T0)["ok"]
    rows = {c["id"]: c for c in cp.list_campaigns(f)}
    assert set(rows) == {"release_assurance", "nightly_assurance"}
    assert rows["release_assurance"]["policy"]["rigor"] == "strict" and rows["nightly_assurance"]["schedule"]["trigger"] == "nightly"
    assert not cp.create(f, {"name": "Release Assurance"})["ok"]


def test_a_plan_is_confirmed_by_a_person_and_a_change_is_a_new_version(tmp_path):
    f, proj = _proj(tmp_path)
    cp.create(f, {"name": "Release"}, now=T0)
    assert not cp.confirm_plan(f, "release", " ")["ok"]
    assert "Accept the baseline first" in cp.confirm_plan(f, "release", "A. Maintainer", now=T0)["error"]
    cp.accept_baseline(f, proj, "A. Owner", now=T0)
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
    cp.accept_baseline(f, proj, "A. Owner", now=T0)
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
    cp.accept_baseline(f, proj, "A. Owner", now=T0)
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


# ── the baseline and the three alignment rules (docs/console-assurance-lifecycle.md §4, §13) ──────

def _declared(tmp_path, body):
    f = tmp_path / "conjecture.yaml"
    f.write_text(body)
    return f, SimpleNamespace(root=tmp_path, file=f, problems=[], categories=[], assessment={},
                              checks=[{"id": "ck_a", "max_age_stated": False}, {"id": "ck_b", "max_age_stated": False}])


BASE = ("project: demo\nsystem: Demo\nprofile: {capabilities: {conversational_interaction: true}}\n"
        "checks: [{id: ck_a, test: tests/test_a.py}, {id: ck_b, test: tests/test_b.py}]\n")


def test_a_baseline_version_is_a_person_accepting_a_change_to_the_declaration(tmp_path):
    f, proj = _declared(tmp_path, BASE)
    st = cp.baseline_state(f, proj)
    assert st["version"] is None and st["pending"]
    assert st["change"] == {"event": "established", "contents": ["checks", "profile"]}, "v1 is initial contents, not changes"
    assert not cp.accept_baseline(f, proj, " ")["ok"]
    r = cp.accept_baseline(f, proj, "A. Owner", now=T0)
    assert r["ok"] and r["baseline"]["version"] == 1 and r["baseline"]["change"]["event"] == "established"
    assert not cp.baseline_state(f, proj)["pending"]
    assert not cp.accept_baseline(f, proj, "A. Owner")["ok"], "nothing changed: no new version"
    f.write_text(BASE.replace("system: Demo", "system: Demo, renamed"))
    assert not cp.baseline_state(f, proj)["pending"], "the one-line description is not the baseline"
    f.write_text(BASE.replace("true}}", "true, modifies_source_code: true}}") + "packs: [conversational_stateful]\n")
    st = cp.baseline_state(f, proj)
    assert st["pending"] and st["version"] == 1
    assert st["change"] == {"event": "revised", "added": ["packs"], "changed": ["profile"], "removed": []}
    assert cp.accept_baseline(f, proj, "A. Owner", now=T0)["baseline"]["version"] == 2
    f.write_text(BASE)
    assert cp.baseline_state(f, proj)["change"] == {"event": "revised", "added": [], "changed": ["profile"], "removed": ["packs"]}
    assert [(v["version"], v["change"]["event"]) for v in cp.baseline_versions(f)] == [(2, "revised"), (1, "established")]
    proj.problems = ["'stak' is not a project-file key"]
    assert "problems" in cp.accept_baseline(f, proj, "A. Owner")["error"]


def test_an_engineering_document_is_baseline_by_its_authority_not_its_type(tmp_path):
    (tmp_path / "AGENTS.md").write_text("Agents: read this first.\n")
    (tmp_path / "constitution.yaml").write_text("rules: []\n")
    (tmp_path / "principles.md").write_text("Every write names its tenant.\n")
    ctx = ("engineering_context: [{path: AGENTS.md, kind: agent_instructions}, {path: constitution.yaml, kind: constitution},"
           " {path: principles.md, kind: guidance, authority: binding}]\n")
    f, proj = _declared(tmp_path, BASE + ctx)
    decl = cp.declaration(proj)
    assert {"binding:constitution.yaml", "binding:principles.md"} <= set(decl["keys"]) and list(decl["context"]) == ["AGENTS.md"]
    cp.accept_baseline(f, proj, "A. Owner", now=T0)
    cp.create(f, {"name": "Release", "verification": {"checks": ["ck_a"]}}, now=T0)
    cp.confirm_plan(f, "release", "A. Maintainer", proj=proj, now=T0)
    # AGENTS.md is context: its change is context drift, the baseline and the plan stand.
    (tmp_path / "AGENTS.md").write_text("Agents: read this first, and the register.\n")
    st = cp.baseline_state(f, proj)
    assert not st["pending"] and st["context_drift"] == {"added": [], "changed": ["AGENTS.md"], "removed": []}
    assert cp.plan_state(cp.load(f, "release"), cp.declaration(proj))["plan_confirmed"]
    # An adopted principle is binding: its change revises the baseline and asks the plan again.
    (tmp_path / "principles.md").write_text("Every write names its tenant and its owner.\n")
    st = cp.baseline_state(f, proj)
    assert st["pending"] and st["change"]["changed"] == ["binding:principles.md"]
    assert cp.plan_state(cp.load(f, "release"), cp.declaration(proj))["plan_baseline_changed"] == ["binding:principles.md"]


def test_rule_1_a_campaign_reference_the_declaration_no_longer_holds_is_a_problem(tmp_path):
    _, proj = _declared(tmp_path, BASE)
    camp = {"knowledge": {"exclude": [{"id": "a", "reason": "r"}, {"id": "gone", "reason": "r"}]},
            "scope": {"domains": ["governance", "astrology"], "lenses": ["security", "vibes"]},
            "verification": {"checks": ["ck_a", "ck_old"]}}
    probs = cp.reference_problems(camp, REG, proj)
    assert len(probs) == 4 and "gone" in probs[0] and "astrology" in probs[1] and "vibes" in probs[2] and "ck_old" in probs[3]
    assert cp.reference_problems({"knowledge": {"exclude": [{"id": "a"}]}, "verification": {"checks": "all"}}, REG, proj) == []


def test_rule_2_a_plan_needs_confirming_again_only_when_what_it_uses_changed(tmp_path):
    f, proj = _declared(tmp_path, BASE)
    cp.accept_baseline(f, proj, "A. Owner", now=T0)
    cp.create(f, {"name": "All checks"}, now=T0)
    cp.create(f, {"name": "Only A", "verification": {"checks": ["ck_a"]}}, now=T0)
    for cid in ("all_checks", "only_a"):
        assert cp.confirm_plan(f, cid, "A. Maintainer", proj=proj, now=T0)["ok"]
    v = cp.load(f, "only_a")["plan_versions"][0]["baseline"]
    assert v["version"] == 1 and "check:ck_a" in v["uses"] and "checks" not in v["uses"]
    # An unrelated change (the system's agents) leaves both confirmed.
    f.write_text(BASE + "agents: []\n")
    decl = cp.declaration(proj)
    assert all(cp.plan_state(cp.load(f, c), decl)["plan_confirmed"] for c in ("all_checks", "only_a"))
    # A change to check B touches the campaign using every check, not the one using only A.
    f.write_text(BASE.replace("tests/test_b.py", "tests/test_b2.py") + "agents: []\n")
    decl = cp.declaration(proj)
    st = cp.plan_state(cp.load(f, "all_checks"), decl)
    assert st["plan_confirmed"] is None and st["plan_baseline_changed"] == ["check:ck_b"] and st["plan_version"] == 2
    assert cp.plan_state(cp.load(f, "only_a"), decl)["plan_confirmed"]
    r = cp.execute(f, "all_checks", proj, REG, _assess({}), now=T0)
    assert not r["ok"] and "earlier baseline" in r["error"]
    refused = cp.confirm_plan(f, "all_checks", "A. Maintainer", proj=proj, now=T0)
    assert not refused["ok"] and "changed since Baseline v1" in refused["error"]
    cp.accept_baseline(f, proj, "A. Owner", now=T0)
    assert cp.confirm_plan(f, "all_checks", "A. Maintainer", proj=proj, now=T0)["ok"]
    st = cp.plan_state(cp.load(f, "all_checks"), decl)
    assert st["plan_confirmed"] and st["plan_version"] == 2 and st["plan_baseline"]["version"] == 2, \
        "a plan is confirmed against the accepted baseline, never an unaccepted declaration"
    # A capability change touches every campaign.
    f.write_text(BASE.replace("true}}", "false}}"))
    assert cp.plan_state(cp.load(f, "only_a"), cp.declaration(proj))["plan_baseline_changed"] == ["profile"]


def test_a_plan_is_confirmed_again_only_for_a_material_change_to_what_it_reads(tmp_path):
    """Rewording the profile's prose, reformatting a binding document or changing a check outside a
    campaign's lenses changes nothing a plan computes, so the plan stays confirmed. A capability, a
    binding document's content or a check the plan uses does."""
    body = ("project: demo\nsystem: Demo\nprofile: {architecture: A monolith., capabilities: {conversational_interaction: true}}\n"
            "engineering_context: [{path: constitution.yaml, kind: constitution}]\n"
            "checks: [{uses: tenant_isolation, test: tests/test_t.py}, {uses: turn_time_bounded, test: tests/test_r.py}]\n")
    (tmp_path / "constitution.yaml").write_text("rules: [{id: r1, principle: P.}]\n")
    f, proj = _declared(tmp_path, body)
    cp.accept_baseline(f, proj, "A. Owner", now=T0)
    cp.create(f, {"name": "Security", "scope": {"lenses": ["security"]}}, now=T0)
    cp.create(f, {"name": "Everything"}, now=T0)
    for cid in ("security", "everything"):
        assert cp.confirm_plan(f, cid, "A. Maintainer", proj=proj, now=T0)["ok"]
    state = lambda cid: cp.plan_state(cp.load(f, cid), cp.declaration(proj))  # noqa: E731
    # Not material: prose, layout, and a reliability check for the security campaign.
    f.write_text(body.replace("A monolith.", "A modular monolith.").replace("tests/test_r.py", "tests/test_r2.py"))
    (tmp_path / "constitution.yaml").write_text("rules:\n  - id: r1\n    principle: P.\n")
    assert state("security")["plan_confirmed"] and state("security")["plan_baseline_changed"] == []
    assert state("everything")["plan_baseline_changed"] == ["check:turn_time_bounded"]
    # Material: a check the security campaign uses, a capability, a binding document's content.
    f.write_text(body.replace("tests/test_t.py", "tests/test_t2.py").replace("true}}", "false}}"))
    (tmp_path / "constitution.yaml").write_text("rules: [{id: r1, principle: Q.}]\n")
    assert state("security")["plan_baseline_changed"] == ["binding:constitution.yaml", "check:tenant_isolation", "profile"]


def test_a_change_to_a_declared_registry_or_constitution_reaches_the_plans_that_adopt_it(tmp_path):
    """A registry's entries and the checks it attaches, and a non-binding constitution's rules, are
    knowledge a plan adopts: a change in what they say asks for the plan to be confirmed again; a
    change in their layout does not."""
    body = BASE + "registries: [mine.yaml]\nengineering_context: [{path: rules.yaml, kind: constitution, authority: context}]\n"
    (tmp_path / "mine.yaml").write_text("entries: [{id: m1, failure_mode: M, verified_by: [tests/test_a.py]}]\n")
    (tmp_path / "rules.yaml").write_text("rules: [{id: r1, principle: P.}]\n")
    f, proj = _declared(tmp_path, body)
    cp.accept_baseline(f, proj, "A. Owner", now=T0)
    cp.create(f, {"name": "All"}, now=T0)
    assert cp.confirm_plan(f, "all", "A. Maintainer", proj=proj, now=T0)["ok"]
    state = lambda: cp.plan_state(cp.load(f, "all"), cp.declaration(proj))  # noqa: E731
    (tmp_path / "mine.yaml").write_text("entries:\n  - {id: m1, failure_mode: M, verified_by: [tests/test_a.py]}\n")
    (tmp_path / "rules.yaml").write_text("rules:\n  - {id: r1, principle: P.}\n")
    assert state()["plan_confirmed"] and state()["plan_baseline_changed"] == []
    (tmp_path / "mine.yaml").write_text("entries: [{id: m1, failure_mode: M, verified_by: [tests/test_b.py]}]\n")
    (tmp_path / "rules.yaml").write_text("rules: [{id: r1, principle: Q.}]\n")
    assert state()["plan_baseline_changed"] == ["knowledge:mine.yaml", "knowledge:rules.yaml"]


def test_a_confirmation_under_scheme_2_does_not_read_knowledge_it_never_recorded(tmp_path):
    body = BASE + "registries: [mine.yaml]\n"
    (tmp_path / "mine.yaml").write_text("entries: [{id: m1, failure_mode: M}]\n")
    f, proj = _declared(tmp_path, body)
    cp.accept_baseline(f, proj, "A. Owner", now=T0)
    cp.create(f, {"name": "Two"}, now=T0)
    assert cp.confirm_plan(f, "two", "A. Maintainer", proj=proj, now=T0)["ok"]
    c = cp.load(f, "two")
    c["plan_versions"][-1]["baseline"]["uses"] = cp._uses(c, cp.declaration(proj), "2")
    cp.save(f, c)
    (tmp_path / "mine.yaml").write_text("entries: [{id: m1, failure_mode: N}]\n")
    assert cp.plan_state(cp.load(f, "two"), cp.declaration(proj))["plan_confirmed"]


def test_a_confirmation_recorded_before_the_material_rule_is_compared_the_way_it_was_recorded(tmp_path):
    """Moving the rule neither drops nor restores a confirmation: one recorded under the old scheme is
    compared under the old scheme."""
    f, proj = _declared(tmp_path, BASE)
    cp.accept_baseline(f, proj, "A. Owner", now=T0)
    cp.create(f, {"name": "Old"}, now=T0)
    assert cp.confirm_plan(f, "old", "A. Maintainer", proj=proj, now=T0)["ok"]
    c = cp.load(f, "old")
    c["plan_versions"][-1]["baseline"]["uses"] = cp._uses_v1(c, cp.declaration(proj))
    cp.save(f, c)
    assert cp.plan_state(cp.load(f, "old"), cp.declaration(proj))["plan_confirmed"]
    f.write_text(BASE.replace("tests/test_b.py", "tests/test_b2.py"))
    assert cp.plan_state(cp.load(f, "old"), cp.declaration(proj))["plan_baseline_changed"] == ["checks"]


def test_rule_3_comparison_separates_the_baseline_from_the_code(tmp_path):
    f, proj = _declared(tmp_path, BASE)
    cp.accept_baseline(f, proj, "A. Owner", now=T0)
    cp.create(f, {"name": "Release", "verification": {"checks": ["ck_a"]}}, now=T0)
    cp.confirm_plan(f, "release", "A. Maintainer", proj=proj, now=T0)
    first = cp.execute(f, "release", proj, REG, _assess({}), now=T0)["execution"]
    assert first["baseline"]["version"] == 1
    f.write_text(BASE + "agents: []\n")  # a declaration change the plan does not use
    cmp = cp.execute(f, "release", proj, REG, _assess({}), now=T0 + timedelta(days=1))["execution"]["compared"]
    assert cmp["baseline_changed"] is True and cmp["code_changed"] is False
    assert cmp["knowledge_changed"] is False and cmp["context_drift"] == {"added": [], "changed": [], "removed": []}
    assert cmp["baseline_version"] == {"before": 1, "after": None}
    assert cp.compare({"system": {"commit": "x"}}, {"system": {"commit": "y"}})["baseline_changed"] is None


def test_a_campaigns_posture_counts_only_the_checks_its_plan_uses(tmp_path):
    """Posture read through a campaign and the campaign's obligations share one rule for which
    checks count (``uses_check``), so a lens never counts a check the plan does not use."""
    _, proj = _proj(tmp_path)
    proj.checks = [{"id": "ck_a", "lens": "security"}, {"id": "ck_b", "lens": "safety"}, {"id": "own", "own_verification": True}]
    seen = []
    cp.campaign_posture_assessment(proj, {"verification": {"checks": ["ck_a"]}}, lambda p: seen.append([c["id"] for c in p.checks]) or {})
    cp.campaign_posture_assessment(proj, {"scope": {"lenses": ["safety"]}}, lambda p: seen.append([c["id"] for c in p.checks]) or {})
    assert seen == [["ck_a", "own"], ["ck_b", "own"]]
    camp = {"verification": {"checks": ["ck_a"]}}
    ob = cp.obligations(REG, _assess({})(SimpleNamespace(assessment={})), camp)
    assert ob["checks_used"] == ["ck_a"]


def test_an_execution_names_the_commit_its_test_evidence_ran_on(tmp_path):
    """The checkout's commit and the commit the regression run was made on are different facts: an
    execution records both, and the comparison says whether the tested code changed."""
    f, proj = _proj(tmp_path)
    cp.create(f, {"name": "Runs"}, now=T0)
    cp.accept_baseline(f, proj, "A", now=T0)
    assert cp.confirm_plan(f, "runs", "A", now=T0)["ok"]
    for c in ("aaa1111", "bbb2222"):
        def fn(p, c=c):
            return {**_assess({})(p), "run": {"commit": c, "mode": "full"}}
        cp.execute(f, "runs", proj, REG, fn, now=T0)
    ex = cp.executions(f, "runs")
    assert ex[0]["evidence"]["run"]["commit"] == "bbb2222"
    assert cp.compare(ex[1], ex[0])["evidence_commit"] == {"before": "aaa1111", "after": "bbb2222"}
