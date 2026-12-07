"""Assurance campaigns: one recorded run of the plan.

A campaign fixes what is in the assessment and what is left out (with each reason), assesses it,
and keeps the posture it yielded. Re-running with more included or more left out is a new campaign,
compared with the one before. The record holds what was read, never a second computation: the
selection comes from the registry as loaded, the posture from the same assessment the console shows.

Records are JSON files in ``campaigns/`` beside the project's ``conjecture.yaml``, so they travel
with the project and read the same with or without the console's database.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

FORMAT = "conjecture-campaign/1"


def _dir(project_file: Path) -> Path:
    return project_file.parent / "campaigns"


def _source(prov: str) -> str:
    if prov == "foundation":
        return "foundation"
    if prov and prov.startswith("pack:"):
        return "pack"
    return "project"


def selection(reg: dict[str, Any]) -> dict[str, Any]:
    """Everything in the knowledge base this project can assess, by source, and what is left out."""
    entries = [*(reg.get("failure_modes") or []), *(reg.get("knowledge") or [])]
    included = Counter(_source(str(m.get("provenance") or "")) for m in entries)
    left_out = [{"key": x.get("key"), "name": x.get("name"), "source": "foundation" if x.get("pack") == "foundation" else "pack",
                 "pack": x.get("pack"), "reason": x.get("reason") or ""} for x in (reg.get("exclusions") or [])]
    return {"included": sum(included.values()), "by_source": dict(included),
            "constitution_rules": len(reg.get("constitution") or []),
            "left_out": sorted(left_out, key=lambda x: str(x["key"])),
            "included_keys": sorted(str(m.get("key")) for m in entries)}


def posture(reg: dict[str, Any], assessment: dict[str, Any]) -> dict[str, Any]:
    entries = [*(reg.get("failure_modes") or []), *(reg.get("knowledge") or [])]
    appl = Counter(str(m.get("applicability_state") or "undetermined") for m in entries)
    checks = Counter(str(c.get("state")) for c in (assessment.get("checks") or []))
    risks = assessment.get("risks") or []
    return {"applicability": dict(appl), "checks": dict(checks), "checks_total": sum(checks.values()),
            "risks_total": assessment.get("risks_total", len(risks)),
            "risks_on_record": assessment.get("risks_on_record", sum(1 for r in risks if r.get("on_record"))),
            "open_findings": sum(int(r.get("open_findings") or 0) for r in risks)}


def _digest(path: Optional[Path]) -> Optional[str]:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()[:12] if path else None
    except OSError:
        return None


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40]


def record(project_file: Path, reg: dict[str, Any], assessment: dict[str, Any], *, name: str = "",
           note: str = "", now: Optional[datetime] = None) -> dict[str, Any]:
    """Write one campaign record and return it, with its comparison to the previous one."""
    now = now or datetime.now(timezone.utc)
    prior = list_campaigns(project_file)
    number = 1 + max([int(c.get("number") or 0) for c in prior] or [0])
    cid = f"{now.strftime('%Y%m%dT%H%M%SZ')}-{number}"
    rec = {"format": FORMAT, "id": cid, "number": number, "name": name.strip() or f"Campaign {number}",
           "note": note.strip(), "project": reg.get("project"), "recorded_at": now.isoformat(),
           "project_file_digest": _digest(project_file), "selection": selection(reg),
           "policy": dict(assessment.get("policy") or {}), "confirmed": None,
           "posture": posture(reg, assessment)}
    d = _dir(project_file)
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{cid}{'-' + _slug(name) if name.strip() else ''}.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    return {**rec, "compared": compare(prior[0], rec) if prior else None}


def list_campaigns(project_file: Optional[Path]) -> list[dict[str, Any]]:
    """Every recorded campaign, newest first; a file that does not parse is skipped, not fatal."""
    if not project_file:
        return []
    out = []
    for f in sorted(_dir(project_file).glob("*.json")) if _dir(project_file).is_dir() else []:
        try:
            c = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if c.get("format") == FORMAT:
            out.append({**c, "file": f.name})
    return sorted(out, key=lambda c: (str(c.get("recorded_at")), int(c.get("number") or 0)), reverse=True)


def compare(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    """What changed from one campaign to the next: the selection, and every posture figure."""
    b_sel, a_sel = before.get("selection") or {}, after.get("selection") or {}
    b_keys, a_keys = set(b_sel.get("included_keys") or []), set(a_sel.get("included_keys") or [])
    b_out = {x["key"]: x for x in b_sel.get("left_out") or []}
    a_out = {x["key"]: x for x in a_sel.get("left_out") or []}

    def delta(path: tuple[str, ...]) -> dict[str, Any]:
        def get(c: dict[str, Any]) -> Any:
            for p in path:
                c = (c or {}).get(p) if isinstance(c, dict) else None
            return c
        bv, av = get(before), get(after)
        if isinstance(bv, dict) or isinstance(av, dict):
            keys = sorted(set(bv or {}) | set(av or {}))
            return {k: {"before": (bv or {}).get(k, 0), "after": (av or {}).get(k, 0)} for k in keys
                    if (bv or {}).get(k, 0) != (av or {}).get(k, 0)}
        return {"before": bv, "after": av} if bv != av else {}

    return {"against": before.get("id"), "against_name": before.get("name"),
            "entries_added": sorted(a_keys - b_keys), "entries_removed": sorted(b_keys - a_keys),
            "newly_left_out": [a_out[k] for k in sorted(set(a_out) - set(b_out))],
            "included_again": [b_out[k] for k in sorted(set(b_out) - set(a_out))],
            "posture": {k: v for k, v in {
                "applicability": delta(("posture", "applicability")), "checks": delta(("posture", "checks")),
                "risks_on_record": delta(("posture", "risks_on_record")), "open_findings": delta(("posture", "open_findings")),
            }.items() if v}}


def confirm(project_file: Path, cid: str, by: str, *, now: Optional[datetime] = None) -> dict[str, Any]:
    """A person confirms one campaign as the baseline the dashboard reads against. Confirming is a
    decision with a name on it; the record is otherwise unchanged."""
    by = by.strip()
    if not by:
        return {"ok": False, "error": "Say who confirms the baseline."}
    for f in _dir(project_file).glob("*.json") if _dir(project_file).is_dir() else []:
        try:
            c = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if c.get("id") == cid:
            c["confirmed"] = {"by": by[:120], "at": (now or datetime.now(timezone.utc)).isoformat()}
            f.write_text(json.dumps(c, indent=2), encoding="utf-8")
            return {"ok": True, "campaign": c}
    return {"ok": False, "error": "No campaign has that id."}


def baseline(project_file: Optional[Path]) -> Optional[dict[str, Any]]:
    """The most recently confirmed campaign, or None."""
    done = [c for c in list_campaigns(project_file) if c.get("confirmed")]
    return max(done, key=lambda c: str(c["confirmed"].get("at"))) if done else None
