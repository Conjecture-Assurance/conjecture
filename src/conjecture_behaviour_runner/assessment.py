"""Risk-informed assessment: risk registries, declared checks, and the scans a project runs itself.

Conjecture does not run scanners or pen tests. A project, its CI or its coding agent runs its own, in
its own way; Conjecture **absorbs the results** and measures them against the assurance targets:

- **Risk registries** are installed with Conjecture (``risks/<name>/risks.yaml``, or under
  ``CONJECTURE_RISKS_DIR``) and adopted by a project (``risk_registries:`` in conjecture.yaml). A risk
  is what could go wrong for people; it informs what an assessment probes. Failure modes stay apart.
  Each registry has a hand-edited **crosswalk** beside it: the kinds of evidence that can address a
  risk, and the weakness codes (CWE) a scanner reports for it.
- **Checks** are declared by the project (``checks:``): each names its lens (security, safety,
  reliability), what it is — a test, a scan by a named tool, or a person's review — and the risks it
  bears on. A test check is evidenced when the latest complete full regression run did not fail it;
  a scan check when the latest scan that ran its tool has no open high-severity finding from it.
- **Findings** come from SARIF files (``.conjecture/scans/``, where agents file them) and from the
  host's scan reports. Each is mapped to risks by code — CWE, OWASP LLM, OWASP agentic — never by
  reading its message.

A lens's measure is the declared checks it has with a passing run on record, beside how many of the
adopted risks have a check on record. Neither is the completeness of the system.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Optional

import yaml

LENSES = ("security", "safety", "reliability")
CHECK_KINDS = ("test", "scan", "review")
EVIDENCE_KINDS = ("static_analysis", "dependency_audit", "secret_scan", "dynamic_test",
                  "behavioural_scenario", "model_evaluation", "manual_review")
CHECK_STATES = {
    "passing": "Its latest run on record passed",
    "failing": "Its latest run on record failed",
    "not_run": "No run on record",
    "awaiting_review": "A person's review, not yet recorded",
}
# Severities a scan finding must be at or above to fail a check, when it is still open.
BLOCKING = {"critical", "high", "error"}
_CWE = re.compile(r"\bCWE[-_ ]?(\d{1,5})\b", re.IGNORECASE)
_ID = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


# ── risk registries ──────────────────────────────────────────────────────────────────────

def _bases() -> list[Path]:
    env = os.getenv("CONJECTURE_RISKS_DIR")
    return ([Path(env).expanduser()] if env else []) + [Path(__file__).parent / "risks"]


def installed_risk_registries() -> list[dict[str, Any]]:
    out, seen = [], set()
    for base in _bases():
        for f in sorted(base.glob("*/risks.yaml")) if base.is_dir() else []:
            if f.parent.name in seen:
                continue
            seen.add(f.parent.name)
            doc = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
            out.append({"name": f.parent.name, "title": doc.get("title") or f.parent.name,
                        "risks": len(doc.get("risks") or []), "frameworks": len(doc.get("frameworks") or [])})
    return out


_CACHE: dict[tuple, dict[str, Any]] = {}


def load_risk_registry(name: str) -> dict[str, Any]:
    """One installed registry with its crosswalk, checked: a crosswalk row names a risk that exists.
    Read once per change of its files."""
    for base in _bases():
        f = base / name / "risks.yaml"
        if f.is_file():
            break
    else:
        return {"name": name, "risks": [], "frameworks": [], "crosswalk": {}, "problems": [f"risk registry {name}: not installed"]}
    cw_file = f.parent / "crosswalk.yaml"
    key = (str(f), f.stat().st_mtime_ns, cw_file.stat().st_mtime_ns if cw_file.is_file() else 0)
    if key not in _CACHE:
        _CACHE[key] = _read_registry(name, f, cw_file)
    return _CACHE[key]


def _read_registry(name: str, f: Path, cw_file: Path) -> dict[str, Any]:
    problems: list[str] = []
    doc = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
    cw = (yaml.safe_load(cw_file.read_text(encoding="utf-8")) or {}) if cw_file.is_file() else {}
    risks = doc.get("risks") or []
    ids = {r["id"] for r in risks}
    for rid in (cw.get("cwe") or {}):
        if rid not in ids:
            problems.append(f"risk registry {name}: crosswalk names {rid}, which is not a risk in it")
    for cat, kinds in (cw.get("evidence_kinds") or {}).items():
        for k in kinds or []:
            if k not in EVIDENCE_KINDS:
                problems.append(f"risk registry {name}: crosswalk {cat}: {k!r} is not an evidence kind")
    return {"name": name, "title": doc.get("title") or name, "description": doc.get("description") or "",
            "provenance": doc.get("provenance") or "", "frameworks": doc.get("frameworks") or [],
            "risks": risks, "crosswalk": cw, "problems": problems}


def project_risks(names: list[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    """The risks of the registries a project adopts, each tagged with its registry."""
    regs, risks, problems = [], [], []
    for n in names:
        r = load_risk_registry(n)
        problems += r["problems"]
        regs.append(r)
        risks += [{**x, "registry": n} for x in r["risks"]]
    return regs, risks, problems


# ── declared checks ──────────────────────────────────────────────────────────────────────

def parse_checks(raw: Any, risk_ids: set[str], problems: list[str]) -> list[dict[str, Any]]:
    """The project's declared checks. Each is exactly one of: a test (one or more test files or test
    ids), a scan (a named tool), or a person's review."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        problems.append("checks: must be a list")
        return []
    out = []
    for i, c in enumerate(raw):
        if not isinstance(c, dict) or not _ID.match(str(c.get("id") or "")):
            problems.append(f"checks[{i}]: needs an id (lower_snake_case)")
            continue
        where = f"checks {c['id']}"
        lens = str(c.get("lens") or "")
        if lens not in LENSES:
            problems.append(f"{where}: lens must be one of {', '.join(LENSES)}")
        kinds = [k for k in ("test", "scan", "review") if c.get(k)]
        if len(kinds) != 1:
            problems.append(f"{where}: name exactly one of test, scan or review")
        tests = c.get("test") or []
        tests = [tests] if isinstance(tests, str) else tests
        risks = [str(x) for x in (c.get("risks") or [])]
        for r in risks:
            if risk_ids and r not in risk_ids:
                problems.append(f"{where}: risk {r!r} is not in an adopted risk registry")
        out.append({"id": c["id"], "name": str(c.get("name") or c["id"]), "lens": lens,
                    "kind": kinds[0] if len(kinds) == 1 else "", "test": [str(t) for t in tests],
                    "scan": str(c.get("scan") or ""), "review": str(c.get("review") or ""),
                    "risks": risks, "description": str(c.get("description") or "")})
    ids = [c["id"] for c in out]
    for n in sorted({n for n in ids if ids.count(n) > 1}):
        problems.append(f"checks: {n!r} is declared more than once")
    return out


