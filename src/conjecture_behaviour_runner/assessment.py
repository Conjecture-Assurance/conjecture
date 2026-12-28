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

from . import yaml_io

# Performance efficiency: does the system fulfil its responsibilities within acceptable time and
# resource budgets? A system can be secure, safe and reliable and still unacceptable in cost or latency.
LENSES = ("security", "safety", "reliability", "performance_efficiency")
CHECK_KINDS = ("test", "scan", "review")
EVIDENCE_KINDS = ("static_analysis", "dependency_audit", "secret_scan", "dynamic_test",
                  "behavioural_scenario", "model_evaluation", "manual_review")
CHECK_STATES = {
    "passing": "Its latest run on record passed",
    "failing": "Its latest run on record failed",
    "stale": "Its latest run on record is older than the check allows",
    "insufficient": "It reads as a pass, but its evidence does not establish it",
    "not_run": "No run on record",
    "awaiting_review": "A person's review, not yet recorded",
}
DOMAINS = ("cognition", "knowledge", "operations", "governance")

#: The kinds of thing a risk registry's entry may be: concepts of the ontology (knowledge/ontology.yaml).
#: ``failure_mode`` marks an entry that reads as a way the system fails; it becomes a failure mode in
#: Conjecture's sense only when a pack states it as the law it breaks.
ENTRY_KINDS = ("risk", "threat", "hazard", "vulnerability", "failure_mode")
# The order in which one catalog entry's bindings combine: the worst binding decides.
_WORST = ("failing", "stale", "not_run", "awaiting_review", "passing")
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
            key = (str(f), f.stat().st_mtime_ns)
            if key not in _SUMMARY:
                doc = yaml_io.safe_load(f.read_text(encoding="utf-8")) or {}
                _SUMMARY[key] = {"name": f.parent.name, "title": doc.get("title") or f.parent.name,
                                 "risks": len(doc.get("risks") or []), "frameworks": len(doc.get("frameworks") or [])}
            out.append(dict(_SUMMARY[key]))
    return out


# Each installed registry's summary, read once per change of its file (as load_risk_registry is).
_SUMMARY: dict[tuple, dict[str, Any]] = {}


_CACHE: dict[tuple, dict[str, Any]] = {}


def is_project_registry(name: str) -> bool:
    """A registry named by a path (it has a slash) is the project's own, kept in its repository;
    a bare name is an installed one."""
    return "/" in name


def load_risk_registry(name: str, root: Optional[Path] = None) -> dict[str, Any]:
    """One registry with its crosswalk, checked: a crosswalk row names a risk that exists. A bare name
    is an installed registry; a path is the project's own folder, relative to the project root and
    inside it. Read once per change of its files."""
    if is_project_registry(name):
        f = _project_registry_file(name, root)
        if f is None:
            return {"name": name, "risks": [], "frameworks": [], "crosswalk": {},
                    "problems": [f"risk registry {name}: no risks.yaml in that folder of the project"]}
    else:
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


def _project_registry_file(name: str, root: Optional[Path]) -> Optional[Path]:
    if root is None:
        return None
    d = (Path(root) / name).resolve()
    try:
        d.relative_to(Path(root).resolve())
    except ValueError:
        return None
    f = d / "risks.yaml"
    from .request_scope import seen
    seen(f)
    seen(d / "crosswalk.yaml")
    return f if f.is_file() else None


def _read_registry(name: str, f: Path, cw_file: Path) -> dict[str, Any]:
    problems: list[str] = []
    doc = yaml_io.safe_load(f.read_text(encoding="utf-8")) or {}
    cw = (yaml_io.safe_load(cw_file.read_text(encoding="utf-8")) or {}) if cw_file.is_file() else {}
    risks = doc.get("risks") or []
    ids = {r["id"] for r in risks}
    for rid in (cw.get("cwe") or {}):
        if rid not in ids:
            problems.append(f"risk registry {name}: crosswalk names {rid}, which is not a risk in it")
    doms, by_risk = cw.get("domains") or {}, cw.get("domain_by_risk") or {}
    for d in list(doms.values()) + list(by_risk.values()):
        if d not in DOMAINS:
            problems.append(f"risk registry {name}: crosswalk domain {d!r} is not one of {', '.join(DOMAINS)}")
    for rid in by_risk:
        if rid not in ids:
            problems.append(f"risk registry {name}: crosswalk places {rid}, which is not a risk in it")
    if doms:
        for c in sorted({r.get("category") for r in risks if r.get("category") not in doms and r["id"] not in by_risk}):
            problems.append(f"risk registry {name}: category {c!r} has no domain in the crosswalk")
    # An entry may say what kind of thing it is, in the ontology's words: a registry mixes risks with
    # threats, hazards, vulnerabilities and ways a system fails. A label outside that set is a problem.
    for r in risks:
        k = r.get("entry_kind")
        if k and k not in ENTRY_KINDS:
            problems.append(f"risk registry {name}: {r['id']} entry_kind {k!r} is not one of {', '.join(ENTRY_KINDS)}")
    risks = [{**r, "domain": by_risk.get(r["id"]) or doms.get(r.get("category")) or ""} for r in risks]
    for cat, kinds in (cw.get("evidence_kinds") or {}).items():
        for k in kinds or []:
            if k not in EVIDENCE_KINDS:
                problems.append(f"risk registry {name}: crosswalk {cat}: {k!r} is not an evidence kind")
    return {"name": name, "title": doc.get("title") or name, "description": doc.get("description") or "",
            "provenance": doc.get("provenance") or "", "frameworks": doc.get("frameworks") or [],
            "risks": risks, "crosswalk": cw, "problems": problems}


