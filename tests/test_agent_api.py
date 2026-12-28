"""The agent doors: one operation catalog, served by the JSON CLI and the MCP server. The agent
proposes; only a person decides (there is no decide operation for agents)."""
from __future__ import annotations

import io
import json
from pathlib import Path

from conjecture_behaviour_runner import agent_api, mcp_server


def _project(tmp_path):
    (tmp_path / "reg.yaml").write_text(
        "entries:\n  - id: pin_drop\n    name: Pin drop\n    definition: Mid-flight continue keeps identity pin.\n"
        "    domain: knowledge\n    family: state_integrity_failure\n")
    # A constitution with one rule, so a link from it is a claim about something established.
    (tmp_path / "rules.yaml").write_text("rules:\n  - {id: r, principle: Pins survive.}\n")
    f = tmp_path / "conjecture.yaml"
    f.write_text("project: demo\nsystem: demo\nregistries: [reg.yaml]\n"
                 "engineering_context:\n  - {path: rules.yaml, kind: constitution}\n")
    return str(f)


def test_search_and_get(tmp_path):
    p = _project(tmp_path)
    found = agent_api.call("search_failure_modes", {"query": "identity pin", "project": p})
    assert [m["key"] for m in found["items"]] == ["pin_drop"]
    assert agent_api.call("get_failure_mode", {"id": "pin_drop", "project": p})["name"] == "Pin drop"
    assert agent_api.call("get_failure_mode", {"id": "nope", "project": p})["ok"] is False


def test_an_agent_can_propose_but_not_decide(tmp_path):
    p = _project(tmp_path)
    out = agent_api.call("propose", {"kind": "guards", "payload": {"rule": "r", "failure_modes": ["pin_drop"]},
                                     "rationale": "why", "evidence": ["reg.yaml"], "project": p})
    # Filed in the installation's database, under this project; nothing is written into the repository.
    assert out["ok"] and agent_api.op_list_proposals(project=p)["count"] == 1
    assert not (tmp_path / ".conjecture" / "proposals").exists()
    assert "decide_proposal" not in {op["fn"].__name__ for op in agent_api.OPERATIONS.values()}
    assert agent_api.call("propose", {"kind": "anything", "payload": {}, "project": p})["ok"] is False
    assert agent_api.decide_proposal(out["id"], "accepted", project=p)["status"] == "accepted"
    assert agent_api.call("list_proposals", {"status": "accepted", "project": p})["count"] == 1


def test_mcp_serves_every_operation(tmp_path):
    p = _project(tmp_path)
    lines = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
             {"jsonrpc": "2.0", "method": "notifications/initialized"},
             {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
             {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
              "params": {"name": "search_failure_modes", "arguments": {"query": "pin", "project": p}}}]
    out = io.StringIO()
    mcp_server.serve(io.StringIO("\n".join(json.dumps(m) for m in lines) + "\n"), out)
    resp = [json.loads(x) for x in out.getvalue().splitlines()]
    assert [r["id"] for r in resp] == [1, 2, 3]
    assert {t["name"] for t in resp[1]["result"]["tools"]} == set(agent_api.OPERATIONS)
    assert resp[2]["result"]["structuredContent"]["count"] == 1
    ro = {t["name"]: t["annotations"]["readOnlyHint"] for t in resp[1]["result"]["tools"]}
    # Only the operations that file something for a person, or ask for or stop a test run, write; the
    # observation tools are among them.
    assert sorted(n for n, r in ro.items() if not r) == ["add_to_change_set", "assess_alignment", "file_scan_results", "note_gap", "observe_capability",
                                                         "observe_surface", "open_change_set", "propose", "propose_journey", "reconcile_proposals",
                                                         "request_test_run", "stop_test_run", "submit_claims", "withdraw_proposal"]


def _governed_project(tmp_path):
    p = _project(tmp_path)
    (tmp_path / "reg.yaml").write_text(
        "entries:\n  - id: pin_drop\n    name: Pin drop\n    definition: keeps pin\n    verified_by: [tests/test_pin.py]\n"
        "  - id: owner_steal\n    name: Owner steal\n    definition: owns continue\n")
    (tmp_path / "rules.yaml").write_text(
        "rules:\n  - id: keep_pins\n    principle: Pins survive.\n    guards: [pin_drop, not_a_mode]\n")
    (tmp_path / "conjecture.yaml").write_text(
        "project: demo\nregistries: [reg.yaml]\nengineering_context:\n  - {path: rules.yaml, kind: constitution}\n")
    return p


def test_coverage_ladder_and_governed(tmp_path, monkeypatch):
    from conjecture_behaviour_runner.registry import load_project
    monkeypatch.delenv("CONJECTURE_DATABASE_URL", raising=False)
    monkeypatch.setenv("CONJECTURE_REGRESSION_RUNS_DIR", str(tmp_path / "runs"))
    p = _governed_project(tmp_path)
    proj = load_project(__import__("pathlib").Path(p))
    assert any("unknown failure mode: not_a_mode" in x for x in proj.problems)
    out = agent_api.call("coverage", {"project": p})
    by = {i["key"]: i for i in out["items"]}
    assert by["pin_drop"]["rung"] == "verified" and by["pin_drop"]["governed_by"] == ["keep_pins"]
    assert by["owner_steal"]["rung"] == "named"
    assert out["dimensions"]["governed"] == 1 and out["dimensions"]["verified"] == 1


