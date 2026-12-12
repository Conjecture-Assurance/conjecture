"""Discovery: what the implemented system is, observed from its code and reconciled with what the
project declares.

The declaration (conjecture.yaml ``profile``, ``scope``) is a claim. Discovery establishes facts from
the implementation and files each one as a proposal for a person to accept or reject:

- **observed_capability** — a capability present, absent or uncertain, with the files that show it;
- **observed_surface** — a way into the implemented system, placed under a declared product surface
  or reported as undeclared;
- **observation_gap** — what could not be settled, and what would settle it.

Who observes is recorded. Today the observer is the project's own coding agent, reaching Conjecture
over MCP: useful evidence, but not independent of the project. Conjecture's own discovery agent, when
it runs, is the independent observer.

The observer never decides. Discrepancies are computed here, by code, from the declaration and the
observations a person accepted; applicability (registry.applicability) reads them so that an
observation can widen what applies and never narrows it.

Everything an observer may say is generated from the ontology and the taxonomy (``contract()``,
``tool_params()``) and checked again by ``validate_*``: one source for the vocabulary the observer
reads, the schema it is held to and the check that follows.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

# What an observation of a capability says, in the order of how much it settles.
OBSERVATION_STATES: dict[str, str] = {
    "present": "the code shows the system does this",
    "absent": "the places it would be implemented were examined and it is not there",
    "uncertain": "the code that could be read does not settle it",
}
# What reconciling one capability's declaration with its accepted observation finds.
RECONCILIATION_STATES: dict[str, str] = {
    "agrees": "the observation confirms the declaration",
    "discrepancy": "the observation contradicts the declaration",
    "undeclared": "observed, but the project has not declared it either way",
    "unobserved": "no accepted observation settles it yet",
}
# Who made an observation. Only Conjecture's own agent is independent of the project.
OBSERVERS: dict[str, str] = {
    "project_agent": "the project's own coding agent, reaching Conjecture over MCP; not independent of the project",
    "conjecture_agent": "Conjecture's discovery agent; independent of the project",
    "person": "a person, recorded by name",
}
OBSERVATION_KINDS = ("observed_capability", "observed_surface", "observation_gap")
# Who is independent of the project. Independence is provenance, never a weight: an independent
# observation is not presumed more correct than the host's (docs/discovery-agent.md §7).
INDEPENDENT_OBSERVERS = ("conjecture_agent", "person")
# The standing of one claim about the system, from who has examined it and whether they agree.
STANDINGS: dict[str, str] = {
    "self_reported": "the host describes its own system: the declaration, or its own agent's observation",
    "independently_observed": "an independent party (Conjecture's discovery agent, or a named person) examined it",
    "corroborated": "an independent observation agrees with another observer's",
    "disputed": "accepted observations disagree; a person decides between them",
    # Not computed yet: the policy's independent_evidence is stated and shown, but an evidence record
    # does not say who produced it, so no evidence can be judged independent. Never from observations.
    "independently_verified": "evidence from a check run by a party independent of the project established it "
                              "(not computed yet: evidence does not record who produced it)",
    "unexamined": "neither declared nor observed",
}
GAP_SUBJECTS = ("capability", "surface")


def _concept(key: str) -> dict[str, Any]:
    from .ontology import concepts
    return next((c for c in concepts() if c["key"] == key), {"key": key, "definition": ""})


def _capabilities() -> dict[str, dict[str, Any]]:
    from .registry import taxonomy
    return taxonomy()["capabilities"]


def _describe(key: str) -> str:
    c = _concept(key)
    text = c.get("definition") or ""
    for b in c.get("boundaries") or []:
        text += f" Not to be confused with {str(b.get('term')).replace('_', ' ')}: {b.get('says')}"
    return text


def tool_params() -> dict[str, dict[str, Any]]:
    """The observation tools' parameters, with their closed values and descriptions taken from the
    ontology and the taxonomy. The MCP server serves these as the tools' input schemas."""
    caps = _capabilities()
    ev = {"type": "array", "description": "The files that show it: each {path, lines, why}. Paths are relative "
          "to the repository root and inside the system's scope. Cite only what you read.",
          "items": {"type": "object", "properties": {"path": {"type": "string"}, "lines": {"type": "string"},
                                                     "why": {"type": "string"}}, "required": ["path"]}}
    proj = {"project": {"type": "string", "description": "Path to conjecture.yaml (default: search upward)"}}
    by = {"author": {"type": "string", "description": "Who observes: the agent and its model"}}
    return {
        "observe_capability": {
            "capability": {"type": "string", "enum": list(caps), "description": _describe("capability") + " Keys: "
                           + "; ".join(f"{k} — {v.get('label')}" for k, v in caps.items())},
            "state": {"type": "string", "enum": list(OBSERVATION_STATES),
                      "description": "; ".join(f"{k}: {v}" for k, v in OBSERVATION_STATES.items())},
            "reason": {"type": "string", "description": "One sentence: why the evidence shows this state"},
            "at_surface": {"type": "string", "description": "The declared product surface where it is exercised, if one"},
            "evidence": ev, **by, **proj},
        "observe_surface": {
            "name": {"type": "string", "description": _describe("observed_surface")},
            "paths": {"type": "array", "items": {"type": "string"}, "description": "The paths that implement it"},
            "declared_surface": {"type": "string", "description": "The declared product surface it belongs to; "
                                 "leave it out when none fits, and it is reported as undeclared"},
            "reason": {"type": "string", "description": "One sentence: what it is"},
            "evidence": ev, **by, **proj},
        "note_gap": {
            "subject_type": {"type": "string", "enum": list(GAP_SUBJECTS)},
            "subject": {"type": "string", "description": "The capability key or surface name it is about"},
            "question": {"type": "string", "description": "What could not be settled"},
            "would_settle": {"type": "string", "description": "What would settle it (a file, a person, a run)"},
            **by, **proj},
    }