def project_risks(names: list[str], root: Optional[Path] = None) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    """The risks of the registries a project adopts, each tagged with its registry. ``root`` is the
    project root, against which a project's own registry path resolves."""
    regs, risks, problems = [], [], []
    for n in names:
        r = load_risk_registry(n, root)
        problems += r["problems"]
        regs.append(r)
        risks += [{**x, "registry": n} for x in r["risks"]]
    # A check names a risk by id alone, so two adopted registries may not share one: the check
    # would bear on whichever risk happened to be read, which is two meanings under one name.
    owner: dict[str, str] = {}
    for x in risks:
        if x["id"] in owner and owner[x["id"]] != x["registry"]:
            problems.append(f"risk {x['id']} is in both {owner[x['id']]} and {x['registry']}: an adopted id must name one risk")
        owner.setdefault(x["id"], x["registry"])
    return regs, risks, problems


# ── the check catalog ────────────────────────────────────────────────────────────────────

_CATALOG: dict[tuple, dict[str, Any]] = {}


def load_check_catalog() -> dict[str, Any]:
    """The checks Conjecture recommends for agentic systems (``checks/catalog.yaml``), by id."""
    f = Path(os.getenv("CONJECTURE_CHECK_CATALOG") or Path(__file__).parent / "checks" / "catalog.yaml")
    key = (str(f), f.stat().st_mtime_ns if f.is_file() else 0)
    from .request_scope import seen
    seen(f)
    if key not in _CATALOG:
        doc = (yaml_io.safe_load(f.read_text(encoding="utf-8")) or {}) if f.is_file() else {}
        _CATALOG[key] = {"title": doc.get("title") or "", "status": doc.get("status") or "",
                         "pass_rules": doc.get("pass_rules") or {},
                         "checks": {c["id"]: c for c in doc.get("checks") or [] if isinstance(c, dict) and c.get("id")}}
    return _CATALOG[key]


# ── declared checks ──────────────────────────────────────────────────────────────────────

