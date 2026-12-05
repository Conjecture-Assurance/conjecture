"""The runner's mechanism is an *invariant check*; the names before the rename keep working.

An invariant is knowledge: a property that must always hold within its scope. The runner does not
define one; it checks one against what it observed. Script files therefore name their checks
``invariant_checks`` (and ``outcome_invariant_checks``, ``trajectory_invariant_checks``), and the
code's classes and functions say *invariant check*. A script written with the earlier keys, and code
importing the earlier names, must keep working unchanged.
"""
from __future__ import annotations

import pytest

import conjecture_behaviour_runner as cbr
from conjecture_behaviour_runner.script import script_from_dict

TURN = {"user_text": "continue", "allowed_outcomes": ["answer"]}
CHECK = [{"kind": "exclusive_owner", "expected": "drafting"}]


def test_the_earlier_names_are_the_same_objects():
    assert cbr.InvariantSpec is cbr.InvariantCheckSpec
    assert cbr.check_standard_invariant is cbr.run_standard_invariant_check
    assert cbr.check_trajectory_invariant is cbr.run_trajectory_invariant_check
    assert cbr.check_content_invariant is cbr.run_content_invariant_check
    assert cbr.STANDARD_INVARIANT_KINDS is cbr.STANDARD_INVARIANT_CHECK_KINDS
    assert cbr.TRAJECTORY_INVARIANT_KINDS is cbr.TRAJECTORY_INVARIANT_CHECK_KINDS
    assert cbr.CONTENT_INVARIANT_KINDS is cbr.CONTENT_INVARIANT_CHECK_KINDS


def test_a_script_with_the_earlier_keys_loads_as_the_same_script():
    old = {"script_id": "s", "turns": [{**TURN, "invariants": CHECK, "outcome_invariants": {"answer": CHECK}}],
           "trajectory_invariants": [{"kind": "act_stable"}]}
    new = {"script_id": "s", "turns": [{**TURN, "invariant_checks": CHECK, "outcome_invariant_checks": {"answer": CHECK}}],
           "trajectory_invariant_checks": [{"kind": "act_stable"}]}
    assert script_from_dict(old) == script_from_dict(new)
    assert script_from_dict(old).turns[0].invariants[0].kind == "exclusive_owner"


def test_a_script_is_written_with_the_new_keys_only():
    d = script_from_dict({"script_id": "s", "turns": [{**TURN, "invariants": CHECK}]}).to_dict()
    assert "trajectory_invariant_checks" in d and "trajectory_invariants" not in d
    assert d["turns"][0]["invariant_checks"] == CHECK and "invariants" not in d["turns"][0]
    assert "outcome_invariant_checks" in d["turns"][0] and "outcome_invariants" not in d["turns"][0]


def test_both_keys_at_once_is_refused_rather_than_merged():
    with pytest.raises(ValueError, match="invariant_checks"):
        script_from_dict({"script_id": "s", "turns": [{**TURN, "invariants": CHECK, "invariant_checks": CHECK}]})
