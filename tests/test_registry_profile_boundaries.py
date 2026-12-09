"""profile.boundaries reaches every reader as a list, whether the project wrote one sentence, a list
of sentences or entries it links to. A single sentence once reached the console as a string and
broke the System context page (b.filter is not a function)."""
from conjecture_behaviour_runner.registry import load_project


def _load(tmp_path, boundaries: str):
    (tmp_path / "conjecture.yaml").write_text("project: demo\nsystem: demo\nprofile:\n  boundaries: " + boundaries + "\n")
    return load_project(tmp_path / "conjecture.yaml")


def test_a_single_sentence_is_a_list_of_one(tmp_path):
    p = _load(tmp_path, "'Local-only: binds loopback.\n\n    '")
    assert p.profile["boundaries"] == ["Local-only: binds loopback."]
    assert not [x for x in p.problems if "boundaries" in x]


def test_a_list_is_kept_and_something_else_is_a_problem(tmp_path):
    assert _load(tmp_path, "[one, two]").profile["boundaries"] == ["one", "two"]
    p = _load(tmp_path, "42")
    assert p.profile["boundaries"] == [] and any("must be a list" in x for x in p.problems)
