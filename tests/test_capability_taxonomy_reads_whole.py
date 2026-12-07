"""Every capability reads whole: its label and every concern it makes possible.

An unquoted comma inside a flow mapping split each capability's concerns into stray keys,
so every reader saw only the first concern ("State corruption" of three)."""
from conjecture_behaviour_runner.registry import taxonomy


def test_each_capability_has_only_a_label_and_its_concerns():
    for key, cap in taxonomy()["capabilities"].items():
        assert set(cap) <= {"label", "risks"}, (key, sorted(cap))
        assert cap["label"] and cap["risks"], key


def test_a_capability_keeps_every_concern_it_names():
    assert taxonomy()["capabilities"]["persistent_task_state"]["risks"] == (
        "State corruption, lost continuity, stale state")