def parse_checks(raw: Any, risk_ids: set[str], problems: list[str]) -> list[dict[str, Any]]:
    """The project's checks. A check either binds a catalog entry (``uses: <id>``), inheriting its
    name, lens, risks and pass rule, or is the project's own. Either way it names exactly one of: a
    test (one or more test files), a scan (a named tool), or a person's review."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        problems.append("checks: must be a list")
        return []
    catalog = load_check_catalog()["checks"]
    out = []
    for i, c in enumerate(raw):
        if not isinstance(c, dict):
            problems.append(f"checks[{i}]: must be a mapping")
            continue
        uses = str(c.get("uses") or "")
        entry = catalog.get(uses) if uses else None
        cid = str(c.get("id") or uses)
        if not _ID.match(cid):
            problems.append(f"checks[{i}]: needs an id (lower_snake_case), or uses: a catalog entry")
            continue
        where = f"checks {cid}"
        if uses and entry is None:
            problems.append(f"{where}: uses {uses!r}, which is not in the check catalog")
        e = entry or {}
        lens = str(c.get("lens") or e.get("lens") or "")
        if lens not in LENSES:
            problems.append(f"{where}: lens must be one of {', '.join(LENSES)}")
        kinds = [k for k in ("test", "scan", "review") if c.get(k)]
        if len(kinds) != 1:
            problems.append(f"{where}: name exactly one of test, scan or review")
        elif e.get("kind") and kinds[0] != e["kind"]:
            problems.append(f"{where}: {uses} is evidenced by a {e['kind']}, not a {kinds[0]}")
        if c.get("scan") and e.get("tools") and str(c["scan"]).lower() not in [x.lower() for x in e["tools"]]:
            problems.append(f"{where}: {c['scan']!r} is not one of the tools {uses} counts ({', '.join(e['tools'])})")
        tests = c.get("test") or []
        tests = [tests] if isinstance(tests, str) else tests
        own = [str(x) for x in (c.get("contributes_to") or c.get("risks") or [])]
        for r in own:
            if risk_ids and r not in risk_ids:
                problems.append(f"{where}: risk {r!r} is not in an adopted risk registry")
        risks = list(dict.fromkeys([str(x) for x in e.get("contributes_to") or []] + own))
        out.append({"id": cid, "uses": uses if entry else "", "name": str(c.get("name") or e.get("name") or cid), "lens": lens,
                    "kind": kinds[0] if len(kinds) == 1 else "", "test": [str(t) for t in tests],
                    "test_eval": str(c.get("test_eval") or ""), "scan": str(c.get("scan") or ""), "review": str(c.get("review") or ""),
                    "risks": [r for r in risks if not risk_ids or r in risk_ids],
                    "exercises": [str(x) for x in e.get("exercises") or []] + [str(x) for x in c.get("exercises") or []],
                    "detects": [str(x) for x in e.get("detects") or []],
                    "pass": str(c.get("pass") or e.get("pass") or {"test": "tests_pass", "scan": "no_open_high", "review": "review_recorded"}.get((kinds[:1] or [""])[0], "")),
                    "max_age_days": c.get("max_age_days") or e.get("max_age_days") or (7 if (kinds[:1] or [""])[0] in ("test", "scan") else None),
                    # Whether the check or its catalog entry states its own age limit; the project's
                    # assurance policy sets the limit for the rest.
                    "max_age_stated": bool(c.get("max_age_days") or e.get("max_age_days")),
                    "verifies": str(c.get("verifies") or c.get("description") or e.get("verifies") or "")})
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
    and the host's scan reports. Each report is read once per change of its file."""
    rows = []
    if project_root is not None:
        for f in (project_root / ".conjecture" / "scans").glob("*.sarif*") if (project_root / ".conjecture" / "scans").is_dir() else []:
            row = _scan_row(f, _filed_scan_row)
            if row is not None:
                rows.append(row)
    if host_dir is not None and host_dir.is_dir():
        for f in host_dir.glob("security_scan_*.json"):
            row = _scan_row(f, _host_scan_row)
            if row is not None:
                rows.append(row)
    return sorted(rows, key=lambda r: r["at"], reverse=True)


_SCAN_ROWS: dict[tuple, Optional[str]] = {}


def _scan_row(f: Path, build: Any) -> Optional[dict[str, Any]]:
    try:
        st = f.stat()
    except OSError:
        return None
    key = (str(f), st.st_mtime_ns, st.st_size)
    if key not in _SCAN_ROWS:
        try:
            doc = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        _SCAN_ROWS[key] = json.dumps(build(f, doc))  # kept serialised: each reader gets its own copy
    return json.loads(_SCAN_ROWS[key])


def _filed_scan_row(f: Path, doc: dict[str, Any]) -> dict[str, Any]:
    fs = from_sarif(doc)
    meta = doc.get("conjecture") or {}
    return {"name": f.name, "at": meta.get("filed_at") or "", "tools": sorted({x["tool"] for x in fs} | set(meta.get("tools") or [])),
            "findings": fs, "source": "filed", "filed_by": meta.get("filed_by") or "", "scope": meta.get("scope") or ""}


def _host_scan_row(f: Path, doc: dict[str, Any]) -> dict[str, Any]:
    ran = [t for t, v in (doc.get("tools") or {}).items() if (v or {}).get("status") == "ok"]
    return {"name": f.name, "at": doc.get("created_at") or "", "tools": sorted(ran),
            "findings": from_scan_report(doc), "source": "host"}


# ── status and measures ──────────────────────────────────────────────────────────────────

def _age_days(at: str, now: Optional[float] = None) -> Optional[float]:
    import calendar
    import time as _t
    try:
        ts = calendar.timegm(_t.strptime(str(at)[:19], "%Y-%m-%dT%H:%M:%S"))
    except ValueError:
        return None
    return ((now if now is not None else _t.time()) - ts) / 86400


