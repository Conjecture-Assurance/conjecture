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
    assert set(alignment.FINDINGS) | {"not_applicable", "not_assessed"} == set(alignment.OUTCOMES)
    assert any(c["key"] == "alignment" for c in o["concepts"])


def test_every_applicable_obligation_starts_not_assessed_and_rules_are_read_both_ways(proj_file: str) -> None:
    s = _summary(proj_file)
    assert s["applicable"] > 0 and s["counts"]["not_assessed"] == s["applicable"]
    assert s["own_doctrine"] == 1 and s["rules"][0]["rule"] == RULE
    assert "not compliance" in s["says"] and "not a missing obligation" in s["says"]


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
    assert row["outcome"] == "aligned" and row["standing"] == "awaiting_review"
    assert row["waiting"][0]["proposal"] == r["id"]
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
    assert (_row(proj_file, t)["outcome"], _row(proj_file, t)["standing"]) == (outcome, "established")
    assert _summary(proj_file)["own_doctrine"] == 0
    # Restating it is refused, and so is saying the obligation has no project rule.
    assert "already accepted" in _propose(proj_file, rule=RULE, relation=relation, target=t)["error"]
    assert "already has an accepted correspondence" in _propose(proj_file, relation="no_counterpart", target=t)["error"]


def test_a_draft_in_the_file_reads_as_proposed_and_its_acceptance_replaces_it(proj_file: str) -> None:
    t = _target(proj_file)
    f = Path(proj_file).parent / "rules.yaml"
    f.write_text(f.read_text().replace("    guards: [owner_steal]", f"    guards: [owner_steal]\n    relations: [{{type: adopts, to: {t}}}, {{type: specialises, to: {t}}}]"))
    assert (_row(proj_file, t)["outcome"], _row(proj_file, t)["standing"]) == ("aligned", "draft")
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
    assert (_row(proj_file, t)["outcome"], _row(proj_file, t)["standing"]) == ("not_addressed", "established")
    assert s["counts"]["not_assessed"] == s["applicable"] - 1
    assert "applies directly" in s["outcomes"]["not_addressed"]
    # A second finding is appended to the same list.
    t2 = s["obligations"][1]["key"]
    assert _accept_and_apply(proj_file, _propose(proj_file, relation="no_counterpart", target=t2)["id"])["ok"]
    assert load_project(Path(proj_file)).alignment_findings[1]["to"] == t2


def test_the_agent_operation_reads_the_same_summary(proj_file: str) -> None:
    r = agent_api.call("alignment", {"project": proj_file})
    assert r["ok"] and r["applicable"] == _summary(proj_file)["applicable"]
    assert agent_api.REVIEW_CLASS_BY_KIND["alignment"] == "knowledge"


# ── the consolidated assessment: one more application of claims, not a workflow of its own ──

QUOTE = "A continue turn keeps its owner"


def _assess(pf: str, findings: list, **kw) -> dict:
    return agent_api.call("assess_alignment", {"findings": findings, "by": "test agent", "project": pf, **kw})


def _finding(pf: str, i: int, outcome: str, **kw) -> dict:
    key = _summary(pf)["obligations"][i]["key"]
    base = {"obligation": key, "outcome": outcome, "reason": "read the constitution"}
    if outcome in ("aligned", "partially_aligned", "conflicting"):
        base.update(rule=RULE, relation="conflicts_with" if outcome == "conflicting" else "specialises",
                    source="rules.yaml", quote=_quote(pf))
    return {**base, **kw}


def _quote(pf: str) -> str:
    import yaml
    rules = yaml.safe_load((Path(pf).parent / "rules.yaml").read_text())
    rule = next(r for r in (rules.get("rules") or rules) if (r.get("id") or r.get("key")) == RULE) \
        if isinstance(rules, dict) else None
    return " ".join(str((rule or {}).get("principle") or QUOTE).split()[:6])


