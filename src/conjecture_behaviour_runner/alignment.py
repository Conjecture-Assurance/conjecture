"""Alignment: how a project's own knowledge corresponds to the foundation knowledge that applies to it.

    Applicability discovers. Alignment reconciles. Review governs. Assurance verifies.

Alignment is one more application of the common claim and reconciliation model (claims.py), not a
workflow of its own. An observer (a coding agent, Conjecture's agent, a person) reads the project's
authoritative engineering artifacts against the foundation and submits one consolidated assessment
(``assess``): for each obligation an outcome, and for a correspondence the rule, the relation and the
quoted source it rests on. Each correspondence is a claim and is reconciled like any other:

* the constitution already accepts it: established, nothing to decide;
* it contradicts an accepted relation, or the observer says it needs judgment: one proposal, all of an
  assessment's proposals in one change set a person decides together or one by one;
* otherwise a grounded observation: recorded with its quote, shown, never put to anyone. It does not
  become accepted knowledge; a person who wants it in the constitution accepts a proposal for it;
* the project states the requirement in one of its governing documents (AGENTS.md, a specification,
  an ADR...) and the structured constitution holds no rule for it yet: the finding codifies one, and
  that rule, citing its source and quote, is proposed the way every rule is. Where a rule is written
  does not decide whether it governs; the source's authority does (``source_authority``);
* a quote that is not in its source, or a rule or obligation that does not exist: undetermined.

Not addressed (no relevant project rule) and undetermined are observations too, never proposals: the
foundation is reference knowledge, not a constitution every project must restate. Not applicable is
computed from applicability, never asserted. Alignment is not compliance: a corresponding rule does
not show the project follows it.
"""
from __future__ import annotations

import copy
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

__all__ = ["RELATIONS", "OUTCOMES", "STANDINGS", "FINDINGS", "OBLIGATION_TYPES", "validate", "assess",
           "assessments", "summary"]

# The alignment relations and what each says. The four Walid named, and three earlier relations that
# remain valid correspondences (claims.ALIGNMENT_RELATIONS holds all seven).
RELATIONS: dict[str, str] = {
    "specialises": "makes the foundation requirement more specific to the project",
    "equivalent_to": "expresses substantially the same requirement",
    "extends": "holds the requirement and adds requirements of its own",
    "conflicts_with": "contradicts the foundation requirement",
    "adopts": "takes the foundation entry into the project's doctrine as it stands",
    "rests_on": "operationalizes it",
    "serves": "supports it",
}
NO_COUNTERPART = "no_counterpart"
OUTCOMES: dict[str, str] = {
    "aligned": "existing authoritative project knowledge addresses the obligation",
    "partially_aligned": "the project addresses only part of the obligation",
    "conflicting": "project knowledge contradicts the obligation",
    "not_addressed": "no relevant project rule was found; the obligation applies directly as the foundation states it",
    "not_applicable": "the obligation does not apply to this system (computed from its capabilities)",
    "undetermined": "there is not enough information to establish alignment",
    "not_assessed": "nobody has assessed it yet",
}
# How an outcome stands: what it rests on.
STANDINGS: dict[str, str] = {
    "established": "accepted in the project's constitution",
    "awaiting_review": "a correspondence that needs judgment waits in Review",
    "observed": "a grounded finding of an assessment, with its quote; recorded, not accepted knowledge",
    "draft": "written in the constitution as a draft, never accepted",
    "computed": "computed by Conjecture from applicability",
}
# What an assessment may state for an obligation (not_applicable is computed, never asserted).
FINDINGS = ("aligned", "partially_aligned", "conflicting", "not_addressed", "undetermined")
OBLIGATION_TYPES = ("principle", "law", "invariant", "contextual_constraint")
ORDER = ("conflicting", "partially_aligned", "aligned", "not_addressed", "undetermined", "not_applicable", "not_assessed")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _obligations(proj: Any) -> dict[str, dict[str, Any]]:
    """The foundation's and adopted packs' obligations (the project's own entries are its doctrine)."""
    return {m["key"]: m for m in getattr(proj, "knowledge", []) or []
            if m.get("type") in OBLIGATION_TYPES and (m.get("provenance") or "local") != "local"}


