"""A project the console assures hands over its own test runs, and its campaigns are kept by the
console, not written into the project's tree.

The run is recorded from its JUnit with every outcome, module by module, so a check bound to a test
is judged on that test's own outcome: passed, failed, skipped or not in the run."""
from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from conjecture_behaviour_runner import campaigns as cp
from conjecture_behaviour_runner import run_records
from conjecture_behaviour_runner.assessment import assess_project
from conjecture_behaviour_runner.evidence import read_junit, run_record_from_junit
from conjecture_behaviour_runner.registry import load_project

JUNIT = """<?xml version="1.0"?>
<testsuites><testsuite name="pytest" timestamp="{now}">
 <testcase classname="tests.test_good" name="test_a"/>
 <testcase classname="tests.test_good.TestThing" name="test_b"/>
 <testcase classname="tests.test_bad" name="test_c"><failure message="no"/></testcase>
 <testcase classname="tests.test_skip" name="test_d"><skipped/></testcase>
</testsuite></testsuites>
""".replace("{now}", time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()))  # a fresh run: freshness is not under test here


@pytest.fixture
def state(tmp_path: Path, monkeypatch) -> Path:
    """A console state folder (the home project's .conjecture) and another project it knows."""
    home = tmp_path / "home"
    (home / ".conjecture").mkdir(parents=True)
    (home / ".conjecture" / "conjecture.yaml").write_text("project: home\nsystem: Home\n", encoding="utf-8")
    monkeypatch.setenv("CONJECTURE_PROJECT", str(home / ".conjecture" / "conjecture.yaml"))
    other = tmp_path / "other"
    (other / "tests").mkdir(parents=True)
    for m in ("test_good", "test_bad", "test_skip", "test_absent"):
        (other / "tests" / f"{m}.py").write_text("", encoding="utf-8")
    (other / "conjecture.yaml").write_text(
        "project: other\nsystem: Other\nchecks:\n"
        "  - {id: good, name: Good, lens: reliability, test: tests/test_good.py}\n"
        "  - {id: bad, name: Bad, lens: reliability, test: tests/test_bad.py}\n"
        "  - {id: skip, name: Skip, lens: reliability, test: tests/test_skip.py}\n"
        "  - {id: absent, name: Absent, lens: reliability, test: tests/test_absent.py}\n", encoding="utf-8")
    (tmp_path / "run.xml").write_text(JUNIT, encoding="utf-8")
    return tmp_path


def test_a_junit_run_names_every_outcome_by_module(tmp_path):
    (tmp_path / "r.xml").write_text(JUNIT, encoding="utf-8")
    rec = run_record_from_junit(read_junit(tmp_path / "r.xml", commit="abc"), mode="full")
    assert rec["outcomes"]["tests.test_good"] == {"passed": 2, "failed": 0, "errors": 0, "skipped": 0}
    assert rec["failed"] == ["tests.test_bad"] and rec["skipped"] == ["tests.test_skip"]
    assert rec["passed"] == ["tests.test_good"] and rec["commit"] == "abc" and rec["tests_run"] == 4
    with pytest.raises(ValueError):
        run_record_from_junit(read_junit(tmp_path / "r.xml"), mode="partial")


def test_each_check_is_judged_on_its_own_tests_outcome(state):
    name, rec = run_records.record("other", state / "run.xml", mode="full", commit="abc123")
    assert not any((state / "other").rglob("*.json")), "nothing is written into the assured project"
    assert not (state / "home" / ".conjecture" / "projects" / "other" / "test-runs").exists()
    [held] = run_records.runs("other")
    assert held["file"] == name and held["commit"] == "abc123"
    from conjecture_behaviour_runner import artifacts
    assert artifacts.read(held["junit"]) == (state / "run.xml").read_bytes()
    a = assess_project(load_project(state / "other" / "conjecture.yaml"), home=False)
    st = {c["id"]: c["state"] for c in a["checks"]}
    assert st == {"good": "passing", "bad": "failing", "skip": "insufficient", "absent": "insufficient"}


