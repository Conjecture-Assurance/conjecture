"""Bring-your-own registry (spec §28, §31): every Conjecture user keeps their own failure modes,
categories and constitution; packs sit beside them with provenance."""
from __future__ import annotations

import os
import uuid
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

from conjecture_behaviour_runner.registry import init_project, load_project  # noqa: E402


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


def test_own_modes_pack_modes_and_an_override_keep_their_provenance(tmp_path):
    p = load_project(_project(tmp_path))
    modes = {m["key"]: m for m in p.modes}
    assert modes["owner_steal"]["provenance"] == "pack:convo"
    assert modes["wrong_file_edited"]["provenance"] == "local"
    assert modes["hollow_open"]["provenance"] == "local"
    assert modes["hollow_open"]["overrides"] == "pack:convo"
    assert modes["hollow_open"]["name"] == "Hollow open (our definition)"
    assert "Bad Id" not in modes and any("no valid id" in x for x in p.problems)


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


def test_init_writes_a_project_that_loads_cleanly_and_never_overwrites(tmp_path):
    written = init_project(tmp_path, system="mine")
    assert {w.name for w in written} == {"conjecture.yaml", "failure-modes.yaml"}
    p = load_project(tmp_path / "conjecture.yaml")
    assert p.problems == [] and [m["key"] for m in p.modes] == ["example_failure_mode"]
    assert init_project(tmp_path) == []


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