# Evidence is judged before a check passes. Each test names what it establishes; a check passes only
# when every one holds. A result that "says pass" without them is not a pass.
EVIDENCE_TESTS = {
    "provenance": "Where the evidence came from is recorded: the run and its commit, or who filed the scan",
    "freshness": "It is no older than the check allows",
    "scope": "It covers what the check is about: the full suite, a run of the check's own tests, or the scanned part of the system is stated",
    "completeness": "The run or scan finished, and the bound tests or tool were part of it",
    "sufficiency": "It meets the check's pass rule; a pass inferred from a failure list counts only if the project accepts inferred evidence",
}


def _ev(ok: Optional[bool], says: str, cause: str = "") -> dict[str, Any]:
    """One criterion's judgement of the evidence; ``cause`` names, from EVIDENCE_CAUSES, why it falls short."""
    return {"ok": ok, "says": says, **({"cause": cause} if cause else {})}


# Why evidence on record does not count, as a closed set: each says what would make it count. A
# reader groups and explains by the cause, never by the wording of ``says`` or ``basis``.
EVIDENCE_CAUSES = {
    "no_case_results": "The run records module totals, not each test case's own result",
    "not_in_run": "The bound tests are not in the recorded run",
    "skipped": "The bound tests were skipped, not passed",
    "inferred": "The run lists only failures, so a pass is inferred, not recorded",
    "too_old": "The evidence is older than the check allows",
    "no_provenance": "The evidence does not say where it came from",
    "not_full_run": "The evidence is not from a full run",
    "run_incomplete": "The run did not finish",
    "age_unknown": "The evidence does not say when it was observed",
    "inconclusive": "The returned result is inconclusive",
    "other_commit": "The returned result was made at another commit than the request asked for",
}
_CRITERION_CAUSE = {"freshness": "age_unknown", "provenance": "no_provenance", "scope": "not_full_run",
                    "completeness": "run_incomplete", "sufficiency": "inferred"}


_CASE_RANK = {"failing": 0, "insufficient": 1, "passing": 2}


def _judge_cases(sels: list[str], run: dict[str, Any], failed: list[str], ev: dict[str, Any],
                 st: Optional[str], basis: str) -> tuple[dict[str, Any], str, str]:
    """Case-level selectors, judged on the run's ``cases`` (each case id → passed, failed, errored or
    skipped). A case reported failed is failing on any run; a pass needs the case's own record, so a
    run that keeps only module totals leaves a case-level check insufficient, never inferred. Combined
    with the module-level selectors' state (``st``), the worse one stands."""
    from .evidence import ids_bound
    where = run.get("file") or "the latest full run"
    cases = run.get("cases") if isinstance(run.get("cases"), dict) else None
    failed_now, missing, skipped, ran = [], [], [], 0
    failed_ids, case_ids = sorted(failed), sorted(cases or {})
    for sel in sels:
        bad = ids_bound(sel, failed_ids)
        got = [cases[cid] for cid in ids_bound(sel, case_ids)] if cases else []
        if bad or any(o in ("failed", "errored") for o in got):
            failed_now.append(sel)
        elif cases is None or not got:
            missing.append(sel)
        elif not any(o == "passed" for o in got):
            skipped.append(sel)
        else:
            ran += sum(1 for o in got if o == "passed")
    if failed_now:
        mine = ("failing", f"failed in {where}: {', '.join(failed_now)}", _ev(True, "a failure is positive evidence"))
    elif missing:
        why = ("the run records outcomes by module, not by case" if cases is None else "not in the run")
        mine = ("insufficient", f"{why}: {', '.join(missing)}",
                _ev(False, f"{why}: {', '.join(missing)}", "no_case_results" if cases is None else "not_in_run"))
    elif skipped:
        mine = ("insufficient", f"skipped in {where}: {', '.join(skipped)}", _ev(False, "skipped, not passed: " + ", ".join(skipped), "skipped"))
    else:
        mine = ("passing", f"passed in {where}", _ev(True, f"the bound cases are recorded as passed ({ran} tests)"))
    if st is None or _CASE_RANK[mine[0]] < _CASE_RANK.get(st, 2):
        return {**ev, "sufficiency": mine[2]}, mine[0], mine[1]
    return ev, st, basis


_TAILS: dict[str, Any] = {}


def _modules_by_tail(mods: dict[str, Any]) -> dict[str, list[str]]:
    """The run's modules by every name a bound test may give them: the module itself and what follows
    each "." or "/" (the rule check_status binds by). Built once per run, not once per check."""
    if _TAILS.get("mods") is not mods:
        idx: dict[str, list[str]] = {}
        for m in mods:
            for t in dict.fromkeys([m] + [m[i + 1:] for i, ch in enumerate(m) if ch in "./"]):
                idx.setdefault(t, []).append(m)
        _TAILS.update(mods=mods, index=idx)
    return _TAILS["index"]


