"""Bring-your-own registry (spec §28, §31): every Conjecture user keeps their own failure modes,
categories and constitution; packs sit beside them with provenance."""
from __future__ import annotations

import os
import uuid
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

from conjecture_behaviour_runner.registry import load_project  # noqa: E402


def _w(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _project(tmp_path: Path) -> Path:
    _w(tmp_path / "packs" / "convo" / "failure-modes.yaml", """
entries:
  - {id: owner_steal, failure_mode: Owner steal, dimension: governance, failure_family: Authority failure}
  - {id: hollow_open, failure_mode: Hollow open, dimension: operations}
""")
    _w(tmp_path / "mine.yaml", """
entries:
  - {id: wrong_file_edited, failure_mode: Wrong file edited, dimension: code, failure_family: Scope expansion}
  - {id: hollow_open, failure_mode: Hollow open (our definition), dimension: operations}
  - {id: Bad Id, failure_mode: x}
""")
    _w(tmp_path / "rules.yaml", """
rules:
  - {id: no_unreviewed_push, version: "2.1", domain: governance, section: constraint,
     principle: Agents never push., enforcement: required, enforced_by: [checks/test_push.py]}
  - {id: small_diffs, principle: Keep diffs small., enforcement: advisory}
  - {id: ghost, principle: Names a missing check., enforced_by: [checks/missing.py]}
""")
    _w(tmp_path / "checks" / "test_push.py", "")
    _w(tmp_path / "conjecture.yaml", """
project: acme
system: coder
packs: [packs/convo]
registries: [{path: mine.yaml}]
categories:
  domains: [{key: code, label: Code changes}]
engineering_context:
  - {path: rules.yaml, kind: constitution}
  - {path: AGENTS.md, kind: agent_instructions}
profile: {access: grey_box, capabilities: {modifies_source_code: true}}
""")
    return tmp_path / "conjecture.yaml"


def test_own_modes_and_pack_modes_keep_their_provenance(tmp_path):
    p = load_project(_project(tmp_path))
    modes = {m["key"]: m for m in p.modes}
    assert modes["owner_steal"]["provenance"] == "pack:convo"
    assert modes["wrong_file_edited"]["provenance"] == "local"
    assert "Bad Id" not in modes and any("no valid id" in x for x in p.problems)


def test_reusing_a_pack_id_without_declaring_it_is_a_problem_and_the_pack_stands(tmp_path):
    # A project never changes a public definition silently.
    p = load_project(_project(tmp_path))
    hollow = {m["key"]: m for m in p.modes}["hollow_open"]
    assert hollow["provenance"] == "pack:convo" and hollow["name"] == "Hollow open" and hollow["overrides"] is None
    assert any("hollow_open reuses pack:convo's id" in x and "specialises: hollow_open" in x for x in p.problems)


def _adopting(tmp_path: Path, mine: str, pack_ref: str = "packs/convo") -> Path:
    _w(tmp_path / "packs" / "convo" / "failure-modes.yaml", """
entries:
  - {id: owner_steal, failure_mode: Owner steal, law: Ownership changes only by handoff., dimension: governance}
  - {id: hollow_open, failure_mode: Hollow open, law: An opened step shows its work., dimension: operations}
""")
    _w(tmp_path / "mine.yaml", mine)
    _w(tmp_path / "conjecture.yaml", f"system: s\npacks: [{pack_ref}]\nregistries: [mine.yaml]\n")
    return tmp_path / "conjecture.yaml"


def test_a_declared_override_replaces_the_definition_and_says_why(tmp_path):
    p = load_project(_adopting(tmp_path, """
entries:
  - id: hollow_open
    failure_mode: Hollow open (ours)
    law: Our steps open with their work.
    overrides: {id: hollow_open, reason: Our product opens work in a side panel.}
  - {id: owner_steal, failure_mode: Owner steal (ours), overrides: {id: owner_steal}}
"""))
    modes = {m["key"]: m for m in p.modes}
    assert modes["hollow_open"]["name"] == "Hollow open (ours)" and modes["hollow_open"]["provenance"] == "local"
    assert modes["hollow_open"]["overrides"] == "pack:convo"
    assert modes["hollow_open"]["override_reason"] == "Our product opens work in a side panel."
    assert modes["owner_steal"]["name"] == "Owner steal" and modes["owner_steal"]["overrides"] is None
    assert any("owner_steal overrides pack:convo's definition without a reason" in x for x in p.problems)


def test_a_specialisation_takes_its_own_id_and_names_what_it_specialises(tmp_path):
    p = load_project(_adopting(tmp_path, """
entries:
  - {id: panel_open_hollow, failure_mode: Side panel opens empty, specialises: hollow_open}
  - {id: orphan, failure_mode: Orphan, specialises: no_such_mode}
"""))
    modes = {m["key"]: m for m in p.modes}
    assert modes["panel_open_hollow"]["specialises"] == "hollow_open"
    assert modes["hollow_open"]["provenance"] == "pack:convo"  # both stand
    assert any("orphan specialises 'no_such_mode'" in x for x in p.problems)
    assert len(p.problems) == 1


def test_attached_checks_join_the_pack_entry_without_changing_it(tmp_path):
    p = load_project(_adopting(tmp_path, """
entries:
  - {id: hollow_open, verified_by: [tests/test_panels.py]}
"""))
    hollow = {m["key"]: m for m in p.modes}["hollow_open"]
    assert p.problems == []
    assert hollow["name"] == "Hollow open" and hollow["provenance"] == "pack:convo"
    assert hollow["verified_by"] == ["tests/test_panels.py"]
    assert [{k: v for k, v in a.items() if k != "digest"} for a in hollow["attached"]] == [
        {"source": "mine.yaml", "verified_by": ["tests/test_panels.py"]}]
    assert len(hollow["attached"][0]["digest"]) == 16  # the attaching source, as it was read


def test_a_declared_registry_attaches_checks_to_another_registrys_entry_and_keeps_its_provenance(tmp_path):
    """A second declared source — one a host generates from its own declarations, say — attaches
    the checks that prove an entry another local registry defines. It may not redefine or override
    it; the first definition stands. Within one file an id is still defined once."""
    _w(tmp_path / "mine.yaml", "entries: [{id: wrong_leaf, failure_mode: Wrong leaf}]")
    _w(tmp_path / "derived.yaml", """
entries:
  - {id: wrong_leaf, verified_by: ["tests/test_multi.py::test_holds[a]"]}
  - {id: wrong_leaf, verified_by: ["tests/test_multi.py::test_holds[b]"]}
""")
    _w(tmp_path / "rival.yaml", """
entries:
  - {id: wrong_leaf, failure_mode: Another wrong leaf}
  - {id: wrong_leaf, verified_by: [tests/x.py], overrides: {id: wrong_leaf, reason: r}}
""")
    _w(tmp_path / "conjecture.yaml", "system: s\nregistries: [mine.yaml, derived.yaml, rival.yaml]\n")
    p = load_project(tmp_path / "conjecture.yaml")
    leaf = {m["key"]: m for m in p.modes}["wrong_leaf"]
    assert leaf["name"] == "Wrong leaf" and leaf["source"] == "mine.yaml"
    assert leaf["verified_by"] == ["tests/test_multi.py::test_holds[a]", "tests/test_multi.py::test_holds[b]"]
    assert [a["source"] for a in leaf["attached"]] == ["derived.yaml", "derived.yaml"]
    assert all(len(a["digest"]) == 16 for a in leaf["attached"])
    assert any("rival.yaml: wrong_leaf reuses mine.yaml's id with its own definition" in x for x in p.problems)
    assert any("rival.yaml: wrong_leaf overrides mine.yaml's definition" in x for x in p.problems)
    assert len(p.problems) == 2


def test_an_exclusion_leaves_a_pack_entry_out_with_its_reason(tmp_path):
    f = _adopting(tmp_path, "entries: [{id: own_mode, failure_mode: Own}]",
                  pack_ref="{path: packs/convo, exclude: [{id: owner_steal, reason: We have one agent.}, {id: hollow_open}, {id: ghost, reason: x}]}")
    p = load_project(f)
    keys = {m["key"] for m in p.modes}
    assert "owner_steal" not in keys and "hollow_open" in keys
    assert p.exclusions == [{"key": "owner_steal", "name": "Owner steal", "pack": "pack:convo", "reason": "We have one agent."}]
    assert any("exclude hollow_open has no reason" in x for x in p.problems)
    assert any("exclude names 'ghost'" in x for x in p.problems)


def test_two_packs_defining_one_id_is_a_problem_and_the_first_stands(tmp_path):
    _w(tmp_path / "packs" / "other" / "failure-modes.yaml", "entries: [{id: hollow_open, failure_mode: Another hollow open}]")
    f = _adopting(tmp_path, "entries: [{id: own_mode, failure_mode: Own}]", pack_ref="packs/convo, packs/other")
    p = load_project(f)
    assert {m["key"]: m for m in p.modes}["hollow_open"]["name"] == "Hollow open"
    assert any("hollow_open is already defined by pack:convo" in x for x in p.problems)


def test_a_user_defines_their_own_categories_and_the_rest_are_derived(tmp_path):
    p = load_project(_project(tmp_path))
    cats = {(c["kind"], c["key"]): c for c in p.categories}
    assert cats[("domain", "code")]["label"] == "Code changes" and cats[("domain", "code")]["provenance"] == "local"
    assert cats[("domain", "governance")]["provenance"] == "derived"
    assert cats[("family", "scope_expansion")]["label"] == "Scope expansion"


def test_a_rule_is_enforced_only_when_its_check_exists(tmp_path):
    p = load_project(_project(tmp_path))
    rules = {r["key"]: r for r in p.rules}
    assert rules["no_unreviewed_push"]["status"] == "enforced" and rules["no_unreviewed_push"]["version"] == "2.1"
    assert rules["small_diffs"]["status"] == "documented"
    assert rules["ghost"]["status"] == "documented"
    assert any("does not exist: checks/missing.py" in x for x in p.problems)
    assert any("AGENTS.md: file not found" in x for x in p.problems)
    assert p.profile["access"] == "grey_box"


@pytest.mark.skipif(not os.getenv("CONJECTURE_TEST_ADMIN_URL"),
                    reason="needs CONJECTURE_TEST_ADMIN_URL (a Postgres URL allowed to create databases)")
def test_sync_applies_the_files_and_removes_what_left_them(tmp_path):
    sa = pytest.importorskip("sqlalchemy")
    from conjecture_behaviour_runner.store import session, upgrade
    from conjecture_behaviour_runner.store.sync import read_registry, sync_project

    admin = os.environ["CONJECTURE_TEST_ADMIN_URL"]
    name = "conjecture_test_" + uuid.uuid4().hex[:8]
    eng = sa.create_engine(admin, isolation_level="AUTOCOMMIT")
    with eng.connect() as c:
        c.execute(sa.text(f'CREATE DATABASE "{name}"'))
    url = admin.rsplit("/", 1)[0] + "/" + name
    try:
        upgrade(url)
        f = _project(tmp_path)
        with session(url) as s:
            out = sync_project(s, load_project(f))
            assert out["added"] == 3 and out["removed"] == 0
            reg = read_registry(s, "acme")
            assert {m["key"] for m in reg["failure_modes"]} == {"owner_steal", "hollow_open", "wrong_file_edited"}
            assert {r["key"]: r["status"] for r in reg["constitution"]}["no_unreviewed_push"] == "enforced"
            assert reg["profile"]["access"] == "grey_box"
        _w(tmp_path / "mine.yaml", "entries: [{id: wrong_file_edited, failure_mode: Wrong file edited}]")
        _w(tmp_path / "rules.yaml", "rules: [{id: no_unreviewed_push, version: '3.0', principle: Never push.}]")
        with session(url) as s:
            out = sync_project(s, load_project(f))
            assert out["removed"] == 0  # hollow_open is still in the pack
            reg = read_registry(s, "acme")
            assert {m["key"]: m["provenance"] for m in reg["failure_modes"]}["hollow_open"] == "pack:convo"
            changes = {c["key"]: (c["from"], c["to"]) for c in reg["history"][0]["rule_changes"]}
            assert changes["no_unreviewed_push"] == ("2.1", "3.0") and changes["small_diffs"] == ("1", None)
    finally:
        from conjecture_behaviour_runner.store.db import _engine
        _engine.cache_clear()
        with eng.connect() as c:
            c.execute(sa.text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))


