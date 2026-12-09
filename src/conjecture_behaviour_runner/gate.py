"""Release gates — does the evidence satisfy the declared release criteria?

A pipeline runs its tests, evals and scanners, then asks the gate. The gate reads the project's
knowledge (rules, failure modes) and its release criteria from Git, binds the pipeline's evidence to
the checks those name (``evidence.py``), and returns one decision with the chain that explains it:

    principle (rule) → [risk, slice 2] → failure mode → check → evidence → status → decision

It runs nothing, deploys nothing and calls no model. Decisions and exit codes:

    MET 0 · MET_WITH_WARNINGS 0 · NOT_MET 1 (refuted) · usage 2 · INSUFFICIENT 3 (not known) ·
    UNDECIDABLE 4 (invalid inputs or an internal error — a crash never exits 1)

Release criteria (``release:`` in the project file, or ``--criteria``)::

    version: 1
    defaults:
      scope: [rules, failure_modes]
      levels: {unlinked: advisory}     # a mode no rule guards
      on_unverified: warn              # a required subject that names no check: block | warn | info
      evidence: {commit: same, max_age: 1d, accept_inferred: false, accept_asserted: true}
    gates:
      merge: {description: ..., enforcement: enforcing}      # enforcing | advisory
      deploy: {evidence: {commit: ancestor, max_age: 36h}}
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import subprocess
from pathlib import Path
from typing import Any, Optional

import yaml

from conjecture_behaviour_runner import evidence as ev
from . import yaml_io

__all__ = ["evaluate", "requirements", "load_criteria", "EXIT", "SCHEMA", "markdown"]

SCHEMA = "conjecture.gate/1"
EXIT = {"MET": 0, "MET_WITH_WARNINGS": 0, "NOT_MET": 1, "INSUFFICIENT": 3, "UNDECIDABLE": 4}
LEVELS = ("required", "recommended", "advisory")
EFFECT = {"required": "block", "recommended": "warn", "advisory": "info"}
_INSUFFICIENT = ("missing", "other_commit", "stale", "incomplete", "inferred", "unverified")
_RANK = {"failed": 0, "missing": 1, "other_commit": 1, "stale": 1, "incomplete": 1, "inferred": 1, "passed": 2}
_TOP_KEYS = {"version", "defaults", "gates", "approvers", "max_waiver_days", "waivers"}
_EVIDENCE_KEYS = {"commit", "max_age", "accept_inferred", "accept_asserted"}
_GATE_KEYS = {"description", "enforcement", "evidence", "scope"}
NOT_READ = ["risks (declared in a later version: the 'why' above each failure mode is not shown yet)",
            "waivers (a later version; none are applied)", "verdicts (a later version; a person's verdicts are not read)"]


class CriteriaError(ValueError):
    pass


def _criteria_path(proj, override: Optional[str]) -> Path:
    if override:
        return Path(override)
    if proj.file is None:
        raise CriteriaError("no project file (run: conjecture registry init)")
    cfg = yaml_io.safe_load(proj.file.read_text(encoding="utf-8")) or {}
    ref = cfg.get("release") if isinstance(cfg, dict) else None
    if not ref:
        raise CriteriaError("the project declares no release criteria (add `release: <file>` to the project file)")
    return proj.root / str(ref)


def load_criteria(proj, override: Optional[str] = None) -> tuple[dict[str, Any], Path, str]:
    """(criteria, path, digest). Raises CriteriaError on anything the gate cannot trust."""
    path = _criteria_path(proj, override)
    if not path.is_file():
        raise CriteriaError(f"release criteria not found: {path}")
    raw = path.read_bytes()
    try:
        c = yaml_io.safe_load(raw) or {}
    except yaml.YAMLError as e:
        raise CriteriaError(f"{path.name}: not YAML ({e.__class__.__name__})") from e
    if not isinstance(c, dict):
        raise CriteriaError(f"{path.name}: must be a mapping")
    unknown = set(c) - _TOP_KEYS
    if unknown:
        raise CriteriaError(f"{path.name}: unknown keys {sorted(unknown)}")
    v = c.get("version", 1)
    if type(v) is not int or v != 1:
        raise CriteriaError(f"{path.name}: version {v!r} is not one this gate understands (1)")
    d = c.get("defaults") or {}
    for k, v in (("on_unverified", d.get("on_unverified", "warn")),):
        if v not in ("block", "warn", "info"):
            raise CriteriaError(f"defaults.{k} must be block, warn or info, not {v!r}")
    lv = (d.get("levels") or {}).get("unlinked", "advisory")
    if lv not in LEVELS:
        raise CriteriaError(f"defaults.levels.unlinked must be one of {', '.join(LEVELS)}")
    gates = c.get("gates") or {}
    if not isinstance(gates, dict) or not gates:
        raise CriteriaError(f"{path.name}: declares no gates")
    for name, g in gates.items():
        g = g or {}
        if set(g) - _GATE_KEYS:
            raise CriteriaError(f"gate {name}: unknown keys {sorted(set(g) - _GATE_KEYS)}")
        if g.get("enforcement", "enforcing") not in ("enforcing", "advisory"):
            raise CriteriaError(f"gate {name}: enforcement must be enforcing or advisory")
    for where, e in [("defaults", d.get("evidence") or {})] + [(n, (g or {}).get("evidence") or {}) for n, g in gates.items()]:
        if set(e) - _EVIDENCE_KEYS:
            raise CriteriaError(f"{where}.evidence: unknown keys {sorted(set(e) - _EVIDENCE_KEYS)}")
        if e.get("commit", "same") not in ("same", "ancestor"):
            raise CriteriaError(f"{where}.evidence.commit must be same or ancestor")
        for k in ("accept_inferred", "accept_asserted"):
            if k in e and not isinstance(e[k], bool):
                raise CriteriaError(f"{where}.evidence.{k} must be true or false, not {e[k]!r}")
        try:
            ev.parse_age(e.get("max_age"))
        except ValueError as x:
            raise CriteriaError(f"{where}.evidence.max_age: {x}") from x
    for where, sc in [("defaults", d.get("scope"))] + [(n, (g or {}).get("scope")) for n, g in gates.items()]:
        if sc is not None and (not isinstance(sc, list) or set(sc) - {"rules", "failure_modes"}):
            raise CriteriaError(f"{where}.scope must list rules and/or failure_modes")
    return c, path, hashlib.sha256(raw).hexdigest()[:16]


def _trusted(proj) -> None:
    """A gate judges only a project that loads cleanly. A missing or unreadable source, a dropped rule
    or an unknown guard changes what is judged, so the decision could not be trusted. A
    reference to a check that does not exist is the exception: the gate reports it as missing evidence."""
    if proj.file is None or not Path(proj.file).is_file():
        raise CriteriaError(proj.problems[0] if proj.problems else "no project file")
    fatal = [p for p in proj.problems if p not in set(proj.dangling)]
    if fatal:
        raise CriteriaError("the project does not load cleanly: " + "; ".join(fatal[:5])
                            + (f" (and {len(fatal) - 5} more)" if len(fatal) > 5 else ""))


def _gate(c: dict[str, Any], name: str) -> dict[str, Any]:
    gates = c.get("gates") or {}
    if name not in gates:
        raise CriteriaError(f"no gate {name!r} (declared: {', '.join(gates)})")
    g, d = gates[name] or {}, c.get("defaults") or {}
    rules = {"commit": "same", "max_age": "1d", "accept_inferred": False, "accept_asserted": True,
             **(d.get("evidence") or {}), **(g.get("evidence") or {})}
    rules["max_age_text"] = rules.get("max_age")
    rules["max_age"] = ev.parse_age(rules.get("max_age"))
    return {"name": name, "description": g.get("description") or "", "enforcement": g.get("enforcement", "enforcing"),
            "scope": g.get("scope") or d.get("scope") or ["rules", "failure_modes"], "evidence": rules,
            "on_unverified": d.get("on_unverified", "warn"),
            "unlinked": (d.get("levels") or {}).get("unlinked", "advisory")}


def _subjects(proj, gate: dict[str, Any]) -> list[dict[str, Any]]:
    """What the gate judges, with each one's level and the reasons for it (the 'why required')."""
    from conjecture_behaviour_runner.registry import applicability
    out = []
    guarded: dict[str, list[dict[str, Any]]] = {}
    for r in proj.rules:
        for g in r.get("guards") or []:
            guarded.setdefault(g, []).append(r)
    if "rules" in gate["scope"]:
        for r in proj.rules:
            out.append({"type": "rule", "key": r["key"], "name": r["key"].replace("_", " "),
                        "statement": r["principle"], "level": r["enforcement"],
                        "why": [f"the constitution states it with enforcement {r['enforcement']}"],
                        "checks": list(r["enforced_by"]), "absent_checks": list(r.get("enforced_by_missing") or []),
                        "chain": {"principle": r["key"], "guards": r.get("guards") or []}})
    if "failure_modes" in gate["scope"]:
        for m in proj.modes:
            appl = applicability(m.get("requires") or [], proj.profile, m.get("requires_any"))["applies_to_system"]
            by = guarded.get(m["key"], [])
            if by:
                level = min((r["enforcement"] for r in by), key=LEVELS.index)
                why = [f"guarded by the rule {r['key']} ({r['enforcement']})" for r in by]
            else:
                level, why = gate["unlinked"], ["no rule guards it and no risk names it yet"]
            out.append({"type": "failure_mode", "key": m["key"], "name": m["name"], "statement": m.get("definition") or "",
                        "level": level, "why": why, "checks": list(m.get("verified_by") or []), "absent_checks": [],
                        "applies": appl, "chain": {"principles": [r["key"] for r in by], "risks": None,
                                                   "family": m.get("family"), "domain": m.get("domain")}})
    return out