def test_without_a_recorded_full_run_the_tests_read_as_not_run(state):
    run_records.record("other", state / "run.xml", mode="scoped", commit="abc123")
    a = assess_project(load_project(state / "other" / "conjecture.yaml"), home=False)
    assert {c["state"] for c in a["checks"]} == {"not_run"}


def test_a_run_record_needs_a_project_name(state):
    with pytest.raises(ValueError):
        run_records.record("../escape", state / "run.xml", mode="full", commit="x")


def test_the_consoles_own_project_is_not_recorded_here(state):
    with pytest.raises(ValueError, match="own project"):
        run_records.record("home", state / "run.xml", mode="full", commit="x")


def test_another_projects_campaigns_are_kept_by_the_console(state):
    r = cp.create("other", {"name": "Release"})
    assert r["ok"] and [c["id"] for c in cp.list_campaigns("other")] == ["release"]
    assert not (state / "other" / "campaigns").exists(), "nothing is written into the assured project"
    assert not (run_records.records_dir("other") / "campaigns").exists(), "nor into the console's folder"
    assert cp.list_campaigns("nobody") == []


def test_the_cli_records_a_run(state, capsys):
    from conjecture_behaviour_runner.cli import main
    assert main(["evidence", "record", "--project", "other", "--junit", str(state / "run.xml"),
                 "--mode", "full", "--commit", "abc123"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["tests_run"] == 4 and out["failures"] == 1 and out["commit"] == "abc123"


def _know(state, **projects) -> None:
    (state / "home" / ".conjecture" / "projects.json").write_text(json.dumps(projects), encoding="utf-8")


def test_an_unknown_project_is_never_given_the_home_projects_campaigns(state, monkeypatch):
    from conjecture_behaviour_runner.ui_server import _campaign_target
    monkeypatch.delenv("CONJECTURE_DATABASE_URL", raising=False)
    _know(state, other=str(state / "other" / "conjecture.yaml"), gone=str(state / "gone" / "conjecture.yaml"))
    assert _campaign_target("nobody") == (None, None, False)
    assert _campaign_target("gone") == (None, None, False)     # registered, but its project file was deleted
    proj, store, home = _campaign_target("other")
    assert proj.project == "other" and store == "other" and home is False
    proj, _, home = _campaign_target("")
    assert proj.project == "home" and home is True


def test_only_projects_whose_file_can_be_read_are_offered(state, monkeypatch):
    from conjecture_behaviour_runner.registry_api import _registry
    monkeypatch.delenv("CONJECTURE_DATABASE_URL", raising=False)
    _know(state, other=str(state / "other" / "conjecture.yaml"), gone=str(state / "gone" / "conjecture.yaml"))
    assert _registry()["projects"] == ["home", "other"]


def test_runs_recorded_as_files_are_imported_once_and_the_files_kept(state):
    d = state / "home" / ".conjecture" / "projects" / "other" / "test-runs"
    d.mkdir(parents=True)
    rec = run_record_from_junit(read_junit(state / "run.xml", commit="old1"), mode="full")
    (d / "full-20261101T0000.json").write_text(json.dumps({**rec, "project": "other"}), encoding="utf-8")
    (d / "broken.json").write_text("{", encoding="utf-8")
    first = run_records.runs("other")
    assert [r["file"] for r in first] == ["full-20261101T0000"] and first[0]["junit"] is None
    assert run_records.import_files("other")["imported"] == 0, "repeatable"
    assert (d / "full-20261101T0000.json").is_file(), "the files are kept"
    run_records.record("other", state / "run.xml", mode="full", commit="new1")
    assert {r["commit"] for r in run_records.runs("other")} == {"old1", "new1"}


def test_the_same_junit_is_stored_once(state):
    from conjecture_behaviour_runner import artifacts
    a = artifacts.put(state / "run.xml", "junit")
    b = artifacts.put(state / "run.xml", "junit")
    assert a == b and a["path"].startswith("artifacts/junit/")
    with pytest.raises(ValueError):
        artifacts.read({"path": "../etc/passwd", "sha256": a["sha256"]})
