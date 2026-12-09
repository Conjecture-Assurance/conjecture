"""A project's history exports to files and imports into another installation unchanged — across
SQLite and PostgreSQL, to a repository at another path; a changed file is refused."""
from __future__ import annotations

import json
import os

import pytest
from sqlalchemy import create_engine, text

from conjecture_behaviour_runner import agent_api, proposal_store
from conjecture_behaviour_runner.store import db as _db
from conjecture_behaviour_runner.store import portable

PG = os.environ.get("CONJECTURE_TEST_POSTGRES_URL", "")


def _repo(path, name="demo"):
    path.mkdir(parents=True)
    (path / "conjecture.yaml").write_text(f"project: {name}\nsystem: demo\n")
    return path


def _history(tmp_path, monkeypatch):
    monkeypatch.setenv("CONJECTURE_DATABASE_URL", f"sqlite:///{tmp_path / 'a.db'}")
    repo = _repo(tmp_path / "here" / "demo")
    p = str(repo / "conjecture.yaml")
    s = agent_api.call("open_change_set", {"title": "Two rules", "project": p})
    sid = s.get("id") or s.get("change_set", {}).get("id")
    first = agent_api.call("propose", {"kind": "guards", "payload": {"rule": "r1", "failure_modes": ["x"]},
                                       "rationale": "one", "evidence": ["conjecture.yaml"], "project": p,
                                       "change_set": sid})["id"]
    second = agent_api.call("propose", {"kind": "guards", "payload": {"rule": "r2", "failure_modes": ["x"]},
                                        "rationale": "two", "evidence": ["conjecture.yaml"], "project": p,
                                        "change_set": sid, "after": first})["id"]
    agent_api.decide_proposal(first, "accepted", note="fine", project=p, decided_by="person:ana")
    from conjecture_behaviour_runner import ledger
    ledger.record_verdict("failure_mode", "x", "confirmed_weakness", note="seen", decided_by="ana", project=p)
    from conjecture_behaviour_runner import run_records
    (tmp_path / "run.xml").write_text('<testsuites><testsuite name="p" timestamp="2026-12-01T10:00:00">'
                                      '<testcase classname="tests.test_a" name="t"/></testsuite></testsuites>')
    run_records.record("demo", tmp_path / "run.xml", mode="full", commit="abc")
    from types import SimpleNamespace

    from conjecture_behaviour_runner import campaigns as cp
    f = repo / "conjecture.yaml"
    assert cp.create(f, {"name": "Release"})["ok"] and cp.confirm_plan(f, "release", "ana")["ok"]
    proj = SimpleNamespace(root=repo, file=f, assessment={}, checks=[])
    assert cp.execute(f, "release", proj, {"project": "demo"}, lambda p: {"policy": {}, "checks": []})["ok"]
    proj.problems = []
    assert cp.accept_baseline(f, proj, "ana")["ok"]
    from conjecture_behaviour_runner import verification_requests as vr
    reg = {"project": "demo", "failure_modes": [{"key": "a", "applicability_state": "applicable"}]}
    assert vr.create(f, "release", proj, reg, lambda p: {"policy": {}, "checks": []}, kind="manual_inspection", by="ana")["ok"]
    return repo, first, second


def _shape(root):
    keep = ("id", "kind", "payload", "status", "rationale", "change_set", "after", "decided_by", "decided_at",
            "note", "proposed_at", "version", "history")
    return [{k: r.get(k) for k in keep} for r in proposal_store.items(root)]


def _targets(tmp_path):
    yield f"sqlite:///{tmp_path / 'b.db'}"
    if PG:
        with create_engine(PG).begin() as c:
            c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
        _db._ready.discard(PG)  # the schema is gone: migrate it again on next use
        yield PG