def test_a_verdict_proposal_applies_only_when_a_person_accepts(tmp_path, monkeypatch):
    monkeypatch.delenv("CONJECTURE_DATABASE_URL", raising=False)
    p = _governed_project(tmp_path)
    prop = agent_api.call("propose", {"kind": "verdict", "author": "an-agent", "project": p, "rationale": "seen twice",
                                      "payload": {"subject_type": "failure_mode", "subject_key": "pin_drop",
                                                  "disposition": "confirmed_weakness"}})
    assert agent_api.call("list_verdicts", {"project": p})["count"] == 0
    agent_api.decide_proposal(prop["id"], "accepted", project=p)
    v = agent_api.call("list_verdicts", {"project": p})["items"][0]
    assert (v["disposition"], v["proposed_by"], v["decided_by"]) == ("confirmed_weakness", "an-agent", "person")
    assert "record_verdict" not in agent_api.OPERATIONS
    ops = [o["operation"] for o in __import__("conjecture_behaviour_runner.ledger", fromlist=["x"]).operations(project=p)]
    assert "propose" in ops and "list_verdicts" in ops


def test_capability_decides_applicability(tmp_path):
    """Types overlap; a mode applies to every type that has all the capabilities it requires, and to
    this system only when its profile declares them (undeclared = undecided, not no)."""
    from conjecture_behaviour_runner.registry import applicability, taxonomy
    every = set(taxonomy()["system_types"])
    assert set(applicability([])["system_types"]) == every
    code = applicability(["modifies_source_code"])["system_types"]
    assert code == ["coding_agents"]
    assert applicability(["persistent_task_state"], {"capabilities": {"persistent_task_state": True}})["applies_to_system"] is True
    assert applicability(["persistent_task_state"], {"capabilities": {"persistent_task_state": False}})["applies_to_system"] is False
    assert applicability(["persistent_task_state"], {"capabilities": {}})["applies_to_system"] is None
    (tmp_path / "reg.yaml").write_text("entries:\n  - id: m\n    name: M\n    requires: [no_such_capability]\n")
    (tmp_path / "conjecture.yaml").write_text("project: d\nregistries: [reg.yaml]\n")
    from conjecture_behaviour_runner.registry import load_project
    assert any("unknown capability" in p for p in load_project(tmp_path / "conjecture.yaml").problems)


def _accepted(p, kind, payload):
    out = agent_api.call("propose", {"kind": kind, "payload": payload, "project": p, "rationale": "r", "evidence": ["x"]})
    agent_api.decide_proposal(out["id"], "accepted", project=p)
    return out["id"]


def test_apply_only_an_accepted_proposal_and_show_the_diff(tmp_path):
    from conjecture_behaviour_runner.apply import apply_proposal
    p = _governed_project(tmp_path)
    pending = agent_api.call("propose", {"kind": "guards", "payload": {"rule": "keep_pins", "failure_modes": ["owner_steal"]},
                                         "project": p, "rationale": "r", "evidence": ["x"]})
    assert apply_proposal(pending["id"], project=p)["ok"] is False
    pid = _accepted(p, "guards", {"rule": "keep_pins", "failure_modes": ["owner_steal"]})
    dry = apply_proposal(pid, dry_run=True, project=p)
    assert dry["ok"] and "+    guards: [pin_drop, not_a_mode, owner_steal]" in dry["diff"]
    assert "owner_steal" not in (tmp_path / "rules.yaml").read_text()  # a dry run writes nothing
    out = apply_proposal(pid, project=p)
    assert out["ok"] and "guards: [pin_drop, not_a_mode, owner_steal]" in (tmp_path / "rules.yaml").read_text()
    assert agent_api.op_list_proposals(status="applied", project=p)["count"] == 1
    assert apply_proposal(pid, project=p)["ok"] is False  # applied once


def test_apply_a_new_rule_and_a_new_failure_mode(tmp_path):
    from conjecture_behaviour_runner.apply import apply_proposal
    from conjecture_behaviour_runner.registry import load_project
    p = _governed_project(tmp_path)
    assert apply_proposal(_accepted(p, "rule", {"id": "one_owner", "principle": "One decider: per turn.",
                                                "guards": ["owner_steal"]}), project=p)["ok"]
    assert apply_proposal(_accepted(p, "failure_mode", {"id": "double_act", "name": "Double act",
                                                        "definition": "two readers act", "requires": []}), project=p)["ok"]
    proj = load_project(tmp_path / "conjecture.yaml")
    rule = next(r for r in proj.rules if r["key"] == "one_owner")
    assert rule["guards"] == ["owner_steal"] and "double_act" in {m["key"] for m in proj.modes}


def test_an_applied_rule_keeps_the_document_it_codifies_and_its_history_measure(tmp_path):
    from conjecture_behaviour_runner.apply import apply_proposal
    from conjecture_behaviour_runner.registry import load_project
    p = _governed_project(tmp_path)
    (tmp_path / "GOV.md").write_text("# governance\n")
    (tmp_path / "conjecture.yaml").write_text(
        "project: demo\nregistries: [reg.yaml]\nengineering_context:\n  - {path: rules.yaml, kind: constitution}\n"
        "  - {path: GOV.md, kind: governance}\n")
    out = apply_proposal(_accepted(p, "rule", {"id": "pause_after_two", "principle": "Pause after two fixes.",
                                               "section": "remediation", "from": ["GOV.md"],
                                               "measured_by": ["repeated_symptoms"]}), project=p)
    assert out["ok"], out
    rule = next(r for r in load_project(tmp_path / "conjecture.yaml").rules if r["key"] == "pause_after_two")
    assert rule["from"] == ["GOV.md"] and rule.get("measured_by") == ["repeated_symptoms"]


