"""Every run mode produces evidence in a named environment, from one closed, ordered set.

The vocabulary names four environments (stub, pinned cognition, live cognition, operational);
a requirement will be able to demand a minimum. That only works if every way the runner can
supply cognition maps to exactly one of them, and the vocabulary and the code agree on the set.
"""
from __future__ import annotations

import pytest

from conjecture_behaviour_runner import ontology
from conjecture_behaviour_runner.modes import EVIDENCE_ENVIRONMENTS, LlmMode, evidence_environment


def test_every_run_mode_has_an_environment_in_the_closed_set():
    for mode in LlmMode:
        assert evidence_environment(mode) in EVIDENCE_ENVIRONMENTS


def test_a_frozen_decision_is_pinned_and_a_model_call_is_live():
    assert evidence_environment("stub") == "stub"
    assert evidence_environment("freeze") == "pinned_cognition"
    for live in ("record", "local", "cloud"):
        assert evidence_environment(live) == "live_cognition"


def test_an_unknown_mode_is_refused_not_defaulted():
    with pytest.raises(ValueError):
        evidence_environment("live-ish")


def test_the_vocabulary_names_the_same_environments_in_the_same_order():
    domain = ontology.ontology()["domains"]["evidence_environment"]
    assert domain["source"] == "modes.EVIDENCE_ENVIRONMENTS"
    assert domain["values"] == list(EVIDENCE_ENVIRONMENTS)
