"""What waits for a person, wherever they are in the console.

A decision waiting in Review, or evidence a verification request asks of someone, is announced where
the person is (the Review entry of the navigation carries the count), and is a required step only
where it changes something: a campaign names the waiting proposals that would change what its plan
uses, and no others. A proposal about the foundation's alignment, a skill or a journey waits in
Review without being any campaign's step.
"""
from __future__ import annotations

from typing import Any, Optional

# The proposal kinds that change what a campaign's plan uses: the declaration, the knowledge in scope,
# what proves an obligation, an adjudication, the release standard. A codified rule is a new
# obligation in scope at the next baseline, so it bears too.
BEARING_KINDS = ("project_file", "failure_mode", "rule", "verified_by", "guards", "verdict", "release_criteria")


def _waiting(project_file: Optional[str]) -> list[dict[str, Any]]:
    from conjecture_behaviour_runner import proposal_store
    from conjecture_behaviour_runner.agent_api import _proposal_dir, _root
    return proposal_store.items(_root(_proposal_dir(project_file)), "proposed")


def _about(p: dict[str, Any]) -> set[str]:
    pl = p.get("payload") or {}
    return {str(x) for x in (pl.get("target"), pl.get("rule"), pl.get("id"), pl.get("subject_key")) if x}


def bearing_on(project_file: Optional[str], included: set[str]) -> list[dict[str, Any]]:
    """The waiting proposals that would change a campaign whose plan includes ``included``: a change to
    the declaration or a new entry always, a link or verdict when it is about an included obligation."""
    out = []
    for p in _waiting(project_file):
        k = p.get("kind")
        if k not in BEARING_KINDS:
            continue
        if k in ("verified_by", "guards", "verdict") and not (_about(p) & included):
            continue
        out.append({"id": p["id"], "kind": k, "change_set": p.get("change_set") or None})
    return out


def for_person(project_file: Optional[str], where: Any, user: Optional[str], roles: list[str]) -> dict[str, Any]:
    """What waits for this person in this project: the Review decisions (theirs to make if they hold the
    reviewer role) and the verification requests addressed to them."""
    from conjecture_behaviour_runner import verification_requests as vr
    props = _waiting(project_file)
    sets = {p.get("change_set") for p in props if p.get("change_set")}
    reqs = vr.for_assignee(where, user or "", roles=roles) if where and user else []
    review = len(props)
    mine = (review if "reviewer" in roles else 0) + len(reqs)
    return {"review": {"count": review, "change_sets": len(sets), "yours": "reviewer" in roles},
            "requests": [{k: q.get(k) for k in ("id", "campaign", "campaign_name", "kind", "obligations", "due")} for q in reqs],
            "for_you": mine, "roles": roles}
