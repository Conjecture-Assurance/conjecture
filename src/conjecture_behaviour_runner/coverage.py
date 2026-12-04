"""The assurance ladder — coverage as a projection (spec §31 P5, §35).

For every failure mode, how far up it has been carried. Each rung needs the one below:

1. **named** — it is in the project's registry (or an adopted pack).
2. **governed** — a constitution rule states the law that prevents it (a rule's ``guards:``).
3. **verified** — checks are named that prove it is held (``verified_by:``, any kind of check).
4. **evidenced** — the latest complete full regression run included those checks and none failed.
   A failing check puts the mode at ``failing`` instead.
5. **adjudicated** — the verdict that stands (newest), with its disposition.

Nothing here is stored: it is recomputed from the registry, the run records and the verdicts, so it
can never disagree with them.
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = ["RUNGS", "ladder", "latest_full_run"]

RUNGS = ("named", "governed", "verified", "evidenced")


def latest_full_run() -> dict[str, Any]:
    """The newest complete full regression run and the checks it failed or errored."""
    from conjecture_behaviour_runner.catalog import regression_run, regression_runs
    full = (regression_runs().get("latest") or {}).get("full")
    if not full or not full.get("file"):
        return {"run": None, "failed": []}
    d = regression_run(full["file"]) or {}
    if d.get("complete") is False:
        return {"run": None, "failed": []}
    return {"run": {k: full.get(k) for k in ("file", "ran_at", "tests_run", "failures", "errors", "commit")},
            "failed": [str(x) for x in (d.get("failed") or []) + (d.get("errored") or [])]}


def _check_name(path: str) -> str:
    return path.rsplit("/", 1)[-1].removesuffix(".py")


def ladder(project: Optional[str] = None) -> dict[str, Any]:
    from conjecture_behaviour_runner.ledger import latest_verdicts
    from conjecture_behaviour_runner.registry_api import registry
    reg = registry(project)
    if not reg.get("available"):
        return {"available": False, "hint": reg.get("hint")}
    ev = latest_full_run()
    guarded: dict[str, list[str]] = {}
    for r in reg.get("constitution") or []:
        for g in r.get("guards") or []:
            guarded.setdefault(g, []).append(r["key"])
    try:
        verdicts = latest_verdicts("failure_mode", project=project)
    except Exception:  # noqa: BLE001 — a verdict store problem must not hide coverage
        verdicts = {}
    rows, counts = [], {k: 0 for k in (*RUNGS, "failing", "adjudicated")}
    # Each dimension counted on its own, so a mode with checks but no rule still shows as verified.
    dims = {"governed": 0, "verified": 0, "evidenced": 0, "failing": 0, "adjudicated": 0}
    for m in reg.get("failure_modes") or []:
        checks = list(m.get("verified_by") or [])
        failing = [c for c in checks if ev["run"] and any(_check_name(c) in f for f in ev["failed"])]
        rung = "named"
        if guarded.get(m["key"]):
            rung = "governed"
            if checks:
                rung = "verified"
                if ev["run"]:
                    rung = "failing" if failing else "evidenced"
        v = verdicts.get(m["key"])
        dims["governed"] += bool(guarded.get(m["key"]))
        dims["verified"] += bool(checks)
        dims["evidenced"] += bool(checks and ev["run"] and not failing)
        dims["failing"] += bool(failing)
        dims["adjudicated"] += bool(v)
        counts[rung] += 1
        counts["adjudicated"] += 1 if v else 0
        rows.append({"key": m["key"], "name": m["name"], "domain": m.get("domain"), "family": m.get("family"),
                     "provenance": m.get("provenance"), "rung": rung, "governed_by": guarded.get(m["key"], []),
                     "verified_by": checks, "failing_checks": failing,
                     # a mode can have checks without a rule; the ladder still says so
                     "checks_without_rule": bool(checks) and not guarded.get(m["key"]),
                     "evidenced": bool(checks and ev["run"] and not failing),
                     "verdict": v})
    return {"available": True, "project": reg.get("project"), "rungs": [*RUNGS, "failing"], "counts": counts,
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