def test_engineering_context_parts_are_the_projects_to_relabel_and_extend(tmp_path):
    _w(tmp_path / "SECURITY.md", "x")
    _w(tmp_path / "conjecture.yaml", """
system: s
engineering_context_parts:
  - {key: governance, label: Change control}
  - {key: security_policy, label: Security policy, description: How we handle secrets}
engineering_context:
  - {path: SECURITY.md, kind: security_policy}
  - {path: SECURITY.md, kind: not_a_part}
""")
    p = load_project(tmp_path / "conjecture.yaml")
    parts = {x["key"]: x for x in p.context_parts}
    assert parts["governance"]["label"] == "Change control"
    assert parts["governance"]["rule_section"] == "governance"  # a relabel keeps the default's mapping
    assert parts["security_policy"]["label"] == "Security policy"
    assert [c["kind"] for c in p.context] == ["security_policy", "not_a_part"]
    assert any("not_a_part" in x and "not a declared part" in x for x in p.problems)


def test_an_engineering_document_states_its_authority_or_takes_its_kinds_default(tmp_path):
    # Binding documents are part of the accepted baseline; context documents are tracked beside it.
    for f in ("rules.yaml", "AGENTS.md", "PRINCIPLES.md", "README.md"):
        _w(tmp_path / f, "rules: []" if f.endswith(".yaml") else "x")
    _w(tmp_path / "conjecture.yaml", """
system: s
engineering_context:
  - {path: rules.yaml, kind: constitution}
  - {path: AGENTS.md, kind: agent_instructions}
  - {path: PRINCIPLES.md, kind: guidance, authority: binding}
  - {path: README.md, kind: other, authority: normative}
""")
    p = load_project(tmp_path / "conjecture.yaml")
    assert [c["authority"] for c in p.context] == ["binding", "context", "binding", "context"]
    assert "engineering_context README.md: authority is binding or context" in p.problems