def _git_head(root: Path) -> Optional[str]:
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def _sources(evidence: list[str], run_records: list[str], commit: str, root: Path) -> list[ev.Source]:
    import glob
    out: list[ev.Source] = []
    for spec in evidence:
        path, _, sha = spec.partition("@")
        files = sorted(glob.glob(path, recursive=True)) if any(ch in path for ch in "*?[") else [path]
        if not files or not all(Path(f).is_file() for f in files):
            raise CriteriaError(f"evidence {spec!r} matches no file")
        for f in files:
            out.append(ev.read_junit(Path(f), commit=sha or commit, commit_label="explicit" if sha else "asserted"))
    for spec in run_records:
        files = sorted(glob.glob(spec, recursive=True)) if any(ch in spec for ch in "*?[") else [spec]
        if not files or not all(Path(f).is_file() for f in files):
            raise CriteriaError(f"run record {spec!r} matches no file")
        out += [ev.read_run_record(Path(f)) for f in files]
    return out


def _decide(subjects: list[dict[str, Any]]) -> str:
    live = [s for s in subjects if s["outcome"] != "not_applicable"]
    if not live:
        return "INSUFFICIENT"
    if any(s["outcome"] == "block" and s["status"] == "failed" for s in live):
        return "NOT_MET"
    if any(s["outcome"] == "block" for s in live):
        return "INSUFFICIENT"
    return "MET_WITH_WARNINGS" if any(s["outcome"] == "warn" for s in live) else "MET"


