"""Conjecture's vocabulary (spec §39): it agrees with the code, it is connected, and it is looked up
only by exact key or label — the definitions are for a model to read, never for code to match."""
from __future__ import annotations

import copy
from pathlib import Path

import pytest

from conjecture_behaviour_runner import agent_api, mcp_server, ontology

PKG = Path(__file__).resolve().parents[1]


def test_the_shipped_vocabulary_agrees_with_the_code():
    assert ontology.problems() == []
    assert len(ontology.concepts()) >= 40


@pytest.fixture
def edited(monkeypatch):
    """Run problems() over an edited copy of the shipped vocabulary (each call starts from the original)."""
    original = ontology.ontology()

    def run(change):
        data = copy.deepcopy(original)
        change(data)
        monkeypatch.setattr(ontology, "ontology", lambda: data)
        return ontology.problems()
    return run


def _c(data, key):
    return next(c for c in data["concepts"] if c["key"] == key)


def test_drift_from_the_code_is_a_problem(edited):
    assert any("domain evidence_status" in p for p in edited(lambda d: d["domains"]["evidence_status"]["values"].reverse()))
    assert any("no longer appears" in p for p in edited(lambda d: _c(d, "gate").update(symbol="_no_such_symbol")))
    assert any("is not a file" in p for p in edited(lambda d: _c(d, "gate").update(where="nope.py")))
    assert any("does not resolve" in p for p in edited(lambda d: d["domains"]["access"].update(source="registry.GONE")))
    # a symbol counts only as a whole token: "_gat" is inside "_gate" but is not a name in gate.py
    assert any("no longer appears" in p for p in edited(lambda d: _c(d, "gate").update(symbol="_gat")))


def test_the_vocabulary_stays_closed_and_connected(edited):
    assert any("relation type 'kind_of_like'" in p
               for p in edited(lambda d: _c(d, "ratchet")["relations"].append({"type": "kind_of_like", "to": "check"})))
    assert any("unknown concept" in p
               for p in edited(lambda d: _c(d, "ratchet")["relations"].append({"type": "is_a", "to": "test"})))
    assert any("related to no other concept" in p
               for p in edited(lambda d: d["concepts"].append({"key": "orphan", "band": "system", "status": "proposed",
                                                               "definition": "x"})))
    assert any("neither a concept nor a declared everyday word" in p
               for p in edited(lambda d: _c(d, "eval")["boundaries"].append({"term": "testcase", "says": "x"})))
    assert any("proposed concepts name no location" in p
               for p in edited(lambda d: _c(d, "waiver").update(where="gate.py")))


def test_the_assurance_argument_is_one_connected_chain(edited):
    steps = [a["concept"] for a in ontology.ontology()["argument"]]
    assert steps[0] == "principle" and steps[-1] == "gate_decision"
    assert "risk" in steps and "failure_mode" in steps and "evidence" in steps
    # cut the step from risk to failure mode and the chain is reported broken
    broken = edited(lambda d: _c(d, "risk").update(relations=[]))
    assert "argument: risk → failure_mode is not joined by any relation" in broken


def test_define_is_exact_and_never_guesses():
    fm = ontology.define("failure mode")
    assert fm["key"] == "failure_mode" and ontology.define("failure_mode")["key"] == "failure_mode"
    assert {"from": "principle", "type": "guards", "says": "is guarded by"} in fm["inbound"]
    assert any(b["term"] == "incident" for b in fm["boundaries"])
    assert ontology.define("check")["in_argument"]["step"] == 5
    assert ontology.define("evidence status")["values"][0] == "missing"
    miss = ontology.define("how do I know it is safe")
    assert miss["ok"] is False and len(miss["concepts"]) == len(ontology.concepts())
    # an everyday word is not resolved to a concept; the boundaries that name it say what to call it
    reg = ontology.define("regression")
    assert reg["ok"] is False and reg["everyday_word"] is True
    assert [r["key"] for r in reg["referred_to_by"]] == ["regression_test"]


def test_agents_reach_the_vocabulary_through_both_doors():
    listed = agent_api.call("list_concepts", {"band": "verification"}, door="test")
    assert listed["ok"] and {c["key"] for c in listed["concepts"]} >= {"check", "ratchet", "eval", "fixture"}
    assert agent_api.call("define", {"term": "ratchet"}, door="test")["status"] == "proposed"
    tools = {t["name"]: t for t in mcp_server._tools()}
    assert tools["define"]["annotations"]["readOnlyHint"] and tools["list_concepts"]["annotations"]["readOnlyHint"]
    out = mcp_server.console_exchange("tools/call", {"name": "define", "arguments": {"term": "waiver"}})
    assert out["response"]["result"]["structuredContent"]["key"] == "waiver"


def test_the_reference_document_is_current():
    doc = (PKG / "docs" / "ontology.md").read_text(encoding="utf-8")
    assert doc == ontology.markdown(), "docs/ontology.md is stale: run `conjecture ontology write`"
