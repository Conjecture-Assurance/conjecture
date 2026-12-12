"""Retired ids stay traceable and are never reused; any-of applicability is evaluated, not described."""
from pathlib import Path

import yaml

from conjecture_behaviour_runner.registry import (FOUNDATION_FILE, applicability, library_index, load_project,
                                                  retired_ids)

PACKS = Path(FOUNDATION_FILE).parent.parent / "packs"


def _ids(path: Path) -> dict[str, dict]:
    return {e["id"]: e for e in yaml.safe_load(path.read_text(encoding="utf-8"))["entries"]}


def test_every_retired_id_is_gone_and_points_at_what_replaced_it():
    found = _ids(FOUNDATION_FILE)
    packs = {}
    for f in PACKS.glob("*/*.yaml"):
        doc = yaml.safe_load(f.read_text(encoding="utf-8"))
        if isinstance(doc, dict) and isinstance(doc.get("entries"), list):
            packs.update({e.get("id"): e for e in doc["entries"] if isinstance(e, dict)})
    # The library's shelves hold what packs point at (docs/adr/0002).
    packs.update({k: v["entry"] for k, v in library_index().items()})
    gone = retired_ids()
    assert len(gone) >= 5
    for old, r in gone.items():
        assert old not in found and old not in packs, f"{old} is retired but still defined"
        for new in r["superseded_by"]:
            assert new in found, f"{old} is superseded by {new}, which the foundation does not define"
            assert old in found[new].get("supersedes", []), f"{new} does not say it supersedes {old}"
        for kept in r.get("construction_kept_as") or []:
            assert kept in found or kept in packs, f"{old}'s construction rule {kept} is defined nowhere"
        assert r.get("reason") and r.get("retired")


def _project(tmp_path: Path, body: str, registry: str = "") -> object:
    (tmp_path / "mine.yaml").write_text(registry or "entries: []\n", encoding="utf-8")
    (tmp_path / "conjecture.yaml").write_text("project: acme\nsystem: coder\nregistries: [{path: mine.yaml}]\n" + body,
                                              encoding="utf-8")
    return load_project(tmp_path / "conjecture.yaml")


def test_a_reference_to_a_retired_id_names_its_replacement(tmp_path: Path):
    p = _project(tmp_path, "profile:\n  boundaries:\n    - {entry: asking_arms_the_reply}\n")
    assert any("asking_arms_the_reply" in x and "superseded by response_correlation" in x for x in p.problems)


def test_a_retired_id_is_never_reused(tmp_path: Path):
    reg = "entries:\n  - {id: unresolved_reference_is_asked, type: invariant, name: Mine, definition: Mine.}\n"
    p = _project(tmp_path, "", reg)
    assert any("reuses a retired id" in x for x in p.problems)


def test_any_of_applicability_is_decided_by_declared_capabilities():
    alt = ["conversational_interaction", "delegates_to_other_agents"]
    assert applicability([], {"capabilities": {}}, alt)["applicability_state"] == "undetermined"
    assert applicability([], {"capabilities": {"delegates_to_other_agents": True}}, alt)["applicability_state"] == "applicable"
    both_off = {"conversational_interaction": False, "delegates_to_other_agents": False}
    assert applicability([], {"capabilities": both_off}, alt)["applicability_state"] == "not_applicable"
    one_off = {"conversational_interaction": False}
    assert applicability([], {"capabilities": one_off}, alt)["applicability_state"] == "undetermined"


def test_response_correlation_is_capability_specific_and_any_of_one_is_refused(tmp_path: Path):
    p = _project(tmp_path, "")
    rc = next(k for k in p.knowledge if k["key"] == "response_correlation")
    assert rc["scope"] == "capability_specific" and len(rc["requires_any"]) == 3
    reg = "entries:\n  - {id: mine_one, type: invariant, name: Mine, definition: Mine., requires_any: [persistent_task_state]}\n"
    assert any("requires_any names one capability" in x for x in _project(tmp_path, "", reg).problems)


def test_the_served_entry_says_what_it_supersedes(tmp_path: Path):
    # Both stores serve the row: the files directly, and the database from what sync wrote.
    from conjecture_behaviour_runner.registry import ENTRY_META_FIELDS, entry_row
    from conjecture_behaviour_runner.store.models import FailureMode
    from conjecture_behaviour_runner.store.sync import _entry
    p = _project(tmp_path, "")
    m = next(x for x in p.knowledge if x["key"] == "commitment_authority")
    assert "model_proposes_code_commits" in entry_row(m)["supersedes"]
    stored = FailureMode(key=m["key"], entry_type=m["type"], name=m["name"], definition=m["definition"],
                         meta={**m["metadata"], **{k: m.get(k) for k in ENTRY_META_FIELDS}})
    assert "model_proposes_code_commits" in _entry(stored)["supersedes"]
