"""The console's Journeys view and its storage clean-up (``conjecture_behaviour_runner.journeys``).

Journey runs accumulate on the machine that runs them; the clean-up deletes by a stated rule
and only inside the directories it manages.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import pytest

from conjecture_behaviour_runner import journeys as jr

JOURNEY = """# Supplier capture, part 1.
# Writes one conversation.
scenario_id: demo_capture
goal_state: [saved]
steps:
  # The spec, pasted in a new conversation.
  - id: paste
    actor: user
    control_point: chat
    maneuver: chat
    payload: { message: "Here is our process" }
    nondeterminism: { type: llm, required_invariants: [step_llm_calls_at_most:4] }
  - id: read_back
    actor: system
    control_point: api
    maneuver: api
    payload: { method: GET, path: /api/things }
"""


@pytest.fixture()
def dirs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    journeys = tmp_path / "journeys"
    (journeys / "supplier").mkdir(parents=True)
    (journeys / "supplier" / "capture.yaml").write_text(JOURNEY)
    (journeys / "loose.yaml").write_text(JOURNEY.replace("demo_capture", "loose_one"))
    (journeys / "notes.yaml").write_text("just: a mapping without steps\n")
    runs = tmp_path / "runs"
    runs.mkdir()
    reports = tmp_path / "reports"
    reports.mkdir()
    monkeypatch.setenv("CONJECTURE_JOURNEYS_DIR", str(journeys))
    monkeypatch.setenv("CONJECTURE_JOURNEY_RUNS_DIR", str(runs))
    monkeypatch.setenv("CONJECTURE_CONTENT_REPORTS_DIR", str(reports))
    return journeys, runs, reports


def _run(runs: Path, name: str, *, journey: str = "supplier/capture", passed: bool = True, age_days: float = 0,
         summary: bool = True) -> Path:
    d = runs / name
    d.mkdir()
    traj = {"scenario_id": "demo_capture", "started_at": f"2026-12-0{len(list(runs.iterdir()))}T10:00:00",
            "overall_pass": passed, "terminal_bucket": "expected" if passed else "failure",
            "step_results": [{"step_id": "paste", "passed": passed, "runner_notes": {"llm": {"calls": 3}}}]}
    (d / "trajectory.json").write_text(json.dumps(traj))
    (d / "paste.response.json").write_text(json.dumps({"answer": "x" * 100}))
    if summary:
        (d / "run.json").write_text(json.dumps({"journey": journey, "scenario_id": "demo_capture",
                                                "started_at": traj["started_at"], "overall_pass": passed,
                                                "steps_run": 1, "steps_passed": int(passed), "llm_calls": 3}))
    t = time.time() - age_days * 86400
    for f in [d, *d.iterdir()]:
        os.utime(f, (t, t))
    return d


def test_journeys_are_grouped_by_use_case(dirs) -> None:
    d = jr.list_journeys()
    assert d["count"] == 2  # a YAML without steps is not a journey
    names = {u["name"]: [j["id"] for j in u["journeys"]] for u in d["use_cases"]}
    assert names == {"supplier": ["supplier/capture"], "general": ["loose"]}
    j = d["use_cases"][0]["journeys"][0]
    assert j["steps"] == 2 and j["maneuvers"] == {"chat": 1, "api": 1}
    assert j["title"] == "Supplier capture, part 1."


def test_a_journey_shows_each_step_with_its_note_and_checks(dirs) -> None:
    j = jr.get_journey("supplier/capture")
    assert j["about"].startswith("Supplier capture")
    paste, read = j["steps"]
    assert paste["note"] == "The spec, pasted in a new conversation."
    assert paste["what"] == "message: Here is our process" and paste["llm"] is True
    assert paste["checks"] == ["step_llm_calls_at_most:4"]
    assert read["what"] == "path: /api/things"
    assert jr.get_journey("../outside") is None


def test_runs_belong_to_their_journey_newest_first(dirs) -> None:
    _, runs, _ = dirs
    _run(runs, "capture-1", passed=False)
    _run(runs, "capture-2")
    _run(runs, "legacy", summary=False)  # no run.json: matched by the trajectory's scenario id
    j = jr.get_journey("supplier/capture")
    assert [r["run"] for r in j["runs"]] == ["legacy", "capture-2", "capture-1"]
    listed = jr.list_journeys()["use_cases"][0]["journeys"][0]
    assert listed["runs"] == 2 and listed["last_run"]["run"] == "capture-2"
    one = jr.get_run("capture-1")
    assert one["trajectory"]["step_results"][0]["step_id"] == "paste"
    assert {f["name"] for f in one["files"]} >= {"trajectory.json", "paste.response.json"}
    assert jr.get_run_file("capture-1", "paste.response.json") == {"answer": "x" * 100}


def test_nothing_is_read_outside_the_runs_directory(dirs) -> None:
    _, runs, _ = dirs
    _run(runs, "capture-1")
    assert jr.get_run("../runs") is None
    assert jr.get_run_file("capture-1", "../../journeys/supplier/capture.yaml") is None
    assert jr.get_run_file("capture-1", "/etc/passwd") is None


def test_cleanup_needs_a_rule_and_previews_by_default(dirs) -> None:
    _, runs, _ = dirs
    _run(runs, "capture-1")
    assert jr.cleanup()["ok"] is False
    preview = jr.cleanup(everything=True)
    assert preview["dry_run"] and preview["runs"] == 1 and preview["bytes"] > 0 and preview["freed"] == 0
    assert (runs / "capture-1").is_dir()


def test_cleanup_keeps_the_newest_runs_of_each_journey(dirs) -> None:
    _, runs, reports = dirs
    for i in range(4):
        _run(runs, f"capture-{i}", age_days=4 - i)
    _run(runs, "loose-0", journey="loose", age_days=10)
    for i in range(3):
        p = reports / f"glossary-2026120{i}T000000.json"
        p.write_text("{}")
        os.utime(p, (time.time() - (3 - i) * 86400,) * 2)
    out = jr.cleanup(keep_last=2, dry_run=False)
    assert sorted(p.name for p in runs.iterdir()) == ["capture-2", "capture-3", "loose-0"]
    assert sorted(p.name for p in reports.iterdir()) == ["glossary-20261201T000000.json", "glossary-20261202T000000.json"]
    assert out["runs"] == 2 and out["reports"] == 1 and out["freed"] > 0


def test_cleanup_by_age_and_without_reports(dirs) -> None:
    _, runs, reports = dirs
    _run(runs, "old", age_days=40)
    _run(runs, "new", age_days=1)
    (reports / "glossary-20261001T000000.json").write_text("{}")
    os.utime(reports / "glossary-20261001T000000.json", (time.time() - 50 * 86400,) * 2)
    jr.cleanup(older_than_days=30, include_reports=False, dry_run=False)
    assert [p.name for p in runs.iterdir()] == ["new"]
    assert len(list(reports.iterdir())) == 1


def test_storage_reports_what_each_directory_holds(dirs) -> None:
    _, runs, reports = dirs
    _run(runs, "capture-1")
    (reports / "glossary-20261201T000000.json").write_text("{}")
    s = jr.storage()
    assert s["journey_runs"]["count"] == 1 and s["journey_runs"]["bytes"] > 0
    assert s["content_reports"]["count"] == 1


def test_any_suite_is_listed_with_its_count_and_reburns(dirs) -> None:
    from conjecture_behaviour_runner.content_reports import list_reports

    _, _, reports = dirs
    (reports / "router_golden-1.json").write_text(json.dumps({
        "suite": "router_golden", "candidate": "haiku", "passed": 1, "total": 2, "cases": [{"id": "a"}, {"id": "b"}],
        "answers": [{"case": "a", "passed": True}, {"case": "b", "passed": False, "guards": ["owner_steal"]}],
        "reburned": {"owner_steal": ["b"]}}))
    it = list_reports()["items"][0]
    assert (it["suite"], it["candidate"], it["passed"], it["cases"], it["reburned"]) == (
        "router_golden", "haiku", 1, 2, ["owner_steal"])
