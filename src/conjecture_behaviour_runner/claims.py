"""Claims: what any observer says about the engineering system, typed over the ontology, and their
reconciliation against what is established.

A **claim** is ``subject`` (an ontology concept and an id), ``relation`` (an ontology relation type),
``object`` (concept and id) and ``provenance``: the source it rests on (path, section, quote,
revision), the ``method`` (``extracted`` by code from a declared source, or ``asserted`` by an
agent) and, for an asserted claim, the ``observer`` (``discovery.OBSERVERS``). An **entry claim** names a subject and its
``content`` instead of a relation and an object: this failure mode, or this constitution rule, exists
and says this. A claim is valid when a row of the ontology's ``knowledge_relations`` allows its
relation between its concepts, so a relation the ontology adds becomes claimable without code.

What is established is what the loader read from the project's declared sources (``load_project``):
the registries, the constitution, the manifest. A declared source is authoritative because the
accepted baseline declares it; what it declares is established knowledge carrying that source as its
provenance, and never becomes a proposal. Reconciliation matches a submitted claim against it and
gives one of five dispositions:

* ``established``: it restates a source that already establishes it. Nothing is recorded.
* ``corroborated``: it agrees with established knowledge from another source or observer. Recorded,
  never a decision.
* ``proposed``: new knowledge, or an interpretation no authoritative source states. A person decides.
* ``conflicting``: it contradicts what is established. A person resolves it.
* ``unresolved``: it names something that cannot be resolved (an unknown id, a missing test, a quote
  not in its source). A gap in understanding, returned to the observer; it lowers no coverage figure.

Evidence and decisions are not claims and never pass through here. Authority is standing, not proof:
an established "this test verifies that failure mode" counts only when a run passes the test.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Optional

__all__ = ["DISPOSITIONS", "METHODS", "validate", "reconcile", "claims_from_proposal", "proposal_from_claim",
           "established_claims"]

DISPOSITIONS = ("established", "corroborated", "proposed", "conflicting", "unresolved")
METHODS = ("extracted", "asserted")
_ID = re.compile(r"^[a-z][a-z0-9_]*$")

# Where established knowledge keeps each claimable relation, and which proposal kind stores one a
# person has still to decide. Keyed by the subject's concept and the relation: the homes stay as they
# are (a failure mode's verified_by, a rule's enforced_by and guards).
_HOMES = {
    ("failure_mode", "verified_by"): ("verified_by", "verified_by"),
    ("constitution", "verified_by"): ("enforced_by", "verified_by"),
    ("constitution", "guards"): ("guards", "guards"),
    # a knowledge entry of this type keeps its checks where a failure mode does
    ("negative_verification_scenario", "verified_by"): ("verified_by", "verified_by"),
}
# Alignment (alignment.py): a constitution rule's correspondence to a foundation or pack obligation,
# kept in the rule's relations, a draft until a person accepts it. Stored for a decision as kind alignment.
ALIGNMENT_RELATIONS = ("specialises", "equivalent_to", "extends", "conflicts_with", "adopts", "rests_on", "serves")
_OBLIGATIONS = ("principle", "law", "invariant", "contextual_constraint")
# Registry entry types that are not failure modes but are held as entries a claim can be about.
_KNOWLEDGE_SUBJECTS = ("negative_verification_scenario",)
# Entry claims: which concept a proposal kind creates, and the content fields compared to settle
# whether a claim agrees with an existing entry or contradicts it.
_ENTRIES = {"failure_mode": ("failure_mode", ("name", "definition")), "constitution": ("rule", ("principle",))}


def _rows() -> list[dict[str, Any]]:
    from .ontology import ontology
    return list(ontology().get("knowledge_relations") or [])


def _concepts() -> set[str]:
    from .ontology import ontology
    return {str(c.get("key")) for c in ontology().get("concepts") or []}


def validate(claim: Any, *, require_source: bool = True) -> list[str]:
    """Why a claim is not well formed, or [] when it is. Shape only: whether what it names exists is
    reconciliation's question. ``require_source=False`` is for the older ``propose`` call, whose
    evidence was optional: a claim filed that way records that it names no source."""
    from .discovery import OBSERVERS
    if not isinstance(claim, dict):
        return ["a claim is a mapping"]
    out: list[str] = []
    subj, rel, obj, prov = claim.get("subject"), claim.get("relation"), claim.get("object"), claim.get("provenance")
    concepts = _concepts()
    if not (isinstance(subj, dict) and subj.get("type") and subj.get("id")):
        out.append("subject needs a type (an ontology concept) and an id")
    elif str(subj["type"]) not in concepts:
        out.append(f"subject type {subj['type']!r} is not an ontology concept")
    if rel is None:
        if not isinstance(claim.get("content"), dict) or not claim["content"]:
            out.append("a claim names a relation and an object, or (an entry claim) its content")
        elif isinstance(subj, dict) and str(subj.get("type")) not in _ENTRIES:
            out.append(f"an entry claim is about one of: {', '.join(_ENTRIES)}")
    else:
        if not (isinstance(obj, dict) and obj.get("type") and obj.get("id")):
            out.append("object needs a type (an ontology concept) and an id")
        elif isinstance(subj, dict) and not any(str(subj.get("type")) in r.get("from", []) and r.get("type") == rel
                                                and str(obj["type"]) in r.get("to", []) for r in _rows()):
            out.append(f"the ontology has no relation {subj.get('type')} {rel} {obj['type']}")
        elif isinstance(subj, dict) and (str(subj.get("type")), str(rel)) not in _HOMES and not _is_alignment(claim):
            out.append(f"{subj.get('type')} {rel} is a relation the ontology allows but no project knowledge keeps yet")
    if not isinstance(prov, dict) or (require_source and not prov.get("source")):
        out.append("provenance needs a source (the file the claim rests on)")
    else:
        if prov.get("method") not in METHODS:
            out.append(f"provenance.method is one of: {', '.join(METHODS)}")
        # An asserted claim says who asserts it; an extracted one is read by Conjecture's own code
        # from the source it names, which is its provenance.
        if prov.get("method") == "asserted" and prov.get("observer") not in OBSERVERS:
            out.append(f"provenance.observer is one of: {', '.join(OBSERVERS)}")
    return out


def _is_alignment(claim: dict[str, Any]) -> bool:
    return ((claim.get("subject") or {}).get("type") == "constitution" and claim.get("relation") in ALIGNMENT_RELATIONS
            and (claim.get("object") or {}).get("type") in _OBLIGATIONS)


def _outcome_class(rel: str) -> str:
    return "conflicting" if rel == "conflicts_with" else "aligned"


def _reconcile_alignment(claim: dict[str, Any], proj: Any, pending: dict[str, set], out: Any) -> dict[str, Any]:
    """A rule's correspondence to an obligation, against the rule's relations in the constitution:
    the same relation accepted is established; an accepted relation that reads differently conflicts;
    a draft of it, or none, is an interpretation for a person to decide."""
    sid, rel, oid = str(claim["subject"]["id"]), str(claim["relation"]), str(claim["object"]["id"])
    partial = (claim.get("extent") == "partial")
    obl = {m["key"]: m for m in getattr(proj, "knowledge", []) or [] if m.get("type") in _OBLIGATIONS}
    if oid not in obl or (obl[oid].get("provenance") or "local") == "local":
        return out("unresolved", f"{oid!r} is not a principle, law, invariant or constraint of the foundation or an adopted pack")
    if obl[oid]["type"] != str(claim["object"]["type"]):
        return out("unresolved", f"{oid} is a {obl[oid]['type']}, not a {claim['object']['type']}")
    rule = next((r for r in getattr(proj, "rules", []) or [] if r["key"] == sid), None)
    if rule is None:
        if sid in pending.get("constitution", set()):
            return out("proposed", f"rule {sid} is itself waiting as a proposal")
        return out("unresolved", f"no constitution rule {sid!r} is established or proposed")
    src = str(rule.get("source") or "")
    held = [x for x in rule.get("relations") or [] if x["to"] == oid]
    acc = [x for x in held if x.get("status") == "accepted"]
    if any(x["type"] == rel and (x.get("extent") == "partial") == partial for x in acc):
        return out("established", f"{sid} {rel} {oid} is accepted in {src}", established_by=[src])
    if acc:
        a = acc[0]
        return out("conflicting", f"{sid} is accepted as {a['type']}{' (in part)' if a.get('extent') else ''} {oid} in {src}"
                   + (", which this contradicts" if _outcome_class(a["type"]) != _outcome_class(rel) else ", which this reads differently"),
                   established_by=[src])
    if any(x["type"] == rel for x in held):
        return out("proposed", f"{sid} {rel} {oid} is drafted in {src} and not yet accepted")
    return out("proposed", f"{src or 'the constitution'} does not state how {sid} corresponds to {oid}")


def _norm(s: Any) -> str:
    return " ".join(str(s or "").split())


def quote_in(quote: Any, text: str) -> bool:
    """Whether a source says what it is quoted as saying: whitespace, case and markdown emphasis
    aside (a document's ``**run**`` is quoted as ``run``). The one check every quote passes."""
    def norm(s: Any) -> str:
        return " ".join(re.sub(r"[*_`>|]", "", str(s or "")).split()).lower()
    return bool(norm(quote)) and norm(quote) in norm(text)


def _sources_of(value: str, item: dict[str, Any], field: str) -> list[str]:
    """The sources that establish ``value`` in ``item``'s ``field``: the item's own source, and each
    source that attached it."""
    out = [str(item.get("source") or "")] if value in (item.get(field) or []) and not any(
        value in (a.get(field) or []) for a in item.get("attached") or []) else []
    out += [str(a.get("source") or "") for a in item.get("attached") or [] if value in (a.get(field) or [])]
    return [s for s in out if s]


def _same_source(a: str, b: str) -> bool:
    a, b = a.replace("\\", "/").lstrip("./"), b.replace("\\", "/").lstrip("./")
    return bool(a) and (a == b or a.endswith("/" + b) or b.endswith("/" + a))


def reconcile(claim: dict[str, Any], proj: Any, pending: Optional[dict[str, set]] = None) -> dict[str, Any]:
    """One claim's disposition against the project's established knowledge, with the reason and,
    for a match, the sources that establish it. ``pending``: the ids, by concept, of entries waiting
    as proposals, so a link to a rule proposed in the same change is proposed with it rather than
    unresolved."""
    pending = pending or {}
    from .evidence import check_exists
    prov = claim.get("provenance") or {}
    root = Path(getattr(proj, "root", ".") or ".")
    subj, rel, obj = claim.get("subject") or {}, claim.get("relation"), claim.get("object") or {}
    out = lambda d, why, **k: {"disposition": d, "reason": why, **k}  # noqa: E731
    # A quoted source must say what it is quoted as saying.
    if prov.get("quote"):
        try:
            text = (root / str(prov["source"])).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return out("unresolved", f"the source {prov['source']} cannot be read to check the quote")
        if not quote_in(prov["quote"], text):
            return out("unresolved", f"the quoted text is not in {prov['source']}")
    stype, sid = str(subj.get("type")), str(subj.get("id"))
    if _is_alignment(claim):
        return _reconcile_alignment(claim, proj, pending, out)
    modes = {m["key"]: m for m in getattr(proj, "modes", []) or []}
    rules = {r["key"]: r for r in getattr(proj, "rules", []) or []}
    held = modes if stype == "failure_mode" else rules if stype == "constitution" else (
        {m["key"]: m for m in getattr(proj, "knowledge", []) or [] if m.get("type") == stype} if stype in _KNOWLEDGE_SUBJECTS else {})
    if rel is None:  # an entry claim
        content = claim.get("content") or {}
        item = held.get(sid)
        if item is None:
            return out("proposed", f"no {stype} {sid!r} is established") if _ID.match(sid) else \
                out("unresolved", f"the id {sid!r} is not lower_snake_case")
        fields = _ENTRIES[stype][1]
        differ = [f for f in fields if content.get(f) and _norm(content.get(f)) != _norm(item.get(f))]
        if differ:
            return out("conflicting", f"{stype} {sid} is established with a different {', '.join(differ)}",
                       established_by=[str(item.get("source") or "")])
        src = str(item.get("source") or "")
        return out("established" if _same_source(src, str(prov.get("source"))) else "corroborated",
                   f"{stype} {sid} is established by {src}", established_by=[src])
    item = held.get(sid)
    field, _ = _HOMES[(stype, str(rel))]
    value = str(obj.get("id"))
    if str(rel) == "verified_by" and not check_exists(root, value):
        return out("unresolved", f"{value} does not exist in the repository")
    if str(rel) == "guards" and value not in modes and value not in pending.get("failure_mode", set()):
        return out("unresolved", f"no failure mode {value!r} is established or proposed")
    if item is None:
        if sid in pending.get(stype, set()):
            return out("proposed", f"{stype} {sid} is itself waiting as a proposal")
        return out("unresolved", f"no {stype} {sid!r} is established or proposed for this claim to be about")
    if str(rel) == "guards" and value not in modes:
        return out("proposed", f"failure mode {value} is itself waiting as a proposal")
    srcs = _sources_of(value, item, field)
    if not srcs and str(rel) == "verified_by":
        # A claim about a whole file whose cases are established one by one agrees with them, less
        # precisely: corroborated, never a second, coarser link for a person to approve.
        under = [v for v in item.get(field) or [] if str(v).startswith(value + "::")]
        if under:
            srcs = sorted({s for v in under for s in _sources_of(v, item, field)})
            return out("corroborated", f"{stype} {sid} is established more precisely: {len(under)} cases in {value}",
                       established_by=srcs)
    if not srcs:
        return out("proposed", f"{stype} {sid} does not yet list {value} under {field}")
    same = any(_same_source(s, str(prov.get("source"))) for s in srcs)
    return out("established" if same else "corroborated", f"{stype} {sid} lists {value} under {field}",
               established_by=srcs)


def claims_from_proposal(kind: str, payload: dict[str, Any], *, source: str, observer: str = "project_agent",
                         method: str = "asserted") -> list[dict[str, Any]]:
    """The claims a proposal of a claim kind makes, so the old ``propose`` call is reconciled the
    same way as a typed submission. [] for a kind that is not a claim (a decision, the manifest,
    a skill, a journey)."""
    prov = {"source": source, "method": method, "observer": observer}
    if kind == "verified_by":
        t = str(payload.get("target") or "")
        return [{"subject": {"type": "_target", "id": t}, "relation": "verified_by",
                 "object": {"type": "check", "id": str(c)}, "provenance": prov} for c in payload.get("checks") or []]
    if kind == "guards":
        return [{"subject": {"type": "constitution", "id": str(payload.get("rule") or "")}, "relation": "guards",
                 "object": {"type": "failure_mode", "id": str(m)}, "provenance": prov} for m in payload.get("failure_modes") or []]
    if kind == "alignment":
        if payload.get("relation") not in ALIGNMENT_RELATIONS:
            return []  # no_counterpart records an assessment, not a relation
        return [{"subject": {"type": "constitution", "id": str(payload.get("rule") or "")}, "relation": payload["relation"],
                 "object": {"type": str(payload.get("target_type") or "law"), "id": str(payload.get("target") or "")},
                 **({"extent": "partial"} if payload.get("extent") == "partial" else {}), "provenance": prov}]
    if kind == "failure_mode":
        return [{"subject": {"type": "failure_mode", "id": str(payload.get("id") or "")},
                 "content": {"name": payload.get("name") or payload.get("failure_mode"), "definition": payload.get("definition") or payload.get("law")},
                 "provenance": prov}]
    if kind == "rule":
        return [{"subject": {"type": "constitution", "id": str(payload.get("id") or "")},
                 "content": {"principle": payload.get("principle")}, "provenance": {**prov, **({"section": payload["source_section"]} if payload.get("source_section") else {})}}]
    return []


def resolve_target(claim: dict[str, Any], proj: Any) -> dict[str, Any]:
    """A ``verified_by`` claim from a proposal names its target without saying whether it is a rule or
    a failure mode; the project's knowledge says which (a rule first, as ``apply`` decides it)."""
    if (claim.get("subject") or {}).get("type") != "_target":
        return claim
    sid = str(claim["subject"]["id"])
    entry = next((m for m in getattr(proj, "knowledge", []) or [] if m["key"] == sid and m.get("type") in _KNOWLEDGE_SUBJECTS), None)
    kind = ("constitution" if any(r["key"] == sid for r in getattr(proj, "rules", []) or [])
            else entry["type"] if entry else "failure_mode")
    return {**claim, "subject": {"type": kind, "id": sid}}


def proposal_from_claim(claim: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """The proposal kind and payload that store a claim a person has to decide."""
    subj, rel, obj = claim.get("subject") or {}, claim.get("relation"), claim.get("object") or {}
    if rel is None:
        c = claim.get("content") or {}
        if subj.get("type") == "failure_mode":
            return "failure_mode", {"id": subj["id"], **{k: v for k, v in c.items() if v}}
        return "rule", {"id": subj["id"], **{k: v for k, v in c.items() if v}}
    if rel == "verified_by":
        return "verified_by", {"target": subj["id"], "checks": [obj["id"]]}
    if _is_alignment(claim):
        return "alignment", {"rule": subj["id"], "relation": rel, "target": obj["id"], "target_type": obj["type"],
                             **({"extent": "partial"} if claim.get("extent") == "partial" else {})}
    return "guards", {"rule": subj["id"], "failure_modes": [obj["id"]]}


def established_claims(proj: Any) -> list[dict[str, Any]]:
    """Every claimable relation the project's knowledge holds, each with the source that establishes
    it: the extracted side of the same contract, for display and for comparing two observers."""
    out = []
    knowledge = getattr(proj, "knowledge", []) or []
    for stype, items in (("failure_mode", getattr(proj, "modes", []) or []), ("constitution", getattr(proj, "rules", []) or []),
                         *((t, [m for m in knowledge if m.get("type") == t]) for t in _KNOWLEDGE_SUBJECTS)):
        for item in items:
            for (t, rel), (field, _) in _HOMES.items():
                if t != stype:
                    continue
                for v in item.get(field) or []:
                    for src in _sources_of(str(v), item, field) or [str(item.get("source") or "")]:
                        out.append({"subject": {"type": stype, "id": item["key"]}, "relation": rel,
                                    "object": {"type": "check" if rel == "verified_by" else "failure_mode", "id": str(v)},
                                    "provenance": {"source": src, "method": "extracted"}})
    return out
