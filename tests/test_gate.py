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


# ── review findings, 12-04: each is a wrong pass or a wrong exit code the first version allowed ──────

def _git(tmp: Path, *args: str) -> str:
    import subprocess
    return subprocess.run(["git", *args], cwd=tmp, check=True, capture_output=True, text=True).stdout.strip()


def test_a_failure_at_the_judged_commit_stands_whatever_else_passed(tmp_path):
    p = _project(tmp_path)
    (tmp_path / "release.yaml").write_text("version: 1\ngates:\n  deploy: {evidence: {commit: ancestor, max_age: 36h}}\n")
    for k in ("init", "-q"), ("config", "user.email", "t@t"), ("config", "user.name", "t"):
        _git(tmp_path, *k)
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "one")
    parent = _git(tmp_path, "rev-parse", "HEAD")
    (tmp_path / "pkg" / "test_x.py").write_text("# changed\n")
    _git(tmp_path, "commit", "-qam", "two")
    head = _git(tmp_path, "rev-parse", "HEAD")
    cases = [("pkg.test_x.C", "t", "failed"), ("pkg.test_y.C", "t", "failed")]
    here = _junit(tmp_path / "here.xml", cases, ts="2026-12-04T10:00:00+00:00")
    older = _junit(tmp_path / "older.xml", [(c, n, "passed") for c, n, _ in cases], ts="2026-12-04T11:00:00+00:00")
    # the ancestor's pass ran later, but a run of older code never overturns what was seen at the judged commit
    r = gate.evaluate("deploy", evidence=[f"{here}@{head}", f"{older}@{parent}"], commit=head, now=NOW, project=p)
    assert (r["decision"], r["exit_code"]) == ("NOT_MET", 1)
    # with nothing at the judged commit, the nearest ancestor decides by ancestry, not by which run is newer
    grand_ok = _junit(tmp_path / "g.xml", [(c, n, "passed") for c, n, _ in cases], ts="2026-12-04T11:30:00+00:00")
    _git(tmp_path, "commit", "-q", "--allow-empty", "-m", "three")
    tip = _git(tmp_path, "rev-parse", "HEAD")
    r = gate.evaluate("deploy", evidence=[f"{here}@{head}", f"{grand_ok}@{parent}"], commit=tip, now=NOW, project=p)
    assert (r["decision"], r["exit_code"]) == ("NOT_MET", 1)
    # the same failure is not overturned by being incomplete or old either, at the judged commit
    rec = tmp_path / "partial.json"
    rec.write_text(json.dumps({"mode": "full", "ran_at": "2026-11-01T00:00:00Z", "commit": SHA, "tests_run": 3,
                               "complete": False, "failed": ["pkg.test_x.C.t"], "errored": []}))
    retry = _junit(tmp_path / "retry.xml", [("pkg.test_x.C", "t", "passed")])
    assert _judge("pkg/test_x.py", [ev.read_run_record(rec), ev.read_junit(retry, commit=SHA)])["status"] == "failed"


def test_a_recursive_glob_reads_every_report(tmp_path):
    p = _project(tmp_path)
    (tmp_path / "reports" / "unit").mkdir(parents=True)
    (tmp_path / "reports" / "it" / "deep").mkdir(parents=True)
    _junit(tmp_path / "reports" / "unit" / "ok.xml", [("pkg.test_x.C", "t", "passed"), ("pkg.test_y.C", "t", "passed")])
    _junit(tmp_path / "reports" / "it" / "deep" / "bad.xml", [("pkg.test_x.C", "t", "failed")])
    r = gate.evaluate("merge", evidence=[str(tmp_path / "reports" / "**" / "*.xml")], commit=SHA, now=NOW, project=p)
    assert (r["decision"], r["exit_code"], len(r["evidence"])) == ("NOT_MET", 1, 2)


def test_a_project_that_does_not_load_cleanly_is_undecidable(tmp_path):
    p = _project(tmp_path)
    ok = str(_junit(tmp_path / "ok.xml", [("pkg.test_x.C", "t", "passed"), ("pkg.test_y.C", "t", "passed")]))
    (tmp_path / "conjecture.yaml").write_text("project: demo\nregistries: [reg.yaml]\nrelease: release.yaml\n"
                                              "engineering_context:\n  - {path: rulez.yaml, kind: constitution}\n")
    r = gate.evaluate("merge", evidence=[ok], commit=SHA, now=NOW, project=p)
    assert r["exit_code"] == 4 and "rulez.yaml" in r["error"]       # not MET on a constitution it never read
    assert gate.requirements("merge", project=p)["ok"] is False
    (tmp_path / "conjecture.yaml").write_text("project: demo\nregistries: [reg.yaml]\nrelease: release.yaml\n"
                                              "engineering_context:\n  - {path: rules.yaml, kind: constitution}\n")
    (tmp_path / "rules.yaml").write_text("rules:\n  - id: Keep-Pins\n    principle: Pins survive.\n    enforcement: required\n")
    assert gate.evaluate("merge", evidence=[ok], commit=SHA, now=NOW, project=p)["exit_code"] == 4  # a dropped rule
    assert gate.evaluate("merge", commit=SHA, project=str(tmp_path / "nope.yaml"))["exit_code"] == 4
    # a check that does not exist is reported as missing evidence, not as an untrustworthy project
    (tmp_path / "rules.yaml").write_text("rules:\n  - id: keep_pins\n    principle: Pins survive.\n    enforcement: required\n"
                                         "    enforced_by: [pkg/test_gone.py]\n")
    r = gate.evaluate("merge", evidence=[ok], commit=SHA, now=NOW, project=p)
    assert (r["decision"], r["exit_code"]) == ("INSUFFICIENT", 3)