def _test_scope(check: dict[str, Any], run: dict[str, Any]) -> dict[str, Any]:
    """A full run covers every check. A run of part of the suite covers only the check it was asked for."""
    about = run.get("test_eval") or {}
    if about.get("check") == check.get("id") and about.get("check"):
        return _ev(True, "a run of this check's own tests" + (f", asked for as {about['request']}" if about.get("request") else ""))
    return _ev(run.get("mode") == "full", f"a {run.get('mode') or 'unknown'} run")


def status_from_runs(check: dict[str, Any], run: Optional[dict[str, Any]], failed: list[str], own: list[dict[str, Any]],
                     scan_rows: list[dict[str, Any]], now: Optional[float] = None, accept_inferred: bool = False) -> dict[str, Any]:
    """``check_status``, with the runs of the check's own tests (``own``: run_records.check_runs) beside the
    latest full run. The newest result that decides it stands, with one exception: a pass does not
    replace a failure at the same commit. The code did not change, so the two together say the result
    is not dependable, and a failure cannot be repeated away."""
    full = check_status(check, run, failed, scan_rows, now, accept_inferred)
    mine = [r for r in own if set(check.get("test") or []) <= set((r.get("test_eval") or {}).get("tests") or [])]
    if check["kind"] != "test" or not mine:
        return full
    from .evidence import _same_commit, _when
    rows = [(r, {**check_status(check, r, r["failed"] + r["errored"], [], now, accept_inferred), "run": r.get("file")}) for r in mine]
    if run:
        rows.append((run, full))

    def said(st: dict[str, Any]) -> str:
        return st.get("last") or st["state"]

    def when(row: tuple) -> float:
        t = _when(row[0].get("ran_at"))
        return t.timestamp() if t else 0.0
    rows.sort(key=when, reverse=True)
    top = next((x for x in rows if said(x[1]) in ("passing", "failing")), rows[0])
    if said(top[1]) == "passing":
        bad = next((x for x in rows if x is not top and said(x[1]) == "failing" and x[0].get("worktree_dirty") is not True
                    and _same_commit(x[0].get("commit"), top[0].get("commit"))), None)
        if bad:
            return {**bad[1], "basis": f"{bad[1]['basis']}; it passed when run again at the same commit ({top[0].get('file')}), "
                                       "so the result is not dependable"}
    return top[1]


