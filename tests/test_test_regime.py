"""The system's own test regime in Conjecture's terms (docs/discussions/existing-regimes-targets-
and-campaigns.md, step 1): every module of the latest run, its outcome and what it is mapped to."""
from types import SimpleNamespace

from conjecture_behaviour_runner.regime import inventory

RUN = {"file": "full-1", "ran_at": "2026-12-09T10:00:00Z", "commit": "abc", "mode": "full",
       "outcomes": {"tests.test_grants": {"passed": 4}, "tests.test_store": {"passed": 2, "failed": 1},
                    "tests.test_ui_copy": {"skipped": 3}}}


def _proj(**kw):
    base = {"checks": [{"id": "tool_grants_enforced", "name": "Tool grants", "kind": "test", "lens": "security",
                        "test": ["tests/test_grants.py", "tests/test_gone.py::case"]},
                       {"id": "secret_scan", "kind": "scan", "test": [], "scan": "gitleaks"}],
            "modes": [{"key": "stale_write", "name": "Stale write", "verified_by": ["tests/test_store.py", "scripts/s.json"]}],
            "rules": [{"key": "R1", "principle": "Writes name their tenant", "enforced_by": ["tests/test_store.py::t"]}]}
    return SimpleNamespace(**{**base, **kw})


def test_every_module_is_listed_with_its_outcome_and_mappings():
    d = inventory(_proj(), home=False, run=RUN)
    by = {m["module"]: m for m in d["modules"]}
    assert [x["id"] for x in by["tests.test_grants"]["mapped_to"]] == ["tool_grants_enforced"]
    assert {x["kind"] for x in by["tests.test_store"]["mapped_to"]} == {"failure_mode", "rule"}
    assert by["tests.test_store"]["state"] == "failing" and by["tests.test_ui_copy"]["state"] == "skipped"
    assert by["tests.test_ui_copy"]["mapped_to"] == []
    assert d["counts"] == {"modules": 3, "mapped": 2, "unmapped": 1, "tests": 10, "tests_mapped": 7, "named_not_run": 1}


def test_a_test_named_in_the_project_that_did_not_run_is_listed_and_a_script_is_not_a_test():
    d = inventory(_proj(), home=False, run=RUN)
    assert [x["module"] for x in d["named_not_run"]] == ["test_gone"]


def test_without_a_run_or_every_outcome_it_says_why():
    assert inventory(_proj(), home=False, run={})["available"] is False
    d = inventory(_proj(), home=False, run={"file": "x", "failed": []})
    assert d["available"] is False and "every outcome" in d["reason"]