def _scope_problem(rel: str, root: Path, scope: dict[str, Any]) -> Optional[str]:
    p = Path(rel)
    if not rel or p.is_absolute() or ".." in p.parts:
        return f"{rel!r}: a path relative to the repository root"
    full = (root / p).resolve()
    if root.resolve() not in full.parents and full != root.resolve():
        return f"{rel}: outside the repository"
    if not full.exists():
        return f"{rel}: not found in the repository"
    inc, exc = scope.get("include") or [], scope.get("exclude") or []
    under = lambda d: p == Path(d) or Path(d) in p.parents  # noqa: E731
    if inc and not any(under(d) for d in inc):
        return f"{rel}: outside the system's scope ({', '.join(inc)})"
    if any(under(d) for d in exc):
        return f"{rel}: in a path the scope excludes"
    return None


def _evidence(items: Any, root: Path, scope: dict[str, Any], problems: list[str]) -> list[dict[str, str]]:
    out = []
    for i, e in enumerate(items or []):
        e = {"path": e} if isinstance(e, str) else e
        if not isinstance(e, dict) or not e.get("path"):
            problems.append(f"evidence[{i}]: needs a path")
            continue
        bad = _scope_problem(str(e["path"]), root, scope)
        if bad:
            problems.append(f"evidence[{i}]: {bad}")
            continue
        out.append({k: str(e[k]) for k in ("path", "lines", "why") if e.get(k)})
    return out


def _surfaces(proj) -> list[str]:
    return [s["name"] for s in (proj.scope or {}).get("surfaces") or []]


def validate_capability(proj, capability: str, state: str, reason: str, evidence: Any,
                        at_surface: str = "") -> tuple[dict[str, Any], list[str]]:
    problems: list[str] = []
    if capability not in _capabilities():
        problems.append(f"capability {capability!r} is not in the taxonomy")
    if state not in OBSERVATION_STATES:
        problems.append(f"state must be one of {', '.join(OBSERVATION_STATES)}")
    if not str(reason or "").strip():
        problems.append("reason: say why the evidence shows this")
    ev = _evidence(evidence, proj.root, proj.scope or {}, problems)
    if state in ("present", "absent") and not ev and not any(p.startswith("evidence") for p in problems):
        problems.append(f"{state} needs evidence: the files that show it" + (" (for absent: where you looked)" if state == "absent" else ""))
    if at_surface and at_surface not in _surfaces(proj):
        problems.append(f"at_surface {at_surface!r} is not a declared product surface ({', '.join(_surfaces(proj)) or 'none declared'})")
    payload = {"concept": "observed_capability", "capability": capability, "state": state, "reason": reason,
               "at_surface": at_surface or None, "evidence": ev}
    return payload, problems


