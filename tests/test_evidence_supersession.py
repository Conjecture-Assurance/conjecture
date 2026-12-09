"""Evidence precedence and supersession (docs/console-assurance-lifecycle.md §6): within one line of
evidence the newest eligible result stands, and an earlier failure no longer outweighs it; across
independent lines a standing failure still fails the obligation."""
from datetime import datetime, timedelta, timezone

from conjecture_behaviour_runner import campaigns as cp
from conjecture_behaviour_runner import verification_requests as vr
from test_verification_requests import REG, T0, _assess, _setup


def _ob(where, proj, assess=_assess):
    c = cp.load(where, "release")
    return cp.obligations(REG, cp.campaign_assessment(proj, c, assess), c, vr.requests(where, "release"))


def _ready(tmp_path):
    where, proj = _setup(tmp_path)
    cp.confirm_plan(where, "release", "A. Maintainer", proj=proj, now=T0)
    return where, proj


def _ret(where, rid, outcome, at, **who):
    r = vr.return_evidence(rid, provenance={"source": "pentest"}, results=[{**who, "outcome": outcome}], where=where, now=at)
    assert r["ok"], r


def test_a_later_valid_pass_supersedes_an_earlier_failure_on_the_same_line(tmp_path):
    where, proj = _ready(tmp_path)
    q = vr.create(where, "release", proj, REG, _assess, kind="human_assessment", by="A", keys=["c"])["request"]
    _ret(where, q["id"], "failed", T0, obligation="c")
    assert "c" in _ob(where, proj)["assurance"]["failed_keys"]
    _ret(where, q["id"], "passed", T0 + timedelta(days=1), obligation="c")
    ob = _ob(where, proj)
    assert "c" in ob["established_keys"] and "c" not in ob["assurance"]["failed_keys"]
    sup = ob["evidence"]["superseded"]
    assert [(x["key"], x["outcome"]) for x in sup] == [("c", "failing")] and sup[0]["by"].startswith("request:")


def test_an_ineligible_result_supersedes_nothing(tmp_path):
    where, proj = _ready(tmp_path)
    q = vr.create(where, "release", proj, REG, _assess, kind="human_assessment", by="A", keys=["c"])["request"]
    _ret(where, q["id"], "failed", T0, obligation="c")
    _ret(where, q["id"], "inconclusive", T0 + timedelta(days=1), obligation="c")
    ob = _ob(where, proj)
    assert "c" in ob["assurance"]["failed_keys"] and not ob["evidence"]["superseded"]


def test_a_newer_run_of_a_check_supersedes_an_older_result_returned_for_it(tmp_path):
    where, proj = _ready(tmp_path)
    q = vr.create(where, "release", proj, REG, _assess, kind="test", by="A", keys=["a"])["request"]
    _ret(where, q["id"], "failed", T0, check="ck_a")
    later = (T0 + timedelta(days=2)).isoformat()

    def ran_later(p):
        a = _assess(p)
        a["checks"][0]["observed_at"] = later   # ck_a passed in a run after the returned failure
        return a
    ob = _ob(where, proj, ran_later)
    assert "a" in ob["established_keys"] and [x["source"] for x in ob["evidence"]["superseded"]] == [f"request:{q['id']} (pentest)"]
    def ran_earlier(p):
        a = _assess(p)
        a["checks"][0]["observed_at"] = (T0 - timedelta(days=1)).isoformat()
        return a
    assert "a" in _ob(where, proj, ran_earlier)["assurance"]["failed_keys"], "the returned failure is the newer"


def test_independent_lines_that_disagree_stay_failed(tmp_path):
    where, proj = _ready(tmp_path)
    # ck_a passes a by its run; a person's direct assessment of a, later, fails it: a different line.
    q = vr.create(where, "release", proj, REG, _assess, kind="human_assessment", by="A", keys=["a"])["request"]
    _ret(where, q["id"], "failed", datetime(2027, 1, 1, tzinfo=timezone.utc), obligation="a")
    ob = _ob(where, proj)
    assert "a" in ob["assurance"]["failed_keys"] and not ob["evidence"]["superseded"]


def test_on_an_exact_tie_the_failure_stands():
    items = [{"key": "k", "line": "check:x", "source": "s1", "at": "2026-12-01", "eligible": True, "outcome": "passing"},
             {"key": "k", "line": "check:x", "source": "s2", "at": "2026-12-01", "eligible": True, "outcome": "failing"}]
    standing, sup = cp._supersede(items)
    assert [x["source"] for x in standing] == ["s2"] and sup[0]["source"] == "s1"
