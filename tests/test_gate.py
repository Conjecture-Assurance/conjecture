"""The release gate (spec §38): exact binding, one status per check, and decisions whose exit codes
separate "refuted" (1) from "not known" (3) and from "could not judge" (4)."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from conjecture_behaviour_runner import evidence as ev
from conjecture_behaviour_runner import gate

SHA = "a" * 40
OTHER = "b" * 40
NOW = dt.datetime(2026, 12, 4, 12, 0, tzinfo=dt.timezone.utc)
RULES = {"commit": "same", "max_age": ev.parse_age("1d"), "accept_inferred": False, "accept_asserted": True}


def _junit(path: Path, cases: list[tuple[str, str, str]], ts: str = "2026-12-04T11:00:00+00:00") -> Path:
    body = []
    for cls, name, outcome in cases:
        inner = {"failed": "<failure message='x'/>", "errored": "<error message='x'/>", "skipped": "<skipped/>",
                 "flaky": "<rerunFailure message='x'/>"}.get(outcome, "")
        body.append(f'<testcase classname="{cls}" name="{name}">{inner}</testcase>')
    path.write_text(f'<testsuites><testsuite name="t" timestamp="{ts}">{"".join(body)}</testsuite></testsuites>')
    return path


def _project(tmp: Path, *, enforcement: str = "required") -> str:
    (tmp / "pkg").mkdir()
    (tmp / "pkg" / "test_x.py").write_text("")
    (tmp / "pkg" / "test_y.py").write_text("")
    (tmp / "reg.yaml").write_text("entries:\n  - id: pin_drop\n    name: Pin drop\n    verified_by: [pkg/test_y.py]\n"
                                  "  - id: folder_only\n    name: Folder only\n    verified_by: [pkg]\n")
    (tmp / "rules.yaml").write_text(f"rules:\n  - id: keep_pins\n    principle: Pins survive.\n    enforcement: {enforcement}\n"
                                    "    enforced_by: [pkg/test_x.py]\n    guards: [pin_drop]\n")
    (tmp / "release.yaml").write_text("version: 1\ngates:\n  merge: {}\n  soft: {enforcement: advisory}\n")
    (tmp / "conjecture.yaml").write_text("project: demo\nregistries: [reg.yaml]\nrelease: release.yaml\n"
                                         "engineering_context:\n  - {path: rules.yaml, kind: constitution}\n")
    return str(tmp / "conjecture.yaml")


def _judge(check, sources, **kw):
    return ev.judge(check, sources, commit=kw.pop("commit", SHA), now=kw.pop("now", NOW), rules={**RULES, **kw},
                    root=Path("."))


def test_binding_is_exact_never_by_substring(tmp_path):
    src = ev.read_junit(_junit(tmp_path / "j.xml", [("pkg.test_x_more.C", "t", "failed"), ("pkg.test_x.C", "t", "passed")]),
                        commit=SHA)
    assert _judge("pkg/test_x.py", [src])["status"] == "passed"           # test_x_more's failure is not test_x's
    assert _judge("pkg/test_x_more.py", [src])["status"] == "failed"
    assert _judge("pkg/test_x.py::C::t", [src])["status"] == "passed"
    assert _judge("pkg/test_z.py", [src])["status"] == "missing"
    assert _judge("pkg", [src])["status"] == "missing"                     # a folder no case names stays missing


def test_each_status_is_distinct(tmp_path):
    j = _junit(tmp_path / "j.xml", [("pkg.test_x.C", "t", "passed")])
    assert _judge("pkg/test_x.py", [ev.read_junit(j, commit=OTHER, commit_label="explicit")])["status"] == "other_commit"
    assert _judge("pkg/test_x.py", [ev.read_junit(j, commit=SHA)], now=NOW + dt.timedelta(days=3))["status"] == "stale"
    no_time = _junit(tmp_path / "n.xml", [("pkg.test_x.C", "t", "passed")], ts="")
    assert _judge("pkg/test_x.py", [ev.read_junit(no_time, commit=SHA)])["status"] == "stale"  # no stated time is never "now"
    skipped = ev.read_junit(_junit(tmp_path / "s.xml", [("pkg.test_x.C", "t", "skipped")]), commit=SHA)
    assert _judge("pkg/test_x.py", [skipped])["status"] == "missing"
    flaky = ev.read_junit(_junit(tmp_path / "f.xml", [("pkg.test_x.C", "t", "flaky")]), commit=SHA)
    r = _judge("pkg/test_x.py", [flaky])
    assert r["status"] == "failed" and r["flaky"] is True                 # a retry never overturns a failure


def test_a_run_that_lists_only_failures_gives_inferred_never_passed(tmp_path):
    rec = tmp_path / "full.json"
    rec.write_text(json.dumps({"mode": "full", "ran_at": "2026-12-04T10:00:00Z", "commit": SHA[:9], "tests_run": 10,
                               "complete": True, "failed": [], "errored": ["unittest.loader._FailedTest.pkg.test_y"]}))
    src = ev.read_run_record(rec)
    assert _judge("pkg/test_x.py", [src])["status"] == "inferred"
    assert _judge("pkg/test_x.py", [src], accept_inferred=True)["status"] == "passed"
    assert _judge("pkg/test_y.py", [src])["status"] == "failed"            # an import failure is an error on its module
    assert _judge("pkg", [src])["status"] == "missing"


def test_decisions_and_exit_codes(tmp_path):
    p = _project(tmp_path)
    ok = _junit(tmp_path / "ok.xml", [("pkg.test_x.C", "t", "passed"), ("pkg.test_y.C", "t", "passed")])
    bad = _junit(tmp_path / "bad.xml", [("pkg.test_x.C", "t", "failed")])
    met = gate.evaluate("merge", evidence=[str(ok)], commit=SHA, now=NOW, project=p)
    assert (met["decision"], met["exit_code"]) == ("MET", 0)  # folder_only is an unlinked mode: it informs, never warns
    refuted = gate.evaluate("merge", evidence=[str(bad)], commit=SHA, now=NOW, project=p)
    assert (refuted["decision"], refuted["exit_code"]) == ("NOT_MET", 1)
    unknown = gate.evaluate("merge", evidence=[], commit=SHA, now=NOW, project=p)
    assert (unknown["decision"], unknown["exit_code"]) == ("INSUFFICIENT", 3)
    soft = gate.evaluate("soft", evidence=[str(bad)], commit=SHA, now=NOW, project=p)
    assert (soft["decision"], soft["exit_code"], soft["advisory"]) == ("NOT_MET", 0, True)  # the word stays honest
    rule = next(s for s in refuted["subjects"] if s["key"] == "keep_pins")
    assert rule["why"] and rule["requirements"][0]["needs"]


def test_what_cannot_be_trusted_is_undecidable_never_refuted(tmp_path, monkeypatch):
    p = _project(tmp_path)
    assert gate.evaluate("nope", commit=SHA, project=p)["exit_code"] == 4
    assert gate.evaluate("merge", evidence=[str(tmp_path / "none*.xml")], commit=SHA, project=p)["exit_code"] == 4
    evil = tmp_path / "evil.xml"
    evil.write_text('<!DOCTYPE x [<!ENTITY a "b">]><testsuite/>')
    assert gate.evaluate("merge", evidence=[str(evil)], commit=SHA, project=p)["exit_code"] == 4
    (tmp_path / "release.yaml").write_text("version: 1\ngates:\n  merge: {evidence: {commit: sometimes}}\n")
    assert gate.evaluate("merge", commit=SHA, project=p)["exit_code"] == 4
    (tmp_path / "release.yaml").write_text("version: 1\ngates:\n  merge: {}\n")
    monkeypatch.setattr(gate, "_subjects", lambda *a, **k: 1 / 0)
    crashed = gate.evaluate("merge", commit=SHA, project=p)
    assert crashed["exit_code"] == 4 and "internal error" in crashed["error"]


def test_requirements_tell_the_pipeline_what_to_produce(tmp_path):
    p = _project(tmp_path)
    out = gate.requirements("merge", project=p)
    assert [c["check"] for c in out["checks"]] == ["pkg/test_x.py", "pkg/test_y.py"]  # required rule + the mode it guards
    assert "markdown" not in out and gate.markdown(gate.evaluate("merge", commit=SHA, now=NOW, project=p)).startswith("## ")


def test_the_ladder_uses_the_same_binder(tmp_path, monkeypatch):
    from conjecture_behaviour_runner.coverage import ladder
    monkeypatch.delenv("CONJECTURE_DATABASE_URL", raising=False)
    p = _project(tmp_path)
    runs = tmp_path / "runs"
    runs.mkdir()
    old = {"mode": "full", "ran_at": "2026-12-01T00:00:00Z", "commit": SHA[:9], "tests_run": 5, "complete": True,
           "failed": [], "errored": []}
    new = {**old, "ran_at": "2026-12-03T00:00:00Z", "failed": ["pkg.test_y.C.t"]}
    (runs / "b-new.json").write_text(json.dumps(new))
    (runs / "a-old.json").write_text(json.dumps(old))   # written last: newest by file time, oldest by run time
    monkeypatch.setenv("CONJECTURE_REGRESSION_RUNS_DIR", str(runs))
    out = ladder(p)
    by = {i["key"]: i for i in out["items"]}
    assert out["evidence_run"]["ran_at"].startswith("2026-12-03")        # by when it ran, not file time
    assert by["pin_drop"]["rung"] == "failing"
    assert by["folder_only"]["check_status"] == {"pkg": "missing"} and not by["folder_only"]["evidenced"]