def test_a_history_moves_to_another_installation_unchanged(tmp_path, monkeypatch):
    repo, first, second = _history(tmp_path, monkeypatch)
    before = _shape(repo)
    assert before[0]["decided_by"] == "ana" and before[0]["note"] == "fine" and before[1]["after"] == first
    events_before = portable.counts(repo)["proposal_events"]
    assert events_before >= 3  # two proposed, one accepted
    out = tmp_path / "export"
    manifest = portable.export_project(repo, out)
    assert manifest["format"] == portable.FORMAT and manifest["project"]["slug"] == "demo"
    assert manifest["files"]["proposals.jsonl"]["records"] == 2
    assert {f.name for f in out.iterdir()} == {"manifest.json", "actors.jsonl", "change_sets.jsonl",
                                               "proposals.jsonl", "proposal_events.jsonl", "verdict_events.jsonl",
                                               "operation_events.jsonl", "test_runs.jsonl", "campaigns.jsonl",
                                               "campaign_executions.jsonl", "baseline_versions.jsonl",
                                               "verification_requests.jsonl", "governance_decisions.jsonl", "artifacts"}
    from conjecture_behaviour_runner import run_records
    runs_before = run_records.runs("demo")
    assert len(runs_before) == 1 and runs_before[0]["junit"]["path"] in manifest["artifacts"]
    from conjecture_behaviour_runner import campaigns as cp
    camps_before = cp.list_campaigns(repo / "conjecture.yaml")
    assert len(camps_before) == 1 and camps_before[0]["executions"] == 1
    from conjecture_behaviour_runner import ledger
    verdicts_before = ledger.verdicts(project=str(repo / "conjecture.yaml"))
    ops_before = ledger.operations(project=str(repo / "conjecture.yaml"))
    assert verdicts_before and ops_before  # the propose and decide calls were operations
    for i, url in enumerate(_targets(tmp_path)):
        monkeypatch.setenv("CONJECTURE_DATABASE_URL", url)
        monkeypatch.setenv("CONJECTURE_HOME", str(tmp_path / f"home{i}"))  # another installation's artifacts
        moved = _repo(tmp_path / f"elsewhere{i}" / "demo")   # the repository is at another path now
        r = portable.import_project(out, moved)
        assert r["counts"]["proposals"] == {"in_export": 2, "imported": 2, "already_present": 0}
        assert _shape(moved) == before, url
        again = portable.import_project(out, moved)        # repeatable: nothing doubles
        assert again["counts"]["proposals"]["imported"] == 0
        assert again["counts"]["proposal_events"]["imported"] == 0
        held = portable.counts(moved)
        assert {k: held[k] for k in ("proposals", "change_sets", "proposal_events")} == {
            "proposals": 2, "change_sets": 1, "proposal_events": events_before}
        mp = str(moved / "conjecture.yaml")
        assert ledger.verdicts(project=mp) == verdicts_before and ledger.operations(project=mp) == ops_before
        assert again["counts"]["verdict_events"]["imported"] == 0 and again["counts"]["operation_events"]["imported"] == 0
        assert run_records.runs("demo") == runs_before and again["counts"]["test_runs"]["imported"] == 0
        assert cp.list_campaigns(moved / "conjecture.yaml") == camps_before
        assert again["counts"]["campaign_executions"]["imported"] == 0
        from conjecture_behaviour_runner import verification_requests as vr
        assert held["baseline_versions"] == 1 and len(vr.requests(moved / "conjecture.yaml", "release")) == 1
        assert again["counts"]["baseline_versions"]["imported"] == 0 and again["counts"]["verification_requests"]["imported"] == 0
        from conjecture_behaviour_runner import artifacts
        assert artifacts.read(runs_before[0]["junit"]) == (tmp_path / "run.xml").read_bytes()


def test_a_file_changed_after_export_is_refused_and_nothing_is_written(tmp_path, monkeypatch):
    repo, *_ = _history(tmp_path, monkeypatch)
    out = tmp_path / "export"
    portable.export_project(repo, out)
    f = out / "proposals.jsonl"
    lines = f.read_text().splitlines()
    rec = json.loads(lines[0])
    rec["status"] = "applied"
    f.write_text("\n".join([json.dumps(rec, sort_keys=True)] + lines[1:]) + "\n")
    monkeypatch.setenv("CONJECTURE_DATABASE_URL", f"sqlite:///{tmp_path / 'b.db'}")
    moved = _repo(tmp_path / "elsewhere" / "demo")
    with pytest.raises(portable.ImportRefused, match="digest"):
        portable.import_project(out, moved)
    assert portable.counts(moved)["proposals"] == 0


