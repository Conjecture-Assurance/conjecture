"""The assurance policy in conjecture.yaml: its fields are checked, and the maximum evidence age is
the limit for every check that states none of its own."""
from conjecture_behaviour_runner.registry import _assessment_policy


def test_policy_fields_are_read_and_checked():
    probs = []
    out = _assessment_policy({"accept_inferred": True, "independent_evidence": True,
                              "live_model_evaluation": False, "max_evidence_age_days": 14}, probs)
    assert probs == [] and out["max_evidence_age_days"] == 14 and out["independent_evidence"] is True
    probs = []
    _assessment_policy({"max_evidence_age_days": 0, "independent_evidence": "yes", "colour": 1}, probs)
    assert len(probs) == 3


def test_no_policy_means_inferred_passes_are_not_accepted():
    assert _assessment_policy(None, []) == {"accept_inferred": False}


def test_the_policy_age_applies_only_where_a_check_states_none(tmp_path):
    from conjecture_behaviour_runner.registry import load_project
    (tmp_path / "conjecture.yaml").write_text(
        "project: demo\nsystem: demo\nassessment: {max_evidence_age_days: 30}\n"
        "checks:\n  - {id: a, name: A, lens: security, test: [tests/test_a.py]}\n"
        "  - {id: b, name: B, lens: security, test: [tests/test_b.py], max_age_days: 3}\n")
    proj = load_project(tmp_path / "conjecture.yaml")
    ages = {c["id"]: c["max_age_days"] for c in proj.checks}
    assert ages == {"a": 30, "b": 3}, (ages, proj.problems)