def test_a_rule_names_the_declared_document_it_codifies(tmp_path):
    # Which document a rule came from is stated, never inferred from its section: a constraint
    # rule codified from the agent instructions must not appear to come from the guidance.
    _w(tmp_path / "AGENTS.md", "x")
    _w(tmp_path / "GUIDE.md", "x")
    _w(tmp_path / "rules.yaml", """
rules:
  - {id: a, principle: A., section: constraint, from: [AGENTS.md]}
  - {id: b, principle: B., section: constraint, from: NOTES.md}
  - {id: c, principle: C., section: constraint}
""")
    _w(tmp_path / "conjecture.yaml", """
system: s
engineering_context:
  - {path: rules.yaml, kind: constitution}
  - {path: AGENTS.md, kind: agent_instructions}
  - {path: GUIDE.md, kind: guidance}
""")
    p = load_project(tmp_path / "conjecture.yaml")
    by = {r["key"]: r["from"] for r in p.rules}
    assert by == {"a": ["AGENTS.md"], "b": ["NOTES.md"], "c": []}
    assert [x for x in p.problems if "codified from" in x] == [
        "rules.yaml: b is codified from NOTES.md, which engineering_context does not declare"]


def test_a_project_entry_references_an_installed_pack_without_adopting_it(tmp_path):
    """Referencing and adoption are the same for every kind of knowledge: a failure mode may
    specialise, and an entry may relate to, an entry of an installed pack the project has not
    adopted. The reference names the pack that holds it; an id no installed pack holds is still refused."""
    _w(tmp_path / "mine.yaml", """
entries:
  - {id: our_menu, failure_mode: Our prose menu, specialises: wrong_delivery_leaf}
  - {id: orphan, failure_mode: Orphan, specialises: no_such_mode}
  - id: laundry_is_banned
    type: law
    name: Laundry is banned
    definition: No phrase lists as the arbiter of meaning.
    relations: [{type: specialises, to: one_decider_per_decision}]
  - id: our_regex
    type: anti_pattern
    name: Our regex
    definition: A regex decides meaning.
    relations: [{type: undermines, to: semantic_responsibility}]
""")
    _w(tmp_path / "conjecture.yaml", "project: demo\nregistries: [mine.yaml]\n")
    p = load_project(tmp_path / "conjecture.yaml")
    modes = {m["key"]: m for m in p.modes}
    assert modes["our_menu"]["specialises_held_by"] == "conversational_stateful"
    assert not any("our_menu" in x for x in p.problems)
    assert any("orphan specialises 'no_such_mode'" in x for x in p.problems)


