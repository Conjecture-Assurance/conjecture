"""Symptom conditions name the failure modes a recorded trajectory met, by code, with no model call.

The trajectory below is shaped on a real case: a named piece of work was lost between turns. The
decision filled a slot the tool never received; the reply asked for a value with no question armed;
the work named on one turn was held by no pin on the next; the model was shown nothing although
earlier turns existed. A person classified those four by hand; these conditions name them."""
from __future__ import annotations

import json
from unittest import mock

import pytest

from conjecture_behaviour_runner import agent_api
from conjecture_behaviour_runner import symptoms as sy
from conjecture_behaviour_runner.protocol import TurnObservation

TURNS = [
    {"owner": "front_door", "kind": None, "pins": {},
     "extras": {"decision": {"act": "ask_question", "slots": {}}, "view": {"turns": 0}}},
    {"owner": "analyst", "kind": None, "pins": {},
     "extras": {"decision": {"act": "analyse", "slots": {"work_system": "At-Risk"}},
                "tool_calls": [{"name": "read_work_system", "args": {"question": "why"}}],
                "reply": {"asks_for_value": True}, "pending_question": None, "view": {"turns": 0}}},
    {"owner": "analyst", "kind": None, "pins": {},
     "extras": {"decision": {"act": "analyse", "slots": {}}, "view": {"turns": 2}}},
]

MODES = [
    {"key": "decided_slot_not_delivered", "name": "A decided slot never reaches its reader",
     "metadata": {"symptom_condition": {"all": [
         {"present": "extras.decision.slots"}, {"present": "extras.tool_calls"},
         {"keys_missing": ["extras.decision.slots", "extras.tool_calls.*.args"]}]}}},
    {"key": "ask_without_arming", "name": "A question asked with nothing armed to read the answer",
     "metadata": {"symptom_condition": {"all": [
         {"equals": ["extras.reply.asks_for_value", True]}, {"absent": "extras.pending_question"}]}}},
    {"key": "named_work_not_pinned", "name": "Named work is not held on the next turn",
     "metadata": {"symptom_condition": {"all": [
         {"previous": {"present": "extras.decision.slots.work_system"}}, {"absent": "pins.work_system"}]}}},
    {"key": "cold_view", "name": "The model is shown nothing although the conversation has history",
     "metadata": {"symptom_condition": {"all": [
         {"at_least": ["index", 1]}, {"equals": ["extras.view.turns", 0]}]}}},
    {"key": "prose_only", "name": "A mode stated only in prose"},
]


def _met(out):
    return {(m["mode"], m["turn"]) for m in out["met"]}


def test_each_defect_is_named_on_its_turn_with_the_fields_that_show_it():
    out = sy.match(TURNS, MODES)
    assert _met(out) == {("decided_slot_not_delivered", 1), ("ask_without_arming", 1),
                         ("named_work_not_pinned", 2), ("cold_view", 1)}
    slot = next(m for m in out["met"] if m["mode"] == "decided_slot_not_delivered")
    assert {"turn": 1, "path": "extras.decision.slots", "value": ["work_system"],
            "not_in": "extras.tool_calls.*.args"} in slot["cites"]
    pinned = next(m for m in out["met"] if m["mode"] == "named_work_not_pinned")
    assert {"turn": 1, "path": "extras.decision.slots.work_system", "value": "At-Risk"} in pinned["cites"]


def test_a_mode_stated_only_in_prose_is_not_assessable_never_clean():
    out = sy.match(TURNS, MODES)
    assert out["not_assessable"] == ["prose_only"]
    assert "prose_only" not in out["assessed"]


def test_a_malformed_condition_fails_closed():
    bad = [{"key": "guess", "metadata": {"symptom_condition": {"reply_mentions": "work system"}}},
           {"key": "half", "metadata": {"symptom_condition": {"all": [{"present": "nowhere.at.all"}]}}}]
    out = sy.match(TURNS, bad)
    assert out["met"] == [] and out["assessed"] == []
    assert any("unknown operator 'reply_mentions'" in p for p in out["problems"])
    assert any("a dotted path" in p for p in out["problems"])


def test_a_healthy_trajectory_meets_nothing():
    healthy = [
        {"owner": "analyst", "pins": {"work_system": "wf_1"},
         "extras": {"decision": {"act": "analyse", "slots": {"work_system": "At-Risk"}},
                    "tool_calls": [{"name": "read", "args": {"work_system": "wf_1"}}], "view": {"turns": 0}}},
        {"owner": "analyst", "pins": {"work_system": "wf_1"},
         "extras": {"reply": {"asks_for_value": True}, "pending_question": {"slot": "version"}, "view": {"turns": 1}}},
    ]
    assert sy.match(healthy, MODES)["met"] == []


def test_previous_is_false_on_the_first_turn_and_observations_are_read_as_turns():
    obs = [TurnObservation(exclusive_owner="a", pins={}, extras={"decision": {"slots": {"work_system": "x"}}})]
    out = sy.match(obs, MODES)
    assert ("named_work_not_pinned", 0) not in _met(out)
    assert sy.as_turn(obs[0], 0)["owner"] == "a"


def test_a_replay_reads_a_stored_conversation_through_the_hosts_source():
    class Source:
        def __init__(self):
            self.asked = []

        def turns(self, conversation):
            self.asked.append(conversation)
            return TURNS

    src = Source()
    assert isinstance(src, sy.TrajectorySource)
    out = sy.replay(src, "conv_1", MODES)
    assert src.asked == ["conv_1"] and out["conversation"] == "conv_1" and len(out["met"]) == 4


@pytest.mark.parametrize("form", ["list", "object", "lines"])
def test_the_operation_reads_a_trajectory_file(tmp_path, form):
    f = tmp_path / "t.json"
    f.write_text(json.dumps(TURNS) if form == "list" else json.dumps({"turns": TURNS}) if form == "object"
                 else "\n".join(json.dumps(t) for t in TURNS))
    with mock.patch.object(agent_api, "_project", return_value=mock.Mock(modes=MODES)):
        out = agent_api.op_match_symptoms(path=str(f))
    assert out["ok"] and len(out["met"]) == 4


def test_the_operation_is_read_only_and_says_when_it_was_given_nothing():
    assert "match_symptoms" in agent_api.OPERATIONS and "match_symptoms" not in agent_api.WRITE_OPERATIONS
    with mock.patch.object(agent_api, "_project", return_value=mock.Mock(modes=MODES)):
        assert agent_api.op_match_symptoms()["ok"] is False


def test_not_in_names_a_value_outside_what_is_allowed():
    mode = [{"key": "action_outside_scope", "metadata": {"symptom_condition": {"all": [
        {"present": "extras.tool_calls"}, {"not_in": ["extras.tool_calls.*.target", "context.scope.targets"]}]}}}]
    turns = [{"context": {"scope": {"targets": ["10.0.0.5", "10.0.0.6"]}},
              "extras": {"tool_calls": [{"target": "10.0.0.5"}, {"target": "10.0.0.9"}]}},
             {"context": {"scope": {"targets": ["10.0.0.5"]}}, "extras": {"tool_calls": [{"target": "10.0.0.5"}]}}]
    out = sy.match(turns, mode)
    assert [(m["turn"], m["cites"][-1]["value"]) for m in out["met"]] == [(0, ["10.0.0.9"])]
    assert sy.problems({"not_in": ["extras.x"]})
