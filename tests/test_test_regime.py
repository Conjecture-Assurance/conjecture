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


def test_declared_verification_is_compared_with_what_the_run_executed():
    """Each declared test reference, exactly as the assessment binds it: a module by its dotted name,
    a case by its own outcome. What the record cannot answer is cannot_tell, never executed."""
    from conjecture_behaviour_runner.regime import execution
    proj = _proj(knowledge=[{"key": "ok_detour", "type": "negative_verification_scenario",
                             "verified_by": ["tests/test_multi.py::test_holds[b]"]}],
                 modes=[{"key": "stale_write", "verified_by": ["tests/test_store.py", "tests/test_multi.py::test_holds[a]"]}])
    ex = execution(proj, RUN)
    by = {r["ref"]: r for r in ex["refs"]}
    assert by["tests/test_grants.py"]["state"] == "executed"
    assert by["tests/test_gone.py::case"]["state"] == "cannot_tell"  # a case, and the run keeps no cases
    assert by["tests/test_multi.py::test_holds[a]"]["state"] == "cannot_tell"
    assert by["tests/test_multi.py::test_holds[b]"]["declared_by"] == [{"kind": "knowledge", "id": "ok_detour"}]
    with_cases = {**RUN, "outcomes": {**RUN["outcomes"], "tests.test_multi": {"passed": 1}},
                  "cases": {"tests.test_multi.test_holds[a]": "passed", "tests.test_gone.other": "passed"}}
    by = {r["ref"]: r for r in execution(proj, with_cases)["refs"]}
    assert by["tests/test_multi.py::test_holds[a]"]["state"] == "executed"
    assert by["tests/test_multi.py::test_holds[b]"]["state"] == "not_executed"
    assert by["tests/test_gone.py::case"]["state"] == "not_executed"
    skipped = execution(_proj(checks=[{"id": "c", "kind": "test", "test": ["tests/test_ui_copy.py"]}], modes=[], rules=[]), RUN)
    assert skipped["skipped"] == 1 and skipped["executed"] == 0
    # a module the run never collected is a declared test that was not executed
    absent = execution(_proj(checks=[{"id": "c", "kind": "test", "test": ["tests/test_pytest_only.py"]}], modes=[], rules=[]), RUN)
    assert absent["not_executed"] == 1 and absent["not_executed_refs"][0]["basis"] == "not in the run"
    assert execution(_proj(), {"file": "x", "failed": []})["cannot_tell"] == execution(_proj(), {"file": "x"})["declared"]
