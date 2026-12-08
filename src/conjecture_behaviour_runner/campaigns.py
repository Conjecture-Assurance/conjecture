"""Assurance campaigns: independent, persistent undertakings against one system under assurance.

A system under assurance is described once (its profile, map and engineering context). A project may
run several campaigns against it, each its own undertaking: release assurance under a strict policy,
continuous assurance on every change, a targeted architecture review. A campaign states its purpose
and objectives, its scope, what it leaves out of the knowledge base and why, its assurance policy,
which checks it uses, what evidence and acceptance it requires, and when it runs.

The plan is the part of the definition that decides what an execution establishes. It is versioned
by its content: editing it makes a new version, and a version is executed only once a named person
has confirmed it. An execution evaluates the confirmed plan against the evidence on record and keeps
the system, plan, policy and knowledge versions it ran against, so two executions can be compared
and a drift between them is never confused with a change of plan.

Campaign execution is not mechanism execution: a mechanism (a test suite, a scanner, an audit)
produces evidence; a campaign execution reads that evidence through its plan and concludes.

Files live beside the project's ``conjecture.yaml`` (or, for another project the console assures, in
the folder the console keeps that project's records in):
    campaigns/<id>/campaign.yaml            the definition and its confirmed plan versions
    campaigns/<id>/executions/<stamp>.json  one execution each
"""
from __future__ import annotations

import copy
import hashlib
import json
import platform
import re
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import yaml

FORMAT = "conjecture-campaign/2"
EXECUTION_FORMAT = "conjecture-campaign-execution/1"

STATUSES = ("draft", "active", "retired")
RIGOR = ("strict", "standard", "routine")
TRIGGERS = ("manual", "before_release", "on_change", "nightly", "weekly")
# The fields that make up the plan: a change to any of them is a new plan version.
PLAN_FIELDS = ("scope", "knowledge", "policy", "verification", "evidence_requirements", "acceptance")
POLICY_FIELDS = {"accept_inferred": bool, "independent_evidence": bool, "live_model_evaluation": bool,
                 "max_evidence_age_days": int}
_ID = re.compile(r"^[a-z][a-z0-9_]{1,62}$")


def _dir(where: Path) -> Path:
    """The campaigns folder. ``where`` is the project file (campaigns beside it) or, for a project the
    console keeps records for outside that project's tree, the folder it keeps them in."""
    where = Path(where)
    return (where.parent if where.suffix in (".yaml", ".yml") else where) / "campaigns"


def _now(now: Optional[datetime]) -> datetime:
    return now or datetime.now(timezone.utc)


def plan_of(c: dict[str, Any]) -> dict[str, Any]:
    return {k: copy.deepcopy(c.get(k)) for k in PLAN_FIELDS}


def plan_digest(c: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(plan_of(c), sort_keys=True, default=str).encode()).hexdigest()[:12]


def check_definition(c: dict[str, Any]) -> list[str]:
    """What is wrong with a campaign definition, in the reader's terms."""
    out = []
    if not _ID.match(str(c.get("id") or "")):
        out.append("a campaign needs an id in lower_snake_case")
    if not str(c.get("name") or "").strip():
        out.append("a campaign needs a name")
    if c.get("status", "draft") not in STATUSES:
        out.append(f"status must be one of {', '.join(STATUSES)}")
    pol = c.get("policy") or {}
    if not isinstance(pol, dict):
        out.append("policy must be a mapping")
        pol = {}
    if pol.get("rigor") not in (None, *RIGOR):
        out.append(f"policy rigor must be one of {', '.join(RIGOR)}")
    for k, t in POLICY_FIELDS.items():
        if k in pol and not (isinstance(pol[k], t) and not (t is int and isinstance(pol[k], bool))):
            out.append(f"policy {k} must be {'yes or no' if t is bool else 'a whole number'}")
    if pol.get("max_evidence_age_days") is not None and isinstance(pol.get("max_evidence_age_days"), int) and pol["max_evidence_age_days"] < 1:
        out.append("policy max_evidence_age_days must be at least 1")
    sch = c.get("schedule") or {}
    if sch.get("trigger") not in (None, *TRIGGERS):
        out.append(f"schedule trigger must be one of {', '.join(TRIGGERS)}")
    for x in (c.get("knowledge") or {}).get("exclude") or []:
        if not (isinstance(x, dict) and x.get("id") and str(x.get("reason") or "").strip()):
            out.append("every knowledge exclusion names an id and its reason")
            break
    acc = c.get("acceptance") or {}
    if "established_min_pct" in acc and not (isinstance(acc["established_min_pct"], int) and 0 <= acc["established_min_pct"] <= 100):
        out.append("acceptance established_min_pct is a whole number from 0 to 100")
    return out