def validate_surface(proj, name: str, paths: Any, reason: str, evidence: Any,
                     declared_surface: str = "") -> tuple[dict[str, Any], list[str]]:
    problems: list[str] = []
    if not str(name or "").strip():
        problems.append("name: required")
    ps = []
    for p in paths or []:
        bad = _scope_problem(str(p), proj.root, proj.scope or {})
        (problems.append(f"paths: {bad}") if bad else ps.append(str(p)))
    if not ps and not any(p.startswith("paths") for p in problems):
        problems.append("paths: at least one path that implements it")
    if declared_surface and declared_surface not in _surfaces(proj):
        problems.append(f"declared_surface {declared_surface!r} is not a declared product surface ({', '.join(_surfaces(proj)) or 'none declared'})")
    if not str(reason or "").strip():
        problems.append("reason: say what it is")
    ev = _evidence(evidence, proj.root, proj.scope or {}, problems)
    payload = {"concept": "observed_surface", "name": name, "paths": ps, "declared_surface": declared_surface or None,
               "reason": reason, "evidence": ev}
    return payload, problems


def validate_gap(proj, subject_type: str, subject: str, question: str, would_settle: str) -> tuple[dict[str, Any], list[str]]:
    problems: list[str] = []
    if subject_type not in GAP_SUBJECTS:
        problems.append(f"subject_type must be one of {', '.join(GAP_SUBJECTS)}")
    elif subject_type == "capability" and subject not in _capabilities():
        problems.append(f"capability {subject!r} is not in the taxonomy")
    if not str(question or "").strip():
        problems.append("question: required")
    payload = {"concept": "observation_gap", "subject_type": subject_type, "subject": subject,
               "question": question, "would_settle": would_settle or None}
    return payload, problems


def file_observation(kind: str, payload: dict[str, Any], problems: list[str], author: str,
                     project: Optional[str], observer: str = "project_agent") -> dict[str, Any]:
    """Refuse an invalid observation with every reason, or file it as a proposal with its observer."""
    if problems:
        return {"ok": False, "refused": kind, "problems": problems,
                "next": "Correct these and call again; nothing was filed."}
    from .agent_api import op_propose
    payload = {**payload, "observed_by": {"kind": observer, "name": author or "unnamed agent"}}
    paths = [e["path"] for e in payload.get("evidence") or []] or list(payload.get("paths") or [])
    return op_propose(kind, payload, rationale=str(payload.get("reason") or payload.get("question") or ""),
                      evidence=paths, author=author or "agent", project=project, _checked=True)


def contract(project: Optional[str] = None) -> dict[str, Any]:
    """What an observer reads before it starts: the system as declared, and the vocabulary it may use,
    with each term's meaning from the ontology and the taxonomy."""
    from .agent_api import _project
    p = _project(project)
    caps = p.profile.get("capabilities") or {}
    return {
        "system": p.system, "project": p.project, "repository_root": str(p.root),
        "scope": p.scope, "declared_capabilities": {k: caps.get(k, "undetermined") for k in _capabilities()},
        "declaration_is_a_claim": "Establish each fact from the code; do not confirm the declaration by reading it back.",
        "you_may_report": {k: _describe(k) for k in OBSERVATION_KINDS},
        "capabilities": {k: {"label": v.get("label"), "makes_possible": v.get("risks")} for k, v in _capabilities().items()},
        "states": OBSERVATION_STATES,
        "you_may_not": "declare a capability, decide whether a failure mode applies, exclude anything, record a "
                       "verdict, or state a discrepancy: discrepancies are computed from what a person accepts.",
        "tools": list(tool_params()),
    }


# ── reconciliation (code; the observer has no part in it) ─────────────────────────────