def evaluate(gate_name: str, *, evidence: Optional[list[str]] = None, run_records: Optional[list[str]] = None,
             commit: Optional[str] = None, now: Optional[_dt.datetime] = None, project: Optional[str] = None,
             criteria: Optional[str] = None) -> dict[str, Any]:
    """Judge one gate. Never raises: anything it cannot trust is UNDECIDABLE (exit 4)."""
    from conjecture_behaviour_runner.registry import load_project
    now = now or _dt.datetime.now(_dt.timezone.utc)
    base: dict[str, Any] = {"schema": SCHEMA, "gate": gate_name, "evaluated_at": now.isoformat()}
    try:
        proj = load_project(Path(project) if project else None)
        _trusted(proj)
        c, cpath, digest = load_criteria(proj, criteria)
        gate = _gate(c, gate_name)
        commit_source = "argument"
        if not commit:
            commit, commit_source = _git_head(proj.root), "git HEAD"
        if not commit:
            raise CriteriaError("no commit to judge (pass --commit)")
        sources = _sources(list(evidence or []), list(run_records or []), commit, proj.root)
        if c.get("waivers"):
            proj.problems.append("waivers are declared but not applied by this version of the gate")
        subjects = _subjects(proj, gate)
        for s in subjects:
            if s.get("applies") is False:
                s.update(status="not_applicable", outcome="not_applicable", requirements=[])
                continue
            reqs = [ev.judge(ch, sources, commit=commit, now=now, rules=gate["evidence"], root=proj.root)
                    for ch in s["checks"]]
            reqs += [{"check": ch, "status": "missing", "bound": [],
                      "needs": "the named check does not exist in the repository"} for ch in s["absent_checks"]]
            s["requirements"] = reqs
            if not reqs:
                s["status"] = "unverified"
                eff = EFFECT[s["level"]]
                s["outcome"] = gate["on_unverified"] if eff == "block" else ("info" if eff == "info" else "warn")
                s["needs"] = "a named check (verified_by / enforced_by) that proves it"
            else:
                s["status"] = min((r["status"] for r in reqs), key=lambda st: _RANK[st])
                s["outcome"] = "pass" if s["status"] == "passed" else EFFECT[s["level"]]
        decision = _decide(subjects)
        counts: dict[str, int] = {}
        for s in subjects:
            counts[s["status"]] = counts.get(s["status"], 0) + 1
        advisory = gate["enforcement"] == "advisory"
        return {**base, "decision": decision, "exit_code": 0 if advisory else EXIT[decision], "advisory": advisory,
                "project": proj.project, "commit": {"sha": commit, "source": commit_source},
                "criteria": {"file": str(cpath.relative_to(proj.root)) if cpath.is_relative_to(proj.root) else str(cpath),
                             "digest": digest, "description": gate["description"],
                             "evidence_rules": {**{k: v for k, v in gate["evidence"].items() if k not in ("max_age", "max_age_text")},
                                                "max_age": gate["evidence"].get("max_age_text")}},
                "evidence": [s.summary() for s in sources], "counts": counts,
                "subjects": subjects, "problems": list(proj.problems), "inputs_not_read": NOT_READ}
    except CriteriaError as e:
        return {**base, "decision": "UNDECIDABLE", "exit_code": EXIT["UNDECIDABLE"], "error": str(e)}
    except Exception as e:  # noqa: BLE001 — a crash must never read as "evidence refutes" (exit 1)
        return {**base, "decision": "UNDECIDABLE", "exit_code": EXIT["UNDECIDABLE"],
                "error": f"internal error: {type(e).__name__}: {e}"}