# ── reading and writing definitions ──────────────────────────────────────────────────────────

def _def_file(project_file: Path, cid: str) -> Path:
    return _dir(project_file) / cid / "campaign.yaml"


def load(project_file: Optional[Path], cid: str) -> Optional[dict[str, Any]]:
    if not project_file or not _ID.match(cid or ""):
        return None
    f = _def_file(project_file, cid)
    try:
        c = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
    except (OSError, ValueError):
        return None
    return c if isinstance(c, dict) and c.get("format") == FORMAT else None


def list_campaigns(project_file: Optional[Path]) -> list[dict[str, Any]]:
    """Every campaign defined for the project, each with its plan state and its executions' summary.
    A definition that does not parse is skipped, not fatal."""
    if not project_file or not _dir(project_file).is_dir():
        return []
    out = []
    for f in sorted(_dir(project_file).glob("*/campaign.yaml")):
        c = load(project_file, f.parent.name)
        if c is None:
            continue
        ex = executions(project_file, c["id"])
        out.append({**c, **plan_state(c), "problems": check_definition(c), "executions": len(ex),
                    "latest_execution": ex[0] if ex else None})
    return out


def plan_state(c: dict[str, Any]) -> dict[str, Any]:
    """The current plan's version: confirmed when a person confirmed exactly this content."""
    d, versions = plan_digest(c), c.get("plan_versions") or []
    hit = next((v for v in versions if v.get("digest") == d), None)
    return {"plan_digest": d, "plan_version": hit["version"] if hit else (max([v.get("version", 0) for v in versions] or [0]) + 1),
            "plan_confirmed": hit.get("confirmed") if hit else None,
            "plan_changed_since_confirmed": bool(versions) and hit is None}