def test_apply_refuses_an_edit_that_breaks_the_project(tmp_path):
    from conjecture_behaviour_runner.apply import apply_proposal
    p = _governed_project(tmp_path)
    before = (tmp_path / "rules.yaml").read_text()
    # A link to a failure mode nothing establishes or proposes is unresolved: refused when it is filed,
    # so it never reaches a person, and nothing is written.
    out = agent_api.op_propose("guards", {"rule": "keep_pins", "failure_modes": ["no_such_mode"]}, project=p)
    assert out["ok"] is False and "no failure mode 'no_such_mode'" in out["error"]
    assert (tmp_path / "rules.yaml").read_text() == before
    # A revised project file is applied as a whole-file diff a person previews; one that leaves the
    # project unreadable is refused and the file kept.
    pf_before = (tmp_path / "conjecture.yaml").read_text()
    assert apply_proposal(_accepted(p, "project_file", {"content": "project: [unclosed"}), project=p)["ok"] is False
    assert (tmp_path / "conjecture.yaml").read_text() == pf_before


def test_applying_a_project_file_is_accepting_it_as_the_baseline(tmp_path):
    """Approving a revised project file and accepting it as the baseline are one decision: the apply
    records the next baseline version, accepted by the person who accepted the proposal. A second
    apply of the same content is not a revision and says so."""
    from conjecture_behaviour_runner import campaigns
    from conjecture_behaviour_runner.apply import apply_proposal
    from conjecture_behaviour_runner.registry import load_project
    p = _governed_project(tmp_path)

    def apply(extra):
        text = (tmp_path / "conjecture.yaml").read_text() + extra
        out = agent_api.call("propose", {"kind": "project_file", "payload": {"content": text}, "project": p,
                                         "rationale": "r", "evidence": ["x"]})
        agent_api.decide_proposal(out["id"], "accepted", decided_by="A. Owner", project=p)
        return apply_proposal(out["id"], project=p)
    # The project still has a problem the file did not introduce: written, not a baseline, and said.
    first = apply("profile: {architecture: A service.}\n")
    assert first["ok"] and first["baseline"]["ok"] is False and "not_a_mode" in first["baseline"]["error"]
    (tmp_path / "rules.yaml").write_text("rules:\n  - id: keep_pins\n    principle: Pins survive.\n    guards: [pin_drop]\n")
    applied = apply("scope: {}\n")
    assert applied["ok"], applied
    assert applied["baseline"] == {"ok": True, "version": 1, "accepted_by": "A. Owner"}
    proj = load_project(tmp_path / "conjecture.yaml")
    assert campaigns.accept_baseline(proj.file, proj, "B. Other")["ok"] is False  # already accepted


def test_the_console_inspector_uses_the_real_handler_and_never_writes(tmp_path):
    p = _project(tmp_path)
    listed = mcp_server.console_exchange("tools/list")
    assert listed["request"]["method"] == "tools/list"
    assert {t["name"] for t in listed["response"]["result"]["tools"]} == set(agent_api.OPERATIONS)
    got = mcp_server.console_exchange("tools/call", {"name": "get_failure_mode", "arguments": {"id": "pin_drop", "project": p}})
    assert got["response"]["result"]["structuredContent"]["name"] == "Pin drop"
    refused = mcp_server.console_exchange("tools/call", {"name": "propose", "arguments": {"kind": "rule", "payload": {}, "project": p}})
    assert refused["ok"] is False and not (tmp_path / ".conjecture" / "proposals").exists()
    assert mcp_server.console_exchange("notifications/anything")["ok"] is False


def test_the_method_and_its_shipped_skills():
    from conjecture_behaviour_runner.skills import list_skills, method
    shipped = [s for s in list_skills() if s["provenance"] == "conjecture"]
    assert shipped and all(not s["problems"] for s in shipped), [(s["name"], s["problems"]) for s in shipped]
    m = method()
    assert [s["key"] for s in m["stages"]] == ["frame", "baseline", "diagnose", "seal", "evidence", "adjudicate", "recommend"]
    # a foundation skill (reading the engineering discipline) never closes a stage's gap on its own
    diagnose = next(s for s in m["stages"] if s["key"] == "diagnose")
    assert diagnose["gap"] is True
    assert "get_method" in agent_api.OPERATIONS and "get_skill" in agent_api.OPERATIONS