def test_an_assessment_records_observations_and_puts_only_judgment_in_one_change_set(proj_file: str) -> None:
    from conjecture_behaviour_runner import proposal_store
    from conjecture_behaviour_runner.agent_api import _proposal_dir, _root
    f = [_finding(proj_file, 0, "aligned"), _finding(proj_file, 1, "partially_aligned", needs_judgment=True),
         _finding(proj_file, 2, "conflicting"), _finding(proj_file, 3, "not_addressed"), _finding(proj_file, 4, "undetermined")]
    out = _assess(proj_file, f, sources=["rules.yaml"])
    assert out["ok"], out
    obs = out["obligations"]
    assert obs[f[0]["obligation"]]["standing"] == "observed"
    assert obs[f[1]["obligation"]]["standing"] == "awaiting_review" and obs[f[1]["obligation"]]["extent"] == "partial"
    assert obs[f[2]["obligation"]]["standing"] == "awaiting_review"
    assert obs[f[3]["obligation"]]["outcome"] == "not_addressed" and "proposal" not in obs[f[3]["obligation"]]
    # Only the two that need judgment reached Review, together, in one change set.
    waiting = proposal_store.items(_root(_proposal_dir(proj_file)), "proposed")
    assert len(waiting) == 2 and {w.get("change_set") for w in waiting} == {out["change_set"]} and out["for_review"] == 2
    # The summary reads the assessment; nothing became accepted knowledge.
    row = _row(proj_file, f[0]["obligation"])
    assert (row["outcome"], row["standing"]) == ("aligned", "observed")
    assert "relations" not in (Path(proj_file).parent / "rules.yaml").read_text()
    s = _summary(proj_file)
    assert s["latest_assessment"]["for_review"] == 2 and RULE in [r["rule"] for r in s["rules"] if r["observed"]]


def test_an_ungrounded_quote_is_undetermined_and_a_malformed_assessment_records_nothing(proj_file: str) -> None:
    out = _assess(proj_file, [_finding(proj_file, 0, "aligned", quote="words the constitution never says")])
    k = next(iter(out["obligations"]))
    assert out["obligations"][k]["outcome"] == "undetermined" and "quote is not in" in out["obligations"][k]["reason"]
    bad = _assess(proj_file, [{"obligation": "nope", "outcome": "compliant"}])
    assert not bad["ok"] and len(bad["problems"]) >= 3
    assert "not_applicable is computed" in " ".join(bad["problems"])
    assert len(alignment.assessments(load_project(Path(proj_file)))) == 1


def test_a_change_set_is_decided_together_at_the_versions_read(proj_file: str) -> None:
    from conjecture_behaviour_runner import proposal_store
    from conjecture_behaviour_runner.agent_api import _proposal_dir, _root, decide_change_set
    out = _assess(proj_file, [_finding(proj_file, 0, "partially_aligned", needs_judgment=True), _finding(proj_file, 1, "conflicting")])
    cs, root = out["change_set"], _root(_proposal_dir(proj_file))
    waiting = {w["id"]: w["version"] for w in proposal_store.items(root, "proposed")}
    assert not decide_change_set(cs, "rejected", project=proj_file, versions=waiting)["ok"]  # a reason is needed
    assert decide_change_set(cs, "accepted", project=proj_file, versions={})["stale"]  # unread steps
    done = decide_change_set(cs, "accepted", project=proj_file, versions=waiting)
    assert done["ok"] and [d["status"] for d in done["decided"]] == ["applied", "applied"], done
    text = (Path(proj_file).parent / "rules.yaml").read_text()
    assert "extent: partial" in text and "type: conflicts_with" in text
    s = _summary(proj_file)
    rows = {r["key"]: r for r in s["obligations"]}
    k0, k1 = (f["obligation"] for f in [_finding(proj_file, 0, "undetermined"), _finding(proj_file, 1, "undetermined")])
    assert (rows[k0]["outcome"], rows[k0]["standing"]) == ("partially_aligned", "established")
    assert (rows[k1]["outcome"], rows[k1]["standing"]) == ("conflicting", "established")