def test_cross_domain_is_a_stated_classification_and_no_domain_is_unclassified(tmp_path):
    """Cross-domain applicability is stated, never inferred from a missing domain: cross_domain is a
    classification, not a fifth domain, and the foundation leaves nothing unclassified."""
    _w(tmp_path / "mine.yaml", """
entries:
  - {id: everywhere, type: law, name: Everywhere, definition: Applies in every domain., primary_domain: cross_domain}
  - {id: two, failure_mode: Two, primary_domain: cognition, related_domains: [governance]}
""")
    _w(tmp_path / "conjecture.yaml", "project: demo\nregistries: [mine.yaml]\n")
    p = load_project(tmp_path / "conjecture.yaml")
    assert not p.problems
    assert "cross_domain" not in {c["key"] for c in p.categories if c["kind"] == "domain"}
    k = {e["key"]: e for e in [*p.modes, *p.knowledge]}
    assert k["everywhere"]["domain"] == "cross_domain" and k["two"]["related_domains"] == ["governance"]
    assert [e["key"] for e in p.knowledge if e.get("provenance") == "foundation" and not e.get("domain")] == []


def test_installed_packs_the_project_has_not_adopted_can_be_browsed(tmp_path, monkeypatch):
    """A person can discover and reference a pack's knowledge without adopting it: the registry lists
    the entries of every installed pack the project has not adopted, marked so, and leaves out the
    packs it adopted (their entries are the project's knowledge)."""
    from conjecture_behaviour_runner.registry_api import registry
    monkeypatch.delenv("CONJECTURE_DATABASE_URL", raising=False)
    _w(tmp_path / "conjecture.yaml", "project: demo\npacks: [engineering_practices]\n")
    d = registry(str(tmp_path / "conjecture.yaml"))
    inst = d["installed_knowledge"]
    packs = {m["provenance"] for m in inst}
    assert "pack:ai_assisted_engineering" in packs and "pack:engineering_practices" not in packs
    assert all(m["adopted"] is False for m in inst)
    assert any(m["key"] == "recency_obedience" and m["definition"] for m in inst)