def test_criteria_values_are_typed(tmp_path):
    p = _project(tmp_path)
    for body in ("version: 1\ngates:\n  merge: {evidence: {accept_inferred: 'false'}}\n",
                 "version: 1\ngates:\n  merge: {evidence: {max_age: 0}}\n",
                 "version: 1\ngates:\n  merge: {evidence: {max_age: 0d}}\n",
                 "version: 7\ngates:\n  merge: {}\n"):
        (tmp_path / "release.yaml").write_text(body)
        assert gate.evaluate("merge", commit=SHA, project=p)["exit_code"] == 4, body


def _record(tmp: Path, **kw) -> Path:
    rec = tmp / "run.json"
    rec.write_text(json.dumps({"mode": "full", "ran_at": "2026-12-04T10:00:00Z", "commit": SHA, "tests_run": 10,
                               "complete": True, "failed": [], "errored": [], **kw}))
    return rec


def test_a_run_record_must_attribute_its_failures_before_anything_is_inferred(tmp_path):
    p = _project(tmp_path)
    for bad in ({"failed": [{"id": "pkg.test_y.C.t"}]}, {"failed": "pkg.test_x.C.t"}):
        assert gate.evaluate("merge", run_records=[str(_record(tmp_path, **bad))], commit=SHA, now=NOW,
                             project=p)["exit_code"] == 4
    lenient = dict(accept_inferred=True)
    # an error the run cannot place (unittest's "setUpClass" with its holder cut off) could be in any module
    assert _judge("pkg/test_x.py", [ev.read_run_record(_record(tmp_path, errored=["setUpClass"]))],
                  **lenient)["status"] == "incomplete"
    assert _judge("pkg/test_x.py", [ev.read_run_record(_record(tmp_path, failures=3))], **lenient)["status"] == "incomplete"
    # the holder named in full binds to its module; an import failure of a package errors everything under it
    held = ev.read_run_record(_record(tmp_path, errored=["setUpClass (pkg.test_x.TestB)"]))
    assert _judge("pkg/test_x.py", [held], **lenient)["status"] == "failed"
    assert _judge("pkg/test_y.py", [held], **lenient)["status"] == "passed"
    pkg = ev.read_run_record(_record(tmp_path, errored=["unittest.loader._FailedTest.pkg"]))
    assert _judge("pkg/test_x.py", [pkg], **lenient)["status"] == "failed"
    assert _judge("pk/test_x.py", [pkg], **lenient)["status"] == "passed"   # dotted boundaries: pk is not pkg


def test_a_node_binds_exactly_by_the_reports_file_attribute(tmp_path):
    j = tmp_path / "j.xml"
    j.write_text('<testsuite timestamp="2026-12-04T11:00:00+00:00">'
                 '<testcase file="pkg/test_s.py" classname="test_s" name="test_ok"/>'
                 '<testcase file="pkg/test_s.py" classname="test_s.TestOther" name="test_ok"><failure/></testcase>'
                 '<testcase file="web/cart.test.ts" classname="cart" name="adds an item"><failure/></testcase>'
                 '<testcase file="web/cart.test.ts" classname="cart" name="empties"/></testsuite>')
    src = ev.read_junit(j, commit=SHA)
    assert _judge("pkg/test_s.py::test_ok", [src])["status"] == "passed"       # not TestOther's test_ok
    assert _judge("pkg/test_s.py::TestOther::test_ok", [src])["status"] == "failed"
    assert _judge("web/cart.test.ts", [src])["status"] == "failed"            # a JS/TS spec binds by its file
    assert _judge("web/cart.test.ts::empties", [src])["status"] == "passed"
    assert _judge("web", [src])["status"] == "failed"


def test_a_rule_may_name_one_test(tmp_path):
    p = _project(tmp_path)
    (tmp_path / "rules.yaml").write_text("rules:\n  - id: keep_pins\n    principle: Pins survive.\n    enforcement: required\n"
                                         "    enforced_by: ['pkg/test_x.py::C::t']\n")
    bad = _junit(tmp_path / "bad.xml", [("pkg.test_x.C", "t", "failed"), ("pkg.test_y.C", "t", "passed")])
    r = gate.evaluate("merge", evidence=[str(bad)], commit=SHA, now=NOW, project=p)
    assert (r["decision"], r["exit_code"]) == ("NOT_MET", 1) and not r["problems"]