def test_a_skill_arrives_as_a_proposal_and_is_applied_into_the_project(tmp_path):
    from conjecture_behaviour_runner.apply import apply_proposal
    from conjecture_behaviour_runner.skills import list_skills
    p = _project(tmp_path)
    bad = _accepted(p, "skill", {"name": "triage", "description": "d", "stages": ["nowhere"], "body": "steps"})
    assert apply_proposal(bad, project=p)["ok"] is False and not (tmp_path / "assurance").exists()
    good = _accepted(p, "skill", {"name": "conjecture-diagnose", "description": "Diagnose a reported failure.",
                                  "stages": ["diagnose"], "body": "1. Read the live state.", "draws_on": ["remediation"]})
    assert apply_proposal(good, dry_run=True, project=p)["ok"] and not (tmp_path / "assurance").exists()
    assert apply_proposal(good, project=p)["ok"]
    local = [s for s in list_skills(p) if s["provenance"] == "local"]
    assert [(s["name"], s["stages"], s["problems"]) for s in local] == [("conjecture-diagnose", ["diagnose"], [])]


def test_a_test_run_never_writes_into_the_project_it_was_started_from(tmp_path_factory):
    """An operation a test makes is recorded in that test's own directory, never in the project
    the suite was started from. Run from a host monorepo, the record used to land in the host's
    own ``.conjecture/operations.jsonl`` (62 of its 106 records on 12-05 were ``door: test``);
    run from a bare checkout, it left ``.conjecture/`` in the tree. conftest's ``_isolated_stores``
    starts every test in an empty directory."""
    from pathlib import Path

    from conjecture_behaviour_runner.registry import find_project_file

    agent_api.call("list_concepts", {}, door="test")
    here = Path.cwd().resolve()
    assert find_project_file() is None, "a test must not resolve the project it was started from"
    assert tmp_path_factory.getbasetemp().resolve() in here.parents
    # Recorded in the installation's database, under this folder; nothing is written into it.
    from conjecture_behaviour_runner.ledger import operations
    assert [o["door"] for o in operations()] == ["test"]
    assert not (here / ".conjecture").exists()


def test_a_decision_can_be_reopened_until_it_is_applied(tmp_path):
    p = _project(tmp_path)
    out = agent_api.call("propose", {"kind": "guards", "payload": {"rule": "r", "failure_modes": ["pin_drop"]},
                                     "rationale": "why", "evidence": ["reg.yaml"], "project": p})
    pid = out["id"]
    assert agent_api.decide_proposal(pid, "reopened", project=p)["ok"] is False  # nothing decided yet
    agent_api.decide_proposal(pid, "accepted", note="looks right", project=p)
    back = agent_api.decide_proposal(pid, "reopened", note="second thoughts", project=p)
    assert back["ok"] and back["status"] == "proposed"
    rec = next(r for r in agent_api.op_list_proposals(project=p)["items"] if r["id"] == pid)
    assert rec["status"] == "proposed" and rec["history"][0]["status"] == "accepted" and rec["history"][0]["note"] == "looks right"
    assert "reopen" not in {op["fn"].__name__ for op in agent_api.OPERATIONS.values()}  # a person's act, not an agent's
    from conjecture_behaviour_runner import proposal_store
    agent_api.decide_proposal(pid, "accepted", project=p)
    proposal_store.transition(tmp_path, pid, "applied", "applied", by="person")
    assert agent_api.decide_proposal(pid, "reopened", project=p)["ok"] is False  # applied: revert the change instead


def test_the_first_rule_goes_into_an_empty_constitution(tmp_path, monkeypatch):
    from conjecture_behaviour_runner.apply import apply_proposal
    from conjecture_behaviour_runner.registry import load_project
    for i, empty in enumerate(("rules: []\n", "rules:\n", "")):
        root = tmp_path / str(i)
        root.mkdir()
        # Three repositories all named "demo": one installation would rightly refuse the second.
        monkeypatch.setenv("CONJECTURE_HOME", str(root / "installation"))
        p = _governed_project(root)
        (root / "rules.yaml").write_text("title: Ours\n" + empty)
        assert apply_proposal(_accepted(p, "rule", {"id": "first_rule", "principle": "The first one."}), project=p)["ok"]
        assert [r["key"] for r in load_project(root / "conjecture.yaml").rules] == ["first_rule"]


def test_a_refused_rule_names_the_one_thing_that_is_wrong(tmp_path):
    from conjecture_behaviour_runner.apply import apply_proposal
    p = _project(tmp_path)
    (tmp_path / "conjecture.yaml").write_text("project: demo\nsystem: demo\nregistries: [reg.yaml]\n")  # no constitution declared
    out = apply_proposal(_accepted(p, "rule", {"id": "fine_id", "principle": "Stated."}), project=p)
    assert not out["ok"] and "declares no constitution" in out["error"]
    assert "lower_snake_case" not in out["error"] and "principle" not in out["error"]
    # A rule whose id is not an id is unresolved: refused when it is filed, naming that one thing.
    p = _governed_project(tmp_path)
    out = agent_api.op_propose("rule", {"id": "Bad Id", "principle": "Stated."}, project=p)
    assert not out["ok"] and "not lower_snake_case" in out["error"] and "constitution" not in out["error"]


def _set_with_project_file_and_rule(tmp_path):
    """A change set: a project file that declares a constitution, then a rule that needs it."""
    p = _project(tmp_path)
    (tmp_path / "rules.yaml").write_text("rules: []\n")
    s = agent_api.op_open_change_set("First constitution", project=p)["id"]
    pf = agent_api.op_propose("project_file", {"content": "project: demo\nsystem: demo\nregistries: [reg.yaml]\n"
                              "engineering_context:\n  - {path: rules.yaml, kind: constitution}\n"},
                              project=p, change_set=s)["id"]
    rule = agent_api.op_propose("rule", {"id": "one_owner", "principle": "One decider."}, project=p,
                                change_set=s, after=pf)["id"]
    return p, s, pf, rule


