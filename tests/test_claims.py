"""Claims: typed over the ontology, reconciled against what the project's declared sources establish.
A claim that restates or agrees with established knowledge never reaches a person; one that names
what cannot be resolved is returned as a gap; repeating a submission changes nothing."""
from __future__ import annotations

from conjecture_behaviour_runner import agent_api, claims


def _project(tmp_path, monkeypatch):
    monkeypatch.delenv("CONJECTURE_DATABASE_URL", raising=False)
    (tmp_path / "tests").mkdir()
    for t in ("test_pin.py", "test_new.py"):
        (tmp_path / "tests" / t).write_text("def test_it():\n    pass\n")
    (tmp_path / "reg.yaml").write_text(
        "entries:\n  - id: pin_drop\n    name: Pin drop\n    definition: The pin is lost mid-flight.\n"
        "    verified_by: [tests/test_pin.py]\n")
    (tmp_path / "rules.yaml").write_text("rules:\n  - {id: keep_pins, principle: Pins survive a detour., guards: [pin_drop]}\n")
    (tmp_path / "AGENTS.md").write_text("# Rules\n\nEvery write names its tenant.\n")
    f = tmp_path / "conjecture.yaml"
    f.write_text("project: demo\nsystem: demo\nregistries: [reg.yaml]\n"
                 "engineering_context:\n  - {path: rules.yaml, kind: constitution}\n  - {path: AGENTS.md, kind: agent_instructions}\n")
    return str(f)


def _verifies(mode, test, source, observer="project_agent"):
    return {"subject": {"type": "failure_mode", "id": mode}, "relation": "verified_by",
            "object": {"type": "check", "id": test}, "provenance": {"source": source, "observer": observer}}


def _submit(p, *cs):
    return agent_api.op_submit_claims(list(cs), author="test agent", project=p)


def _dispositions(out):
    return [r["disposition"] for x in out["results"] for r in x.get("results") or []]


def test_a_claim_is_typed_over_the_ontology():
    ok = _verifies("pin_drop", "tests/test_pin.py", "reg.yaml")
    assert claims.validate({**ok, "provenance": {**ok["provenance"], "method": "asserted"}}) == []
    bad = claims.validate({"subject": {"type": "failure_mode", "id": "a"}, "relation": "exploits",
                           "object": {"type": "check", "id": "t"}, "provenance": {"source": "x", "method": "asserted", "observer": "project_agent"}})
    assert bad == ["the ontology has no relation failure_mode exploits check"]
    assert "provenance needs a source" in " ".join(claims.validate({**ok, "provenance": {"method": "asserted", "observer": "project_agent"}}))
    assert "observer" in " ".join(claims.validate({**ok, "provenance": {"source": "x", "method": "asserted", "observer": "someone"}}))


