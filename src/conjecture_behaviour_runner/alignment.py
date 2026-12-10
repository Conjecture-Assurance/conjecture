"""Alignment: how a project's own knowledge corresponds to the foundation knowledge that applies to it.

Four responsibilities, kept apart (ontology: ``alignment``):

    Applicability discovers. Alignment reconciles. Review governs. Assurance verifies.

Applicability (registry.applicability) says which foundation and pack obligations apply to this
system. Alignment says, for each of them, how the project's constitution corresponds to it, and,
the other way round, which project rules correspond to nothing in the foundation. A correspondence
is a typed relation from a project rule to an obligation, proposed with a rationale and decided in
Review (proposal kind ``alignment``); none is ever established silently. Nothing here adopts an
entry, decides applicability or claims compliance: an aligned rule is not proof that the obligation
holds, and an obligation with no project rule is not a missing obligation; it applies directly.

No alignment engine: the relations are rule relations in the constitution (registry), the decision
is a proposal, and this module only validates the proposal and reads the result.
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = ["RELATIONS", "OUTCOMES", "OBLIGATION_TYPES", "validate", "summary"]

# The alignment relations: what each says, and the outcome it gives the obligation once accepted.
RELATIONS: dict[str, dict[str, str]] = {
    "specialises": {"outcome": "aligned", "means": "makes the foundation requirement more specific to the project"},
    "equivalent_to": {"outcome": "aligned", "means": "expresses substantially the same requirement"},
    "extends": {"outcome": "aligned", "means": "holds the requirement and adds requirements of its own"},
    "conflicts_with": {"outcome": "conflicting", "means": "contradicts the foundation requirement"},
}
# Assessed, and no project rule corresponds: the obligation applies directly as the foundation states it.
NO_COUNTERPART = "no_counterpart"
# Rule relations from before alignment had its own relations. They still say a rule corresponds to the
# obligation, but not which of the four ways; the obligation reads as related until one is decided.
EARLIER_RELATIONS = ("adopts", "rests_on", "serves")
OUTCOMES: dict[str, str] = {
    "aligned": "a project rule specialises it, is equivalent to it or extends it",
    "conflicting": "a project rule conflicts with it; a person decides which yields",
    "related": "a project rule adopts, operationalizes or supports it, without saying which way it aligns",
    "no_counterpart": "assessed: no project rule restates it, so it applies directly as the foundation states it",
    "proposed": "a correspondence is proposed and waits for a decision",
    "not_assessed": "nobody has assessed how the project's knowledge corresponds to it",
}
# Order of precedence when one obligation has more than one answer.
_ORDER = ("conflicting", "aligned", "related", "no_counterpart", "proposed", "not_assessed")
OBLIGATION_TYPES = ("principle", "law", "invariant", "contextual_constraint")


def _obligations(proj: Any) -> dict[str, dict[str, Any]]:
    """The foundation's and adopted packs' obligations in this project (the project's own entries are
    its doctrine, not something to align with)."""
    return {m["key"]: m for m in getattr(proj, "knowledge", []) or []
            if m.get("type") in OBLIGATION_TYPES and (m.get("provenance") or "local") != "local"}


def validate(proj: Any, payload: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Check an alignment proposal before it is filed: a known relation (or no_counterpart), an
    obligation this project holds, a rule that exists (none for no_counterpart), and nothing that
    would restate or contradict an accepted answer. Returns the normalised payload and the problems."""
    rel = str(payload.get("relation") or "").strip()
    target = str(payload.get("target") or "").strip()
    rule = str(payload.get("rule") or "").strip()
    extent = payload.get("extent")
    problems: list[str] = []
    obl = _obligations(proj)
    if rel not in RELATIONS and rel != NO_COUNTERPART:
        problems.append(f"relation is one of {', '.join([*RELATIONS, NO_COUNTERPART])}")
    if target not in obl:
        problems.append(f"target {target!r} is not a principle, law, invariant or contextual constraint of the foundation "
                        "or of a pack this project adopts")
    rules = {r["key"]: r for r in getattr(proj, "rules", []) or []}
    if rel == NO_COUNTERPART:
        if rule:
            problems.append("no_counterpart names no rule: it records that no project rule corresponds")
    elif rule not in rules:
        problems.append(f"rule {rule!r} is not a rule of the project's constitution")
    if extent not in (None, "", "partial"):
        problems.append("extent is partial, or left out")
    if not problems:
        accepted = [(r["key"], x) for r in rules.values() for x in r.get("relations") or []
                    if x["to"] == target and x.get("status") == "accepted"]
        if rel == NO_COUNTERPART:
            if accepted:
                problems.append(f"{target} already has an accepted correspondence ({accepted[0][0]} {accepted[0][1]['type']} it)")
            elif any(f["to"] == target for f in getattr(proj, "alignment_findings", []) or []):
                problems.append(f"{target} is already recorded as having no project rule")
        elif any(k == rule and x["type"] == rel for k, x in accepted):
            problems.append(f"{rule} {rel} {target} is already accepted")
    out = {"relation": rel, "target": target, **({"rule": rule} if rule else {}), **({"extent": "partial"} if extent == "partial" else {})}
    return out, problems