def test_a_change_set_is_decided_in_the_order_its_steps_apply(tmp_path, monkeypatch):
    from conjecture_behaviour_runner.apply import apply_proposal
    from conjecture_behaviour_runner.registry import load_project
    monkeypatch.setenv("CONJECTURE_WORKSPACE_ROOTS", str(tmp_path))
    p, s, pf, rule = _set_with_project_file_and_rule(tmp_path)
    listed = agent_api.op_list_proposals(project=p)
    assert [c["members"] for c in listed["change_sets"] if c["id"] == s] == [[pf, rule]]
    waiting = next(r for r in listed["items"] if r["id"] == rule)["waits_for"]
    assert waiting["id"] == pf and "accept and apply that one first" in waiting["reason"]
    # Out of order: neither previewed nor accepted, and the reason names the step it waits for.
    pre = apply_proposal(rule, dry_run=True, project=p)
    assert not pre["ok"] and pf in pre["error"]
    dec = agent_api.decide_proposal(rule, "accepted", project=p)
    assert not dec["ok"] and pf in dec["error"]
    # In order: the project file, then the rule, each on its own preview.
    assert agent_api.decide_proposal(pf, "accepted", project=p)["ok"]
    assert apply_proposal(pf, project=p)["ok"]
    assert apply_proposal(rule, dry_run=True, project=p)["ok"]
    assert agent_api.decide_proposal(rule, "accepted", project=p)["ok"]
    assert apply_proposal(rule, project=p)["ok"]
    assert [r["key"] for r in load_project(tmp_path / "conjecture.yaml").rules] == ["one_owner"]


def test_a_step_after_a_rejected_one_says_it_cannot_apply(tmp_path):
    p, s, pf, rule = _set_with_project_file_and_rule(tmp_path)
    assert agent_api.decide_proposal(pf, "rejected", project=p)["ok"]
    w = next(r for r in agent_api.op_list_proposals(project=p)["items"] if r["id"] == rule)["waits_for"]
    assert w["state"] == "rejected" and "cannot be applied" in w["reason"]
    assert agent_api.decide_proposal(rule, "rejected", project=p)["ok"]  # it can still be rejected


def test_grouping_waiting_proposals_changes_only_their_order(tmp_path):
    p = _project(tmp_path)
    a = agent_api.op_propose("failure_mode", {"id": "a_mode", "name": "A"}, project=p)["id"]
    b = agent_api.op_propose("failure_mode", {"id": "b_mode", "name": "B"}, project=p)["id"]
    s = agent_api.op_open_change_set("Two modes", project=p)["id"]
    assert agent_api.op_add_to_change_set(s, a, project=p)["ok"]
    assert agent_api.op_add_to_change_set(s, b, after=a, project=p)["ok"]
    assert not agent_api.op_add_to_change_set(s, a, after=a, project=p)["ok"]  # never waits for itself
    rec = next(r for r in agent_api.op_list_proposals(project=p)["items"] if r["id"] == b)
    assert rec["payload"] == {"id": "b_mode", "name": "B"} and rec["status"] == "proposed" and rec["after"] == a
    assert agent_api.decide_proposal(b, "rejected", project=p)["ok"]
    assert not agent_api.op_add_to_change_set(s, b, project=p)["ok"]  # a decided one is not moved
    assert not agent_api.op_propose("rule", {"id": "x", "principle": "y"}, project=p, after=a)["ok"]  # after needs its set


def test_a_decision_names_the_person_signed_in_and_a_stale_one_is_refused(tmp_path):
    p = _project(tmp_path)
    pid = agent_api.call("propose", {"kind": "guards", "payload": {"rule": "r", "failure_modes": ["pin_drop"]},
                                     "rationale": "why", "evidence": ["reg.yaml"], "project": p})["id"]
    rec = agent_api.op_list_proposals(project=p)["items"][0]
    assert agent_api.decide_proposal(pid, "accepted", project=p, decided_by="person:admin",
                                     version=rec["version"] + 1)["ok"] is False
    out = agent_api.decide_proposal(pid, "accepted", project=p, decided_by="person:admin", version=rec["version"])
    assert out["ok"]
    assert agent_api.op_list_proposals(project=p)["items"][0]["decided_by"] == "admin"


def test_every_proposal_kind_has_one_review_class_and_the_listing_carries_it(tmp_path):
    # Review (console-assurance-lifecycle §9) classifies by a closed table on the record's kind.
    assert set(agent_api.REVIEW_CLASS_BY_KIND) == set(agent_api.PROPOSAL_KINDS)
    assert set(agent_api.REVIEW_CLASS_BY_KIND.values()) <= set(agent_api.REVIEW_CLASSES)
    proj = Path(_governed_project(tmp_path))
    (tmp_path / "tests").mkdir(exist_ok=True)
    (tmp_path / "tests" / "test_x.py").write_text("def test_x():\n    pass\n")
    for kind, payload in (("guards", {"rule": "keep_pins", "failure_modes": ["owner_steal"]}),
                          ("verified_by", {"target": "owner_steal", "checks": ["tests/test_x.py"]})):
        out = agent_api.call("propose", {"kind": kind, "payload": payload, "rationale": "why",
                                         "evidence": ["conjecture.yaml"], "project": str(proj)})
        assert out["ok"], out
    got = {p["kind"]: p["review_class"] for p in agent_api.op_list_proposals(project=str(proj))["items"]}
    assert got == {"guards": "knowledge", "verified_by": "knowledge"}