def _outcome_of(rel: str, partial: bool) -> str:
    return "conflicting" if rel == "conflicts_with" else "partially_aligned" if partial else "aligned"


def validate(proj: Any, payload: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Check an alignment proposal: a known relation (or no_counterpart), an obligation the project
    holds, a rule that exists (none for no_counterpart), nothing restating an accepted answer."""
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
    out = {"relation": rel, "target": target, **({"target_type": obl[target]["type"]} if target in obl else {}),
           **({"rule": rule} if rule else {}), **({"extent": "partial"} if extent == "partial" else {})}
    return out, problems


def _applicability(proj: Any, m: dict[str, Any]) -> str:
    from conjecture_behaviour_runner.registry import applicability
    return applicability(m.get("requires") or [], getattr(proj, "profile", None) or {}, m.get("requires_any") or [])["applicability_state"]


_ID = re.compile(r"^[a-z][a-z0-9_]*$")


def _norm_p(s: Any) -> str:
    return " ".join(str(s or "").split()).lower()


def source_authority(proj: Any, source: str) -> str:
    """Whether a document governs the project: ``binding`` when the project declares it so (a
    constitution by default) or its constitution already codifies rules from it; ``context`` when it
    is declared and does neither; ``undeclared`` when the project file does not name it."""
    ref = str(source or "").strip()
    entry = next((c for c in getattr(proj, "context", []) or [] if c.get("ref") == ref), None)
    if any(ref in (r.get("from") or []) for r in getattr(proj, "rules", []) or []):
        return "binding"
    if entry is None:
        return "undeclared"
    return "binding" if entry.get("authority") == "binding" else "context"


def _quote_problem(proj: Any, source: Any, quote: Any) -> str:
    """Why a quote does not ground a correspondence, or "": the source is a file of the project's
    repository and the quote is in it (``claims.quote_in``)."""
    from conjecture_behaviour_runner.claims import quote_in
    root = Path(proj.file).parent if getattr(proj, "file", None) else None
    src = str(source or "").split("#")[0].split(":")[0].strip()
    path = (root / src) if root and not Path(src).is_absolute() else Path(src)
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        if root and (root.parent / src).is_file():
            text = (root.parent / src).read_text(encoding="utf-8", errors="replace")
        else:
            return f"the source {src!r} is not a readable file of the repository"
    return "" if quote_in(quote, text) else f"the quote is not in {src}"


# ── the consolidated assessment ──────────────────────────────────────────────────────────────

def assess(proj: Any, findings: Any, *, by: str, observer: str = "project_agent", sources: Optional[list] = None,
           title: str = "", project: Optional[str] = None) -> dict[str, Any]:
    """Record one consolidated alignment assessment. ``findings``: one per obligation assessed —
    ``obligation``, ``outcome`` (aligned, partially_aligned, conflicting, not_addressed, undetermined),
    ``reason``; a correspondence also names ``rule``, ``relation``, ``source`` and the ``quote`` from the
    source it rests on, and ``needs_judgment`` when a person must decide it. Each correspondence is
    reconciled as a claim; only conflicts and what needs judgment become proposals, in one change set.
    A project states its rules wherever it states them (AGENTS.md, a specification, an ADR); where
    the structured constitution has no rule for one yet, the finding names the source and quote and
    may ``codify`` it (id, principle, the relation): that rule is proposed citing its source, in the
    same change set. Uncodified, the finding is recorded from its quote. A rule is codified only from
    a document the project file declares.
    Refused, with every reason, before anything is recorded if a finding is malformed."""
    from conjecture_behaviour_runner import agent_api
    from conjecture_behaviour_runner.claims import reconcile
    from conjecture_behaviour_runner.claims import validate as claim_shape
    from conjecture_behaviour_runner.discovery import OBSERVERS
    if not (by or "").strip():
        return {"ok": False, "problems": ["say who made the assessment (by)"]}
    if observer not in OBSERVERS:
        return {"ok": False, "problems": [f"observer is one of {', '.join(OBSERVERS)}"]}
    if not isinstance(findings, list) or not findings:
        return {"ok": False, "problems": ["findings is a non-empty list, one per obligation assessed"]}
    obl, rules = _obligations(proj), {r["key"]: r for r in getattr(proj, "rules", []) or []}
    problems, seen = [], set()
    codified_as: dict[str, str] = {}
    for i, f in enumerate(findings):
        f = f if isinstance(f, dict) else {}
        k, oc = str(f.get("obligation") or ""), str(f.get("outcome") or "")
        at = f"finding {i} ({k or 'no obligation'})"
        if k not in obl:
            problems.append(f"{at}: not an obligation of the foundation or an adopted pack")
        elif k in seen:
            problems.append(f"{at}: assessed twice; one finding per obligation")
        seen.add(k)
        if oc not in FINDINGS:
            problems.append(f"{at}: outcome is one of {', '.join(FINDINGS)} (not_applicable is computed)")
        if not str(f.get("reason") or "").strip():
            problems.append(f"{at}: say why (reason)")
        if oc in ("aligned", "partially_aligned", "conflicting"):
            rel = str(f.get("relation") or "")
            if not f.get("source") or not str(f.get("quote") or "").strip():
                problems.append(f"{at}: a correspondence rests on a source and the quote from it")
            if not f.get("rule"):
                # The project states it in one of its governing documents and the structured
                # constitution has no rule for it yet: the finding may codify one (id, principle),
                # which reaches the constitution the way every rule does, as a rule proposal.
                cod = f.get("codify")
                if oc == "conflicting" and not cod:
                    problems.append(f"{at}: a conflict names the rule, or codifies it from its source")
                if cod is not None:
                    if not isinstance(cod, dict) or not _ID.match(str(cod.get("id") or "")) or not str(cod.get("principle") or "").strip():
                        problems.append(f"{at}: codify gives the rule's id (lower_snake_case) and its principle")
                    elif str(cod["id"]) in rules:
                        problems.append(f"{at}: rule {cod['id']} is already in the constitution; name it as the rule")
                    elif str(cod["id"]) in codified_as and _norm_p(codified_as[str(cod["id"])]) != _norm_p(cod["principle"]):
                        problems.append(f"{at}: rule {cod['id']} is codified twice with different principles")
                    else:
                        codified_as[str(cod["id"])] = str(cod["principle"])
                    if source_authority(proj, str(f.get("source") or "")) == "undeclared":
                        problems.append(f"{at}: {f.get('source')} is not declared under engineering_context in the project "
                                        "file; a rule is codified only from a document the project declares")
                    if rel not in RELATIONS or (rel == "conflicts_with") != (oc == "conflicting"):
                        problems.append(f"{at}: a codified rule states its relation to the obligation")
                continue
            if str(f.get("rule") or "") not in rules:
                problems.append(f"{at}: {f.get('rule')!r} is not a rule of the constitution")
            if rel not in RELATIONS or (rel == "conflicts_with") != (oc == "conflicting"):
                problems.append(f"{at}: a {oc} finding's relation is "
                                + ("conflicts_with" if oc == "conflicting" else "one of " + ", ".join(r for r in RELATIONS if r != "conflicts_with")))
    if problems:
        return {"ok": False, "problems": problems}

    pf = str(proj.file) if getattr(proj, "file", None) else None
    rows: dict[str, dict[str, Any]] = {}
    judgments: list[tuple[str, dict[str, Any], dict[str, Any], str]] = []
    codify: list[tuple[str, dict[str, Any], dict[str, Any], dict[str, Any], str]] = []
    for f in findings:
        k, oc = f["obligation"], f["outcome"]
        if _applicability(proj, obl[k]) == "not_applicable":
            rows[k] = {"outcome": "not_applicable", "standing": "computed",
                       "reason": "it does not apply to this system; the finding was set aside", "set_aside": oc}
            continue
        row = {"outcome": oc, "standing": "observed", "reason": str(f["reason"]).strip()[:600]}
        if oc in ("aligned", "partially_aligned", "conflicting") and not f.get("rule"):
            src = str(f["source"])
            unquoted = _quote_problem(proj, src, f["quote"])
            row.update(source=src, quote=str(f["quote"])[:600], authority=source_authority(proj, src))
            if unquoted:
                row.update(outcome="undetermined", reason=unquoted, asserted=oc)
            elif f.get("codify"):
                cod = f["codify"]
                row.update(rule=str(cod["id"]), relation=str(f["relation"]), codified=True,
                           **({"extent": "partial"} if oc == "partially_aligned" else {}))
                relation = {"type": str(f["relation"]), "to": k, **({"extent": "partial"} if oc == "partially_aligned" else {})}
                payload = {"id": str(cod["id"]), "principle": " ".join(str(cod["principle"]).split())[:600],
                           "from": [src], "section": str(cod.get("section") or "") or None,
                           "source_section": str(cod.get("source_section") or "") or None, "relations": [relation]}
                claim = {"subject": {"type": "constitution", "id": payload["id"]}, "content": {"principle": payload["principle"]},
                         "provenance": {"source": src, "quote": str(f["quote"]), "method": "asserted", "observer": observer}}
                row["standing"] = "awaiting_review"
                codify.append((k, claim, payload, row, str(f["reason"])))
            rows[k] = row
            continue
        if oc in ("aligned", "partially_aligned", "conflicting"):
            claim = {"subject": {"type": "constitution", "id": f["rule"]}, "relation": f["relation"],
                     "object": {"type": obl[k]["type"], "id": k}, **({"extent": "partial"} if oc == "partially_aligned" else {}),
                     "provenance": {"source": str(f["source"]), "quote": str(f["quote"]), "method": "asserted", "observer": observer}}
            shape = claim_shape(claim)
            r = ({"disposition": "unresolved", "reason": "; ".join(shape)} if shape
                 else {"disposition": "unresolved", "reason": unquoted} if (unquoted := _quote_problem(proj, f["source"], f["quote"]))
                 else reconcile(claim, proj))
            row.update(rule=f["rule"], relation=f["relation"], source=str(f["source"]), quote=str(f["quote"])[:600],
                       **({"extent": "partial"} if oc == "partially_aligned" else {}), claim=r["disposition"])
            if r["disposition"] == "unresolved":
                row.update(outcome="undetermined", standing="observed", reason=r["reason"], asserted=oc)
            elif r["disposition"] == "established":
                row["standing"] = "established"
            elif r["disposition"] == "conflicting" or oc == "conflicting" or f.get("needs_judgment"):
                row["standing"] = "awaiting_review"
                judgments.append((k, claim, row, r["reason"] if r["disposition"] == "conflicting" else str(f["reason"])))
        rows[k] = row
    # One rule may ground several obligations: findings that codify the same rule become one proposal
    # carrying every relation (its principle as first stated; a different one is refused above).
    merged: dict[str, tuple[str, dict[str, Any], dict[str, Any], dict[str, Any], str]] = {}
    for k, claim, payload, row, why in codify:
        if payload["id"] in merged:
            first = merged[payload["id"]]
            first[2]["relations"].extend(payload["relations"])
            row["shares_proposal_with"] = first[0]
        else:
            merged[payload["id"]] = (k, claim, payload, row, why)
    rows_by_rule = {}
    for k, _, payload, row, _ in codify:
        rows_by_rule.setdefault(payload["id"], []).append(row)
    codify = list(merged.values())
    change_set = None
    if judgments or codify:
        n = len(judgments) + len(codify)
        cs = agent_api.call("open_change_set", {"title": title or f"Foundation alignment: {n} item{'s' if n > 1 else ''} to decide",
                                                "summary": "From one alignment assessment: rules the project states in its own "
                                                           "documents that the structured constitution does not hold yet, each with "
                                                           "the obligation it corresponds to, and correspondences that conflict or "
                                                           "need judgment. The rest of the assessment is recorded without a decision.",
                                                "author": by, **({"project": pf} if pf else {})})
        change_set = cs.get("id")
        from conjecture_behaviour_runner.claims import proposal_from_claim
        for k, claim, payload, row, why in codify:
            out = agent_api._file_claims([claim], "rule", payload, rationale=why, evidence=[claim["provenance"]["source"]],
                                         author=by, project=pf, change_set=change_set or "", require_source=True)
            pid = (out.get("filed") or [None])[0]
            for r in rows_by_rule[payload["id"]]:
                r["proposal"] = pid
                if not pid:
                    r.update(standing="observed", codified=False, filing=out.get("error") or "")
        for k, claim, row, why in judgments:
            kind, payload = proposal_from_claim(claim)
            out = agent_api._file_claims([claim], kind, payload, rationale=why, evidence=[claim["provenance"]["source"]],
                                         author=by, project=pf, change_set=change_set or "", require_source=True)
            row["proposal"] = (out.get("filed") or [None])[0]
            if not row["proposal"]:
                row["standing"] = "observed"
    for k, m in obl.items():
        if k not in rows and _applicability(proj, m) == "not_applicable":
            rows[k] = {"outcome": "not_applicable", "standing": "computed", "reason": OUTCOMES["not_applicable"]}
    counts = {o: sum(1 for r in rows.values() if r["outcome"] == o) for o in ORDER}
    counts["not_assessed"] = sum(1 for k in obl if k not in rows)
    rec = {"assessed_at": _now().isoformat(), "by": by.strip()[:120], "observer": observer,
           "sources": [str(s) for s in sources or []][:40], "obligations": rows, "counts": counts,
           "change_set": change_set, "for_review": sum(1 for r in rows.values() if r.get("proposal"))}
    from conjecture_behaviour_runner.campaigns import _pid as cp_pid
    from conjecture_behaviour_runner.store.db import operational
    from conjecture_behaviour_runner.store.models import AlignmentAssessment
    with operational() as s, s.begin():
        s.add(AlignmentAssessment(project_id=cp_pid(s, proj.file, create=True), created_at=_now(), record=rec))
    return {"ok": True, **rec}


def assessments(proj: Any, limit: int = 5) -> list[dict[str, Any]]:
    """The project's alignment assessments, newest first."""
    if getattr(proj, "file", None) is None:
        return []
    from sqlalchemy import select

    from conjecture_behaviour_runner.campaigns import _pid as cp_pid
    from conjecture_behaviour_runner.store.db import operational
    from conjecture_behaviour_runner.store.models import AlignmentAssessment
    with operational() as s:
        pid = cp_pid(s, proj.file, create=False)
        if pid is None:
            return []
        rows = s.scalars(select(AlignmentAssessment).where(AlignmentAssessment.project_id == pid)
                         .order_by(AlignmentAssessment.seq.desc()).limit(limit)).all()
        return [copy.deepcopy(r.record) for r in rows]


# ── reading it ───────────────────────────────────────────────────────────────────────────────

def _proposals(project_file: Optional[str]) -> dict[str, dict[str, Any]]:
    from conjecture_behaviour_runner import proposal_store
    from conjecture_behaviour_runner.agent_api import _proposal_dir, _root
    return {p["id"]: p for p in proposal_store.items(_root(_proposal_dir(project_file))) if p.get("kind") == "alignment"}


def summary(proj: Any) -> dict[str, Any]:
    """Alignment in both directions. Every obligation of the foundation and adopted packs with its
    outcome and what that rests on: an accepted relation in the constitution (established), the latest
    assessment (observed, or awaiting review), a draft in the constitution, or applicability (computed);
    otherwise not assessed. And every project rule with the obligations it corresponds to; a rule with
    none is the project's own doctrine."""
    obl = _obligations(proj)
    props = _proposals(str(proj.file) if getattr(proj, "file", None) else None)
    rules = getattr(proj, "rules", []) or []
    found = {f["to"]: f for f in getattr(proj, "alignment_findings", []) or []}
    latest = (assessments(proj, 1) or [None])[0]
    seen = (latest or {}).get("obligations") or {}
    rows = []
    for key, m in obl.items():
        appl = _applicability(proj, m)
        corr = [{"rule": r["key"], "relation": x["type"], "reads_as": x.get("reads_as") or x["type"], "status": x.get("status"),
                 **({k: x[k] for k in ("extent", "proposal", "by", "date") if x.get(k)})}
                for r in rules for x in r.get("relations") or [] if x["to"] == key]
        waiting = [{"proposal": p["id"], "rule": (p.get("payload") or {}).get("rule"), "relation": (p.get("payload") or {}).get("relation")}
                   for p in props.values() if p.get("status") == "proposed" and (p.get("payload") or {}).get("target") == key]
        acc = [c for c in corr if c["status"] == "accepted"]
        row: dict[str, Any]
        if appl == "not_applicable":
            row = {"outcome": "not_applicable", "standing": "computed", "reason": OUTCOMES["not_applicable"]}
        elif acc:
            outs = {_outcome_of(c["relation"], bool(c.get("extent"))) for c in acc}
            row = {"outcome": next(o for o in ORDER if o in outs), "standing": "established",
                   "reason": "; ".join(f"{c['rule']} {c['reads_as']} it" + (" in part" if c.get("extent") else "") for c in acc)}
        elif key in found:
            row = {"outcome": "not_addressed", "standing": "established", "reason": "a person accepted that no project rule restates it"}
        elif key in seen:
            row = dict(seen[key])
            p = props.get(row.get("proposal") or "")
            if p is not None and p.get("status") not in ("proposed", "accepted", "applied"):
                row.update(outcome="undetermined", standing="observed",
                           reason=f"the proposed correspondence was {p.get('status')} in Review")
            elif p is not None and p.get("status") != "proposed" and row.get("standing") == "awaiting_review":
                row["standing"] = "observed"
        elif waiting:
            w = waiting[0]
            row = {"outcome": _outcome_of(str(w["relation"]), False) if w["relation"] in RELATIONS else "not_addressed",
                   "standing": "awaiting_review", "reason": "a proposed correspondence waits in Review"}
        elif corr:
            outs = {_outcome_of(c["relation"], bool(c.get("extent"))) for c in corr}
            row = {"outcome": next(o for o in ORDER if o in outs), "standing": "draft",
                   "reason": "; ".join(f"{c['rule']} {c['reads_as']} it" for c in corr) + " (a draft in the constitution)"}
        elif appl != "applicable":
            row = {"outcome": "undetermined", "standing": "computed", "reason": "whether it applies is undetermined"}
        else:
            row = {"outcome": "not_assessed", "standing": None, "reason": OUTCOMES["not_assessed"]}
        rows.append({"key": key, "name": m.get("name") or key, "type": m["type"], "provenance": m.get("provenance"),
                     "domain": m.get("domain"), "applicability": appl, "correspondences": corr, "waiting": waiting, **row})
    counts = {o: sum(1 for r in rows if r["outcome"] == o) for o in ORDER}
    own = [{"rule": r["key"], "principle": r.get("principle"), "corresponds_to": [
        {"to": x["to"], "relation": x["type"], "status": x.get("status")} for x in r.get("relations") or [] if x.get("to_type") in OBLIGATION_TYPES]}
        for r in rules]
    # A rule an assessment found corresponding counts too: the other direction reads both.
    for r in own:
        r["observed"] = sorted(k for k, v in seen.items() if v.get("rule") == r["rule"] and v.get("outcome") in ("aligned", "partially_aligned", "conflicting"))
    return {"obligations": rows, "counts": counts, "total": len(rows),
            "applicable": sum(1 for r in rows if r["applicability"] == "applicable"),
            "rules": own, "own_doctrine": sum(1 for r in own if not r["corresponds_to"] and not r["observed"]),
            "latest_assessment": ({k: latest[k] for k in ("assessed_at", "by", "observer", "sources", "change_set", "for_review", "counts")}
                                  if latest else None),
            "relations": RELATIONS, "outcomes": OUTCOMES, "standings": STANDINGS, "order": list(ORDER),
            "says": "Alignment is not compliance: a corresponding rule does not show the project follows it, and an obligation "
                    "with no project rule is not a missing obligation; it applies directly. Assurance (campaigns, checks, "
                    "evidence) verifies the obligations."}