# ── findings ─────────────────────────────────────────────────────────────────────────────

def _codes(*texts: Any) -> set[str]:
    out = set()
    for t in texts:
        for m in _CWE.finditer(json.dumps(t) if not isinstance(t, str) else t):
            out.add(f"CWE-{int(m.group(1))}")
    return out


def from_sarif(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Findings from a SARIF 2.1 log: tool, rule, severity, location and the weakness codes its rule
    declares (in tags, properties or a CodeQL ``external/cwe/cwe-N`` tag)."""
    out = []
    for run in doc.get("runs") or []:
        driver = ((run.get("tool") or {}).get("driver") or {})
        tool = str(driver.get("name") or "unknown").lower()
        rules = {r.get("id"): r for r in driver.get("rules") or [] if isinstance(r, dict)}
        for res in run.get("results") or []:
            rule = rules.get(res.get("ruleId")) or {}
            loc = (((res.get("locations") or [{}])[0].get("physicalLocation") or {}))
            sev = str((res.get("properties") or {}).get("severity") or res.get("level")
                      or (rule.get("defaultConfiguration") or {}).get("level") or "warning").lower()
            tags = (rule.get("properties") or {}).get("tags") or []
            codes = _codes(res.get("ruleId") or "", tags, rule.get("properties") or {}, res.get("properties") or {})
            codes |= {f"CWE-{int(t.rsplit('-', 1)[-1])}" for t in tags if isinstance(t, str) and t.startswith("external/cwe/cwe-")}
            out.append({"tool": tool, "rule": str(res.get("ruleId") or ""), "severity": sev,
                        "file": ((loc.get("artifactLocation") or {}).get("uri") or ""),
                        "line": ((loc.get("region") or {}).get("startLine")), "codes": sorted(codes),
                        "open": not (res.get("suppressions") or [])})
    return out


def from_scan_report(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Findings from a scan report in Conjecture's own form (tool, rule, severity, triage, ...)."""
    out = []
    for f in doc.get("findings") or []:
        codes = _codes(f.get("rule") or "", f.get("cwe") or "")
        for fw, key in (("OWASP-LLM", "owasp_llm"), ("OWASP-ASI", "owasp_asi")):
            for loc in ([f[key]] if isinstance(f.get(key), str) else f.get(key) or []):
                codes.add(f"{fw}:{loc}")
        out.append({"tool": str(f.get("tool") or "").lower(), "rule": str(f.get("rule") or ""),
                    "severity": str(f.get("severity") or "").lower(), "file": f.get("file") or "",
                    "line": f.get("line"), "codes": sorted(codes), "open": not f.get("triage")})
    return out


def finding_risks(finding: dict[str, Any], regs: list[dict[str, Any]]) -> list[str]:
    """The risks a finding bears on, by code: the crosswalk's CWE codes, the codes every finding of its
    tool stands for, and the registry's own framework references (OWASP LLM, OWASP agentic)."""
    out = []
    for reg in regs:
        cw = reg["crosswalk"]
        codes = set(finding.get("codes") or []) | set(((cw.get("tools") or {}).get(finding.get("tool")) or {}).get("cwe") or [])
        for r in reg["risks"]:
            refs = {f"{x.get('framework')}:{x.get('locator')}" for x in r.get("references") or []}
            refs |= {f"OWASP-ASI:{x.get('locator', '').replace('-', '')}" for x in r.get("references") or [] if x.get("framework") == "OWASP-ASI"}
            if codes & set((cw.get("cwe") or {}).get(r["id"]) or []) or codes & refs:
                out.append(r["id"])
    return out


def scans(project_root: Optional[Path], host_dir: Optional[Path]) -> list[dict[str, Any]]:
    """Every scan on record, newest first: SARIF files filed under the project's .conjecture/scans/,
    and the host's scan reports."""
    rows = []
    if project_root is not None:
        for f in (project_root / ".conjecture" / "scans").glob("*.sarif*") if (project_root / ".conjecture" / "scans").is_dir() else []:
            try:
                doc = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            fs = from_sarif(doc)
            meta = doc.get("conjecture") or {}
            rows.append({"name": f.name, "at": meta.get("filed_at") or "", "tools": sorted({x["tool"] for x in fs} | set(meta.get("tools") or [])),
                         "findings": fs, "source": "filed"})
    if host_dir is not None and host_dir.is_dir():
        for f in host_dir.glob("security_scan_*.json"):
            try:
                doc = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            ran = [t for t, v in (doc.get("tools") or {}).items() if (v or {}).get("status") == "ok"]
            rows.append({"name": f.name, "at": doc.get("created_at") or "", "tools": sorted(ran),
                         "findings": from_scan_report(doc), "source": "host"})
    return sorted(rows, key=lambda r: r["at"], reverse=True)


# ── status and measures ──────────────────────────────────────────────────────────────────

def check_status(check: dict[str, Any], run: Optional[dict[str, Any]], failed: list[str],
                 scan_rows: list[dict[str, Any]]) -> dict[str, Any]:
    if check["kind"] == "test":
        if not run:
            return {"state": "not_run", "basis": "no complete full regression run is recorded"}
        names = [t.split("::")[0].split("/")[-1].removesuffix(".py") for t in check["test"]]
        bad = [n for n in names if any(n in f for f in failed)]
        return ({"state": "failing", "basis": f"failed in {run.get('file') or 'the latest full run'}: {', '.join(bad)}"} if bad
                else {"state": "passing", "basis": f"passed in {run.get('file') or 'the latest full run'}"})
    if check["kind"] == "scan":
        tool = check["scan"].lower()
        latest = next((s for s in scan_rows if tool in s["tools"]), None)
        if latest is None:
            return {"state": "not_run", "basis": f"no scan on record ran {tool}"}
        blocking = [f for f in latest["findings"] if f["tool"] == tool and f["open"] and f["severity"] in BLOCKING]
        return ({"state": "failing", "basis": f"{len(blocking)} open high-severity finding(s) in {latest['name']}"} if blocking
                else {"state": "passing", "basis": f"no open high-severity finding in {latest['name']}"})
    return {"state": "awaiting_review", "basis": "a person's review is not recorded yet"}


def assess(proj: Any, run: Optional[dict[str, Any]] = None, failed: Optional[list[str]] = None,
           host_scans: Optional[Path] = None) -> dict[str, Any]:
    """The project's checks with their state, each lens's measure, and every adopted risk with the
    checks and open findings that bear on it."""
    regs, risks, _ = project_risks(getattr(proj, "risk_registries", []) or [])
    rows = scans(getattr(proj, "root", None) if getattr(proj, "file", None) else None, host_scans)
    checks = [{**c, **check_status(c, run, failed or [], rows)} for c in getattr(proj, "checks", []) or []]
    latest = rows[0] if rows else None
    open_by_risk: dict[str, int] = {}
    for f in (latest["findings"] if latest else []):
        if f["open"]:
            for rid in finding_risks(f, regs):
                open_by_risk[rid] = open_by_risk.get(rid, 0) + 1
    on_record = {r for c in checks if c["state"] in ("passing", "failing") for r in c["risks"]}
    lenses = {}
    for lens in LENSES:
        mine = [c for c in checks if c["lens"] == lens]
        lr = {r for c in mine for r in c["risks"]}
        lenses[lens] = {"declared": len(mine), **{s: sum(1 for c in mine if c["state"] == s) for s in CHECK_STATES},
                        "risks_named": len(lr), "risks_on_record": len(lr & on_record)}
    cw_kinds = {reg["name"]: (reg["crosswalk"].get("evidence_kinds") or {}) for reg in regs}
    return {"risk_registries": [{k: r[k] for k in ("name", "title", "description", "provenance")} | {"risks": len(r["risks"])} for r in regs],
            "checks": checks, "lenses": lenses, "check_states": CHECK_STATES,
            "scan": {k: latest[k] for k in ("name", "at", "tools", "source")} if latest else None,
            "risks": [{"id": r["id"], "name": r.get("name"), "category": r.get("category"), "level": r.get("level"),
                       "registry": r["registry"], "checks": [c["id"] for c in checks if r["id"] in c["risks"]],
                       "on_record": r["id"] in on_record, "open_findings": open_by_risk.get(r["id"], 0),
                       "evidence_kinds": cw_kinds.get(r["registry"], {}).get(r.get("category"), [])} for r in risks],
            "risks_on_record": len(on_record & {r["id"] for r in risks}), "risks_total": len(risks)}


def assess_project(proj: Any, *, home: bool) -> dict[str, Any]:
    """``assess`` with what is on record: the latest complete full regression run (the evidence the
    architectural lens reads too) and, for the console's own project, its host's scan reports."""
    run, failed = None, []
    if home:
        try:
            from .catalog import regression_run, regression_runs
            full = ((regression_runs().get("latest") or {}).get("full")) or None
            d = regression_run(full["file"]) if full and full.get("file") else None
            if d and d.get("complete") is not False:
                run, failed = full, [str(x) for x in (d.get("failed") or []) + (d.get("errored") or [])]
        except Exception:  # no run catalog here: test checks read as not run
            run, failed = None, []
    host_scans = None
    if home:
        from .host_adapter import host_report
        host_scans = host_report("security_scans")
    return assess(proj, run, failed, host_scans)