def _pending(project_file: Optional[str]) -> list[dict[str, Any]]:
    from conjecture_behaviour_runner import proposal_store
    from conjecture_behaviour_runner.agent_api import _proposal_dir, _root
    return [p for p in proposal_store.items(_root(_proposal_dir(project_file)), "proposed") if p.get("kind") == "alignment"]


def summary(proj: Any) -> dict[str, Any]:
    """Alignment in both directions. For every obligation that applies to this system: its outcome
    (aligned, conflicting, related, no_counterpart, proposed, not_assessed) and the correspondences
    behind it. For every project rule: the obligations it corresponds to, or none (its own doctrine).
    Obligations whose applicability is undetermined are counted apart; not applicable ones are left out."""
    from conjecture_behaviour_runner.registry import applicability
    obl = _obligations(proj)
    pend = _pending(str(proj.file) if getattr(proj, "file", None) else None)
    rules = getattr(proj, "rules", []) or []
    findings = {f["to"]: f for f in getattr(proj, "alignment_findings", []) or []}
    rows, undetermined = [], 0
    for key, m in obl.items():
        a = applicability(m.get("requires") or [], getattr(proj, "profile", None) or {}, m.get("requires_any") or [])
        state = a["applicability_state"]
        if state == "not_applicable":
            continue
        if state != "applicable":
            undetermined += 1
            continue
        corr = [{"rule": r["key"], "relation": x["type"], "reads_as": x.get("reads_as") or x["type"], "status": x.get("status"),
                 **({k: x[k] for k in ("extent", "proposal", "by", "date") if x.get(k)})}
                for r in rules for x in r.get("relations") or [] if x["to"] == key]
        waiting = [{"proposal": p["id"], "rule": (p.get("payload") or {}).get("rule"), "relation": (p.get("payload") or {}).get("relation")}
                   for p in pend if (p.get("payload") or {}).get("target") == key]
        found: set[str] = set()
        for c in corr:
            if c["status"] != "accepted":
                found.add("proposed")
            elif c["relation"] in RELATIONS:
                found.add(RELATIONS[c["relation"]]["outcome"])
            elif c["relation"] in EARLIER_RELATIONS:
                found.add("related")
        if key in findings:
            found.add("no_counterpart")
        if waiting:
            found.add("proposed")
        outcome = next((o for o in _ORDER if o in found), "not_assessed")
        rows.append({"key": key, "name": m.get("name") or key, "type": m["type"], "provenance": m.get("provenance"),
                     "domain": m.get("domain"), "outcome": outcome, "correspondences": corr, "waiting": waiting,
                     **({"finding": findings[key]} if key in findings else {}),
                     # Two accepted answers that cannot both stand: a person settles it.
                     **({"contradiction": True} if "no_counterpart" in found and ({"aligned", "related", "conflicting"} & found) else {})})
    counts = {o: sum(1 for r in rows if r["outcome"] == o) for o in _ORDER}
    own = []
    for r in rules:
        to = [x for x in r.get("relations") or [] if x.get("to_type") in OBLIGATION_TYPES]
        own.append({"rule": r["key"], "principle": r.get("principle"), "corresponds_to": [
            {"to": x["to"], "relation": x["type"], "status": x.get("status")} for x in to]})
    return {"applicable": len(rows), "counts": counts, "undetermined": undetermined, "obligations": rows,
            "rules": own, "own_doctrine": sum(1 for r in own if not r["corresponds_to"]),
            "relations": RELATIONS, "outcomes": OUTCOMES, "no_counterpart": NO_COUNTERPART,
            "says": "An aligned rule is not proof of compliance, and an obligation with no project rule is not a missing "
                    "obligation: it applies directly. Assurance (campaigns, checks, evidence) verifies the obligations."}