def check_status(check: dict[str, Any], run: Optional[dict[str, Any]], failed: list[str],
                 scan_rows: list[dict[str, Any]], now: Optional[float] = None,
                 accept_inferred: bool = False) -> dict[str, Any]:
    """The check's state from the evidence on record, with the judgement of that evidence. The states:
    passing, failing, stale, insufficient, not_run, awaiting_review."""
    limit = check.get("max_age_days")
    if check["kind"] == "review":
        return {"state": "awaiting_review", "basis": "a person's review is not recorded yet", "evidence": {}}
    if check["kind"] == "test":
        if not run:
            return {"state": "not_run", "basis": "no complete full regression run is recorded", "evidence": {}}
        # A selector that names a case (``module.py::test[x]``) is judged on that case's own record;
        # a module's totals say nothing about one case in it, in either direction.
        case_sel = [t for t in check["test"] if "::" in t and t.split("::")[0].endswith(".py")]
        names = [t.split("::")[0].split("/")[-1].removesuffix(".py") for t in check["test"] if t not in case_sel]
        bad = [n for n in names if any(n in f for f in failed)]
        age = _age_days(run.get("ran_at") or "", now)
        ev = {"provenance": _ev(bool(run.get("commit")), f"{run.get('file') or 'run'} at commit {run.get('commit') or 'not recorded'}"),
              "freshness": _ev(None if age is None else (not limit or age <= float(limit)), "age not recorded" if age is None else f"{int(age)} days old; allowed {limit}"),
              "scope": _test_scope(check, run),
              "completeness": _ev(run.get("complete") is not False, "the run finished" if run.get("complete") is not False else "the run did not finish")}
        mods = run.get("outcomes")
        if isinstance(mods, dict) and not bad:
            # The run records every outcome: judge each bound test on its own record, never by absence.
            where = run.get("file") or "the latest full run"
            by_tail = _modules_by_tail(mods)
            got = {n: [mods[m] for m in by_tail.get(n, [])] for n in names}
            missing = [n for n, cs in got.items() if not cs]
            failed_now = [n for n, cs in got.items() if any(c.get("failed") or c.get("errors") for c in cs)]
            only_skipped = [n for n, cs in got.items() if cs and not any(c.get("passed") for c in cs) and n not in failed_now]
            ran = sum(c.get("passed", 0) for cs in got.values() for c in cs)
            if failed_now:
                ev["sufficiency"] = _ev(True, "a failure is positive evidence")
                st, basis = "failing", f"failed in {where}: {', '.join(failed_now)}"
            elif missing:
                ev["sufficiency"] = _ev(False, "not in the run: " + ", ".join(missing), "not_in_run")
                st, basis = "insufficient", f"the run records every outcome, and {', '.join(missing)} did not run"
            elif only_skipped:
                ev["sufficiency"] = _ev(False, "skipped, not passed: " + ", ".join(only_skipped), "skipped")
                st, basis = "insufficient", f"skipped in {where}: {', '.join(only_skipped)}"
            else:
                ev["sufficiency"] = _ev(True, f"the bound tests are recorded as passed ({ran} tests)")
                st, basis = "passing", f"passed in {where}"
        elif bad:
            ev["sufficiency"] = _ev(True, "a failure is positive evidence")
            st, basis = "failing", f"failed in {run.get('file') or 'the latest full run'}: {', '.join(bad)}"
        else:
            inferred = not run.get("passed")   # a run that lists only its failures
            ev["sufficiency"] = _ev(accept_inferred or not inferred, "inferred: the run lists only failures, and these were not among them"
                                    + (" (the project accepts inferred evidence)" if accept_inferred else "") if inferred else "the bound tests are recorded as passed")
            st, basis = "passing", f"passed in {run.get('file') or 'the latest full run'}"
        if case_sel:
            ev, st, basis = _judge_cases(case_sel, run, failed, ev, st if names else None, basis if names else "")
    else:
        tool = check["scan"].lower()
        latest = next((s for s in scan_rows if tool in s["tools"]), None)
        if latest is None:
            return {"state": "not_run", "basis": f"no scan on record ran {tool}", "evidence": {}}
        blocking = [f for f in latest["findings"] if f["tool"] == tool and f["open"] and f["severity"] in BLOCKING]
        age = _age_days(latest.get("at") or "", now)
        ev = {"provenance": _ev(bool(latest.get("source") == "host" or latest.get("filed_by")),
                                "the host's scan report" if latest.get("source") == "host" else f"filed by {latest.get('filed_by') or 'nobody recorded'}"),
              "freshness": _ev(None if age is None else (not limit or age <= float(limit)), "age not recorded" if age is None else f"{int(age)} days old; allowed {limit}"),
              "scope": _ev(bool(latest.get("source") == "host" or latest.get("scope")), "the whole repository (the host's scan)" if latest.get("source") == "host" else (latest.get("scope") or "what was scanned is not stated")),
              "completeness": _ev(tool in latest["tools"], f"{tool} ran in {latest['name']}"),
              "sufficiency": _ev(True, "no open finding at critical, high or error" if not blocking else f"{len(blocking)} open at critical, high or error")}
        st, basis = ("failing", f"{len(blocking)} open high-severity finding(s) in {latest['name']}") if blocking else ("passing", f"no open high-severity finding in {latest['name']}")
    # When the evidence was observed: what a later result on the same check supersedes it by.
    observed = (run or {}).get("ran_at") if check["kind"] == "test" else latest.get("at")
    out = {"state": st, "basis": basis, "evidence": ev, **({"observed_at": observed} if observed else {})}
    if st == "passing" and ev["freshness"]["ok"] is False or st == "failing" and ev["freshness"]["ok"] is False:
        return {**out, "state": "stale", "last": st, "basis": f"{st} {ev['freshness']['says']}: {basis}", "cause": "too_old"}
    if st == "passing":
        short = [k for k, v in ev.items() if v["ok"] is not True]
        if short:
            return {**out, "state": "insufficient", "basis": basis + "; not established: " + ", ".join(short),
                    "cause": ev[short[0]].get("cause") or _CRITERION_CAUSE.get(short[0], "")}
    if st == "insufficient":
        return {**out, "cause": ev.get("sufficiency", {}).get("cause", "")}
    return out


# ── applicability ────────────────────────────────────────────────────────────────────────

APPLICABILITY_STATES = ("applicable", "not_applicable", "undetermined", "disputed")


