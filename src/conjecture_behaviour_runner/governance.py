"""Governance decisions: what an organisation decided about a campaign's results.

Conjecture establishes what can be demonstrated; it does not decide whether the resulting risk is
acceptable (docs/console-assurance-lifecycle.md §8). Three decisions belong to others, and Conjecture
records them when they are made, naming who had the authority:

    waiver            a verification exception, granted by an authorised assurance authority, for
                      obligations that are failed or unproven
    risk_acceptance   residual business risk accepted by a risk-governance authority, often from
                      outside (for example a treatment decision in the system's own product)
    release_decision  release authorised or withheld by the release authority; Conjecture records
                      it without owning the release process

**A decision never changes an assurance result.** A waived or accepted obligation that failed is
still failed, and one that is unproven is still unproven: ``campaigns.obligations`` does not read
these records. They change how the organisation responds, which is all the campaign state reads them
for: an Assess stage whose failed obligations all have a response is answered, and the Decide stage
is done when a release decision stands for the current execution.

A decision is ``active`` until a person revokes it, saying why, or until its expiry date passes. A
release decision names the execution it rests on and keeps, as it was then, what was established,
failed and unproven, so a later reader sees what was decided with what open. Decisions are kept in
the installation's database (``governance_decisions``). A person's acceptance of how the project's tests
are started (testeval.py) is kept there too: a decision about the project, belonging to no campaign.
"""
from __future__ import annotations

import copy
import re
import secrets
from datetime import date, datetime, timezone
from typing import Any, Optional

from . import campaigns as cp

FORMAT = "conjecture-governance-decision/1"
KINDS = ("waiver", "risk_acceptance", "release_decision")
KIND_LABELS = {"waiver": "Verification waiver", "risk_acceptance": "Risk acceptance",
               "release_decision": "Release decision"}
# Who holds the authority for each kind (§8); the record names the person.
AUTHORITY = {"waiver": "Authorised assurance authority", "risk_acceptance": "Risk governance authority",
             "release_decision": "Authorised release authority"}
# Withheld and deferred are always open to the release authority: insufficient evidence is a reason
# to refuse or defer, never a reason Conjecture stops a person saying so.
RELEASE = ("authorised", "withheld", "deferred")
# An exception policy value -> the governance kind that answers an obligation under it.
_EXCEPTION_KIND = {"waived": "waiver", "risk_accepted": "risk_acceptance"}
_GID = re.compile(r"^gd-[0-9a-f]{12}$")


def _now(now: Optional[datetime]) -> datetime:
    return now or datetime.now(timezone.utc)


def _clean(v: Any, n: int = 500) -> str:
    return str(v or "").strip()[:n]


def is_active(d: dict[str, Any], today: Optional[date] = None) -> bool:
    """In force: not revoked, and not past its expiry date."""
    if d.get("status") != "active":
        return False
    exp = d.get("expires") or ""
    return not exp or date.fromisoformat(exp) >= (today or datetime.now(timezone.utc).date())


def responses(decs: list[dict[str, Any]], today: Optional[date] = None) -> dict[str, list[dict[str, Any]]]:
    """Each obligation key with the active waivers and risk acceptances about it."""
    out: dict[str, list[dict[str, Any]]] = {}
    for d in decs:
        if d.get("kind") in ("waiver", "risk_acceptance") and is_active(d, today):
            for k in d.get("about") or []:
                out.setdefault(k, []).append({"id": d["id"], "kind": d["kind"]})
    return out


def standing_release(decs: list[dict[str, Any]], execution_id: Optional[str],
                     today: Optional[date] = None) -> Optional[dict[str, Any]]:
    """The newest active release decision about this execution, if any."""
    if not execution_id:
        return None
    rel = [d for d in decs if d.get("kind") == "release_decision" and is_active(d, today)
           and (d.get("scope") or {}).get("execution_id") == execution_id]
    return max(rel, key=lambda d: str((d.get("recorded") or {}).get("at")), default=None)