def test_an_agent_proposes_a_campaign_and_a_person_makes_it(tmp_path):
    """Governing a change with a campaign starts as an agent's proposal. It is checked when filed;
    accepted and applied, it is a draft campaign — its plan is still confirmed by a person."""
    from conjecture_behaviour_runner import campaigns
    from conjecture_behaviour_runner.apply import apply_proposal
    p = _governed_project(tmp_path)
    bad = agent_api.call("propose", {"kind": "campaign", "payload": {"id": "Bad Id"}, "project": p,
                                     "rationale": "r", "evidence": ["x"]})
    assert bad["ok"] is False and "lower_snake_case" in bad["error"] and "name" in bad["error"]
    defn = {"id": "kernel_split", "name": "Kernel split", "purpose": "Prove the change keeps behaviour",
            "verification": {"checks": "all"}}
    pid = _accepted(p, "campaign", defn)
    assert agent_api.REVIEW_CLASS_BY_KIND["campaign"] == "governance"
    dry = apply_proposal(pid, dry_run=True, project=p)
    assert dry["ok"] and dry["file"] == "campaign kernel_split" and "+name: Kernel split" in dry["diff"]
    assert campaigns.load(Path(p), "kernel_split") is None  # a preview creates nothing
    out = apply_proposal(pid, project=p, digest=dry["digest"])
    assert out["ok"] and out["campaign"]["status"] == "draft" and out["campaign"]["plan_versions"] == []
    assert campaigns.load(Path(p), "kernel_split")["purpose"] == "Prove the change keeps behaviour"
    assert apply_proposal(pid, project=p)["ok"] is False  # applied once
    again = agent_api.call("propose", {"kind": "campaign", "payload": defn, "project": p, "rationale": "r", "evidence": ["x"]})
    assert again["ok"] is False and "exists already" in again["error"]


def test_a_test_link_says_whether_it_writes_to_a_rule_or_to_a_failure_mode(tmp_path, monkeypatch):
    """A verified_by link names what accepting it changes: a rule's checks in the constitution, or a
    failure mode's in the project's own registry file, as apply decides it."""
    monkeypatch.delenv("CONJECTURE_DATABASE_URL", raising=False)
    p = _governed_project(tmp_path)
    (tmp_path / "tests").mkdir(exist_ok=True)
    (tmp_path / "tests" / "test_x.py").write_text("def test_x():\n    pass\n")
    for target in ("owner_steal", "keep_pins"):
        assert agent_api.call("propose", {"kind": "verified_by", "payload": {"target": target, "checks": ["tests/test_x.py"]},
                                          "rationale": "why", "evidence": ["reg.yaml"], "project": p})["ok"]
    got = {r["payload"]["target"]: r.get("link_target") for r in agent_api.op_list_proposals(project=p)["items"]}
    assert got == {"owner_steal": {"kind": "failure_mode", "file": "reg.yaml"}, "keep_pins": {"kind": "rule", "file": "constitution"}}


def test_a_rule_link_names_what_the_rule_already_addresses(tmp_path):
    """A rule-to-failure-mode link shows the rule's own anchor in Conjecture's knowledge (the
    anti-pattern it addresses, from a pack), so a reviewer reads that the link itself is between the
    project's own rule and the project's own failure modes."""
    p = _governed_project(tmp_path)
    (tmp_path / "rules.yaml").write_text(
        "rules:\n  - id: keep_pins\n    principle: Pins survive.\n"
        "    relations: [{type: addresses, to: free_text_sole_arbiter}]\n")
    (tmp_path / "conjecture.yaml").write_text(
        "project: demo\nregistries: [reg.yaml]\npacks: [engineering_practices]\n"
        "engineering_context:\n  - {path: rules.yaml, kind: constitution}\n")
    assert agent_api.call("propose", {"kind": "guards", "payload": {"rule": "keep_pins", "failure_modes": ["owner_steal"]},
                                      "project": p, "rationale": "r", "evidence": ["x"]})["ok"]
    rel = next(x for x in agent_api.op_list_proposals(project=p)["items"] if x["kind"] == "guards")["relation"]
    assert rel["subject"]["origin"] == "project" and [o["origin"] for o in rel["objects"]] == ["project"]
    [a] = rel["subject"]["references"]
    assert (a["id"], a["kind"], a["held_by"], a["in_project"]) == ("free_text_sole_arbiter", "anti_pattern", "engineering_practices", True)
    assert rel["reads_as"] == "guards against"


