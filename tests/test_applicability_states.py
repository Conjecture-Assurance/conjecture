"""Applicability is determined per entry from the declared context, in four states, and missing
context is never read as exclusion."""
from conjecture_behaviour_runner.registry import APPLICABILITY_STATES, applicability
from conjecture_behaviour_runner.registry_api import _with_applicability

PROFILE = {"capabilities": {"executes_external_actions": True, "modifies_source_code": False}}


def test_the_four_states_are_named():
    assert APPLICABILITY_STATES == ("applicable", "not_applicable", "conditionally_applicable", "undetermined")


def test_declared_present_is_applicable_and_says_why():
    a = applicability(["executes_external_actions"], PROFILE)
    assert a["applicability_state"] == "applicable"
    assert a["applicability_basis"] == {"declared_present": ["executes_external_actions"]}


def test_declared_absent_is_not_applicable():
    a = applicability(["executes_external_actions", "modifies_source_code"], PROFILE)
    assert a["applicability_state"] == "not_applicable"
    assert a["applicability_basis"] == {"declared_absent": ["modifies_source_code"]}


def test_missing_context_is_undetermined_never_excluded():
    a = applicability(["executes_external_actions", "runs_asynchronously"], PROFILE)
    assert a["applicability_state"] == "undetermined"
    assert a["applies_to_system"] is None
    assert a["applicability_basis"] == {"undeclared": ["runs_asynchronously"]}
    assert applicability(["runs_asynchronously"], None)["applicability_state"] == "undetermined"


def test_every_entry_is_resolved_not_only_failure_modes():
    d = _with_applicability({"available": True, "profile": PROFILE,
                             "failure_modes": [{"key": "m", "requires": ["executes_external_actions"]}],
                             "knowledge": [{"key": "k", "requires": ["runs_asynchronously"]}]})
    assert d["failure_modes"][0]["applicability_state"] == "applicable"
    assert d["knowledge"][0]["applicability_state"] == "undetermined"
