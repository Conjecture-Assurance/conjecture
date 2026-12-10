"""Alignment (alignment.py): how a project's rules correspond to the foundation obligations that apply.

Applicability discovers. Alignment reconciles. Review governs. Assurance verifies. These tests hold
the semantic contract: a correspondence is proposed with a rationale and decided in Review, never
established silently; it is written citing that decision; it works in both directions; and an
aligned rule is never read as compliance, nor a missing project rule as a missing obligation.
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from conjecture_behaviour_runner import agent_api, alignment
from conjecture_behaviour_runner.apply import apply_proposal
from conjecture_behaviour_runner.ontology import ontology
from conjecture_behaviour_runner.registry import load_project

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "gate"
RULE = "continue_keeps_its_owner"


@pytest.fixture()
def proj_file(tmp_path: Path, monkeypatch) -> str:
    repo = tmp_path / "repo"
    shutil.copytree(EXAMPLE, repo)
    monkeypatch.chdir(repo)
    return str(repo / "conjecture.yaml")


def _summary(pf: str) -> dict:
    return alignment.summary(load_project(Path(pf)))


def _row(pf: str, key: str) -> dict:
    return next(o for o in _summary(pf)["obligations"] if o["key"] == key)


def _target(pf: str) -> str:
    return _summary(pf)["obligations"][0]["key"]


def _propose(pf: str, rationale: str = "The rule's section says so.", **payload) -> dict:
    return agent_api.call("propose", {"kind": "alignment", "payload": payload, "rationale": rationale,
                                      "evidence": ["rules.yaml"], "project": pf})


def _accept_and_apply(pf: str, pid: str) -> dict:
    assert agent_api.decide_proposal(pid, "accepted", project=pf)["ok"]
    return apply_proposal(pid, project=pf)


def test_the_four_relations_and_no_counterpart_are_the_contract() -> None:
    o = ontology()
    assert {"equivalent_to", "extends", "conflicts_with", "specialises"} <= set(o["relation_types"])
    rows = [r for r in o["knowledge_relations"] if r.get("from") == ["constitution"]]
    for rel in alignment.RELATIONS:
        assert any(r["type"] == rel and "law" in r["to"] for r in rows), rel
    assert {v["outcome"] for v in alignment.RELATIONS.values()} == {"aligned", "conflicting"}
    assert any(c["key"] == "alignment" for c in o["concepts"])


def test_every_applicable_obligation_starts_not_assessed_and_rules_are_read_both_ways(proj_file: str) -> None:
    s = _summary(proj_file)
    assert s["applicable"] > 0 and s["counts"]["not_assessed"] == s["applicable"]
    assert s["own_doctrine"] == 1 and s["rules"][0]["rule"] == RULE
    assert "not proof of compliance" in s["says"] and "not a missing obligation" in s["says"]


def test_a_correspondence_is_refused_without_a_rationale_or_with_an_unknown_part(proj_file: str) -> None:
    t = _target(proj_file)
    assert "rationale" in _propose(proj_file, rationale="", rule=RULE, relation="specialises", target=t)["error"]
    assert "relation is one of" in _propose(proj_file, rule=RULE, relation="maps_to", target=t)["error"]
    assert "not a principle, law" in _propose(proj_file, rule=RULE, relation="extends", target="owner_steal")["error"]
    assert "not a rule" in _propose(proj_file, rule="nope", relation="extends", target=t)["error"]
    assert "names no rule" in _propose(proj_file, rule=RULE, relation="no_counterpart", target=t)["error"]


def test_a_proposed_correspondence_waits_and_is_not_established(proj_file: str) -> None:
    t = _target(proj_file)
    r = _propose(proj_file, rule=RULE, relation="specialises", target=t)
    assert r["ok"]
    row = _row(proj_file, t)
    assert row["outcome"] == "proposed" and row["waiting"][0]["proposal"] == r["id"]
    assert "already waiting" in _propose(proj_file, rule=RULE, relation="specialises", target=t)["error"]
    # Nothing was written: the constitution is unchanged until a person decides.
    assert "relations" not in (Path(proj_file).parent / "rules.yaml").read_text()


@pytest.mark.parametrize("relation, outcome", [("specialises", "aligned"), ("equivalent_to", "aligned"),
                                               ("extends", "aligned"), ("conflicts_with", "conflicting")])
def test_an_accepted_correspondence_is_written_citing_its_decision(proj_file: str, relation: str, outcome: str) -> None:
    t = _target(proj_file)
    pid = _propose(proj_file, rule=RULE, relation=relation, target=t)["id"]
    out = _accept_and_apply(proj_file, pid)
    assert out["ok"], out
    text = (Path(proj_file).parent / "rules.yaml").read_text()
    assert f"relations: [{{type: {relation}, to: {t}, status: accepted, proposal: {pid}}}]" in text
    proj = load_project(Path(proj_file))
    assert not proj.problems, proj.problems
    assert _row(proj_file, t)["outcome"] == outcome
    assert _summary(proj_file)["own_doctrine"] == 0
    # Restating it is refused, and so is saying the obligation has no project rule.
    assert "already accepted" in _propose(proj_file, rule=RULE, relation=relation, target=t)["error"]
    assert "already has an accepted correspondence" in _propose(proj_file, relation="no_counterpart", target=t)["error"]


def test_a_draft_in_the_file_reads_as_proposed_and_its_acceptance_replaces_it(proj_file: str) -> None:
    t = _target(proj_file)
    f = Path(proj_file).parent / "rules.yaml"
    f.write_text(f.read_text().replace("    guards: [owner_steal]", f"    guards: [owner_steal]\n    relations: [{{type: adopts, to: {t}}}, {{type: specialises, to: {t}}}]"))
    assert _row(proj_file, t)["outcome"] == "proposed"
    pid = _propose(proj_file, rule=RULE, relation="specialises", target=t)["id"]
    assert _accept_and_apply(proj_file, pid)["ok"]
    text = f.read_text()
    assert text.count("type: specialises") == 1 and f"type: adopts, to: {t}}}" in text
    assert _row(proj_file, t)["outcome"] == "aligned"


def test_no_counterpart_is_assessed_and_applies_directly(proj_file: str) -> None:
    t = _target(proj_file)
    pid = _propose(proj_file, relation="no_counterpart", target=t)["id"]
    assert _accept_and_apply(proj_file, pid)["ok"]
    text = (Path(proj_file).parent / "rules.yaml").read_text()
    assert f"alignment:\n  - {{to: {t}, finding: no_counterpart, proposal: {pid}}}" in text
    proj = load_project(Path(proj_file))
    assert not proj.problems, proj.problems
    s = _summary(proj_file)
    assert _row(proj_file, t)["outcome"] == "no_counterpart"
    assert s["counts"]["not_assessed"] == s["applicable"] - 1
    assert "applies directly" in s["outcomes"]["no_counterpart"]
    # A second finding is appended to the same list.
    t2 = s["obligations"][1]["key"]
    assert _accept_and_apply(proj_file, _propose(proj_file, relation="no_counterpart", target=t2)["id"])["ok"]
    assert load_project(Path(proj_file)).alignment_findings[1]["to"] == t2


def test_the_agent_operation_reads_the_same_summary(proj_file: str) -> None:
    r = agent_api.call("alignment", {"project": proj_file})
    assert r["ok"] and r["applicable"] == _summary(proj_file)["applicable"]
    assert agent_api.REVIEW_CLASS_BY_KIND["alignment"] == "knowledge"