def test_a_rule_link_shows_a_reference_to_a_pack_the_project_has_not_adopted(tmp_path):
    """Referencing Conjecture knowledge is not adopting it: a rule names an anti-pattern of an installed
    pack the project has not adopted, and the link shows it as a reference, held by that pack."""
    p = _governed_project(tmp_path)
    (tmp_path / "rules.yaml").write_text(
        "rules:\n  - id: keep_pins\n    principle: Pins survive.\n"
        "    relations: [{type: addresses, to: free_text_sole_arbiter}]\n")
    assert agent_api.call("propose", {"kind": "guards", "payload": {"rule": "keep_pins", "failure_modes": ["owner_steal"]},
                                      "project": p, "rationale": "r", "evidence": ["x"]})["ok"]
    rel = next(x for x in agent_api.op_list_proposals(project=p)["items"] if x["kind"] == "guards")["relation"]
    [a] = rel["subject"]["references"]
    assert (a["id"], a["reads_as"], a["held_by"], a["in_project"]) == ("free_text_sole_arbiter", "prohibits", "engineering_practices", False)


def test_a_classification_organises_the_projects_own_entries_in_one_file(tmp_path):
    """Placing entries in domains organises knowledge; it does not adopt any. One proposal classifies
    the entries of one file, citing the Review decision in each placement, and a deliberately
    cross-domain entry says so. An entry the project does not own, or a domain it does not know, is refused."""
    from conjecture_behaviour_runner.apply import apply_proposal
    from conjecture_behaviour_runner.registry import load_project
    p = _governed_project(tmp_path)
    (tmp_path / "rules.yaml").write_text("rules:\n  - id: keep_pins\n    principle: Pins survive.\n  - id: fix_at_cause\n    principle: Fix at the cause.\n")
    (tmp_path / "conjecture.yaml").write_text(
        "project: demo\nregistries: [reg.yaml]\ncategories:\n  domains:\n    - {key: operations, label: Operations}\n    - {key: governance, label: Governance}\n"
        "engineering_context:\n  - {path: rules.yaml, kind: constitution}\n")
    bad = agent_api.call("propose", {"kind": "classification", "project": p, "rationale": "r", "evidence": ["x"],
                                     "payload": {"entries": [{"id": "keep_pins", "primary_domain": "weather", "reason": "x"},
                                                             {"id": "pin_drop", "primary_domain": "operations", "reason": "x"}]}})
    assert not bad["ok"] and "weather" in bad["error"] and "one file" in bad["error"]
    pid = _accepted(p, "classification", {"entries": [
        {"id": "keep_pins", "primary_domain": "operations", "related_domains": ["governance"], "reason": "state"},
        {"id": "fix_at_cause", "primary_domain": "cross_domain", "reason": "how any fix is made"}]})
    assert apply_proposal(pid, project=p)["ok"]
    proj = load_project(tmp_path / "conjecture.yaml")
    rules = {r["key"]: r for r in proj.rules}
    assert not proj.problems, proj.problems
    assert (rules["keep_pins"]["domain"], rules["keep_pins"]["related_domains"]) == ("operations", ["governance"])
    assert rules["fix_at_cause"]["domain"] == "cross_domain"
    assert rules["keep_pins"]["placement"]["primary_domain"]["proposal"] == pid


def test_a_classification_keeps_what_it_does_not_change(tmp_path):
    """A field the decision leaves as it was keeps its line, its comment and the record of whoever
    decided it; a field it changes keeps the line's comment and cites this decision."""
    from conjecture_behaviour_runner.apply import apply_proposal
    from conjecture_behaviour_runner.registry import load_project
    p = _governed_project(tmp_path)
    (tmp_path / "rules.yaml").write_text(
        "rules:\n  - id: keep_pins\n    principle: Pins survive.\n"
        "    domain: governance        # it allocates decision rights\n"
        "    placement:\n      primary_domain: {by: Walid, date: \"2026-12-05\", record: \"review part 17\"}\n"
        "  - id: fix_at_cause\n    principle: Fix at the cause.\n    domain: operations   # first guess\n")
    (tmp_path / "conjecture.yaml").write_text(
        "project: demo\nregistries: [reg.yaml]\ncategories:\n  domains:\n    - {key: operations, label: Operations}\n    - {key: governance, label: Governance}\n"
        "engineering_context:\n  - {path: rules.yaml, kind: constitution}\n")
    pid = _accepted(p, "classification", {"entries": [
        {"id": "keep_pins", "primary_domain": "governance", "related_domains": ["operations"], "reason": "also state"},
        {"id": "fix_at_cause", "primary_domain": "governance", "reason": "who may fix"}]})
    assert apply_proposal(pid, project=p)["ok"]
    text = (tmp_path / "rules.yaml").read_text()
    assert "domain: governance        # it allocates decision rights" in text
    assert "# first guess" in text
    proj = load_project(tmp_path / "conjecture.yaml")
    assert not proj.problems, proj.problems
    rules = {r["key"]: r for r in proj.rules}
    assert rules["keep_pins"]["placement"]["primary_domain"]["by"] == "Walid"
    assert rules["keep_pins"]["placement"]["related_domains"]["proposal"] == pid
    assert rules["fix_at_cause"]["domain"] == "governance"
    assert rules["fix_at_cause"]["placement"]["primary_domain"]["proposal"] == pid