def record(where: cp.Where, cid: str, proj: Any, reg: dict[str, Any], assess_fn: Any, *, kind: str, by: str,
           authority: Optional[dict[str, Any]] = None, about: Optional[list[str]] = None, decision: str = "",
           reason: str = "", reference: str = "", expires: str = "", conditions: str = "",
           assessment: Optional[dict[str, Any]] = None, now: Optional[datetime] = None) -> dict[str, Any]:
    """Record a governance decision about a campaign. ``by`` is who records it; ``authority`` names
    who decided (``name``; optionally ``role`` and ``organisation``), which for a decision taken
    outside Conjecture is not the same person."""
    if kind not in KINDS:
        return {"ok": False, "error": f"The kind of decision is one of {', '.join(KINDS)}."}
    by = _clean(by, 120)
    if not by:
        return {"ok": False, "error": "Say who records the decision."}
    auth = {k: _clean((authority or {}).get(k), 160) for k in ("name", "role", "organisation")}
    if not auth["name"]:
        return {"ok": False, "error": f"Name who decided: the {AUTHORITY[kind].lower()}."}
    auth["role"] = auth["role"] or AUTHORITY[kind]
    reason = _clean(reason, 2000)
    if not reason:
        return {"ok": False, "error": "Say why: a decision is recorded with its reason."}
    today = _now(now).date()
    if expires:
        try:
            if date.fromisoformat(expires) < today:
                return {"ok": False, "error": "The expiry date has already passed."}
        except ValueError:
            return {"ok": False, "error": "An expiry date is written YYYY-MM-DD."}
    c = cp.load(where, cid)
    if c is None:
        return {"ok": False, "error": "No campaign has that id."}
    a = assessment if assessment is not None else cp.campaign_assessment(proj, c, assess_fn)
    from . import verification_requests as vr
    ob = cp.obligations(reg, a, c, vr.requests(where, cid))
    asr = ob["assurance"]
    decl = cp.declaration(proj)
    st = cp.plan_state(c, decl)
    bs = cp.baseline_state(where, proj)
    ex = cp.executions(where, cid)
    latest = ex[0] if ex else None
    keys = sorted({_clean(k, 200) for k in (about or []) if _clean(k, 200)})
    rec: dict[str, Any] = {"format": FORMAT, "kind": kind, "campaign": cid, "status": "active",
                           "authority": auth, "recorded": {"by": by, "at": _now(now).isoformat()},
                           "reason": reason, "reference": _clean(reference, 500), "expires": expires or ""}
    if kind in ("waiver", "risk_acceptance"):
        if not keys:
            return {"ok": False, "error": "Name the obligations the decision is about."}
        if unknown := [k for k in keys if k not in ob["included_keys"]]:
            return {"ok": False, "error": f"The campaign does not include {', '.join(unknown)}."}
        if kind == "waiver" and (done := [k for k in keys if k in ob["established_keys"]]):
            return {"ok": False, "error": f"{', '.join(done)} {'is' if len(done) == 1 else 'are'} established: there is nothing to waive."}
        rec["about"] = keys
        # What the obligations were when the decision was taken: it does not change them.
        rec["at_decision"] = {k: ("failed" if k in asr["failed_keys"] else "unproven" if k in asr["unproven_keys"]
                                  else "established") for k in keys}
    else:
        if decision not in RELEASE:
            return {"ok": False, "error": f"A release decision is one of {', '.join(RELEASE)}."}
        if latest is None:
            return {"ok": False, "error": "Execute the campaign first: a release decision rests on an execution."}
        from .campaign_state import _execution_current
        current, why = _execution_current(latest, st, ob, decl)
        relied: dict[str, str] = {}
        if decision == "authorised":
            # Release is authorised only on a current execution with every included obligation
            # established, unless the campaign's stated exception policy covers the rest.
            if not current:
                return {"ok": False, "error": f"The last execution is out of date ({why}). Execute the campaign again "
                                             "before authorising release; withholding or deferring it is always possible."}
            allowed = {_EXCEPTION_KIND[x] for x in ((c.get("acceptance") or {}).get("release_exceptions") or [])
                       if x in _EXCEPTION_KIND}
            answered = responses(decisions(where, cid), today)
            open_keys = sorted(set(asr["failed_keys"]) | set(asr["unproven_keys"]))
            for k in open_keys:
                kinds = sorted({r["kind"] for r in answered.get(k, []) if r["kind"] in allowed})
                if kinds:
                    relied[k] = kinds[0]
            if blocked := [k for k in open_keys if k not in relied]:
                failed = [k for k in blocked if k in asr["failed_keys"]]
                msg = (f"Release cannot be authorised with {len(blocked)} included obligation{'s' if len(blocked) > 1 else ''} "
                       f"{'failed or unproven' if failed and len(failed) < len(blocked) else 'failed' if failed else 'unproven'}"
                       f" ({', '.join(blocked[:5])}{', …' if len(blocked) > 5 else ''})")
                msg += (". The campaign's exception policy allows " + " and ".join(sorted(allowed)) + " responses; none covers them."
                        if allowed else ". The campaign states no exception policy (acceptance.release_exceptions).")
                return {"ok": False, "error": msg + " The release can be withheld or deferred.", "blocking": blocked}
        rec["decision"] = decision
        if relied:
            rec["exceptions_relied_on"] = relied
        rec["conditions"] = _clean(conditions, 2000)
        rec["at_decision"] = {"established": asr["established"], "failed_keys": asr["failed_keys"],
                              "unproven_keys": asr["unproven_keys"],
                              "execution_current": current, **({"not_current_because": why} if not current else {})}
    rec["scope"] = {"plan_version": st["plan_version"], "baseline_version": bs.get("version"),
                    "declaration_digest": (decl or {}).get("digest"),
                    "execution_id": (latest or {}).get("id"), "commit": ((latest or {}).get("system") or {}).get("commit")}
    rec["id"] = "gd-" + secrets.token_hex(6)
    from .store.db import operational
    from .store.models import GovernanceDecision
    with operational() as s, s.begin():
        pid = cp._pid(s, where, create=True)
        at = _now(now)
        s.add(GovernanceDecision(project_id=pid, campaign_id=cid, decision_id=rec["id"], kind=kind,
                                 status="active", created_at=at, updated_at=at, record=rec))
    return {"ok": True, "decision": rec}