def test_each_disposition_and_what_is_kept(tmp_path, monkeypatch):
    p = _project(tmp_path, monkeypatch)
    # Restating the registry that establishes it: nothing recorded, nothing to decide.
    out = _submit(p, _verifies("pin_drop", "tests/test_pin.py", "reg.yaml"))
    assert _dispositions(out) == ["established"] and out["filed"] == [] and out["corroborations"] == []
    # The same, read by another observer from another source: corroborated, recorded, not put to anyone.
    out = _submit(p, _verifies("pin_drop", "tests/test_pin.py", "tests/test_pin.py"))
    assert _dispositions(out) == ["corroborated"] and len(out["corroborations"]) == 1
    listed = agent_api.op_list_proposals(project=p)
    assert listed["count"] == 0 and listed["corroborations"] == 1
    # New knowledge: proposed, with its claim kept on the proposal.
    out = _submit(p, _verifies("pin_drop", "tests/test_new.py", "tests/test_new.py"))
    assert _dispositions(out) == ["proposed"] and len(out["filed"]) == 1
    rec = agent_api.op_list_proposals(project=p)["items"][0]
    assert rec["kind"] == "verified_by" and rec["payload"] == {"target": "pin_drop", "checks": ["tests/test_new.py"]}
    assert rec["claims"][0]["provenance"]["source"] == "tests/test_new.py" and rec["claims"][0]["disposition"] == "proposed"
    # Contradicting an established entry: conflicting, for a person to resolve.
    out = _submit(p, {"subject": {"type": "failure_mode", "id": "pin_drop"}, "content": {"definition": "Something else."},
                      "provenance": {"source": "AGENTS.md", "observer": "project_agent"}})
    assert _dispositions(out) == ["conflicting"] and len(out["filed"]) == 1
    # Naming what cannot be resolved: a gap returned to the observer, nothing filed.
    out = _submit(p, _verifies("pin_drop", "tests/test_gone.py", "tests/test_gone.py"))
    assert not out["ok"] and _dispositions(out) == ["unresolved"] and out["filed"] == []
    out = _submit(p, {"subject": {"type": "constitution", "id": "names_its_tenant"}, "content": {"principle": "Every write names its tenant."},
                      "provenance": {"source": "AGENTS.md", "quote": "Every read names its tenant.", "observer": "project_agent"}})
    assert not out["ok"] and "quoted text is not in AGENTS.md" in out["results"][0]["error"]


def test_submitting_again_changes_nothing(tmp_path, monkeypatch):
    p = _project(tmp_path, monkeypatch)
    for _ in range(3):
        _submit(p, _verifies("pin_drop", "tests/test_new.py", "tests/test_new.py"),
                _verifies("pin_drop", "tests/test_pin.py", "tests/test_pin.py"))
    listed = agent_api.op_list_proposals(project=p)
    assert listed["count"] == 1 and listed["corroborations"] == 1


def test_a_rule_read_from_prose_is_proposed_with_its_quote_and_a_link_from_it_goes_with_it(tmp_path, monkeypatch):
    p = _project(tmp_path, monkeypatch)
    out = _submit(p, {"subject": {"type": "constitution", "id": "names_its_tenant"}, "content": {"principle": "Every write names its tenant."},
                      "provenance": {"source": "AGENTS.md", "section": "Rules", "quote": "Every write names its tenant.", "observer": "project_agent"}})
    assert _dispositions(out) == ["proposed"]
    out = _submit(p, {"subject": {"type": "constitution", "id": "names_its_tenant"}, "relation": "guards",
                      "object": {"type": "failure_mode", "id": "pin_drop"}, "provenance": {"source": "AGENTS.md", "observer": "project_agent"}})
    assert _dispositions(out) == ["proposed"], "a link to a rule waiting as a proposal is proposed with it"
    # The older propose call is reconciled the same way: a guards link the constitution already states.
    out = agent_api.op_propose("guards", {"rule": "keep_pins", "failure_modes": ["pin_drop"]}, evidence=["rules.yaml"], project=p)
    assert out["ok"] and out["filed"] == [] and out["results"][0]["disposition"] == "established"


def test_a_waiting_link_is_superseded_once_a_declared_source_establishes_it(tmp_path, monkeypatch):
    """A link filed as a proposal before its source was declared is re-reconciled: once a declared
    registry establishes it (here at case level, more precisely than the proposal named it), the
    proposal is superseded by that source and leaves the inbox. A link nothing establishes stays."""
    p = _project(tmp_path, monkeypatch)
    (tmp_path / "tests" / "test_multi.py").write_text("def test_holds():\n    pass\n")
    filed = agent_api.op_propose("verified_by", {"target": "pin_drop", "checks": ["tests/test_multi.py"]},
                                 rationale="r", evidence=["tests/test_multi.py"], author="test agent", project=p)
    other = agent_api.op_propose("verified_by", {"target": "pin_drop", "checks": ["tests/test_new.py"]},
                                 rationale="r", evidence=["tests/test_new.py"], author="test agent", project=p)
    assert agent_api.op_reconcile_proposals(project=p)["superseded"] == []
    (tmp_path / "derived.yaml").write_text("entries: [{id: pin_drop, verified_by: ['tests/test_multi.py::test_holds[a]']}]\n")
    (tmp_path / "conjecture.yaml").write_text((tmp_path / "conjecture.yaml").read_text().replace(
        "registries: [reg.yaml]", "registries: [reg.yaml, derived.yaml]"))
    out = agent_api.op_reconcile_proposals(project=p)
    assert [x["id"] for x in out["superseded"]] == [filed["id"]] and out["superseded"][0]["established_by"] == ["derived.yaml"]
    assert [x["id"] for x in out["still_waiting"]] == [other["id"]]
    assert agent_api.op_reconcile_proposals(project=p)["superseded"] == []  # again: nothing changes
    waiting = {r["id"] for r in agent_api.op_list_proposals(status="proposed", project=p)["items"]}
    assert waiting == {other["id"]}