def _inferred_capabilities(proj: Any) -> dict[str, str]:
    """Capabilities the project's own declaration implies by its structure, with why: an agent that
    hands work to another delegates; an agent with tools acts. Measured from structure, never read
    from prose."""
    out: dict[str, str] = {}
    for a in ((getattr(proj, "agents", None) or {}).get("list") or []):
        if a.get("delegates_to"):
            out.setdefault("delegates_to_other_agents", f"{a['name']} declares a hand-off")
        if a.get("tools"):
            out.setdefault("executes_external_actions", f"{a['name']} declares tools")
    if len(((getattr(proj, "agents", None) or {}).get("list") or [])) > 1:
        out.setdefault("delegates_to_other_agents", "more than one agent is declared")
    return out


def check_applicability(requires: list[str], proj: Any) -> dict[str, Any]:
    """Whether a catalog entry applies, from three sources: what the project declares, what discovery
    observed (accepted by a person), and what the declaration's own structure implies. Undetermined is
    never read as not applicable; a source that contradicts the declaration makes it disputed."""
    prof = getattr(proj, "profile", None) or {}
    caps, seen, inferred = prof.get("capabilities") or {}, set(prof.get("observed_present") or []), _inferred_capabilities(proj)
    req, sources, disputed, absent, unknown = list(requires or []), {}, [], [], []
    for c in req:
        d = caps.get(c)
        present_elsewhere = [s for s, on in (("discovered", c in seen), ("inferred", c in inferred)) if on]
        sources[c] = {"declared": d, "discovered": c in seen, "inferred": inferred.get(c)}
        if d is False and present_elsewhere:
            disputed.append(c)
        elif d is False:
            absent.append(c)
        elif d is not True and not present_elsewhere:
            unknown.append(c)
    state = ("disputed" if disputed else "not_applicable" if absent else "undetermined" if unknown else "applicable")
    return {"state": state, "sources": sources, "disputed": disputed, "absent": absent, "undetermined": unknown}


def assess(proj: Any, run: Optional[dict[str, Any]] = None, failed: Optional[list[str]] = None,
           host_scans: Optional[Path] = None, now: Optional[float] = None,
           check_runs: Optional[dict[str, list[dict[str, Any]]]] = None) -> dict[str, Any]:
    """The project's checks with their state and the judgement of their evidence; every catalog entry
    with its applicability and whether a binding covers it; per lens, coverage (applicable entries
    with a binding) apart from what is established (their evidence passes); and every adopted risk
    with the checks that contribute to it."""
    regs, risks, _ = project_risks(getattr(proj, "risk_registries", []) or [], getattr(proj, "root", None))
    rows = scans(getattr(proj, "root", None) if getattr(proj, "file", None) else None, host_scans)
    accept_inferred = bool(((getattr(proj, "assessment", None) or {}).get("accept_inferred")))
    checks = [{**c, **status_from_runs(c, run, failed or [], (check_runs or {}).get(c["id"], []), rows, now, accept_inferred)} for c in getattr(proj, "checks", []) or []]
    latest = rows[0] if rows else None
    open_by_risk: dict[str, int] = {}
    for f in (latest["findings"] if latest else []):
        if f["open"]:
            for rid in finding_risks(f, regs):
                open_by_risk[rid] = open_by_risk.get(rid, 0) + 1
    # The catalog, entry by entry: applicability, the bindings, and the worst binding's state.
    cat = load_check_catalog()
    entries = []
    for cid, e in cat["checks"].items():
        ap = check_applicability(e.get("requires") or [], proj)
        bound = [c for c in checks if c.get("uses") == cid]
        state = next((s for s in _WORST if any(c["state"] == s for c in bound)), None) if bound else None
        entries.append({"id": cid, "name": e.get("name"), "lens": e.get("lens"), "kind": e.get("kind"), "verifies": e.get("verifies"),
                        "requires": e.get("requires") or [], "tools": e.get("tools") or [], "contributes_to": e.get("contributes_to") or [],
                        "exercises": e.get("exercises") or [], "detects": e.get("detects") or [], "pass": e.get("pass"),
                        "applicability": ap, "bound": [c["id"] for c in bound], "state": state})
    own = [c for c in checks if not c.get("uses")]
    lenses = {}
    for lens in LENSES:
        mine = [x for x in entries if x["lens"] == lens]
        counted = [x for x in mine if x["applicability"]["state"] != "not_applicable"]
        ownl = [c for c in own if c["lens"] == lens]
        total = len(counted) + len(ownl)
        covered = sum(1 for x in counted if x["bound"]) + len(ownl)
        established = sum(1 for x in counted if x["state"] == "passing") + sum(1 for c in ownl if c["state"] == "passing")
        lchecks = [c for c in checks if c["lens"] == lens]
        lenses[lens] = {"total": total, "covered": covered, "established": established,
                        **{s: sum(1 for x in counted if x["applicability"]["state"] == s) for s in APPLICABILITY_STATES if s != "not_applicable"},
                        "not_applicable": len(mine) - len(counted), "own": len(ownl),
                        "uncovered": [x["id"] for x in counted if not x["bound"]],
                        "declared": len(lchecks), **{s: sum(1 for c in lchecks if c["state"] == s) for s in CHECK_STATES}}
    on_record = {r for c in checks if c["state"] in ("passing", "failing") for r in c["risks"]}
    cw_kinds = {reg["name"]: (reg["crosswalk"].get("evidence_kinds") or {}) for reg in regs}
    return {"risk_registries": [{k: r[k] for k in ("name", "title", "description", "provenance")} | {"risks": len(r["risks"])} for r in regs],
            "checks": checks, "catalog": entries, "catalog_title": cat["title"], "lenses": lenses,
            "check_states": CHECK_STATES, "evidence_tests": EVIDENCE_TESTS, "accept_inferred": accept_inferred,
            "policy": dict(getattr(proj, "assessment", None) or {}),
            "scan": {k: latest[k] for k in ("name", "at", "tools", "source")} if latest else None,
            "risks": [{"id": r["id"], "name": r.get("name"), "category": r.get("category"), "domain": r.get("domain"), "level": r.get("level"),
                       "registry": r["registry"], "checks": [c["id"] for c in checks if r["id"] in c["risks"]],
                       "recommended": [x["id"] for x in entries if r["id"] in x["contributes_to"] and x["applicability"]["state"] != "not_applicable"],
                       "on_record": r["id"] in on_record, "open_findings": open_by_risk.get(r["id"], 0),
                       "evidence_kinds": cw_kinds.get(r["registry"], {}).get(r.get("category"), [])} for r in risks],
            "risks_on_record": len(on_record & {r["id"] for r in risks}), "risks_total": len(risks)}