def save(project_file: Path, c: dict[str, Any]) -> dict[str, Any]:
    probs = check_definition(c)
    if probs:
        return {"ok": False, "error": "; ".join(probs).capitalize() + "."}
    c = {"format": FORMAT, **{k: v for k, v in c.items() if k != "format"}}
    f = _def_file(project_file, c["id"])
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(yaml.safe_dump(c, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")
    return {"ok": True, "campaign": c}


def create(project_file: Path, raw: dict[str, Any], *, now: Optional[datetime] = None) -> dict[str, Any]:
    cid = str(raw.get("id") or re.sub(r"[^a-z0-9]+", "_", str(raw.get("name") or "").lower()).strip("_"))[:62]
    if load(project_file, cid) is not None:
        return {"ok": False, "error": "A campaign with that id exists."}
    c = {"id": cid, "name": str(raw.get("name") or "").strip(), "status": "draft",
         "purpose": str(raw.get("purpose") or "").strip(), "objectives": [str(x) for x in raw.get("objectives") or []],
         "scope": raw.get("scope") or {"description": "Every applicable obligation"},
         "knowledge": raw.get("knowledge") or {"exclude": []},
         "policy": raw.get("policy") or {"rigor": "standard"},
         "verification": raw.get("verification") or {"checks": "all"},
         "evidence_requirements": [str(x) for x in raw.get("evidence_requirements") or []],
         "acceptance": raw.get("acceptance") or {},
         "schedule": raw.get("schedule") or {"trigger": "manual"},
         "created_at": _now(now).isoformat(), "plan_versions": []}
    return save(project_file, c)


def confirm_plan(project_file: Path, cid: str, by: str, *, now: Optional[datetime] = None) -> dict[str, Any]:
    """A named person confirms the campaign's current plan. It becomes a numbered version, kept with
    its content, so every execution can name the plan it ran."""
    by = by.strip()
    if not by:
        return {"ok": False, "error": "Say who confirms the plan."}
    c = load(project_file, cid)
    if c is None:
        return {"ok": False, "error": "No campaign has that id."}
    st = plan_state(c)
    if st["plan_confirmed"]:
        return {"ok": False, "error": f"Plan version {st['plan_version']} is already confirmed."}
    probs = check_definition(c)
    if probs:
        return {"ok": False, "error": "The plan cannot be confirmed: " + "; ".join(probs) + "."}
    c.setdefault("plan_versions", []).append({"version": st["plan_version"], "digest": st["plan_digest"],
                                              "confirmed": {"by": by[:120], "at": _now(now).isoformat()},
                                              "plan": plan_of(c)})
    if c.get("status", "draft") == "draft":
        c["status"] = "active"
    return save(project_file, c)


# ── obligations: one computation for the plan page and for every execution ─────────────────────

def _bound_keys(check: dict[str, Any]) -> set[str]:
    out = set()
    for k in [*(check.get("exercises") or []), *(check.get("detects") or [])]:
        k = k if isinstance(k, str) else (k or {}).get("id") or (k or {}).get("key")
        if k:
            out.add(str(k))
    return out


def obligations(reg: dict[str, Any], assessment: dict[str, Any], campaign: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """The campaign's obligations and how far its evidence establishes them. Applicable knowledge
    entries, less what the project leaves out and what the campaign leaves out (each with its reason),
    within the campaign's scope; covered when a check the campaign uses binds it; established when
    such a check passes on its evidence. Without a campaign, the project's own plan."""
    entries = [*(reg.get("failure_modes") or []), *(reg.get("knowledge") or [])]
    state = lambda m: m.get("applicability_state") or "undetermined"  # noqa: E731
    applicable = [m for m in entries if state(m) in ("applicable", "conditionally_applicable")]
    project_out = {x.get("key") for x in reg.get("exclusions") or []}
    camp_out = {str(x.get("id")): str(x.get("reason") or "") for x in ((campaign or {}).get("knowledge") or {}).get("exclude") or []}
    domains = set(((campaign or {}).get("scope") or {}).get("domains") or [])
    in_scope = [m for m in applicable if not domains or m.get("domain") in domains]
    included = [m for m in in_scope if m["key"] not in project_out and m["key"] not in camp_out]
    ver = ((campaign or {}).get("verification") or {}).get("checks", "all")
    lenses = set(((campaign or {}).get("scope") or {}).get("lenses") or [])
    checks = [c for c in assessment.get("checks") or []
              if c.get("own_verification") or ((ver == "all" or c.get("id") in (ver or [])) and (not lenses or c.get("lens") in lenses))]
    bound, passing = set(), set()
    for c in checks:
        keys = _bound_keys(c)
        bound |= keys
        if c.get("state") == "passing":
            passing |= keys
    inc = {m["key"] for m in included}
    states = Counter(str(c.get("state")) for c in checks)
    return {"applicable": len(applicable), "undetermined": sum(1 for m in entries if state(m) == "undetermined"),
            "not_applicable": sum(1 for m in entries if state(m) == "not_applicable"),
            "in_scope": len(in_scope), "included": len(inc),
            "left_out_by_project": sorted(project_out & {m["key"] for m in in_scope}),
            "left_out_by_campaign": [{"id": k, "reason": v} for k, v in sorted(camp_out.items())],
            "covered": len(inc & bound), "established": len(inc & passing),
            "established_keys": sorted(inc & passing), "covered_keys": sorted(inc & bound),
            # What the campaign includes and which declared checks it uses: Posture reads its sections
            # through these, so a campaign's posture is its own and never the whole system's.
            "included_keys": sorted(inc),
            "checks_used": sorted(c["id"] for c in checks if not c.get("own_verification")),
            "checks": sum(1 for c in checks if not c.get("own_verification")),
            "own_verification": sum(1 for c in checks if c.get("own_verification")),
            "check_states": dict(states),
            "failing_checks": sorted(c["id"] for c in checks if c.get("state") == "failing"),
            "stale_checks": sorted(c["id"] for c in checks if c.get("state") == "stale")}


def _pct(n: int, d: int) -> Optional[int]:
    return round(100 * n / d) if d else None


# ── executions ────────────────────────────────────────────────────────────────────────────────

def _git_commit(root: Path) -> Optional[str]:
    try:
        return subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True,
                              timeout=5, check=True).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def _digest(path: Optional[Path]) -> Optional[str]:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()[:12] if path else None
    except OSError:
        return None


OWN = "own_verification"


def own_verification_checks(proj: Any) -> list[dict[str, Any]]:
    """An entry that names its own verification tests (``verified_by``) is bound by them: each becomes
    a test check on that entry alone, judged by the same evidence rules as a declared check. Its lens
    is its own, so it never enters the security, safety and reliability counts."""
    out = []
    for m in [*(getattr(proj, "modes", None) or []), *(getattr(proj, "knowledge", None) or [])]:
        tests = [str(t) for t in m.get("verified_by") or [] if str(t).split("::")[0].endswith(".py")]
        if tests:
            out.append({"id": f"{OWN}:{m['key']}", "name": f"Own verification of {m['key']}", "lens": OWN, "kind": "test",
                        "test": tests, "exercises": [m["key"]], "detects": [], "risks": [], "own_verification": True})
    return out


def campaign_assessment(proj: Any, campaign: Optional[dict[str, Any]], assess_fn: Any) -> dict[str, Any]:
    """Assess the project under the campaign's policy: the campaign's maximum evidence age applies
    to every check that states none of its own, and its stance on inferred passes is the one used.
    Entries' own verification tests are judged alongside the declared checks, unless the campaign
    leaves them out (``verification: {own_verification: false}``)."""
    campaign = campaign or {}
    p = copy.copy(proj)
    pol = {k: v for k, v in (campaign.get("policy") or {}).items() if k in POLICY_FIELDS}
    p.assessment = {**(getattr(proj, "assessment", None) or {}), **pol}
    age = p.assessment.get("max_evidence_age_days")
    own = own_verification_checks(proj) if (campaign.get("verification") or {}).get(OWN, True) else []
    p.checks = [{**c, **({"max_age_days": age} if age and not c.get("max_age_stated") else {})} for c in [*proj.checks, *own]]
    return assess_fn(p)


def execute(project_file: Path, cid: str, proj: Any, reg: dict[str, Any], assess_fn: Any, *,
            environment: str = "console", now: Optional[datetime] = None) -> dict[str, Any]:
    """One execution of the campaign's confirmed plan against the evidence on record. Refused while
    the current plan is unconfirmed: an execution always names the plan a person confirmed."""
    c = load(project_file, cid)
    if c is None:
        return {"ok": False, "error": "No campaign has that id."}
    st = plan_state(c)
    if not st["plan_confirmed"]:
        return {"ok": False, "error": "The current plan is not confirmed. Confirm it before executing the campaign."}
    started = _now(now)
    a = campaign_assessment(proj, c, assess_fn)
    ob = obligations(reg, a, c)
    acc = c.get("acceptance") or {}
    est_pct = _pct(ob["established"], ob["included"])
    verdict = None
    if acc:
        ok = (est_pct is not None and est_pct >= acc.get("established_min_pct", 0)) and \
             (not acc.get("no_failing_checks") or not ob["failing_checks"])
        verdict = "met" if ok else "not_met"
    root = getattr(proj, "root", None) or Path(project_file).parent
    rec = {"format": EXECUTION_FORMAT, "campaign": cid, "campaign_name": c.get("name"),
           "id": f"{started.strftime('%Y%m%dT%H%M%SZ')}",
           "started_at": started.isoformat(), "finished_at": _now(None if now is None else now).isoformat(),
           "plan_version": st["plan_version"], "plan_digest": st["plan_digest"],
           "policy": dict(a.get("policy") or {}),
           "system": {"project": reg.get("project"), "commit": _git_commit(Path(root)),
                      "project_file_digest": _digest(getattr(proj, "file", None) or project_file), **_characterisation(proj)},
           "knowledge": {"sources": [{"ref": x.get("ref"), "digest": x.get("digest")} for x in reg.get("context") or []
                                     if x.get("digest")],
                         "entries": len([*(reg.get("failure_modes") or []), *(reg.get("knowledge") or [])])},
           "environment": {"runner": environment, "python": platform.python_version(), "host": platform.node()},
           "scope": c.get("scope"),
           "evidence": {"checks": [{"id": x.get("id"), "state": x.get("state"), "basis": x.get("basis")}
                                   for x in a.get("checks") or []],
                        "scan": (a.get("scan") or {}).get("latest") if isinstance(a.get("scan"), dict) else None},
           "obligations": ob,
           "posture": {"established_pct": est_pct, "coverage_pct": _pct(ob["covered"], ob["included"]),
                       "acceptance": verdict}}
    d = _dir(project_file) / cid / "executions"
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{rec['id']}.json"
    n = 1
    while f.exists():
        n += 1
        rec["id"] = f"{started.strftime('%Y%m%dT%H%M%SZ')}-{n}"
        f = d / f"{rec['id']}.json"
    f.write_text(json.dumps(rec, indent=2, default=str), encoding="utf-8")
    prior = executions(project_file, cid)
    return {"ok": True, "execution": {**rec, "compared": compare(prior[1], rec) if len(prior) > 1 else None}}


def executions(project_file: Optional[Path], cid: str) -> list[dict[str, Any]]:
    """A campaign's executions, newest first."""
    if not project_file or not _ID.match(cid or ""):
        return []
    d = _dir(project_file) / cid / "executions"
    out = []
    for f in d.glob("*.json") if d.is_dir() else []:
        try:
            e = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if e.get("format") == EXECUTION_FORMAT:
            out.append(e)
    return sorted(out, key=lambda e: str(e.get("started_at")), reverse=True)


def _characterisation(proj: Any) -> dict[str, Any]:
    """What the system declared and what it was determined to be at this execution, so a later one
    can name capability, archetype and applicability drift. An evolving system inherits nothing: the
    next execution reads its own characterisation, never this one."""
    prof = getattr(proj, "profile", None)
    if not isinstance(prof, dict):
        return {}
    out: dict[str, Any] = {"capabilities": dict(prof.get("capabilities") or {})}
    from conjecture_behaviour_runner import discovery
    try:
        types = discovery.reconcile(proj)["system_types"]
    except Exception:  # noqa: BLE001 -- no observations can be read: determine from the declaration alone
        rows = [{"capability": k, "label": k, "declared": v, "observed": None, "observed_by": None}
                for k, v in out["capabilities"].items()]
        types = discovery.system_types(proj, rows)
    out["archetypes"] = {t["type"]: t["determination"] for t in types}
    return out


def _changed(b: dict[str, Any], a: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"key": k, "before": b.get(k), "after": a.get(k)} for k in sorted(set(b) | set(a)) if b.get(k) != a.get(k)]


def compare(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    """What changed between two executions: obligations newly established or no longer established,
    checks newly failing, evidence gone stale, whether the plan or the system moved between them, and
    the system's drift — capabilities declared, archetypes determined, how much applies."""
    bo, ao = before.get("obligations") or {}, after.get("obligations") or {}
    b_est, a_est = set(bo.get("established_keys") or []), set(ao.get("established_keys") or [])
    b_cov, a_cov = set(bo.get("covered_keys") or []), set(ao.get("covered_keys") or [])
    bp, ap = before.get("posture") or {}, after.get("posture") or {}
    return {"against": before.get("id"),
            "plan_changed": before.get("plan_digest") != after.get("plan_digest"),
            "system_changed": (before.get("system") or {}).get("commit") != (after.get("system") or {}).get("commit"),
            "newly_established": sorted(a_est - b_est), "no_longer_established": sorted(b_est - a_est),
            "newly_failing_checks": sorted(set(ao.get("failing_checks") or []) - set(bo.get("failing_checks") or [])),
            "newly_stale_checks": sorted(set(ao.get("stale_checks") or []) - set(bo.get("stale_checks") or [])),
            "coverage_gained": sorted(a_cov - b_cov), "coverage_lost": sorted(b_cov - a_cov),
            # Drift between generations of the system: what it can do, what it is, what applies.
            "capability_drift": _changed((before.get("system") or {}).get("capabilities") or {}, (after.get("system") or {}).get("capabilities") or {}),
            "archetype_drift": _changed((before.get("system") or {}).get("archetypes") or {}, (after.get("system") or {}).get("archetypes") or {}),
            "applicability_drift": {"before": bo.get("applicable"), "after": ao.get("applicable")},
            "established_pct": {"before": bp.get("established_pct"), "after": ap.get("established_pct")},
            "coverage_pct": {"before": bp.get("coverage_pct"), "after": ap.get("coverage_pct")}}