def test_only_its_author_withdraws_a_waiting_proposal_and_says_why(tmp_path, monkeypatch):
    p = _project(tmp_path, monkeypatch)
    out = agent_api.op_propose("verified_by", {"target": "pin_drop", "checks": ["tests/test_new.py"]},
                               rationale="r", evidence=["x"], author="agent a", project=p)
    assert agent_api.op_withdraw_proposal(out["id"], "filed in error", "agent b", project=p)["ok"] is False
    assert agent_api.op_withdraw_proposal(out["id"], " ", "agent a", project=p)["ok"] is False
    assert agent_api.op_withdraw_proposal(out["id"], "filed in error", "agent a", project=p)["ok"]
    assert agent_api.op_withdraw_proposal(out["id"], "again", "agent a", project=p)["ok"] is False
    assert agent_api.op_list_proposals(status="withdrawn", project=p)["count"] == 1


def test_a_negative_verification_scenario_is_verified_by_the_checks_that_run_it(tmp_path, monkeypatch):
    """A counterexample entry is reconciled as what it is, never re-filed as a failure mode."""
    _project(tmp_path, monkeypatch)
    (tmp_path / "reg.yaml").write_text((tmp_path / "reg.yaml").read_text()
                                       + "  - id: ok_detour\n    type: negative_verification_scenario\n    name: OK detour\n"
                                         "    verified_by: [tests/test_pin.py]\n")
    c = {"subject": {"type": "_target", "id": "ok_detour"}, "relation": "verified_by", "object": {"type": "check", "id": "tests/test_pin.py"},
         "provenance": {"source": "reg.yaml", "method": "extracted"}}
    from conjecture_behaviour_runner.registry import load_project
    proj = load_project(tmp_path / "conjecture.yaml")
    c = claims.resolve_target(c, proj)
    assert c["subject"]["type"] == "negative_verification_scenario" and claims.validate(c) == []
    assert claims.reconcile(c, proj)["disposition"] == "established"
    assert any(x["subject"]["id"] == "ok_detour" for x in claims.established_claims(proj))


def test_claims_that_one_source_makes_about_one_subject_are_one_decision(tmp_path, monkeypatch):
    p = _project(tmp_path, monkeypatch)
    (tmp_path / "tests" / "test_multi.py").write_text("def test_holds():\n    pass\n")
    cs = [_verifies("pin_drop", f"tests/test_multi.py::test_holds[{x}]", "tests/test_multi.py") for x in ("a", "b")]
    out = _submit(p, *cs, _verifies("pin_drop", "tests/test_new.py", "tests/test_new.py"))
    assert len(out["filed"]) == 2  # one per source
    rec = next(r for r in agent_api.op_list_proposals(status="proposed", project=p)["items"]
               if (r["payload"]["checks"] or [""])[0].startswith("tests/test_multi.py"))
    assert rec["payload"]["checks"] == ["tests/test_multi.py::test_holds[a]", "tests/test_multi.py::test_holds[b]"]
    assert _submit(p, *cs)["filed"] == [rec["id"]]  # again: the same proposal, nothing new