def test_a_junit_changed_after_export_is_refused(tmp_path, monkeypatch):
    repo, *_ = _history(tmp_path, monkeypatch)
    out = tmp_path / "export"
    m = portable.export_project(repo, out)
    [rel] = m["artifacts"]
    (out / rel).write_text("<testsuites/>")
    monkeypatch.setenv("CONJECTURE_DATABASE_URL", f"sqlite:///{tmp_path / 'b.db'}")
    with pytest.raises(portable.ImportRefused, match="digest"):
        portable.import_project(out, _repo(tmp_path / "elsewhere" / "demo"))


def test_an_id_that_belongs_to_another_project_is_refused(tmp_path, monkeypatch):
    repo, *_ = _history(tmp_path, monkeypatch)
    out = tmp_path / "export"
    portable.export_project(repo, out)
    other = _repo(tmp_path / "other", name="other")      # same installation, a different project
    with pytest.raises(portable.ImportRefused, match="another project"):
        portable.import_project(out, other)


def test_export_refuses_a_directory_that_is_not_empty(tmp_path, monkeypatch):
    repo, *_ = _history(tmp_path, monkeypatch)
    (tmp_path / "busy").mkdir()
    (tmp_path / "busy" / "x").write_text("x")
    with pytest.raises(FileExistsError):
        portable.export_project(repo, tmp_path / "busy")


def test_the_cli_exports_and_imports(tmp_path, monkeypatch, capsys):
    from conjecture_behaviour_runner.cli import main

    repo, *_ = _history(tmp_path, monkeypatch)
    assert main(["store", "export", str(tmp_path / "exp"), "--project", str(repo / "conjecture.yaml")]) == 0
    monkeypatch.setenv("CONJECTURE_DATABASE_URL", f"sqlite:///{tmp_path / 'b.db'}")
    moved = _repo(tmp_path / "elsewhere" / "demo")
    assert main(["store", "import", str(tmp_path / "exp"), "--project", str(moved / "conjecture.yaml")]) == 0
    capsys.readouterr()
    assert main(["store", "status", "--project", str(moved / "conjecture.yaml")]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["project"]["records"]["proposals"] == 2 and out["project"]["root"] == str(moved.resolve())
    assert main(["store", "import", str(tmp_path / "nowhere"), "--project", str(moved / "conjecture.yaml")]) == 2


def test_the_export_wins_over_older_proposal_files_in_the_target_repository(tmp_path, monkeypatch):
    repo, first, _ = _history(tmp_path, monkeypatch)
    out = tmp_path / "export"
    portable.export_project(repo, out)
    monkeypatch.setenv("CONJECTURE_DATABASE_URL", f"sqlite:///{tmp_path / 'b.db'}")
    moved = _repo(tmp_path / "elsewhere" / "demo")
    # The repository still carries the proposal as a file, written before it was decided.
    d = moved / ".conjecture" / "proposals"
    d.mkdir(parents=True)
    rec = json.loads((out / "proposals.jsonl").read_text().splitlines()[0])
    assert rec["id"] == first
    (d / f"{first}.json").write_text(json.dumps({"id": first, "kind": rec["kind"], "payload": rec["payload"],
                                                 "rationale": rec["rationale"], "evidence": rec["evidence"],
                                                 "proposed_by": "agent", "proposed_at": "2026-12-01T00:00:00Z",
                                                 "status": "proposed"}))
    portable.import_project(out, moved)
    got = proposal_store.get(moved, first)
    assert got["status"] == "accepted" and got["decided_by"] == "ana"


def test_store_migrate_imports_every_record_type_still_kept_as_files(tmp_path, monkeypatch, capsys):
    from conjecture_behaviour_runner.cli import main
    monkeypatch.setenv("CONJECTURE_DATABASE_URL", f"sqlite:///{tmp_path / 'a.db'}")
    repo = _repo(tmp_path / "here" / "demo")
    d = repo / ".conjecture"
    d.mkdir()
    (d / "verdicts.jsonl").write_text(json.dumps({"subject_type": "failure_mode", "subject_key": "x",
                                                  "disposition": "confirmed_weakness", "decided_by": "ana",
                                                  "at": "2026-11-01T00:00:00+00:00"}) + "\n")
    assert main(["store", "migrate", "--project", str(repo / "conjecture.yaml")]) == 0
    out = json.loads(capsys.readouterr().out)
    assert set(out["from_files"]) >= {"proposals", "verdicts_and_operations", "known_projects", "test_runs"}
    assert out["now_in_database"]["verdict_events"] == 1