def test_a_rule_the_project_states_in_its_own_documents_is_codified_into_the_constitution(proj_file: str) -> None:
    """A constitution is the body of rules a project states, wherever it states them. An obligation
    held in AGENTS.md with no structured rule yet is not lesser: it is codified as a rule citing
    AGENTS.md and its quote, through the one rule proposal, and once accepted it is established."""
    from conjecture_behaviour_runner import proposal_store
    from conjecture_behaviour_runner.agent_api import _proposal_dir, _root, decide_change_set
    key = _summary(proj_file)["obligations"][0]["key"]
    Path(proj_file).parent.joinpath("AGENTS.md").write_text("# Rules\n\nEvery **run** declares what it may spend.\n")
    quote = "Every run declares what it may spend"
    # Stated in a document with no rule codified: recorded from its quote, its authority said.
    out = _assess(proj_file, [{"obligation": key, "outcome": "aligned", "source": "AGENTS.md", "quote": quote,
                               "relation": "specialises", "reason": "the agent instructions hold it"}])
    row = out["obligations"][key]
    assert (row["outcome"], row["standing"]) == ("aligned", "observed") and not out["change_set"]
    assert "in_constitution" not in row and row["authority"] == "undeclared"
    codify = {"id": "every_run_declares_its_spend", "principle": "Every run declares what it may spend."}
    refused = _assess(proj_file, [{"obligation": key, "outcome": "aligned", "source": "AGENTS.md", "quote": quote,
                                   "relation": "specialises", "reason": "x", "codify": codify}])
    assert not refused["ok"] and "not declared under engineering_context" in " ".join(refused["problems"])
    pfile = Path(proj_file)
    pfile.write_text(pfile.read_text().replace("  - {path: rules.yaml, kind: constitution}",
                                               "  - {path: rules.yaml, kind: constitution}\n  - {path: AGENTS.md, kind: agent_instructions}"))
    # Codified: one rule proposal, in the change set, from AGENTS.md, carrying its relation.
    out = _assess(proj_file, [{"obligation": key, "outcome": "aligned", "source": "AGENTS.md", "quote": quote,
                               "relation": "specialises", "reason": "the agent instructions hold it",
                               "codify": codify}])
    row = out["obligations"][key]
    assert (row["standing"], row["rule"], row["codified"]) == ("awaiting_review", "every_run_declares_its_spend", True), row
    root = _root(_proposal_dir(proj_file))
    waiting = proposal_store.items(root, "proposed")
    assert [w["kind"] for w in waiting] == ["rule"] and waiting[0]["change_set"] == out["change_set"]
    assert waiting[0]["payload"]["from"] == ["AGENTS.md"]
    done = decide_change_set(out["change_set"], "accepted", project=proj_file, versions={w["id"]: w["version"] for w in waiting})
    assert done["ok"], done
    text = (Path(proj_file).parent / "rules.yaml").read_text()
    assert "every_run_declares_its_spend" in text and "from: [AGENTS.md]" in text and f"to: {key}" in text
    assert _row(proj_file, key)["standing"] == "established"
    # A rule is not codified twice: the next assessment names it as the rule.
    again = _assess(proj_file, [{"obligation": key, "outcome": "aligned", "source": "AGENTS.md", "quote": quote,
                                 "relation": "specialises", "reason": "x",
                                 "codify": {"id": "every_run_declares_its_spend", "principle": "p"}}])
    assert not again["ok"] and "name it as the rule" in " ".join(again["problems"])


def test_one_rule_that_grounds_two_obligations_is_one_proposal(proj_file: str) -> None:
    from conjecture_behaviour_runner import proposal_store
    from conjecture_behaviour_runner.agent_api import _proposal_dir, _root
    k0, k1 = [o["key"] for o in _summary(proj_file)["obligations"][:2]]
    repo = Path(proj_file).parent
    repo.joinpath("AGENTS.md").write_text("Every run declares what it may spend.\n")
    pfile = Path(proj_file)
    pfile.write_text(pfile.read_text().replace("  - {path: rules.yaml, kind: constitution}",
                                               "  - {path: rules.yaml, kind: constitution}\n  - {path: AGENTS.md, kind: agent_instructions}"))
    cod = {"id": "every_run_declares_its_spend", "principle": "Every run declares what it may spend."}
    f = lambda k, oc: {"obligation": k, "outcome": oc, "source": "AGENTS.md", "quote": "Every run declares what it may spend",  # noqa: E731
                       "relation": "specialises", "reason": "r", "codify": cod}
    out = _assess(proj_file, [f(k0, "aligned"), f(k1, "partially_aligned")])
    assert out["ok"] and out["obligations"][k0]["proposal"] == out["obligations"][k1]["proposal"]
    (p,) = proposal_store.items(_root(_proposal_dir(proj_file)), "proposed")
    assert p["payload"]["relations"] == [{"type": "specialises", "to": k0}, {"type": "specialises", "to": k1, "extent": "partial"}]
    bad = _assess(proj_file, [f(k0, "aligned"), {**f(k1, "aligned"), "codify": {**cod, "principle": "Something else."}}])
    assert not bad["ok"] and "different principles" in " ".join(bad["problems"])
