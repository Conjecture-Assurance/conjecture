"""A campaign records the selection it ran with and the posture it yielded; the next one is
compared with it."""
from datetime import datetime, timezone

from conjecture_behaviour_runner import campaigns as cp


def _reg(left_out=()):
    return {"project": "demo",
            "failure_modes": [{"key": "a", "provenance": "foundation", "applicability_state": "applicable"},
                              {"key": "b", "provenance": "local", "applicability_state": "undetermined"}],
            "knowledge": [{"key": "c", "provenance": "pack:p", "applicability_state": "applicable"}],
            "constitution": [{"key": "r1"}],
            "exclusions": [{"key": k, "name": k, "pack": "foundation", "reason": "not ours"} for k in left_out]}


ASSESS = {"checks": [{"state": "passing"}, {"state": "failing"}], "risks": [{"on_record": True, "open_findings": 2}], "risks_total": 5, "risks_on_record": 1}


def test_a_campaign_records_its_selection_and_posture(tmp_path):
    f = tmp_path / "conjecture.yaml"; f.write_text("project: demo\n")
    rec = cp.record(f, _reg(), ASSESS, name="Baseline", now=datetime(2026, 12, 7, tzinfo=timezone.utc))
    assert rec["selection"]["by_source"] == {"foundation": 1, "project": 1, "pack": 1}
    assert rec["selection"]["constitution_rules"] == 1
    assert rec["posture"]["checks"] == {"passing": 1, "failing": 1}
    assert rec["posture"]["open_findings"] == 2 and rec["compared"] is None
    assert [c["name"] for c in cp.list_campaigns(f)] == ["Baseline"]


def test_running_again_with_more_left_out_is_a_new_campaign_compared_with_the_last(tmp_path):
    f = tmp_path / "conjecture.yaml"; f.write_text("project: demo\n")
    cp.record(f, _reg(), ASSESS, now=datetime(2026, 12, 7, tzinfo=timezone.utc))
    reg2 = _reg(left_out=("x",)); reg2["failure_modes"] = reg2["failure_modes"][1:]
    rec = cp.record(f, reg2, ASSESS, now=datetime(2026, 12, 8, tzinfo=timezone.utc))
    assert rec["number"] == 2 and rec["name"] == "Campaign 2"
    cmpd = rec["compared"]
    assert cmpd["entries_removed"] == ["a"] and [x["key"] for x in cmpd["newly_left_out"]] == ["x"]
    assert cmpd["posture"]["applicability"] == {"applicable": {"before": 2, "after": 1}}
    assert [c["number"] for c in cp.list_campaigns(f)] == [2, 1]


def test_an_unreadable_record_is_skipped(tmp_path):
    f = tmp_path / "conjecture.yaml"; f.write_text("project: demo\n")
    (tmp_path / "campaigns").mkdir(); (tmp_path / "campaigns" / "bad.json").write_text("{")
    assert cp.list_campaigns(f) == []


def test_a_person_confirms_a_campaign_as_the_baseline(tmp_path):
    f = tmp_path / "conjecture.yaml"; f.write_text("project: demo\n")
    rec = cp.record(f, _reg(), ASSESS, now=datetime(2026, 12, 7, tzinfo=timezone.utc))
    assert cp.confirm(f, rec["id"], "  ")["ok"] is False
    assert cp.confirm(f, "nope", "Walid")["ok"] is False
    assert cp.confirm(f, rec["id"], "Walid")["ok"] is True
    assert cp.baseline(f)["confirmed"]["by"] == "Walid"