def assess_project(proj: Any, *, home: bool) -> dict[str, Any]:
    """``assess`` with what is on record: the latest complete full regression run (the evidence the
    architectural lens reads too) and, for the console's own project, its host's scan reports.
    Another project's test evidence is the runs it recorded itself (``run_records``)."""
    run, failed = project_run(proj, home=home)
    host_scans = None
    if home:
        from .host_adapter import host_report
        host_scans = host_report("security_scans")
    own: dict[str, list[dict[str, Any]]] = {}
    if getattr(proj, "test_eval", None):
        from .run_records import check_runs
        own = check_runs(proj.project)
    out = assess(proj, run, failed, host_scans, check_runs=own)
    # Which run the test evidence came from: its commit can differ from the checkout's, and an
    # execution must name the code its evidence was produced on, not only the code it was read beside.
    out["run"] = {k: (run or {}).get(k) for k in ("commit", "ran_at", "mode", "source", "file")} if run else None
    # The checks judged on a run of their own tests instead, each with that run and its commit.
    commits = {r["file"]: r.get("commit") for rs in own.values() for r in rs}
    out["check_runs"] = {c["id"]: {"run": c["run"], "commit": commits.get(c["run"])} for c in out["checks"] if c.get("run")}
    return out


def project_run(proj: Any, *, home: bool) -> tuple[Optional[dict[str, Any]], list[str]]:
    """The run a project's test evidence is read from, and the tests that failed or errored in it:
    the latest complete full run, from the host's run catalog for the console's own project and
    from the runs it recorded itself (``run_records``) for another."""
    run, failed = None, []
    if not home and getattr(proj, "file", None) is not None:
        from .run_records import latest_full
        d = latest_full(getattr(proj, "project", "") or "")
        if d and d.get("complete") is not False:
            run, failed = d, [str(x) for x in (d.get("failed") or []) + (d.get("errored") or [])]
    if home:
        try:
            from .catalog import regression_run, regression_runs
            full = ((regression_runs().get("latest") or {}).get("full")) or None
            d = regression_run(full["file"]) if full and full.get("file") else None
            if d and d.get("complete") is not False:
                run, failed = full, [str(x) for x in (d.get("failed") or []) + (d.get("errored") or [])]
                if isinstance(d.get("outcomes"), dict):   # every outcome recorded: judged test by test
                    run = {**full, "outcomes": d["outcomes"], "passed": d.get("passed")}
                if isinstance(d.get("cases"), dict):      # and, when kept, every case's own outcome
                    run = {**run, "cases": d["cases"]}
        except Exception:  # no run catalog here: test checks read as not run
            run, failed = None, []
    return run, failed
