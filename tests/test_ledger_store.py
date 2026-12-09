"""Verdicts and operations live in the installation's database (docs/STORAGE.md, slice 2):
attributed, with the revision a verdict was made at, never written into the repository, and the
records kept as files before the database imported once."""
from __future__ import annotations

import json

from conjecture_behaviour_runner import ledger


def _repo(tmp_path, name="demo"):
    r = tmp_path / name
    r.mkdir()
    (r / "conjecture.yaml").write_text(f"project: {name}\nsystem: demo\n")
    return r, str(r / "conjecture.yaml")


def test_a_verdict_names_who_made_it_and_the_revision_and_writes_nothing_into_the_repository(tmp_path):
    repo, p = _repo(tmp_path)
    out = ledger.record_verdict("failure_mode", "owner_steal", "confirmed_weakness", note="seen in a run",
                                decided_by="ana", project=p)
    assert out["ok"] and out["store"] == "database"
    v = ledger.verdicts(project=p)[0]
    assert (v["subject_key"], v["decided_by"], v["note"]) == ("owner_steal", "ana", "seen in a run")
    assert set(v["revision"]) >= {"commit", "dirty", "digests"}
    ledger.record_operation("list_concepts", {"x": 1}, True, 12, door="cli", actor="claude", project=p)
    assert ledger.operations(project=p)[0]["actor"] == "claude"
    assert not (repo / ".conjecture").exists()


def test_the_newest_verdict_stands(tmp_path):
    _, p = _repo(tmp_path)
    ledger.record_verdict("finding", "f1", "inconclusive", project=p)
    ledger.record_verdict("finding", "f1", "false_positive", project=p)
    assert ledger.latest_verdicts("finding", project=p)["f1"]["disposition"] == "false_positive"


def test_projects_do_not_see_each_others_records(tmp_path):
    _, a = _repo(tmp_path, "a")
    _, b = _repo(tmp_path, "b")
    ledger.record_verdict("finding", "f1", "inconclusive", project=a)
    assert ledger.verdicts(project=b) == []


def test_records_kept_as_files_are_imported_once_and_the_files_kept(tmp_path):
    repo, p = _repo(tmp_path)
    d = repo / ".conjecture"
    d.mkdir()
    (d / "verdicts.jsonl").write_text(json.dumps({
        "subject_type": "failure_mode", "subject_key": "drop_pin", "disposition": "verified_mitigation",
        "note": "", "evidence": ["tests/t.py"], "decided_by": "person", "proposed_by": None,
        "at": "2026-12-01T10:00:00Z"}) + "\n")
    (d / "operations.jsonl").write_text("".join(json.dumps({
        "operation": "survey", "door": "mcp", "actor": None, "ok": True, "ms": 5 + i,
        "args_digest": "abc", "at": "2026-12-01T10:00:0%dZ" % i}) + "\n" for i in range(3)) + "not json\n")
    assert [v["subject_key"] for v in ledger.verdicts(project=p)] == ["drop_pin"]
    assert len(ledger.operations(project=p)) == 3
    again = ledger.import_files(repo.resolve())        # repeatable: nothing doubles
    assert again["imported"] == {"verdicts": 0, "operations": 0} and again["unreadable"] == ["operations.jsonl:4"]
    assert len(ledger.operations(project=p)) == 3 and (d / "verdicts.jsonl").is_file()
