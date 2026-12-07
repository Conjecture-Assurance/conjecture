"""A failure mode is specific to a system type only when it needs that type's defining capability.

The Multi-agent coordination card once listed 31 of the first pack's failure modes, none of which
needs delegation to another agent. A mode fits a type when the type has every capability the mode needs,
which says only that the type does not rule the mode out. The taxonomy states each type's defining
capabilities; a mode needing one of them is specific to that type.
"""
from __future__ import annotations

import pytest

pytest.importorskip("yaml")

from conjecture_behaviour_runner.registry import applicability, taxonomy  # noqa: E402


def test_a_mode_that_needs_only_task_state_fits_multi_agent_but_is_not_specific_to_it():
    a = applicability(["persistent_task_state"])
    assert "multi_agent" in a["system_types"]
    assert "multi_agent" not in a["specific_to"]


def test_a_mode_that_needs_delegation_is_specific_to_multi_agent():
    a = applicability(["delegates_to_other_agents"])
    assert a["specific_to"] == ["multi_agent"]


def test_every_defining_capability_is_one_of_its_types_capabilities():
    for key, t in taxonomy()["system_types"].items():
        assert set(t.get("defining_capabilities") or []) <= set(t.get("capabilities") or []), key
