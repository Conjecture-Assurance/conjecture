"""Knowledge entries of their own kinds, and who decided how each is classified.

A failure mode is one kind of knowledge entry, not the parent of the others: an anti-pattern, an
invariant or an accepted behaviour is complete without one and is never counted as a failure. A
classification is a draft until a person decides it. A family is knowledge of its own, with its own
definition and boundary; it takes no domain from its members, and they take nothing from it. Scope
follows from the conditions a failure needs. Relations are typed and served from both ends.
"""
from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("yaml")

from conjecture_behaviour_runner.registry import load_project  # noqa: E402


def _w(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _load(tmp_path: Path, entries: str, categories: str = "", files: dict[str, str] | None = None):
    _w(tmp_path / "mine.yaml", "entries:\n" + entries)
    for name, text in (files or {}).items():
        _w(tmp_path / name, text)
    _w(tmp_path / "conjecture.yaml", "project: acme\nsystem: coder\nregistries: [{path: mine.yaml}]\n" + categories)
    return load_project(tmp_path / "conjecture.yaml")


def test_an_entry_of_another_type_is_knowledge_of_its_own_and_never_counted_as_a_failure(tmp_path):
    p = _load(tmp_path, """
  - {id: owner_steal, failure_mode: Owner steal, failure_family: Authority failure}
  - {id: dispatch_ladder, type: anti_pattern, name: Conditional dispatch proliferation, failure_family: Authority failure}
  - {id: glossary_detour, type: negative_verification_scenario, name: A definition question answered with the glossary}
""")
    assert p.problems == []
    assert [m["key"] for m in p.modes] == ["owner_steal"]
    own = [k for k in p.knowledge if k["provenance"] != "foundation"]   # the foundation principles are every project's
    assert {k["key"]: k["type"] for k in own} == {"dispatch_ladder": "anti_pattern",
                                                  "glossary_detour": "negative_verification_scenario"}
    assert p.summary()["failure_modes"] == 1
    from collections import Counter
    foundation = Counter(k["type"] for k in p.knowledge if k["provenance"] == "foundation")
    assert p.summary()["knowledge_entries"] == dict(Counter({"anti_pattern": 1, "negative_verification_scenario": 1}) + foundation)
    family = next(c for c in p.categories if c["key"] == "authority_failure")
    assert family["measures"]["members"] == 1  # the anti-pattern is not a member of a failure family


def test_an_unknown_entry_type_is_a_problem(tmp_path):
    p = _load(tmp_path, "  - {id: x, type: rumour, name: X}\n")
    assert any("type 'rumour' is not one of" in x for x in p.problems)


def test_a_placement_is_draft_until_a_person_is_named_with_the_date(tmp_path):
    p = _load(tmp_path, """
  - id: owner_steal
    failure_mode: Owner steal
    primary_domain: governance
    related_domains: [cognition]
    failure_family: Authority failure
    placement:
      primary_domain: {by: Jane, date: "2026-12-05", record: review notes}
""")
    m = p.modes[0]
    assert m["placement"]["primary_domain"] == {"status": "accepted", "by": "Jane", "date": "2026-12-05",
                                                "record": "review notes", "condition": None}
    assert m["placement"]["family"] == {"status": "draft"}
    assert m["placement"]["related_domains"] == {"status": "draft"}
    assert "type" not in m["placement"]  # not stated, so there is nothing to place


def test_a_placement_needs_who_and_when_and_something_to_place(tmp_path):
    p = _load(tmp_path, """
  - id: a
    failure_mode: A
    primary_domain: governance
    placement:
      primary_domain: {by: Jane}
      family: {by: Jane, date: "2026-12-05"}
      colour: {by: Jane, date: "2026-12-05"}
""")
    assert p.modes[0]["placement"]["primary_domain"] == {"status": "draft"}
    assert any("placement.primary_domain needs by and date" in x for x in p.problems)
    assert any("placement.family is accepted, but it states no family" in x for x in p.problems)
    assert any("placement names 'colour'" in x for x in p.problems)


def test_the_primary_domain_is_read_before_its_earlier_names(tmp_path):
    p = _load(tmp_path, "  - {id: a, failure_mode: A, primary_domain: governance, dimension: cognition}\n"
                        "  - {id: b, failure_mode: B, dimension: knowledge}\n")
    assert {m["key"]: m["domain"] for m in p.modes} == {"a": "governance", "b": "knowledge"}


def test_a_family_takes_no_domain_from_its_members(tmp_path):
    p = _load(tmp_path, "  - {id: a, failure_mode: A, dimension: governance, failure_family: Authority failure}\n")
    family = next(c for c in p.categories if c["key"] == "authority_failure")
    assert family["parent"] is None and family["declared"] is False and family["definition"] is None
    assert p.modes[0]["domain"] == "governance"  # and the member keeps its own


def test_a_declared_family_has_its_own_definition_boundary_and_status(tmp_path):
    p = _load(tmp_path, """
  - {id: a, failure_mode: A, dimension: governance, failure_family: Authority failure, verified_by: [t.py], incidents: [one]}
  - {id: b, failure_mode: B, dimension: operations, failure_family: Authority failure}
""", """categories:
  families:
    - label: Authority failure
      definition: A party other than the entitled one decides.
      excludes: [A named owner bypassed]
      distinct_from: [{family: Delivery failure, says: A decided act that never takes effect is there.}]
    - {label: Delivery failure, definition: A decided act does not take effect., status: established}
    - {label: Odd family, status: settled, distinct_from: [{family: Nowhere family}]}
""")
    fams = {c["key"]: c for c in p.categories if c["kind"] == "family"}
    auth = fams["authority_failure"]
    assert auth["declared"] and auth["status"] == "proposed" and auth["parent"] is None
    assert auth["definition"] == "A party other than the entitled one decides."
    assert auth["distinct_from"] == [{"family": "delivery_failure", "says": "A decided act that never takes effect is there."}]
    assert auth["measures"] == {"members": 2, "incident_backed": 1, "verification_ready": 1}
    assert fams["delivery_failure"]["status"] == "established" and fams["delivery_failure"]["measures"]["members"] == 0
    assert any("odd_family status 'settled'" in x for x in p.problems)
    assert any("distinguished from 'nowhere_family'" in x for x in p.problems)


def test_families_can_be_declared_in_a_file_of_their_own(tmp_path):
    p = _load(tmp_path, "  - {id: a, failure_mode: A, failure_family: Authority failure}\n",
              "categories:\n  families: {path: families.yaml}\n",
              {"families.yaml": "families:\n  - {label: Authority failure, definition: Decided by the wrong party.}\n"})
    assert p.problems == []
    family = next(c for c in p.categories if c["key"] == "authority_failure")
    assert family["provenance"] == "local" and family["definition"] == "Decided by the wrong party."


def test_scope_follows_the_conditions_a_failure_needs(tmp_path):
    p = _load(tmp_path, """
  - {id: needs_state, failure_mode: A, requires: [persistent_task_state]}
  - {id: not_said, failure_mode: B}
  - {id: baseline_only, failure_mode: E, requires: []}
  - {id: ours_only, failure_mode: C, requires: [persistent_task_state], scope: implementation_specific}
  - {id: bad, failure_mode: D, scope: universal}
""")
    scope = {m["key"]: (m["scope"], m["scope_basis"]) for m in p.modes}
    assert scope["needs_state"] == ("capability_specific", "computed")
    assert scope["not_said"] == (None, "undetermined")  # nobody has said what it needs
    # needs nothing beyond the minimal agentic baseline: an agent reasoning within granted authority
    assert scope["baseline_only"] == ("foundational", "computed")
    assert scope["ours_only"] == ("implementation_specific", "declared")
    assert scope["bad"] == (None, "undetermined") and any("scope 'universal'" in x for x in p.problems)
    assert next(m for m in p.modes if m["key"] == "ours_only")["placement"]["scope"] == {"status": "draft"}


def test_relations_are_typed_and_served_from_both_ends(tmp_path):
    p = _load(tmp_path, """
  - {id: owner_steal, failure_mode: Owner steal, failure_family: Authority failure,
     relations: [{type: realised_as, to: dispatch_ladder}, {type: about, to: authority_failure}]}
  - {id: dispatch_ladder, type: anti_pattern, name: Conditional dispatch proliferation}
  - {id: narrow_steal, failure_mode: Narrow steal, specialises: owner_steal}
  - {id: odd, failure_mode: Odd, relations: [{type: loves, to: owner_steal}, {type: about, to: nothing_here}]}
""")
    entries = {m["key"]: m for m in [*p.modes, *p.knowledge]}
    assert entries["dispatch_ladder"]["related_from"] == [{"type": "realised_as", "from": "owner_steal"}]
    assert entries["owner_steal"]["related_from"] == [{"type": "specialises", "from": "narrow_steal"}]
    family = next(c for c in p.categories if c["key"] == "authority_failure")
    assert family["related_from"] == [{"type": "about", "from": "owner_steal"}]
    assert any("relation type 'loves'" in x for x in p.problems)
    assert any("names 'nothing_here', which is not an entry or a family" in x for x in p.problems)


def test_a_rule_records_who_placed_its_domain(tmp_path):
    p = _load(tmp_path, "  - {id: a, failure_mode: A}\n", "engineering_context: [{path: rules.yaml, kind: constitution}]\n",
              {"rules.yaml": "rules:\n  - id: separation\n    principle: The model proposes; code decides.\n"
                             "    domain: governance\n"
                             "    placement: {primary_domain: {by: Jane, date: '2026-12-05'}}\n"})
    assert p.rules[0]["placement"]["primary_domain"]["status"] == "accepted"


def test_a_boundary_item_that_yaml_read_as_a_mapping_is_a_problem(tmp_path):
    # An unquoted item holding ': ' is a mapping to YAML; read as text it would carry braces and quotes.
    p = _load(tmp_path, "  - {id: a, failure_mode: A, failure_family: Replay failure}\n", """categories:
  families:
    - label: Replay failure
      includes:
        - An act is triggered again: a retry or a resubmission
        - "Quoted: so it stays text"
""")
    assert any("replay_failure includes item" in x and "is not text" in x for x in p.problems), p.problems
    assert len([x for x in p.problems if "is not text" in x]) == 1


def test_a_property_carries_a_strength_and_a_conditional_one_its_condition(tmp_path):
    p = _load(tmp_path, """
  - id: a
    failure_mode: A
    properties:
      direct: [controllability]
      related: [reliability]
      conditional: [{property: safety, when: the act touches an irreversible effect}]
  - id: b
    failure_mode: B
    properties:
      direct: [controllability, kindness]
      related: [controllability]
      conditional: [{property: security}]
      possible: [usability]
""")
    a = next(m for m in p.modes if m["key"] == "a")
    assert a["properties"] == {"direct": ["controllability"], "related": ["reliability"],
                               "conditional": [{"property": "safety", "when": "the act touches an irreversible effect"}]}
    assert a["placement"]["properties"] == {"status": "draft"}
    assert any("property 'kindness' is not one of" in x for x in p.problems)
    assert any("property controllability is stated as both direct and related" in x for x in p.problems)
    assert any("conditional property security states no condition" in x for x in p.problems)
    assert any("property strength 'possible'" in x for x in p.problems)


def test_an_acceptance_keeps_the_condition_its_decider_attached(tmp_path):
    p = _load(tmp_path, """
  - id: a
    failure_mode: A
    primary_domain: governance
    placement:
      primary_domain: {by: Jane, date: "2026-12-05", condition: "provided what it violates is an allocation of authority"}
""")
    assert p.problems == []
    assert p.modes[0]["placement"]["primary_domain"]["condition"] == "provided what it violates is an allocation of authority"


def test_a_family_records_who_decided_its_scope(tmp_path):
    p = _load(tmp_path, "  - {id: a, failure_mode: A, failure_family: Transfer failure}\n", """categories:
  families:
    - label: Transfer failure
      domain: governance
      scope: capability_specific
      properties: {direct: [controllability]}
      placement:
        scope: {by: Jane, date: "2026-12-05"}
        family: {by: Jane, date: "2026-12-05"}
""")
    family = next(c for c in p.categories if c["key"] == "transfer_failure")
    assert family["placement"]["scope"]["status"] == "accepted" and family["placement"]["primary_domain"] == {"status": "draft"}
    assert family["properties"] == {"direct": ["controllability"]} and family["status"] == "proposed"
    assert any("transfer_failure placement names 'family'" in x for x in p.problems)


def test_a_rule_carries_its_scope_and_properties(tmp_path):
    p = _load(tmp_path, "  - {id: a, failure_mode: A}\n", "engineering_context: [{path: rules.yaml, kind: constitution}]\n",
              {"rules.yaml": "rules:\n  - id: separation\n    principle: The model proposes; code decides.\n"
                             "    domain: governance\n    related_domains: [cognition]\n"
                             "    scope: foundational\n    properties: {direct: [integrity]}\n"
                             "    placement: {scope: {by: Jane, date: '2026-12-05'}}\n"})
    assert p.problems == []
    rule = p.rules[0]
    assert rule["scope"] == "foundational" and rule["properties"] == {"direct": ["integrity"]}
    assert rule["related_domains"] == ["cognition"] and rule["placement"]["related_domains"] == {"status": "draft"}
    assert rule["placement"]["scope"]["status"] == "accepted" and rule["placement"]["properties"] == {"status": "draft"}


def test_a_principle_anti_pattern_or_practice_states_what_it_governs(tmp_path):
    """Subject scope separates the system being built from the work of building it: an anti-pattern of
    engineering with AI agents governs the engineering, and is never a failure mode of the system."""
    p = _load(tmp_path, """
  - {id: doctrine, type: principle, name: Doctrine, subject_scope: [system, assurance]}
  - {id: method, type: principle, name: Method, subject_scope: assurance}
  - {id: odd, type: principle, name: Odd, subject_scope: runtime}
  - {id: rule, type: law, name: Rule, subject_scope: system}
  - {id: oscillation, type: anti_pattern, name: Corrective oscillation, subject_scope: engineering}
  - {id: proof_path, type: engineering_practice, name: Proof on the path, subject_scope: engineering}
""")
    entries = {m["key"]: m for m in p.knowledge}
    assert entries["doctrine"]["subject_scope"] == ["system", "assurance"]
    assert entries["method"]["subject_scope"] == ["assurance"]
    assert entries["oscillation"]["subject_scope"] == ["engineering"] and entries["proof_path"]["subject_scope"] == ["engineering"]
    assert any("odd subject_scope runtime is not one of system, engineering, assurance" in x for x in p.problems)
    assert any("rule states a subject_scope, which only a principle, an anti-pattern or an engineering practice carries" in x for x in p.problems)


def test_an_anti_pattern_relates_to_the_doctrine_it_works_against(tmp_path):
    p = _load(tmp_path, """
  - {id: doctrine, type: principle, name: Doctrine}
  - {id: rule, type: law, name: Rule}
  - {id: holds, type: invariant, name: Holds}
  - {id: local_rule, type: contextual_constraint, name: Local rule, relations: [{type: rests_on, to: holds}]}
  - {id: shortcut, type: anti_pattern, name: Shortcut,
     relations: [{type: undermines, to: doctrine}, {type: undermines, to: rule}, {type: undermines, to: holds}]}
  - {id: wrong_way, type: anti_pattern, name: Wrong way, relations: [{type: rests_on, to: doctrine}]}
""")
    entries = {m["key"]: m for m in p.knowledge}
    assert {"type": "undermines", "from": "shortcut"} in entries["doctrine"]["related_from"]
    assert {"type": "rests_on", "from": "local_rule"} in entries["holds"]["related_from"]
    assert not [x for x in p.problems if "shortcut" in x or "local_rule" in x]
    assert [x for x in p.problems if "wrong_way" in x]


def test_the_foundation_is_accepted_scoped_and_related():
    from conjecture_behaviour_runner.registry import _yaml
    doc = _yaml().safe_load((Path(__file__).resolve().parents[1] / "src/conjecture_behaviour_runner/knowledge/foundation.yaml").read_text())
    for e in doc["entries"]:
        assert ((e.get("placement") or {}).get("type") or {}).get("by"), f"{e['id']} is not accepted"
        if e["type"] == "principle":
            assert e.get("subject_scope"), f"{e['id']} states no subject scope"
        if e["type"] == "anti_pattern":
            assert any(r["type"] == "undermines" for r in e.get("relations") or []), f"{e['id']} works against nothing"
        # A control is one system's mechanism; the foundation holds the reusable pattern (a mitigation).
        assert e["type"] != "control", f"{e['id']} is a control; the foundation holds mitigations"


def test_a_control_implements_a_mitigation(tmp_path):
    p = _load(tmp_path, """
  - {id: f, failure_mode: F}
  - {id: our_gate, type: control, name: Our gate,
     relations: [{type: instance_of, to: verify_proposal_against_authoritative_state}, {type: prevents, to: f}]}
""")
    assert p.problems == []
    m = next(k for k in p.knowledge if k["key"] == "verify_proposal_against_authoritative_state")
    assert m["type"] == "mitigation" and {"type": "instance_of", "from": "our_gate"} in m["related_from"]


def test_a_project_excludes_a_foundation_entry_with_its_reason(tmp_path):
    p = _load(tmp_path, """
  - {id: f, failure_mode: F}
""", categories="""foundation:
  exclude:
    - {id: work_is_bounded, reason: this system runs no model calls of its own}
    - {id: one_decider_per_decision}
    - {id: no_such_entry, reason: whatever}
""")
    keys = {k["key"] for k in p.knowledge}
    assert "work_is_bounded" not in keys
    assert {"key": "work_is_bounded", "name": "Every unit of work runs within a declared budget",
            "pack": "foundation", "reason": "this system runs no model calls of its own"} in p.exclusions
    assert "one_decider_per_decision" in keys  # no reason, so not excluded
    assert any("foundation: exclude one_decider_per_decision has no reason" in x for x in p.problems)
    assert any("foundation: exclude names 'no_such_entry'" in x for x in p.problems)


def test_excluding_a_principle_leaves_the_laws_that_rest_on_it_unbroken(tmp_path):
    p = _load(tmp_path, "  - {id: f, failure_mode: F}\n", categories="""foundation:
  exclude: [{id: hybrid_architectural_integrity, reason: assessed by another programme}]
""")
    assert not [x for x in p.problems if "hybrid_architectural_integrity" in x]
    law = next(k for k in p.knowledge if k["key"] == "work_is_bounded")
    assert [r for r in law["relations"] if r["type"] == "rests_on"] == [{"type": "rests_on", "to": "hybrid_architectural_integrity"}]


def test_attaching_to_an_excluded_foundation_entry_is_named(tmp_path):
    p = _load(tmp_path, """
  - {id: f, failure_mode: F}
  - {id: work_is_bounded, verified_by: [tests/test_x.py]}
""", categories="""foundation:
  exclude: [{id: work_is_bounded, reason: not ours}]
""")
    assert any("work_is_bounded attaches to an entry this project excludes" in x for x in p.problems)


def test_the_engineering_practices_pack_is_opt_in_and_loads_clean(tmp_path: Path) -> None:
    from conjecture_behaviour_runner.registry import available_packs

    _w(tmp_path / "conjecture.yaml", "project: acme\nsystem: coder\npacks: [engineering_practices]\n"
       "profile:\n  capabilities: {persistent_task_state: true, conversational_interaction: true, delegates_to_other_agents: true}\n")
    proj = load_project(tmp_path / "conjecture.yaml")
    assert proj.problems == []
    mine = [m for m in proj.knowledge if m["provenance"] == "pack:engineering_practices"]
    assert {m["type"] for m in mine} == {"architectural_pattern", "engineering_practice", "mitigation", "anti_pattern"}
    assert len(mine) >= 50
    # Not foundation: a project that does not adopt it holds none of it.
    _w(tmp_path / "conjecture.yaml", "project: acme\nsystem: coder\n")
    assert not [m for m in load_project(tmp_path / "conjecture.yaml").knowledge if m["provenance"].startswith("pack:")]
    listed = {p["name"]: p for p in available_packs()}
    assert "engineering_practices" in listed and listed["engineering_practices"]["entries"]


def test_a_capability_conditional_foundation_entry_names_its_capability() -> None:
    import yaml

    from conjecture_behaviour_runner import registry

    doc = yaml.safe_load((Path(registry.__file__).parent / "knowledge" / "foundation.yaml").read_text(encoding="utf-8"))
    by = {e["id"]: e for e in doc["entries"]}
    for key in ("current_state_is_read_not_reconstructed", "completion_and_abandonment_are_distinct",
                "handed_off_act_performed_once", "open_work_keeps_its_owner_through_detours",
                "interactive_turn_signals_within_a_bound", "writes_apply_once_to_the_state_they_were_decided_on"):
        assert by[key]["requires"], key


def test_every_entry_type_has_a_console_label():
    import re
    from conjecture_behaviour_runner.registry import ENTRY_TYPES
    from conjecture_behaviour_runner.ui_server import _console_dir
    m = re.search(r"const AS_ENTRY_TYPE = \{(.*?)\};", (_console_dir() / "js" / "assurance.js").read_text(), re.S)
    labelled = set(re.findall(r"(\w+): '", m.group(1)))
    assert set(ENTRY_TYPES) - labelled == set()