def decisions(where: Optional[cp.Where], cid: Optional[str] = None, *,
              today: Optional[date] = None) -> list[dict[str, Any]]:
    """The project's governance decisions (a campaign's, with ``cid``), newest first, each saying
    whether it is in force now."""
    from sqlalchemy import select

    from .store.db import operational
    from .store.models import GovernanceDecision
    if not where:
        return []
    with operational() as s:
        pid = cp._pid(s, where, create=False)
        if pid is None:
            return []
        q = select(GovernanceDecision.record).where(GovernanceDecision.project_id == pid)
        if cid:
            q = q.where(GovernanceDecision.campaign_id == cid)
        out = [copy.deepcopy(r) for r in s.scalars(q)]
    for d in out:
        d["active"] = is_active(d, today)
    return sorted(out, key=lambda r: str((r.get("recorded") or {}).get("at")), reverse=True)


def revoke(gid: str, by: str, reason: str, *, where: cp.Where, now: Optional[datetime] = None) -> dict[str, Any]:
    """A person withdraws a decision, saying why. The record stays, marked revoked."""
    from sqlalchemy import select

    from .store.db import operational
    from .store.models import GovernanceDecision
    by, reason = _clean(by, 120), _clean(reason, 2000)
    if not _GID.match(gid or ""):
        return {"ok": False, "error": "No governance decision of this project has that id."}
    if not by:
        return {"ok": False, "error": "Say who revokes the decision."}
    if not reason:
        return {"ok": False, "error": "Say why the decision is revoked."}
    with operational() as s, s.begin():
        pid = cp._pid(s, where, create=False)
        row = s.scalar(select(GovernanceDecision).where(GovernanceDecision.decision_id == gid,
                                                        GovernanceDecision.project_id == pid))
        if row is None:
            return {"ok": False, "error": "No governance decision of this project has that id."}
        rec = copy.deepcopy(row.record)
        if rec.get("status") != "active":
            return {"ok": False, "error": "The decision is already revoked."}
        rec["status"] = "revoked"
        rec["revoked"] = {"by": by, "at": _now(now).isoformat(), "reason": reason}
        row.record, row.status, row.updated_at = rec, "revoked", _now(now)
    return {"ok": True, "decision": rec}