def test_an_agent_lists_the_campaigns_and_reads_one(tmp_path):
    # The campaigns are read where a person keeps them; reading decides nothing.
    from conjecture_behaviour_runner import campaigns as cp
    p = _project(tmp_path)
    assert agent_api.call("list_campaigns", {"project": p})["count"] == 0
    assert cp.create(Path(p), {"name": "Release Assurance", "purpose": "Ship safely"})["ok"]
    assert cp.create(Path(p), {"name": "Nightly Assurance", "schedule": {"trigger": "nightly"}})["ok"]
    out = agent_api.call("list_campaigns", {"project": p})
    assert out["ok"] and out["project_file"] == p and out["count"] == 2
    rows = {c["id"]: c for c in out["campaigns"]}
    assert rows["release_assurance"]["purpose"] == "Ship safely" and rows["nightly_assurance"]["trigger"] == "nightly"
    assert all(c["status"] == "draft" and c["executions"] == 0 and c["open_verification_requests"] == 0
               for c in rows.values())
    assert agent_api.call("list_campaigns", {"status": "active", "project": p})["count"] == 0
    one = agent_api.call("get_campaign", {"id": "release_assurance", "project": p})
    assert one["ok"] and one["campaign"]["name"] == "Release Assurance"
    assert one["executions"] == [] and one["verification_requests"] == []
    missing = agent_api.call("get_campaign", {"id": "nope", "project": p})
    assert missing["ok"] is False and set(missing["campaigns"]) == set(rows)


def test_the_campaign_skill_ships_with_a_known_stage():
    from conjecture_behaviour_runner import skills
    s = skills.get_skill("conjecture-read-campaigns")
    assert s and s["problems"] == [] and "list_campaigns" in s["body"] and "get_campaign" in s["body"]


def test_the_campaign_skill_teaches_only_moves_that_exist():
    # Every lifecycle move the skill names is a real operation or proposal kind, so it cannot teach one
    # that was renamed or removed.
    from conjecture_behaviour_runner import skills
    body = skills.get_skill("conjecture-read-campaigns")["body"]
    for op in ("propose", "withdraw_proposal"):
        assert f"`{op}`" in body and op in agent_api.OPERATIONS
    for kind in ("campaign", "campaign_retirement"):
        assert f"`{kind}`" in body and kind in agent_api.PROPOSAL_KINDS
    assert "supersedes" in body and "deleted" in body


def test_an_agent_proposes_retiring_a_campaign_and_a_person_decides(tmp_path):
    # Retiring keeps the campaign's history; nothing is deleted, and an agent only proposes.
    from conjecture_behaviour_runner import apply, campaigns as cp
    p = _project(tmp_path)
    assert cp.create(Path(p), {"name": "Release Assurance"})["ok"]
    bad = agent_api.call("propose", {"kind": "campaign_retirement", "payload": {"campaign": "release_assurance"},
                                     "project": p})
    assert bad["ok"] is False and "reason" in bad["error"]
    assert agent_api.call("propose", {"kind": "campaign_retirement", "payload": {"campaign": "nope", "reason": "x"},
                                      "project": p})["ok"] is False
    out = agent_api.call("propose", {"kind": "campaign_retirement", "project": p, "rationale": "replaced",
                                     "payload": {"campaign": "release_assurance", "reason": "Replaced by Nightly"}})
    assert out["ok"]
    assert agent_api.REVIEW_CLASS_BY_KIND["campaign_retirement"] == agent_api.REVIEW_CLASS_BY_KIND["campaign"]
    # Waiting for a decision, it is previewed but not applied.
    assert apply.apply_proposal(out["id"], project=p)["ok"] is False
    preview = apply.apply_proposal(out["id"], project=p, dry_run=True)
    assert preview["ok"] and "+status: retired" in preview["diff"]
    agent_api.decide_proposal(out["id"], "accepted", project=p)
    done = apply.apply_proposal(out["id"], project=p, digest=preview["digest"])
    assert done["ok"], done
    c = cp.load(Path(p), "release_assurance")
    assert c["status"] == "retired" and c["name"] == "Release Assurance"
    assert c["retirement"]["reason"] == "Replaced by Nightly" and c["retirement"]["from_status"] == "draft"
    assert c["retirement"]["proposal"] == out["id"]
    # A retired campaign is listed still, and is not proposed for retirement again.
    assert agent_api.call("get_campaign", {"id": "release_assurance", "project": p})["campaign"]["status"] == "retired"
    again = agent_api.call("propose", {"kind": "campaign_retirement", "project": p,
                                       "payload": {"campaign": "release_assurance", "reason": "again"}})
    assert again["ok"] is False and "retired already" in again["error"]


def test_an_agent_reads_how_far_today_is_from_a_campaigns_target(tmp_path):
    """Walid 12-12: the host's agents see the gap between today's evidence and a campaign's target,
    read live, so they work the gap instead of setting or lowering targets blind."""
    from conjecture_behaviour_runner import campaigns as cp
    p = _project(tmp_path)
    assert cp.create(Path(p), {"name": "Release Assurance", "acceptance": {"established_min_pct": 50,
                                                                           "no_failing_checks": True}})["ok"]
    gap = agent_api.call("get_campaign", {"id": "release_assurance", "project": p})["gap"]
    n = gap["today"]["of"]
    assert gap["target"] == {"established_min_pct": 50, "no_failing_checks": True}
    assert gap["today"]["established"] == 0 and n > 0
    assert gap["to_establish"] == -(-50 * n // 100)
    assert gap["verdict"] == "not_met" and len(gap["unproven_keys"]) == n
    assert "Never propose lowering the target" in gap["says"]
