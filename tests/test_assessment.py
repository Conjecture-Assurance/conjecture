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


def test_the_agentic_ai_registry_ships_with_the_package_and_names_no_host() -> None:
    assert "agentic_ai" in {r["name"] for r in installed_risk_registries()}
    reg = load_risk_registry("agentic_ai")
    assert reg["problems"] == [] and len(reg["risks"]) > 100
    assert all(r.get("id") and r.get("name") and r.get("category") for r in reg["risks"])
    text = json.dumps(reg).lower()
    assert "bot0" not in text and "aicorp" not in text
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
    test = {"kind": "test", "test": ["tests/test_tenant.py"], "scan": ""}
    assert check_status(test, None, [], [])["state"] == "not_run"
    assert check_status(test, {"file": "r.json"}, ["tests/test_tenant.py::x"], [])["state"] == "failing"
    assert check_status(test, {"file": "r.json"}, ["tests/test_other.py"], [])["state"] == "passing"
    scan = {"kind": "scan", "scan": "bandit", "test": []}
    assert check_status(scan, None, [], [])["state"] == "not_run"
    row = {"name": "s.sarif", "tools": ["bandit"], "findings": [
        {"tool": "bandit", "open": True, "severity": "high"}]}
    assert check_status(scan, None, [], [row])["state"] == "failing"
    row["findings"][0]["open"] = False
    assert check_status(scan, None, [], [row])["state"] == "passing"
    assert check_status({"kind": "review"}, None, [], [])["state"] == "awaiting_review"


def _project(tmp_path: Path) -> Path:
    f = tmp_path / "conjecture.yaml"
    f.write_text(
        "project: demo\nrisk_registries: [agentic_ai]\nchecks:\n"
        "  - {id: ssrf_scan, name: Static analysis, lens: security, scan: codeql, risks: [ASI-14]}\n"
        "  - {id: pen_test, lens: security, review: an outside pen test, risks: [ASI-03]}\n"
        "  - {id: safety_suite, lens: safety, test: tests/test_safety.py, risks: [ASI-10]}\n")
    return f


def test_a_lens_measures_its_declared_checks(tmp_path: Path) -> None:
    proj = load_project(_project(tmp_path))
    assert proj.problems == [] and len(proj.checks) == 3
    a = assess(proj)
    assert a["lenses"]["security"]["declared"] == 2 and a["lenses"]["security"]["passing"] == 0
    assert a["lenses"]["safety"]["not_run"] == 1 and a["lenses"]["reliability"]["declared"] == 0
    assert a["risks_on_record"] == 0 and a["risks_total"] > 100


def test_an_agent_reads_the_plan_and_files_its_scan(tmp_path: Path) -> None:
    p = str(_project(tmp_path))
    plan = agent_api.call("risk_test_plan", {"lens": "security", "project": p})
    assert plan["ok"] and {c["id"] for c in plan["checks"]} == {"ssrf_scan", "pen_test"}
    assert "static_analysis" in plan["evidence_kinds"] and plan["uncovered"]
    refused = agent_api.call("file_scan_results", {"sarif": {"runs": []}, "author": "", "project": p})
    assert refused["ok"] is False and len(refused["problems"]) == 2
    doc = _sarif("CodeQL", [{"ruleId": "py/ssrf", "level": "error"}],
                 rules=[{"id": "py/ssrf", "properties": {"tags": ["external/cwe/cwe-918"]}}])
    out = agent_api.call("file_scan_results", {"sarif": doc, "author": "an agent", "project": p})
    assert out["ok"] and out["tools"] == ["codeql"] and out["risks"].get("ASI-14") == 1
    filed = json.loads((tmp_path / out["filed"]).read_text())
    assert filed["conjecture"]["filed_by"] == "an agent"
    a = assess(load_project(Path(p)))
    ssrf = next(c for c in a["checks"] if c["id"] == "ssrf_scan")
    assert ssrf["state"] == "failing" and a["lenses"]["security"]["failing"] == 1
    assert next(r for r in a["risks"] if r["id"] == "ASI-14")["open_findings"] == 1
