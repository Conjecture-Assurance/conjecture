"""Risk-informed assessment: a project adopts a risk registry that ships with Conjecture, declares
the checks that bear on its risks (each a test, a scan or a person's review), and files the results
of the scans it runs itself. Findings reach risks by code (CWE, OWASP), never by their wording. A
lens's measure is the declared checks that pass; nothing is counted that is not on record."""
from __future__ import annotations

import json
from pathlib import Path

from conjecture_behaviour_runner import agent_api
from conjecture_behaviour_runner.assessment import (
    assess, check_status, finding_risks, from_sarif, from_scan_report, installed_risk_registries,
    load_risk_registry, parse_checks, project_risks)
from conjecture_behaviour_runner.registry import load_project


def _sarif(tool: str, results: list[dict], rules: list[dict] | None = None) -> dict:
    return {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": tool, "rules": rules or []}}, "results": results}]}


def test_the_agentic_ai_registry_ships_with_the_package() -> None:
    assert "agentic_ai" in {r["name"] for r in installed_risk_registries()}
    reg = load_risk_registry("agentic_ai")
    assert reg["problems"] == [] and len(reg["risks"]) > 100
    assert all(r.get("id") and r.get("name") and r.get("category") for r in reg["risks"])
    # every crosswalk row names a risk the registry has
    ids = {r["id"] for r in reg["risks"]}
    assert set(reg["crosswalk"]["cwe"]) <= ids


def test_an_unknown_registry_is_a_problem_not_a_crash() -> None:
    _, risks, problems = project_risks(["no_such_registry"])
    assert risks == [] and problems


def test_checks_are_validated() -> None:
    problems: list[str] = []
    out = parse_checks([
        {"id": "ok_test", "lens": "security", "test": "tests/test_a.py", "risks": ["ASI-01"]},
        {"id": "two_kinds", "lens": "security", "test": "t.py", "scan": "semgrep"},
        {"id": "bad_lens", "lens": "vibes", "review": "a person looks"},
        {"id": "bad_risk", "lens": "safety", "review": "x", "risks": ["NOPE-1"]},
        {"id": "ok_test", "lens": "security", "scan": "bandit"},
        {"name": "no id"},
    ], {"ASI-01"}, problems)
    assert out[0]["kind"] == "test" and out[0]["test"] == ["tests/test_a.py"]
    joined = " ".join(problems)
    for says in ("two_kinds: name exactly one", "bad_lens: lens must be", "'NOPE-1' is not in an adopted",
                 "'ok_test' is declared more than once", "checks[5]: needs an id"):
        assert says in joined, says


def test_sarif_findings_carry_their_weakness_codes() -> None:
    doc = _sarif("CodeQL", [
        {"ruleId": "py/ssrf", "level": "error", "locations": [{"physicalLocation": {"artifactLocation": {"uri": "a.py"}, "region": {"startLine": 3}}}]},
        {"ruleId": "py/other", "level": "note", "suppressions": [{"kind": "inSource"}]},
    ], rules=[{"id": "py/ssrf", "properties": {"tags": ["security", "external/cwe/cwe-918"]}},
              {"id": "py/other", "properties": {"cwe": "CWE-79: XSS"}}])
    fs = from_sarif(doc)
    assert fs[0] == {"tool": "codeql", "rule": "py/ssrf", "severity": "error", "file": "a.py", "line": 3,
                     "codes": ["CWE-918"], "open": True}
    assert fs[1]["codes"] == ["CWE-79"] and fs[1]["open"] is False


def test_findings_reach_risks_by_code_never_by_wording() -> None:
    regs, _, _ = project_risks(["agentic_ai"])
    ssrf = {"tool": "codeql", "codes": ["CWE-918"], "rule": "anything"}
    assert "ASI-14" in finding_risks(ssrf, regs)
    # a secret scanner's every finding stands for a hard-coded credential
    assert {"SEC-02", "PRV-05"} <= set(finding_risks({"tool": "gitleaks", "codes": []}, regs))
    # an OWASP LLM code reaches the risks that cite it
    llm = from_scan_report({"findings": [{"tool": "garak", "rule": "x", "severity": "high", "owasp_llm": "LLM01"}]})
    assert "OWASP-LLM:LLM01" in llm[0]["codes"] and finding_risks(llm[0], regs)
    # the words "prompt injection" with no code reach nothing
    assert finding_risks({"tool": "semgrep", "codes": [], "rule": "prompt injection"}, regs) == []


def test_a_checks_state_comes_only_from_what_is_on_record() -> None:
    now = 1_765_000_000.0   # 2025-12-06
    fresh = {"file": "r.json", "ran_at": "2025-12-05T00:00:00Z", "commit": "abc", "mode": "full", "complete": True}
    test = {"kind": "test", "test": ["tests/test_tenant.py"], "scan": "", "max_age_days": 7}
    assert check_status(test, None, [], [], now)["state"] == "not_run"
    assert check_status(test, fresh, ["tests/test_tenant.py::x"], [], now)["state"] == "failing"
    # a run that lists only failures implies a pass; it is not evidence unless the project accepts it
    inferred = check_status(test, fresh, ["tests/test_other.py"], [], now)
    assert inferred["state"] == "insufficient" and inferred["evidence"]["sufficiency"]["ok"] is False
    assert check_status(test, fresh, ["tests/test_other.py"], [], now, accept_inferred=True)["state"] == "passing"
    old = {**fresh, "ran_at": "2025-11-01T00:00:00Z"}
    assert check_status(test, old, [], [], now, accept_inferred=True)["state"] == "stale"
    assert check_status(test, {**fresh, "mode": "scoped"}, [], [], now, accept_inferred=True)["state"] == "insufficient"
    scan = {"kind": "scan", "scan": "bandit", "test": [], "max_age_days": 7}
    assert check_status(scan, None, [], [], now)["state"] == "not_run"
    row = {"name": "s.sarif", "at": "2025-12-05T00:00:00Z", "source": "filed", "filed_by": "an agent", "scope": "whole repository",
           "tools": ["bandit"], "findings": [{"tool": "bandit", "open": True, "severity": "high"}]}
    assert check_status(scan, None, [], [row], now)["state"] == "failing"
    row["findings"][0]["open"] = False
    assert check_status(scan, None, [], [row], now)["state"] == "passing"
    # what was scanned must be stated, or the pass is not established
    assert check_status(scan, None, [], [{**row, "scope": ""}], now)["state"] == "insufficient"
    assert check_status({"kind": "review"}, None, [], [])["state"] == "awaiting_review"


def test_the_catalog_ships_and_cites_only_real_risks_and_failure_modes() -> None:
    from conjecture_behaviour_runner.assessment import LENSES, load_check_catalog
    from conjecture_behaviour_runner.registry import load_project as _lp  # noqa: F401
    cat = load_check_catalog()["checks"]
    assert len(cat) >= 30 and {c["lens"] for c in cat.values()} == set(LENSES)
    risks = {r["id"] for r in load_risk_registry("agentic_ai")["risks"]}
    import yaml as _y
    from conjecture_behaviour_runner import registry as _r
    pack = {e["id"] for e in _y.safe_load((Path(_r.__file__).parent / "packs" / "conversational_stateful" / "failure-modes.yaml").read_text())["entries"]}
    for c in cat.values():
        assert c["kind"] in ("test", "scan", "review") and c.get("verifies"), c["id"]
        assert set(c.get("contributes_to") or []) <= risks, c["id"]
        assert set(c.get("exercises") or []) <= pack, c["id"]


def test_every_risk_has_a_domain() -> None:
    reg = load_risk_registry("agentic_ai")
    assert reg["problems"] == []
    assert {r["domain"] for r in reg["risks"]} <= {"cognition", "knowledge", "operations", "governance"}
    assert all(r["domain"] for r in reg["risks"])


def test_applicability_has_four_states_and_three_sources(tmp_path: Path) -> None:
    from conjecture_behaviour_runner.assessment import check_applicability
    f = tmp_path / "conjecture.yaml"
    f.write_text("project: demo\nprofile:\n  capabilities: {executes_external_actions: true, delegates_to_other_agents: false}\n"
                 "agents:\n  - {name: A, id: a, delegates_to: [b]}\n  - {name: B, id: b}\n")
    p = load_project(f)
    assert check_applicability(["executes_external_actions"], p)["state"] == "applicable"
    assert check_applicability([], p)["state"] == "applicable"
    # declared absent, but the declaration's own structure says it hands work on: disputed, not excluded
    d = check_applicability(["delegates_to_other_agents"], p)
    assert d["state"] == "disputed" and d["sources"]["delegates_to_other_agents"]["inferred"]
    assert check_applicability(["runs_asynchronously"], p)["state"] == "undetermined"
    f.write_text("project: demo\nprofile:\n  capabilities: {runs_asynchronously: false}\n")
    assert check_applicability(["runs_asynchronously"], load_project(f))["state"] == "not_applicable"


def _project(tmp_path: Path) -> Path:
    f = tmp_path / "conjecture.yaml"
    f.write_text(
        "project: demo\nrisk_registries: [agentic_ai]\n"
        "profile:\n  capabilities: {conversational_interaction: true, executes_external_actions: true, runs_asynchronously: false}\n"
        "checks:\n"
        "  - {uses: static_analysis, scan: codeql}\n"
        "  - {uses: external_pen_test, review: an outside pen test}\n"
        "  - {id: safety_suite, lens: safety, test: tests/test_safety.py, risks: [ASI-10]}\n")
    return f


def test_coverage_and_established_are_measured_apart(tmp_path: Path) -> None:
    proj = load_project(_project(tmp_path))
    assert proj.problems == [] and len(proj.checks) == 3
    sa = next(c for c in proj.checks if c["id"] == "static_analysis")
    assert sa["uses"] == "static_analysis" and "ASI-14" in sa["risks"] and sa["lens"] == "security"
    a = assess(proj)
    sec = a["lenses"]["security"]
    # two catalog entries bound, none established yet; the rest of the applicable security checks are uncovered
    assert sec["covered"] == 2 and sec["established"] == 0 and sec["total"] > sec["covered"]
    assert "tenant_isolation" in sec["uncovered"] or sec["undetermined"]   # tenants undeclared: undetermined, still counted
    rel = a["lenses"]["reliability"]
    assert rel["not_applicable"] >= 1                     # async declared absent excludes the async checks
    assert rel["total"] == rel["applicable"] + rel["undetermined"] + rel["disputed"] + rel["own"]
    assert a["lenses"]["safety"]["own"] == 1


def test_a_binding_must_match_its_catalog_entry(tmp_path: Path) -> None:
    f = tmp_path / "conjecture.yaml"
    f.write_text("project: demo\nchecks:\n  - {uses: dependency_audit, scan: semgrep}\n  - {uses: secret_scan, test: t.py}\n  - {uses: nope, test: t.py}\n")
    joined = " ".join(load_project(f).problems)
    assert "'semgrep' is not one of the tools dependency_audit counts" in joined
    assert "secret_scan is evidenced by a scan, not a test" in joined and "'nope', which is not in the check catalog" in joined


def test_an_agent_reads_the_plan_and_files_its_scan(tmp_path: Path) -> None:
    p = str(_project(tmp_path))
    plan = agent_api.call("risk_test_plan", {"lens": "security", "project": p})
    assert plan["ok"] and {c["id"] for c in plan["checks"]} == {"static_analysis", "external_pen_test"}
    assert any(x["id"] == "tenant_isolation" for x in plan["recommended"]) and "provenance" in plan["evidence_tests"]
    refused = agent_api.call("file_scan_results", {"sarif": {"runs": []}, "author": "", "scope": "", "project": p})
    assert refused["ok"] is False and len(refused["problems"]) == 3
    doc = _sarif("CodeQL", [{"ruleId": "py/ssrf", "level": "error"}],
                 rules=[{"id": "py/ssrf", "properties": {"tags": ["external/cwe/cwe-918"]}}])
    out = agent_api.call("file_scan_results", {"sarif": doc, "author": "an agent", "scope": "whole repository", "project": p})
    assert out["ok"] and out["tools"] == ["codeql"] and out["risks"].get("ASI-14") == 1
    filed = json.loads((tmp_path / out["filed"]).read_text())
    assert filed["conjecture"]["filed_by"] == "an agent" and filed["conjecture"]["scope"] == "whole repository"
    a = assess(load_project(Path(p)))
    sa = next(c for c in a["checks"] if c["id"] == "static_analysis")
    assert sa["state"] == "failing" and all(v["ok"] for k, v in sa["evidence"].items() if k != "sufficiency")
    assert next(r for r in a["risks"] if r["id"] == "ASI-14")["open_findings"] == 1


def test_a_run_that_records_every_outcome_is_judged_test_by_test() -> None:
    now = 1_765_000_000.0
    test = {"kind": "test", "test": ["tests/test_tenant.py"], "scan": "", "max_age_days": 7}

    def run(outcomes):
        return {"file": "r.json", "ran_at": "2025-12-05T00:00:00Z", "commit": "abc", "mode": "full",
                "complete": True, "outcomes": outcomes}

    passed = check_status(test, run({"suite.test_tenant": {"passed": 4, "skipped": 1}}), [], [], now)
    assert passed["state"] == "passing" and passed["evidence"]["sufficiency"]["ok"] is True
    assert "recorded as passed" in passed["evidence"]["sufficiency"]["says"]
    errored = check_status(test, run({"suite.test_tenant": {"passed": 3, "errors": 1}}), [], [], now)
    assert errored["state"] == "failing"
    skipped = check_status(test, run({"suite.test_tenant": {"skipped": 5}}), [], [], now)
    assert skipped["state"] == "insufficient" and "skipped" in skipped["basis"]
    # absent from a run that records everything: it did not run, which is not a pass
    absent = check_status(test, run({"suite.test_other": {"passed": 9}}), [], [], now, accept_inferred=True)
    assert absent["state"] == "insufficient" and "did not run" in absent["basis"]
    # a name that only contains the bound test's name is not the bound test
    assert check_status(test, run({"suite.test_tenant_extra": {"passed": 2}}), [], [], now)["state"] == "insufficient"
    # recorded outcomes are still judged for age
    old = {**run({"suite.test_tenant": {"passed": 4}}), "ran_at": "2025-11-01T00:00:00Z"}
    assert check_status(test, old, [], [], now)["state"] == "stale"
