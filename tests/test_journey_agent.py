"""The journey agent: code checks a journey against the grammar and the driver, and files only a
journey that checks; a person accepts it, and acceptance writes it (never over another)."""
import sys
import types
from pathlib import Path

import pytest

from conjecture_behaviour_runner import agent_api, journey_agent

GOOD = """scenario_id: a_case
writes: nothing
steps:
  - id: ask
    actor: user
    control_point: chat
    maneuver: chat
    payload: {message: hello}
    capture: {THREAD: thread}
    nondeterminism:
      type: llm
      required_invariants: ["llm_calls_at_most:5"]
  - id: read_back
    actor: user
    control_point: api
    maneuver: api
    payload: {path: "/api/x/${THREAD}"}
"""


@pytest.fixture
def proj(tmp_path: Path, monkeypatch) -> Path:
    mod = types.ModuleType("fake_journey_driver")
    mod.journey_maneuvers = lambda: {
        "chat": {"description": "A chat turn (B-1)", "writes": True, "runs_in": "api"},
        "api": {"description": "Call the API", "writes": False, "runs_in": "api"},
        "click": {"description": "Click", "writes": True, "runs_in": "browser"},
    }
    monkeypatch.setitem(sys.modules, "fake_journey_driver", mod)
    (tmp_path / "journeys").mkdir()
    f = tmp_path / "conjecture.yaml"
    f.write_text("project: p\nsystem: s\njourneys:\n  dir: journeys\n  driver: fake_journey_driver\n"
                 "  budget: {llm_calls: 7, seconds: 60}\n", encoding="utf-8")
    monkeypatch.setenv("CONJECTURE_PROJECT", str(f))
    monkeypatch.delenv("CONJECTURE_JOURNEYS_DIR", raising=False)
    return tmp_path


def test_settings_come_from_the_project_file(proj):
    s = journey_agent.settings()
    assert s["dir"]["value"] == str(proj / "journeys") and s["dir"]["source"] == "project file"
    assert s["budget"]["llm_calls"] == 7


def test_the_driver_publishes_its_maneuvers_without_ticket_ids(proj):
    m = journey_agent.maneuvers()
    assert m["ok"] and set(m["maneuvers"]) == {"chat", "api", "click"}
    assert m["maneuvers"]["chat"]["description"] == "A chat turn"


def test_a_sound_journey_checks(proj):
    v = journey_agent.validate(GOOD)
    assert v["ok"], v
    assert v["summary"]["runs_in"] == "api" and v["summary"]["writing_maneuvers"] == ["chat"]


@pytest.mark.parametrize("text, problem", [
    (GOOD.replace("maneuver: api", "maneuver: teleport"), "not one the driver publishes"),
    (GOOD.replace('["llm_calls_at_most:5"]', "[]"), "states no budget"),
    (GOOD.replace("id: read_back", "id: ask"), "used twice"),
    (GOOD.replace("maneuver: api", "maneuver: click"), "mixes api and browser"),
    (GOOD.replace("    actor: user\n    control_point: api\n", "    control_point: api\n"), "actor is missing"),
    ("steps: [", "Not valid YAML"),
])
def test_a_broken_journey_is_refused_with_its_reason(proj, text, problem):
    v = journey_agent.validate(text)
    assert not v["ok"] and any(problem in p for p in v["problems"]), v


def test_an_uncaptured_variable_is_a_warning_not_a_problem(proj):
    v = journey_agent.validate(GOOD.replace("/api/x/${THREAD}", "/api/x/${RUN_TAG}"))
    assert v["ok"] and any("${RUN_TAG}" in w for w in v["warnings"])


def test_only_a_checked_journey_is_filed_and_propose_cannot_bypass_the_check(proj):
    assert agent_api.call("propose", {"kind": "journey", "payload": {"path": "x.yaml", "content": GOOD}})["ok"] is False
    bad = agent_api.call("propose_journey", {"path": "case/x.yaml", "content": GOOD.replace("maneuver: api", "maneuver: teleport")})
    assert bad["ok"] is False and bad["problems"]
    assert agent_api.call("propose_journey", {"path": "../escape.yaml", "content": GOOD})["ok"] is False
    ok = agent_api.call("propose_journey", {"path": "case/first.yaml", "content": GOOD, "rationale": "catches X"})
    assert ok["ok"], ok
    rec = next(r for r in agent_api.op_list_proposals()["items"] if r["id"] == ok["id"])
    assert rec["kind"] == "journey" and rec["payload"]["check"]["ok"]
    assert not (proj / "journeys" / "case" / "first.yaml").exists()  # proposing writes no journey


def test_accepting_writes_the_journey_once(proj):
    pid = agent_api.call("propose_journey", {"path": "case/first.yaml", "content": GOOD})["id"]
    out = agent_api.decide_proposal(pid, "accepted")
    assert out["ok"] and out["applied"]["written"] is True
    assert (proj / "journeys" / "case" / "first.yaml").read_text(encoding="utf-8") == GOOD
    again = agent_api.call("propose_journey", {"path": "case/first.yaml", "content": GOOD})["id"]
    assert agent_api.decide_proposal(again, "accepted")["ok"] is False  # never over an existing journey


def test_the_agent_tools_and_skills_exist(proj):
    for op in ("journey_contract", "list_journeys", "get_journey", "validate_journey", "propose_journey", "get_journey_run"):
        assert op in agent_api.OPERATIONS
    assert "propose_journey" in agent_api.WRITE_OPERATIONS and "validate_journey" not in agent_api.WRITE_OPERATIONS
    for name in ("conjecture-author-journey", "conjecture-read-journey-run"):
        assert agent_api.call("get_skill", {"name": name}).get("name") == name


def test_a_maneuver_description_drops_where_it_came_from() -> None:
    from conjecture_behaviour_runner.journey_agent import _clean
    text = ("Reads the run (X-12). AB-397: what each run reports. "
            "Pat 10-25: \"keep the newest\". Stops at the first error (10-19).")
    out = _clean(text)
    assert out == "Reads the run. what each run reports. Stops at the first error."
