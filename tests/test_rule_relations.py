"""A constitution rule relates to library knowledge by typed relations from the ontology, each a
draft until a person accepts it. A pack entry may be referenced without adopting its pack; a retired
id is never a target; a rule with no relation is the project's own doctrine."""
from conjecture_behaviour_runner.registry import load_project, retired_ids


def _project(tmp_path, relations):
    (tmp_path / "rules.yaml").write_text(
        "rules:\n  - id: our_rule\n    principle: Our rule.\n" + (f"    relations: {relations}\n" if relations else ""))
    (tmp_path / "conjecture.yaml").write_text(
        "project: demo\nsystem: demo\nengineering_context:\n  - {path: rules.yaml, kind: constitution}\n")
    return load_project(tmp_path / "conjecture.yaml")


def _rel(proj):
    return next(r for r in proj.rules if r["key"] == "our_rule")["relations"]


def test_a_foundation_relation_is_typed_and_a_draft(tmp_path):
    proj = _project(tmp_path, "[{type: specialises, to: access_is_scoped_to_its_owner}]")
    (r,) = _rel(proj)
    assert (r["reads_as"], r["status"], r["in_project"]) == ("specialises", "draft", True), proj.problems
    entry = next(k for k in proj.knowledge if k["key"] == "access_is_scoped_to_its_owner")
    assert entry["rules"][0]["rule"] == "our_rule"


def test_a_pack_entry_is_referenced_without_adopting_the_pack(tmp_path):
    proj = _project(tmp_path, "[{type: adopts, to: declared_stickiness_grade}]")
    (r,) = _rel(proj)
    assert r["in_project"] is False and r["pack"] == "engineering_practices"
    assert not [p for p in proj.problems if "declared_stickiness_grade" in p]


def test_a_relation_the_ontology_does_not_allow_is_a_problem(tmp_path):
    proj = _project(tmp_path, "[{type: addresses, to: access_is_scoped_to_its_owner}]")
    assert _rel(proj) == [] and any("allows no addresses relation" in p for p in proj.problems)


def test_a_retired_id_is_never_a_target(tmp_path):
    gone = sorted(retired_ids())[0]
    proj = _project(tmp_path, f"[{{type: specialises, to: {gone}}}]")
    assert _rel(proj) == [] and any("retired id" in p for p in proj.problems)


def test_accepted_needs_a_name_and_a_date_and_partial_is_kept(tmp_path):
    proj = _project(tmp_path, "[{type: serves, to: access_is_scoped_to_its_owner, status: accepted, extent: partial}]")
    assert _rel(proj) == [] and any("names who accepted it" in p for p in proj.problems)
    proj = _project(tmp_path / "b" if (tmp_path / "b").mkdir() is None else tmp_path,
                    "[{type: serves, to: access_is_scoped_to_its_owner, extent: partial}]")
    assert _rel(proj)[0]["extent"] == "partial"


def test_a_rule_with_no_relation_has_none(tmp_path):
    assert _rel(_project(tmp_path, "")) == []
