"""K3n: a bundled law split into related entries (rule 8).

One legacy entry carried its failure, the law it breaks, the fix and the check. Normalised, each is
an entry of its own kind, related by typed relations, and the legacy id stays. Two things the loader
must do for that: let a failure mode state what fails apart from the law it breaks (``definition``
wins over ``law``, and the legacy law is kept beside it), and accept a verification requirement as
an entry of its own.
"""
from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("yaml")

from conjecture_behaviour_runner.ontology import ontology  # noqa: E402
from conjecture_behaviour_runner.registry import ENTRY_TYPES, load_project  # noqa: E402

LEGACY = """\
entries:
  - id: success_payload_rewrite
    failure_mode: Mutative success rewrite
    definition: A mutating tool's success reply is rewritten by the model instead of being the code-owned result.
    law: Mutative tool success early-returns a code message; no model essay after success.
    specialises: execution_result_distortion
"""
NORMALISED = """\
entries:
  - id: execution_result_distortion
    failure_mode: Execution-result distortion
    definition: The reported outcome of an executed action omits, embellishes or contradicts the authoritative execution result.
  # The invariant and the anti-pattern are the foundation's: the project adopts them and attaches
  # the links to its own failure mode, without redefining them.
  - id: execution_outcomes_reported_faithfully
    relations: [{type: guards, to: execution_result_distortion}]
  - id: generative_rewrite_of_execution_results
    relations: [{type: makes_likely, to: execution_result_distortion}]
  - id: compare_delivered_result_to_execution_record
    type: verification_requirement
    name: Compare the delivered result against the authoritative execution record
    relations: [{type: detects, to: execution_result_distortion}]
"""


def _project(tmp_path: Path):
    (tmp_path / "legacy.yaml").write_text(LEGACY, encoding="utf-8")
    (tmp_path / "knowledge.yaml").write_text(NORMALISED, encoding="utf-8")
    (tmp_path / "conjecture.yaml").write_text(
        "project: acme\nsystem: s\nregistries: [{path: legacy.yaml}, {path: knowledge.yaml}]\n", encoding="utf-8")
    return load_project(tmp_path / "conjecture.yaml")


def test_a_failure_mode_states_what_fails_apart_from_the_law_it_breaks(tmp_path):
    p = _project(tmp_path)
    m = next(x for x in p.modes if x["key"] == "success_payload_rewrite")
    assert m["definition"].startswith("A mutating tool's success reply")
    assert m["metadata"]["law"].startswith("Mutative tool success")  # the legacy law is kept, not lost


def test_an_entry_with_only_a_law_still_reads_it_as_its_definition(tmp_path):
    (tmp_path / "r.yaml").write_text("entries:\n  - {id: a, failure_mode: A, law: Only a law.}\n", encoding="utf-8")
    (tmp_path / "conjecture.yaml").write_text("project: x\nregistries: [{path: r.yaml}]\n", encoding="utf-8")
    m = load_project(tmp_path / "conjecture.yaml").modes[0]
    assert m["definition"] == "Only a law." and "law" not in m["metadata"]


def test_a_verification_requirement_is_an_entry_of_its_own_and_never_a_failure(tmp_path):
    assert "verification_requirement" in ENTRY_TYPES
    domain = ontology()["domains"]["entry_type"]["values"]
    assert list(domain) == list(ENTRY_TYPES)
    p = _project(tmp_path)
    assert p.problems == []
    assert sorted(m["key"] for m in p.modes) == ["execution_result_distortion", "success_payload_rewrite"]
    assert {k["key"]: k["type"] for k in p.knowledge}["compare_delivered_result_to_execution_record"] == \
        "verification_requirement"


def test_the_split_entries_are_related_across_registries_and_served_from_both_ends(tmp_path):
    p = _project(tmp_path)
    parent = next(x for x in p.modes if x["key"] == "execution_result_distortion")
    assert sorted((r["type"], r["from"]) for r in parent["related_from"]) == [
        ("detects", "compare_delivered_result_to_execution_record"),
        ("guards", "execution_outcomes_reported_faithfully"),
        ("makes_likely", "generative_rewrite_of_execution_results"),
        ("specialises", "success_payload_rewrite"),
    ]
    adopted = {k["key"]: k for k in p.knowledge}
    for key in ("execution_outcomes_reported_faithfully", "generative_rewrite_of_execution_results"):
        assert adopted[key]["provenance"] == "foundation"  # the definition stays the foundation's
        assert adopted[key]["attached"][0]["source"] == "knowledge.yaml"


def test_attaching_to_an_adopted_entry_never_redefines_it(tmp_path):
    (tmp_path / "r.yaml").write_text("""entries:
  - {id: f, failure_mode: F}
  - {id: execution_outcomes_reported_faithfully, name: My own wording, relations: [{type: guards, to: f}]}
""", encoding="utf-8")
    (tmp_path / "conjecture.yaml").write_text("project: x\nregistries: [{path: r.yaml}]\n", encoding="utf-8")
    p = load_project(tmp_path / "conjecture.yaml")
    assert any("reuses foundation's id with its own definition (name)" in x for x in p.problems)
    inv = next(k for k in p.knowledge if k["key"] == "execution_outcomes_reported_faithfully")
    assert {"type": "guards", "to": "f"} not in inv["relations"]


def test_a_contextual_constraint_is_its_own_kind_not_a_law(tmp_path):
    """A law is what must hold throughout its scope; a contextual constraint
    restricts permissible behaviour in one context, and may specialise a law. Kept distinct."""
    assert "contextual_constraint" in ENTRY_TYPES
    (tmp_path / "r.yaml").write_text("""entries:
  - {id: f, failure_mode: F}
  - {id: must_hold, type: law, name: What must hold, relations: [{type: guards, to: f}]}
  - {id: here_only, type: contextual_constraint, name: What is restricted here, specialises: must_hold}
""", encoding="utf-8")
    (tmp_path / "conjecture.yaml").write_text("project: x\nregistries: [{path: r.yaml}]\n", encoding="utf-8")
    p = load_project(tmp_path / "conjecture.yaml")
    assert p.problems == []
    assert {k["key"]: k["type"] for k in p.knowledge if k["provenance"] != "foundation"} == {"must_hold": "law", "here_only": "contextual_constraint"}
    law = next(k for k in p.knowledge if k["key"] == "must_hold")
    assert law["related_from"] == [{"type": "specialises", "from": "here_only"}]


def test_the_vocabulary_keeps_law_constraint_requirement_and_procedure_apart():
    concepts = {c["key"]: c for c in ontology()["concepts"]}
    assert "contextual_constraint" in concepts
    assert any(b["term"] == "law" for b in concepts["contextual_constraint"].get("boundaries", []))
    assert any(b["term"] == "procedure" for b in concepts["verification_requirement"].get("boundaries", []))