def _accepted(root: Path) -> list[dict[str, Any]]:
    """Every observation filed for the project at ``root`` (the callers read the decided ones)."""
    from conjecture_behaviour_runner import proposal_store
    return [r for r in proposal_store.items(root) if r.get("kind") in OBSERVATION_KINDS]


def observed_present(root: Path) -> list[str]:
    """Capabilities whose latest accepted observation is present."""
    latest = _latest_capabilities(_accepted(root))
    return sorted(k for k, r in latest.items() if r["payload"].get("state") == "present")


def observed_present_at(root: Path) -> dict[str, list[str]]:
    """By declared surface: capabilities an accepted observation found present there."""
    out: dict[str, set[str]] = {}
    for r in _accepted(root):
        pl = r.get("payload") or {}
        if r.get("kind") == "observed_capability" and r.get("status") == "accepted" and pl.get("state") == "present" and pl.get("at_surface"):
            out.setdefault(pl["at_surface"], set()).add(pl["capability"])
    return {k: sorted(v) for k, v in out.items()}


def _latest_capabilities(records: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    latest: dict[str, dict[str, Any]] = {}
    for r in records:
        if r.get("kind") != "observed_capability" or r.get("status") != "accepted":
            continue
        k = (r.get("payload") or {}).get("capability")
        if k and (k not in latest or str(r.get("decided_at") or "") >= str(latest[k].get("decided_at") or "")):
            latest[k] = r
    return latest


def _observer(r: dict[str, Any]) -> tuple[str, str]:
    ob = (r.get("payload") or {}).get("observed_by") or {}
    return (ob.get("kind") or "project_agent", ob.get("name") or "")


def standing(declared: Any, records: list[dict[str, Any]]) -> str:
    """One capability's standing from its accepted observations (the latest of each observer) and
    its declaration. Corroboration is agreement, not verification: two observers reading the same
    document can agree on it without establishing that the system complies."""
    latest: dict[tuple[str, str], dict[str, Any]] = {}
    for r in records:
        k = _observer(r)
        if k not in latest or str(r.get("decided_at") or "") >= str(latest[k].get("decided_at") or ""):
            latest[k] = r
    settled = {k: (r.get("payload") or {}).get("state") for k, r in latest.items()}
    settled = {k: v for k, v in settled.items() if v in ("present", "absent")}
    if len(set(settled.values())) > 1:
        return "disputed"
    indep = [k for k in latest if k[0] in INDEPENDENT_OBSERVERS]
    if any(k in settled and any(o != k and settled.get(o) == settled[k] for o in settled) for k in indep):
        return "corroborated"
    if indep:
        return "independently_observed"
    return "self_reported" if latest or declared in (True, False) else "unexamined"


def _state(declared: Any, observed: Optional[str]) -> str:
    if observed not in ("present", "absent"):
        return "unobserved"
    if declared is not True and declared is not False:
        return "undeclared"
    return "agrees" if declared == (observed == "present") else "discrepancy"


# What the evidence says about one system type, from its defining capabilities. Observation outranks
# declaration: a person accepted it from the implementation, while the declaration is a claim.
TYPE_DETERMINATIONS: dict[str, str] = {
    "established": "named by the project, and an accepted observation shows its defining capabilities",
    "observed_unnamed": "an accepted observation shows its defining capabilities; the project does not name it",
    "declared": "named by the project, and its defining capabilities are declared present; not yet observed",
    "implied": "its defining capabilities are declared present; the project does not name it",
    "contradicted": "named by the project, but its defining capabilities are declared or observed absent",
    "named_only": "named by the project; it has no defining capability, so nothing can confirm or rule it out",
    "not_this_type": "its defining capabilities are declared or observed absent",
    "undetermined": "its defining capabilities are neither declared nor observed",
}


def _any_of(values: list[Optional[bool]]) -> Optional[bool]:
    """A type holds when ANY of its defining capabilities is present (a physical agent perceives OR
    acts), and is ruled out when every one is absent; otherwise unknown (also when it has none)."""
    if any(v is True for v in values):
        return True
    return False if values and all(v is False for v in values) else None


def system_types(proj, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Each system type in the taxonomy, determined for this system from its defining capabilities:
    what the project declares, what accepted observations show and who made them. Code decides; the
    project's own list of types is one input, never the answer."""
    from conjecture_behaviour_runner.registry import taxonomy
    by_cap = {r["capability"]: r for r in rows}
    named = set(proj.profile.get("types") or [])
    out = []
    for key, t in taxonomy()["system_types"].items():
        defining = [by_cap.get(c) or {"capability": c, "label": c, "declared": None, "observed": None, "observed_by": None}
                    for c in (t.get("defining_capabilities") or [])]
        decl = _any_of([d["declared"] if isinstance(d["declared"], bool) else None for d in defining])
        obs = _any_of([{"present": True, "absent": False}.get(d["observed"]) for d in defining])
        is_named = key in named
        if obs is not None:
            state = ("established" if is_named else "observed_unnamed") if obs else ("contradicted" if is_named else "not_this_type")
        elif decl is not None:
            state = ("declared" if is_named else "implied") if decl else ("contradicted" if is_named else "not_this_type")
        else:
            state = "named_only" if is_named and not defining else "undetermined"
        observers = sorted({((d.get("observed_by") or {}).get("kind") or "project_agent") for d in defining if d.get("observed")})
        out.append({"type": key, "label": t.get("label") or key, "named": is_named, "determination": state,
                    "by_declaration": decl, "by_observation": obs, "observers": observers,
                    "defining": [{k: d.get(k) for k in ("capability", "label", "declared", "observed", "observed_by")} for d in defining]})
    return out


def reconcile(proj) -> dict[str, Any]:
    """The declaration against the observations a person accepted: agreements, discrepancies, what is
    undeclared and what is not yet observed, for capabilities and surfaces; and what is pending."""
    records = _accepted(proj.root)
    latest = _latest_capabilities(records)
    caps = proj.profile.get("capabilities") or {}
    rows = []
    by_cap: dict[str, list[dict[str, Any]]] = {}
    for r in records:
        if r.get("kind") == "observed_capability" and r.get("status") == "accepted":
            by_cap.setdefault((r.get("payload") or {}).get("capability"), []).append(r)
    for k, v in _capabilities().items():
        r = latest.get(k)
        obs = (r or {}).get("payload") or {}
        rows.append({"capability": k, "label": v.get("label"), "declared": caps.get(k),
                     "standing": standing(caps.get(k), by_cap.get(k) or []),
                     "observers": sorted({_observer(x)[0] for x in by_cap.get(k) or []}),
                     "observed": obs.get("state"), "state": _state(caps.get(k), obs.get("state")),
                     "at_surface": obs.get("at_surface"), "evidence": obs.get("evidence") or [],
                     "observed_by": obs.get("observed_by"), "proposal": (r or {}).get("id")})
    surf = [r for r in records if r.get("kind") == "observed_surface" and r.get("status") == "accepted"]
    declared = _surfaces(proj)
    surfaces = [{"name": s, "observed": [x["payload"]["name"] for x in surf if x["payload"].get("declared_surface") == s]}
                for s in declared]
    undeclared = [{"name": x["payload"]["name"], "paths": x["payload"].get("paths") or [], "proposal": x["id"]}
                  for x in surf if not x["payload"].get("declared_surface")]
    observers = sorted({((x.get("payload") or {}).get("observed_by") or {}).get("kind") or "project_agent"
                        for x in records if x.get("status") == "accepted"})
    return {"capabilities": rows, "system_types": system_types(proj, rows), "type_determinations": TYPE_DETERMINATIONS,
            "surfaces": surfaces, "undeclared_surfaces": undeclared,
            "gaps": [{"subject_type": x["payload"].get("subject_type"), "subject": x["payload"].get("subject"),
                      "question": x["payload"].get("question"), "would_settle": x["payload"].get("would_settle"),
                      "status": x.get("status"), "proposal": x["id"]}
                     for x in records if x.get("kind") == "observation_gap" and x.get("status") != "rejected"],
            "pending": sum(1 for x in records if x.get("status") == "proposed"),
            "accepted": sum(1 for x in records if x.get("status") == "accepted"),
            "observers": observers, "independent": "conjecture_agent" in observers,
            "states": RECONCILIATION_STATES, "observer_kinds": OBSERVERS, "standings": STANDINGS}
