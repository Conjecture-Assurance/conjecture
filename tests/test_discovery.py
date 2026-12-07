"""Discovery: an observer reports what the implementation shows, in the vocabulary the ontology and
the taxonomy define; code checks it, files it for a person, and reconciles what they accept with the
declaration. An observation can widen what applies and never narrows it.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from conjecture_behaviour_runner import agent_api, discovery, mcp_server
from conjecture_behaviour_runner.registry import applicability, load_project, taxonomy


@pytest.fixture()
def repo(tmp_path: Path, monkeypatch) -> str:
    (tmp_path / "app" / "chat").mkdir(parents=True)
    (tmp_path / "app" / "chat" / "turn.py").write_text("def turn(): ...\n")
    (tmp_path / "app" / "jobs.py").write_text("def run(): ...\n")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "notes.md").write_text("notes\n")
    f = tmp_path / "conjecture.yaml"
    f.write_text("""project: demo
system: demo
profile:
  capabilities:
    conversational_interaction: true
    modifies_source_code: false
scope:
  include: [app]
  surfaces:
    - {name: Chat, paths: [app/chat]}
""", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    return str(f)


def _cap(repo: str, **kw):
    args = {"capability": "modifies_source_code", "state": "present", "reason": "writes files",
            "evidence": [{"path": "app/jobs.py", "lines": "1", "why": "writes"}], "author": "agent-x", "project": repo}
    return agent_api.call("observe_capability", {**args, **kw}, door="mcp")


def test_the_tools_speak_the_ontology_and_the_taxonomy() -> None:
    p = discovery.tool_params()["observe_capability"]
    assert p["capability"]["enum"] == list(taxonomy()["capabilities"])
    assert p["state"]["enum"] == ["present", "absent", "uncertain"]
    # The meaning comes from the ontology, not from a list typed into the tool.
    assert "makes a class of failure possible" in p["capability"]["description"]
    tools = {t["name"]: t for t in mcp_server._tools()}
    assert tools["observe_capability"]["inputSchema"]["properties"]["capability"]["enum"] == p["capability"]["enum"]
    assert tools["observe_capability"]["annotations"]["readOnlyHint"] is False
    # A write is never sent from the console's try-it panel.
    assert not mcp_server.console_exchange("tools/call", {"name": "observe_capability", "arguments": {}})["ok"]


@pytest.mark.parametrize("kw, says", [
    ({"capability": "reads_minds"}, "not in the taxonomy"),
    ({"state": "probably"}, "state must be one of"),
    ({"evidence": []}, "present needs evidence"),
    ({"evidence": [{"path": "../outside.py"}]}, "relative to the repository root"),
    ({"evidence": [{"path": "docs/notes.md"}]}, "outside the system's scope"),
    ({"evidence": [{"path": "app/missing.py"}]}, "not found"),
    ({"at_surface": "Billing"}, "not a declared product surface"),
    ({"reason": ""}, "reason"),
])
def test_an_observation_outside_the_contract_is_refused_and_nothing_is_filed(repo: str, kw, says) -> None:
    out = _cap(repo, **kw)
    assert out["ok"] is False and any(says in p for p in out["problems"]), out
    assert agent_api.call("list_proposals", {"project": repo})["count"] == 0


def test_an_observation_cannot_bypass_its_checks_through_propose(repo: str) -> None:
    out = agent_api.call("propose", {"kind": "observed_capability", "payload": {"capability": "x"}, "project": repo})
    assert out["ok"] is False and "observe_capability" in out["error"]


def test_a_filed_observation_waits_for_a_person_and_changes_nothing_until_accepted(repo: str) -> None:
    out = _cap(repo)
    assert out["ok"], out
    rec = agent_api.call("list_proposals", {"project": repo})["items"][0]
    assert rec["kind"] == "observed_capability" and rec["status"] == "proposed"
    assert rec["payload"]["observed_by"] == {"kind": "project_agent", "name": "agent-x"}
    r = discovery.reconcile(load_project(Path(repo)))
    assert next(c for c in r["capabilities"] if c["capability"] == "modifies_source_code")["state"] == "unobserved"
    assert r["pending"] == 1
    # Not yet accepted: the declared absence still decides.
    assert applicability(["modifies_source_code"], load_project(Path(repo)).profile)["applicability_state"] == "not_applicable"


def test_an_accepted_observation_contests_a_declared_absence_and_never_narrows(repo: str) -> None:
    pid = _cap(repo)["id"]
    agent_api.decide_proposal(pid, "accepted", project=repo)
    absent = _cap(repo, capability="conversational_interaction", state="absent", evidence=[{"path": "app/chat/turn.py"}])
    agent_api.decide_proposal(absent["id"], "accepted", project=repo)
    proj = load_project(Path(repo))
    rows = {c["capability"]: c for c in discovery.reconcile(proj)["capabilities"]}
    assert rows["modifies_source_code"]["state"] == "discrepancy"
    assert rows["conversational_interaction"]["state"] == "discrepancy"
    assert rows["persistent_task_state"]["state"] == "unobserved"
    # Declared absent, observed present: contested, so undetermined — never not applicable.
    ap = applicability(["modifies_source_code"], proj.profile)
    assert ap["applicability_state"] == "undetermined" and ap["applicability_basis"]["contested"] == ["modifies_source_code"]
    # Declared present, observed absent: the observation does not narrow it.
    assert applicability(["conversational_interaction"], proj.profile)["applicability_state"] == "applicable"
    # The declaration itself is untouched.
    assert load_project(Path(repo)).profile["capabilities"]["modifies_source_code"] is False


def test_surfaces_and_gaps_are_reconciled_against_the_declared_surfaces(repo: str) -> None:
    a = agent_api.call("observe_surface", {"name": "turn endpoint", "paths": ["app/chat"], "declared_surface": "Chat",
                                           "reason": "the chat turn", "project": repo})
    b = agent_api.call("observe_surface", {"name": "job runner", "paths": ["app/jobs.py"], "reason": "background jobs",
                                           "project": repo})
    g = agent_api.call("note_gap", {"subject_type": "capability", "subject": "operates_autonomously",
                                    "question": "is there a scheduler?", "would_settle": "the deploy config", "project": repo})
    assert a["ok"] and b["ok"] and g["ok"], (a, b, g)
    bad = agent_api.call("observe_surface", {"name": "x", "paths": ["app"], "declared_surface": "Billing", "reason": "r", "project": repo})
    assert not bad["ok"]
    for pid in (a["id"], b["id"]):
        agent_api.decide_proposal(pid, "accepted", project=repo)
    r = discovery.reconcile(load_project(Path(repo)))
    assert r["surfaces"] == [{"name": "Chat", "observed": ["turn endpoint"]}]
    assert [x["name"] for x in r["undeclared_surfaces"]] == ["job runner"]
    assert r["gaps"][0]["subject"] == "operates_autonomously"
    assert r["independent"] is False and r["observers"] == ["project_agent"]


def test_the_contract_is_what_the_observer_reads_first(repo: str) -> None:
    c = agent_api.call("discovery_contract", {"project": repo})
    assert c["declared_capabilities"]["modifies_source_code"] is False
    assert c["declared_capabilities"]["persistent_task_state"] == "undetermined"
    assert set(c["you_may_report"]) == {"observed_capability", "observed_surface", "observation_gap"}
    assert c["scope"]["surfaces"][0]["name"] == "Chat"
    assert "observe_capability" in c["tools"]


def test_the_system_type_is_determined_from_evidence_not_from_the_list_the_project_names(repo: str) -> None:
    f = Path(repo)
    f.write_text(f.read_text().replace("profile:\n", "profile:\n  types: [conversational_stateful, agentic_workflows, multi_agent]\n"))

    def det() -> dict[str, str]:
        return {t["type"]: t["determination"] for t in discovery.reconcile(load_project(f))["system_types"]}
    d = det()
    # Named and its defining capability declared present; named with no defining capability; named
    # with its defining capability undeclared; ruled out by a declared absence.
    assert d["conversational_stateful"] == "declared" and d["agentic_workflows"] == "named_only"
    assert d["multi_agent"] == "undetermined" and d["coding_agents"] == "not_this_type"
    # An accepted observation outranks the declaration, in both directions, and says who observed.
    agent_api.decide_proposal(_cap(repo)["id"], "accepted", project=repo)
    absent = _cap(repo, capability="conversational_interaction", state="absent", evidence=[{"path": "app/chat/turn.py"}])
    agent_api.decide_proposal(absent["id"], "accepted", project=repo)
    rows = {t["type"]: t for t in discovery.reconcile(load_project(f))["system_types"]}
    assert rows["coding_agents"]["determination"] == "observed_unnamed" and rows["coding_agents"]["observers"] == ["project_agent"]
    assert rows["conversational_stateful"]["determination"] == "contradicted"
    assert set(discovery.TYPE_DETERMINATIONS) >= {r["determination"] for r in rows.values()}
