"""Engineering-process rules measured from version history: three strikes and the two-attempt pause."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from conjecture_behaviour_runner import process_measures as pm


def _git(repo: Path, *args: str, date: str = "2026-11-01T10:00:00") -> None:
    env = {"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@x",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@x", "PATH": "/usr/bin:/bin"}
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)


def _commit(repo: Path, path: str, subject: str, day: int, body: str = "") -> None:
    f = repo / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(f.read_text() + subject + "\n" if f.exists() else subject + "\n")
    _git(repo, "add", "-A")
    msg = ["-m", subject] + (["-m", body] if body else [])
    _git(repo, "commit", "-q", *msg, date=f"2026-11-{day:02d}T10:00:00")


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    if subprocess.run(["git", "--version"], capture_output=True).returncode != 0:
        pytest.skip("git is not installed")
    _git(tmp_path, "init", "-q")
    return tmp_path


def _measure(repo: Path, **kw):
    commits = pm.read_history(str(repo), since_days=3650)
    return commits, pm.fix_loops(commits, **kw)


def test_a_fourth_fix_with_no_contract_is_a_breach(repo: Path) -> None:
    for d in (1, 2, 3, 4):
        _commit(repo, "svc/router.py", f"fix(router): attempt {d}", d)
    _, loops = _measure(repo)
    assert [(r["area"], r["state"], r["most"]) for r in loops] == [("svc/router.py", "breach", 4)]


def test_the_third_fix_is_the_limit_not_a_breach(repo: Path) -> None:
    for d in (1, 2, 3):
        _commit(repo, "svc/router.py", f"fix(router): attempt {d}", d)
    _, loops = _measure(repo)
    assert loops[0]["state"] == "at_limit"


def test_a_contract_added_with_the_area_seals_the_loop(repo: Path) -> None:
    for d in (1, 2, 3):
        _commit(repo, "svc/router.py", f"fix(router): attempt {d}", d)
    (repo / "svc").joinpath("router_contract.py").write_text("X = 1\n")
    _commit(repo, "svc/router.py", "feat(router): the contract", 4)
    _commit(repo, "svc/router.py", "fix(router): after the contract", 5)
    _, loops = _measure(repo)
    assert all(r["state"] != "breach" for r in loops)


def test_a_test_added_with_each_fix_does_not_seal(repo: Path) -> None:
    for d in (1, 2, 3, 4):
        (repo / "tests").mkdir(exist_ok=True)
        (repo / "tests" / f"test_attempt_{d}.py").write_text("def test_x(): pass\n")
        _commit(repo, "svc/router.py", f"fix(router): attempt {d}", d)
    _, loops = _measure(repo)
    assert loops[0]["state"] == "breach"


def test_fixes_outside_the_window_do_not_chain(repo: Path) -> None:
    for d in (1, 10, 20, 29):
        _commit(repo, "svc/router.py", f"fix: attempt {d}", d)
    _, loops = _measure(repo, window_days=7)
    assert loops == []


def test_only_fix_commits_count_and_documents_are_not_areas(repo: Path) -> None:
    for d in (1, 2, 3, 4):
        _commit(repo, "svc/router.py", f"feat: step {d}", d)
        _commit(repo, "docs/notes.md", f"fix: wording {d}", d)
    _, loops = _measure(repo)
    assert loops == []


def test_a_symptom_fixed_twice_with_no_record_between_is_unpaused(repo: Path) -> None:
    _commit(repo, "svc/a.py", "fix: first", 1, body="symptom S-1234")
    _commit(repo, "svc/b.py", "fix: second", 2, body="symptom S-1234")
    commits = pm.read_history(str(repo), since_days=3650)
    reps = pm.repeated_symptoms(commits, symptom_pattern=r"S-\d{4}", record_paths=["records/"])
    assert [(r["symptom"], r["paused"]) for r in reps] == [("S-1234", False)]


def test_a_record_written_between_the_fixes_is_the_pause(repo: Path) -> None:
    _commit(repo, "svc/a.py", "fix: first", 1, body="symptom S-1234")
    _commit(repo, "records/S-1234.md", "docs: symptom ledger", 2)
    _commit(repo, "svc/b.py", "fix: second", 3, body="symptom S-1234")
    commits = pm.read_history(str(repo), since_days=3650)
    reps = pm.repeated_symptoms(commits, symptom_pattern=r"S-\d{4}", record_paths=["records/"])
    assert reps[0]["paused"] is True


def test_a_record_inside_the_second_fix_is_not_a_pause(repo: Path) -> None:
    _commit(repo, "svc/a.py", "fix: first", 1, body="symptom S-1234")
    (repo / "records").mkdir()
    (repo / "records" / "S-1234.md").write_text("ledger\n")
    _commit(repo, "svc/b.py", "fix: second", 3, body="symptom S-1234")
    commits = pm.read_history(str(repo), since_days=3650)
    reps = pm.repeated_symptoms(commits, symptom_pattern=r"S-\d{4}", record_paths=["records/"])
    assert reps[0]["paused"] is False


def test_a_filed_report_is_the_latest_one_read(repo: Path, tmp_path: Path) -> None:
    out = tmp_path / "reports"
    pm.write_report({"fix_loop_breaches": 1}, str(out))
    got = pm.latest_report(out)
    assert got["fix_loop_breaches"] == 1 and got["file"].startswith(pm.REPORT_PREFIX)
    assert pm.latest_report(tmp_path / "missing") is None


def _project(tmp_path: Path, rule_extra: str, profile: str = "") -> dict:
    from conjecture_behaviour_runner.registry import load_project

    (tmp_path / "rules.yaml").write_text(
        "rules:\n  - id: three_strike_stop\n    principle: Stop after the third fix.\n    section: remediation\n" + rule_extra,
        encoding="utf-8")
    (tmp_path / "conjecture.yaml").write_text(
        "project: acme\nsystem: coder\nengineering_context:\n  - {path: rules.yaml, kind: constitution}\n" + profile,
        encoding="utf-8")
    return load_project(tmp_path / "conjecture.yaml")


def test_a_rule_measured_from_history_is_measured_not_documented(tmp_path: Path) -> None:
    proj = _project(tmp_path, "    measured_by: [fix_loops]\n")
    rule = next(r for r in proj.rules if r["key"] == "three_strike_stop")
    assert rule["status"] == "measured" and rule["measured_by"] == ["fix_loops"]


def test_an_unknown_measurement_is_named(tmp_path: Path) -> None:
    proj = _project(tmp_path, "    measured_by: [vibes]\n")
    assert any("measured_by 'vibes'" in p for p in proj.problems)


def test_a_boundary_points_at_an_entry_and_an_unknown_one_is_named(tmp_path: Path) -> None:
    proj = _project(tmp_path, "", "profile:\n  boundaries:\n    - {entry: three_strike_stop}\n    - {entry: nowhere}\n    - A sentence\n")
    probs = [p for p in proj.problems if p.startswith("profile.boundaries")]
    assert probs == ["profile.boundaries: item 1 names 'nowhere', which is no entry or rule of this project"]
