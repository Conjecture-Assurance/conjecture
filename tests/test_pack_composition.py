"""A pack composes knowledge: it defines some entries and references others by their one canonical
id. Two packs naming the same entry give one entry with two memberships, never two copies."""
from __future__ import annotations

from pathlib import Path

from conjecture_behaviour_runner.registry import available_packs, load_project


def _pack(base: Path, name: str, body: str) -> None:
    (base / name).mkdir(parents=True)
    (base / name / "failure-modes.yaml").write_text(f"pack: {name}\ntitle: {name}\n" + body, encoding="utf-8")


def test_two_packs_referencing_one_principle_share_it_and_count_it_once(tmp_path, monkeypatch):
    base = tmp_path / "packs"
    _pack(base, "alpha", "includes: [cognitive_responsibility]\nentries:\n  - {id: a_fails, failure_mode: A fails}\n")
    _pack(base, "beta", "includes: [cognitive_responsibility, no_such_entry]\nentries:\n"
                        "  - {id: b_shape, type: anti_pattern, name: B shape}\n")
    monkeypatch.setenv("CONJECTURE_PACKS_DIR", str(base))
    (tmp_path / "conjecture.yaml").write_text("system: s\npacks: [alpha, beta]\n", encoding="utf-8")
    p = load_project(tmp_path / "conjecture.yaml")
    principle = [k for k in p.knowledge if k["key"] == "cognitive_responsibility"]
    assert len(principle) == 1 and principle[0]["provenance"] == "foundation"
    assert principle[0]["packs"] == ["pack:alpha", "pack:beta"]
    assert next(m for m in p.modes if m["key"] == "a_fails")["packs"] == ["pack:alpha"]
    assert p.problems == ["pack beta: includes 'no_such_entry', which no loaded source defines"]
    inv = {i["name"]: i for i in available_packs()}
    assert inv["beta"]["defined"] == {"anti_pattern": 1} and inv["beta"]["failure_modes"] == 0
    assert inv["alpha"]["composition"]["includes"] == ["cognitive_responsibility"]


def test_the_foundation_principles_are_every_projects_with_one_identity(tmp_path):
    (tmp_path / "conjecture.yaml").write_text("system: s\n", encoding="utf-8")
    p = load_project(tmp_path / "conjecture.yaml")
    principles = [k for k in p.knowledge if k["type"] == "principle"]
    assert len(principles) == 10 and {k["provenance"] for k in principles} == {"foundation"}
    assert all(k["packs"] == [] for k in principles)   # held by the foundation, adopted by no pack


def test_the_installed_conversational_pack_references_what_exists():
    pack = next(i for i in available_packs() if i["name"] == "conversational_stateful")
    from conjecture_behaviour_runner import registry
    foundation = {e["id"] for e in registry._entries(registry._read(registry.FOUNDATION_FILE)[0])}
    library = set(registry.library_index())
    assert pack["composition"]["includes"] and set(pack["composition"]["includes"]) <= foundation | library
    assert foundation & set(pack["composition"]["includes"])   # it also points at foundation principles
    import yaml
    catalog = {c["id"] for c in yaml.safe_load((Path(registry.__file__).parent / "checks" / "catalog.yaml").read_text())["checks"]}
    assert pack["composition"]["checks"] and set(pack["composition"]["checks"]) <= catalog
    skills = Path(registry.__file__).parent / "skills"
    assert all((skills / s).is_dir() for s in pack["composition"]["skills"])


def test_a_relation_must_be_one_the_ontology_allows_between_those_two_types(tmp_path):
    (tmp_path / "k.yaml").write_text("""entries:
  - {id: owner_steal, failure_mode: Owner steal}
  - {id: one_owner, type: invariant, name: One owner, relations: [{type: guards, to: owner_steal}, {type: rests_on, to: cognitive_responsibility}]}
  - {id: ladder, type: anti_pattern, name: Ladder, relations: [{type: prevents, to: owner_steal}]}
""", encoding="utf-8")
    (tmp_path / "conjecture.yaml").write_text("system: s\nregistries: [{path: k.yaml}]\n", encoding="utf-8")
    p = load_project(tmp_path / "conjecture.yaml")
    assert p.problems == ["k.yaml: ladder prevents owner_steal: the ontology allows no prevents relation from a anti_pattern to a failure_mode"]
    principle = next(k for k in p.knowledge if k["key"] == "cognitive_responsibility")
    assert {"type": "rests_on", "from": "one_owner"} in principle["related_from"]   # navigable from the principle's end