def requirements(gate_name: str, *, project: Optional[str] = None, criteria: Optional[str] = None) -> dict[str, Any]:
    """What evidence this gate will ask for, and why — so a pipeline knows what to produce.
    Runs nothing."""
    from conjecture_behaviour_runner.registry import load_project
    try:
        proj = load_project(Path(project) if project else None)
        _trusted(proj)
        c, _, _ = load_criteria(proj, criteria)
        gate = _gate(c, gate_name)
    except CriteriaError as e:
        return {"ok": False, "error": str(e), "exit_code": EXIT["UNDECIDABLE"]}
    subs = [s for s in _subjects(proj, gate) if s.get("applies") is not False and EFFECT[s["level"]] in ("block", "warn")]
    checks: dict[str, list[str]] = {}
    for s in subs:
        for ch in s["checks"] + s["absent_checks"]:
            checks.setdefault(ch, []).append(f"{s['type']}:{s['key']}")
    return {"ok": True, "gate": gate_name, "exit_code": 0,
            "checks": [{"check": k, "required_by": v, "exists": ev.check_exists(proj.root, k)}
                       for k, v in sorted(checks.items())],
            "unverified": [f"{s['type']}:{s['key']}" for s in subs if not s["checks"] and not s["absent_checks"]]}


_WORD = {"MET": "✅ Met", "MET_WITH_WARNINGS": "⚠️ Met with warnings", "NOT_MET": "❌ Not met",
         "INSUFFICIENT": "❔ Insufficient evidence", "UNDECIDABLE": "⛔ Undecidable"}


def markdown(r: dict[str, Any]) -> str:
    """A summary for a pull request or a CI job page."""
    head = f"## Conjecture gate `{r['gate']}`: {_WORD.get(r['decision'], r['decision'])}"
    if r.get("error"):
        return head + f"\n\n{r['error']}\n"
    lines = [head, ""]
    if r.get("advisory"):
        lines += ["_Advisory gate: the pipeline continues; the decision above is still the honest one._", ""]
    lines += [f"Commit `{r['commit']['sha'][:12]}` ({r['commit']['source']}) · criteria `{r['criteria']['file']}` · "
              f"{len(r['evidence'])} evidence file(s)", ""]
    c = r["counts"]
    lines += ["| passed | failed | missing | other commit | stale | incomplete | inferred | unverified | n/a |",
              "|---|---|---|---|---|---|---|---|---|",
              "| " + " | ".join(str(c.get(k, 0)) for k in ("passed", "failed", "missing", "other_commit", "stale",
                                                           "incomplete", "inferred", "unverified", "not_applicable")) + " |", ""]
    for title, outcome in (("Blocking", "block"), ("Warnings", "warn")):
        rows = [s for s in r["subjects"] if s["outcome"] == outcome]
        if not rows:
            continue
        lines += [f"### {title} ({len(rows)})", "", "| subject | status | why it is required | what would make it sufficient |",
                  "|---|---|---|---|"]
        for s in rows[:40]:
            need = s.get("needs") or next((q.get("needs", "") for q in s.get("requirements") or [] if q["status"] != "passed"), "")
            lines.append(f"| {s['type'].replace('_', ' ')} `{s['key']}` | {s['status']} | {'; '.join(s['why'])} | {need} |")
        if len(rows) > 40:
            lines.append(f"| … {len(rows) - 40} more in the JSON report | | | |")
        lines.append("")
    lines += ["<details><summary>Not read by this gate</summary>", ""] + [f"- {x}" for x in r["inputs_not_read"]] + ["", "</details>"]
    return "\n".join(lines) + "\n"
