"""The assurance ladder — coverage as a projection.

For every failure mode, how far up it has been carried. Each rung needs the one below:

1. **named** — it is in the project's registry (or an adopted pack).
2. **governed** — a constitution rule states the law that prevents it (a rule's ``guards:``).
3. **verified** — checks are named that prove it is held (``verified_by:``, any kind of check).
4. **evidenced** — every check has positive evidence (a test report naming its cases) from the
   newest complete full run. A run that lists only failures gives **inferred** instead — "it ran
   and is not in the failure list" — which is shown, never counted as evidenced. A failing check
   puts the mode at ``failing``. The binder is the release gate's, so they agree.
5. **adjudicated** — the verdict that stands (newest), with its disposition.

Nothing here is stored: it is recomputed from the registry, the run records and the verdicts, so it
can never disagree with them.
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = ["RUNGS", "ladder", "latest_full_run"]

RUNGS = ("named", "governed", "verified", "evidenced")


def latest_full_run() -> dict[str, Any]:
    """The newest COMPLETE full regression run, by when it ran (not by file time), as an evidence
    source. A host run record lists only failures, so what it shows for a check that did not fail
    is *inferred*, never passed."""
    from conjecture_behaviour_runner.catalog import regression_runs, runs_dir
    from conjecture_behaviour_runner.evidence import read_run_record
    full = [r for r in regression_runs().get("items") or []
            if r.get("mode") == "full" and r.get("complete") is not False and r.get("ran_at") and r.get("file")]
    if not full:
        return {"run": None, "source": None}
    top = max(full, key=lambda r: str(r["ran_at"]))
    try:
        src = read_run_record(runs_dir() / top["file"])
    except (OSError, ValueError):
        return {"run": None, "source": None}
    if not src.complete:
        return {"run": None, "source": None}
    return {"run": {k: top.get(k) for k in ("file", "ran_at", "tests_run", "failures", "errors", "commit")}, "source": src}


def ladder(project: Optional[str] = None) -> dict[str, Any]:
    import datetime as _dt
    from pathlib import Path

    from conjecture_behaviour_runner.evidence import judge
    from conjecture_behaviour_runner.ledger import latest_verdicts
    from conjecture_behaviour_runner.registry_api import registry
    reg = registry(project)
    if not reg.get("available"):
        return {"available": False, "hint": reg.get("hint")}
    ev = latest_full_run()
    src = ev["source"]
    from conjecture_behaviour_runner.registry import project_root
    root = project_root(Path(project)) if project and str(project).endswith(".yaml") else Path.cwd()
    now = _dt.datetime.now(_dt.timezone.utc)
    guarded: dict[str, list[str]] = {}
    for r in reg.get("constitution") or []:
        for g in r.get("guards") or []:
            guarded.setdefault(g, []).append(r["key"])
    try:
        verdicts = latest_verdicts("failure_mode", project=project)
    except Exception:  # noqa: BLE001 — a verdict store problem must not hide coverage
        verdicts = {}
    rows, counts = [], {k: 0 for k in (*RUNGS, "inferred", "failing", "adjudicated")}
    # Each dimension counted on its own, so a mode with checks but no rule still shows as verified.
    dims = {"governed": 0, "verified": 0, "evidenced": 0, "inferred": 0, "failing": 0, "adjudicated": 0}
    for m in reg.get("failure_modes") or []:
        checks = list(m.get("verified_by") or [])
        # One binder for the ladder and the release gate: exact, positive, on the run's own commit.
        status = {c: (judge(c, [src], commit=src.commit or "", now=now, root=root,
                            rules={"commit": "same", "max_age": None, "accept_inferred": False})["status"]
                      if src else "missing") for c in checks}
        failing = [c for c, st in status.items() if st == "failed"]
        evidenced = bool(checks) and all(st == "passed" for st in status.values())
        inferred = bool(checks) and not evidenced and all(st in ("passed", "inferred") for st in status.values())
        rung = "named"
        if guarded.get(m["key"]):
            rung = "governed"
            if checks:
                rung = "verified"
                if failing:
                    rung = "failing"
                elif evidenced:
                    rung = "evidenced"
                elif inferred:
                    rung = "inferred"
        v = verdicts.get(m["key"])
        dims["governed"] += bool(guarded.get(m["key"]))
        dims["verified"] += bool(checks)
        dims["evidenced"] += evidenced
        dims["inferred"] += inferred
        dims["failing"] += bool(failing)
        dims["adjudicated"] += bool(v)
        counts[rung] += 1
        counts["adjudicated"] += 1 if v else 0
        rows.append({"key": m["key"], "name": m["name"], "domain": m.get("domain"), "family": m.get("family"),
                     "provenance": m.get("provenance"), "rung": rung, "governed_by": guarded.get(m["key"], []),
                     "verified_by": checks, "failing_checks": failing, "check_status": status,
                     # a mode can have checks without a rule; the ladder still says so
                     "checks_without_rule": bool(checks) and not guarded.get(m["key"]),
                     "evidenced": evidenced, "inferred": inferred,
                     "verdict": v})
    return {"available": True, "project": reg.get("project"), "rungs": [*RUNGS, "inferred", "failing"], "counts": counts,
            "dimensions": dims, "total": len(rows), "evidence_run": ev["run"], "security": security_coverage(), "items": rows}


def security_coverage() -> dict[str, Any]:
    """The security strip: the newest scan, its candidates by severity, and how old it is. A scan
    older than its weekly schedule allows is itself a coverage gap."""
    import datetime as _dt

    from conjecture_behaviour_runner.quality_console_api import list_security_scans
    try:
        scans = list_security_scans(limit=1)
    except Exception:  # noqa: BLE001
        return {"available": False}
    if not scans.get("scans"):
        return {"available": bool(scans.get("available")), "latest": None, "hint": scans.get("hint")}
    s = scans["scans"][0]
    age = None
    try:
        at = _dt.datetime.fromisoformat(str(s.get("created_at")).replace("Z", "+00:00"))
        if at.tzinfo is None:
            at = at.replace(tzinfo=_dt.timezone.utc)
        age = (_dt.datetime.now(_dt.timezone.utc) - at).days
    except (TypeError, ValueError):
        pass
    return {"available": True, "latest": s.get("name"), "created_at": s.get("created_at"),
            "age_days": age, "stale": age is not None and age > 8, "total": s.get("total"),
            "by_severity": s.get("summary") or {}}
