"""Verification requests: a campaign asking for evidence it does not produce itself.

Conjecture does not assume it runs every mechanism. A campaign's obligations that no evidence yet
establishes can be put to whoever verifies them — the Conjecture runner, an external CI/CD pipeline,
an engineering or QA team, a third-party penetration tester — as a request
(docs/console-assurance-lifecycle.md §7). A request names:

    obligations   what must be verified (knowledge entry keys the campaign includes)
    checks        the campaign's checks that bear on them
    kind          the mechanism asked for (KINDS)
    scope         the commit, baseline version and plan version it applies to
    assignee      who does it: ``agent`` (the project's coding agent, which lists its open requests
                  through the agent operation ``verification_requests`` and records the run under the
                  request's id), ``engine`` (the project's Test & Eval engine, for a check a person
                  asked to run; such a request belongs to no campaign, see testeval.py), a person who
                  signs in here (it is in their "waiting for you"), or
                  blank (whoever holds the verifier role)
    due           optional
    id            the correlation id, returned with the evidence

Evidence comes back under the request's id: a test run recorded with it
(``conjecture evidence record --correlation <id>``), or a result returned to the request with its
provenance. A returned result is kept on the request as returned; it does not decide anything by
being returned. Whether it is admissible (eligible) is judged with the rest of the evidence, in
``campaigns.obligations``: an inconclusive result, or one made at another commit than requested, is
present but not eligible.

A request is ``open`` until evidence is returned, then ``returned``; a person closes it, or cancels
it with a reason. Requests are kept in the installation's database (``verification_requests``).
"""
from __future__ import annotations

import copy
import re
import secrets
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Optional

from . import campaigns as cp

FORMAT = "conjecture-verification-request/1"
KINDS = ("test", "scan", "architectural_review", "manual_inspection", "penetration_test", "human_assessment")
KIND_LABELS = {"test": "Executable test", "scan": "Scan", "architectural_review": "Architectural review",
               "manual_inspection": "Manual inspection", "penetration_test": "External penetration test",
               "human_assessment": "Human assessment"}
STATUSES = ("open", "returned", "closed", "cancelled")
AGENT = "agent"  # the assignee that names the project's coding agent


def how_to_return(rid: str) -> str:
    """What the one who does the work runs to send the evidence back under the request's id."""
    return (f"Run the requested checks and record the run with `conjecture evidence record --correlation {rid}` "
            "(the run's own report, a case-level one where the runner can write it).")


def for_assignee(where: Optional["cp.Where"], who: str, *, roles: Optional[list[str]] = None) -> list[dict[str, Any]]:
    """The open requests addressed to ``who`` (``agent``, or a user name), and, for a person holding
    the verifier role, the open requests addressed to nobody in particular."""
    out = []
    for q in requests(where):
        if q.get("status") != "open":
            continue
        a = str(q.get("assignee") or "")
        if a == who or (not a and who != AGENT and "verifier" in (roles or [])):
            out.append({**q, "how_to_return": how_to_return(q["id"])})
    return out
OUTCOMES = ("passed", "failed", "inconclusive")
_RID = re.compile(r"^vr-[0-9a-f]{12}$")


def _now(now: Optional[datetime]) -> datetime:
    return now or datetime.now(timezone.utc)


def is_request_id(rid: str) -> bool:
    return bool(_RID.match(rid or ""))


def _outstanding(ob: dict[str, Any]) -> list[str]:
    """Obligations with no eligible evidence yet: what there is to ask for."""
    return list((ob.get("evidence") or {}).get("outstanding_keys") or [])


def create(where: cp.Where, cid: str, proj: Any, reg: dict[str, Any], assess_fn: Any, *, kind: str, by: str,
           keys: Optional[list[str]] = None, checks: Optional[list[str]] = None, assignee: str = "",
           due: str = "", note: str = "", now: Optional[datetime] = None) -> dict[str, Any]:
    """Ask for verification of a campaign's obligations. Without ``keys``, every obligation the
    campaign includes that has no eligible evidence yet (outstanding); without ``checks``, the campaign's
    checks that bind those. Refused while the plan is unconfirmed: a request asks for what a
    confirmed plan requires."""
    by = (by or "").strip()
    if not by:
        return {"ok": False, "error": "Say who requests the verification."}
    if kind not in KINDS:
        return {"ok": False, "error": f"The kind of verification is one of {', '.join(KINDS)}."}
    if due:
        try:
            date.fromisoformat(due)
        except ValueError:
            return {"ok": False, "error": "A due date is written YYYY-MM-DD."}
    c = cp.load(where, cid)
    if c is None:
        return {"ok": False, "error": "No campaign has that id."}
    decl = cp.declaration(proj)
    st = cp.plan_state(c, decl)
    if not st["plan_confirmed"]:
        return {"ok": False, "error": "The campaign's plan is not confirmed. Confirm it before requesting verification."}
    a = cp.campaign_assessment(proj, c, assess_fn)
    ob = cp.obligations(reg, a, c, requests(where, cid))
    included = set(ob["included_keys"])
    keys = sorted({str(k) for k in keys}) if keys else _outstanding(ob)
    if bad := [k for k in keys if k not in included]:
        return {"ok": False, "error": f"The campaign does not include {', '.join(bad)}."}
    if not keys:
        return {"ok": False, "error": "Every obligation the campaign includes is established: there is nothing to request."}
    used = {x["id"]: cp._bound_keys(x) for x in a.get("checks") or [] if x.get("id") in set(ob["checks_used"])}
    if checks:
        checks = sorted({str(x) for x in checks})
        if bad := [x for x in checks if x not in used]:
            return {"ok": False, "error": f"The campaign does not use the check{'s' if len(bad) > 1 else ''} {', '.join(bad)}."}
    else:
        checks = sorted(i for i, bound in used.items() if bound & set(keys))
    root = getattr(proj, "root", None) or (Path(where).parent if not isinstance(where, str) else None)
    bs = cp.baseline_state(where, proj)
    rid = "vr-" + secrets.token_hex(6)
    at = _now(now)
    rec = {"format": FORMAT, "id": rid, "campaign": cid, "campaign_name": c.get("name"),
           "plan_version": st["plan_version"], "obligations": keys, "checks": checks, "kind": kind,
           # Checks that bind none of the obligations asked for are not requested; obligations no
           # check binds are named, so the verifier knows nothing on record will prove them.
           "unbound_obligations": sorted(set(keys) - set().union(*[used[x] for x in checks] or [set()])),
           "scope": {"commit": cp._git_commit(Path(root)) if root else None,
                     "baseline_version": None if bs.get("pending") else bs.get("version"),
                     "declaration_digest": bs.get("declaration_digest")},
           "assignee": assignee.strip()[:120], "due": due or None, "note": note.strip()[:2000],
           "requested": {"by": by[:120], "at": at.isoformat()}, "status": "open", "returned": []}
    from .store.db import operational
    from .store.models import VerificationRequest
    with operational() as s, s.begin():
        pid = cp._pid(s, where, create=True)
        s.add(VerificationRequest(project_id=pid, campaign_id=cid, request_id=rid, status="open",
                                  created_at=at, updated_at=at, record=rec))
    return {"ok": True, "request": rec}


def requests(where: Optional[cp.Where], cid: Optional[str] = None) -> list[dict[str, Any]]:
    """The project's verification requests (a campaign's, with ``cid``), newest first."""
    from sqlalchemy import select

    from .store.db import operational
    from .store.models import VerificationRequest
    if not where:
        return []
    with operational() as s:
        pid = cp._pid(s, where, create=False)
        if pid is None:
            return []
        q = select(VerificationRequest.record).where(VerificationRequest.project_id == pid)
        if cid:
            q = q.where(VerificationRequest.campaign_id == cid)
        out = [copy.deepcopy(r) for r in s.scalars(q)]
    return sorted(out, key=lambda r: str((r.get("requested") or {}).get("at")), reverse=True)


def get(rid: str) -> Optional[dict[str, Any]]:
    """A request by its correlation id, with the name and row of the project it belongs to."""
    from sqlalchemy import select

    from .store.db import operational
    from .store.models import Project, VerificationRequest
    if not is_request_id(rid):
        return None
    with operational() as s:
        row = s.execute(select(VerificationRequest.record, Project.slug, Project.id).join(
            Project, Project.id == VerificationRequest.project_id).where(VerificationRequest.request_id == rid)).first()
    return None if row is None else {**copy.deepcopy(row[0]), "project": row[1], "project_row": row[2]}


def _belongs(r: dict[str, Any], where: Optional[cp.Where], project: Optional[str]) -> bool:
    """Whether a request belongs to the project named (by ``where``, or by slug)."""
    if project is not None and r["project"] != project:
        return False
    if where is not None:
        from .store.db import operational
        with operational() as s:
            return cp._pid(s, where, create=False) == r["project_row"]
    return True


def _update(rid: str, fn: Any) -> dict[str, Any]:
    from sqlalchemy import select, update

    from .store.db import operational
    from .store.models import VerificationRequest
    with operational() as s, s.begin():
        # Take the row before reading it: the record is written back whole, so two writers (the
        # engine reporting a run, a person stopping it) must each start from the other's result.
        s.execute(update(VerificationRequest).where(VerificationRequest.request_id == rid)
                  .values(updated_at=VerificationRequest.updated_at))
        row = s.scalar(select(VerificationRequest).where(VerificationRequest.request_id == rid))
        if row is None:
            return {"ok": False, "error": "No verification request has that id."}
        rec = copy.deepcopy(row.record)
        err = fn(rec)
        if err:
            return {"ok": False, "error": err}
        row.record, row.status, row.updated_at = rec, rec["status"], _now(None)
    return {"ok": True, "request": rec}


def check_return(rid: str, project: Optional[str] = None, where: Optional[cp.Where] = None) -> Optional[str]:
    """Why evidence cannot be returned to this request, or None when it can. A request is answered
    only within its own project."""
    r = get(rid)
    if r is None or not _belongs(r, where, project):
        return f"No verification request of this project has the id {rid!r}."
    if r["status"] in ("closed", "cancelled"):
        return f"Request {rid} is {r['status']}; evidence is no longer returned to it."
    return None


def return_evidence(rid: str, *, provenance: dict[str, Any], results: Optional[list[dict[str, Any]]] = None,
                    commit: Optional[str] = None, project: Optional[str] = None, where: Optional[cp.Where] = None,
                    now: Optional[datetime] = None) -> dict[str, Any]:
    """Evidence returned under a request's correlation id. ``provenance`` says where it came from
    (``source``: a test run, a CI job, a tester, a reviewer — and who); ``results`` give an outcome
    per requested check or obligation. Whether the commit it was made at is the one requested is
    recorded, never assumed. Admissibility is judged later, with all the evidence."""
    err = check_return(rid, project, where)
    if err:
        return {"ok": False, "error": err}
    prov = {str(k): v for k, v in (provenance or {}).items() if isinstance(k, str)}
    if not str(prov.get("source") or "").strip():
        return {"ok": False, "error": "Returned evidence names its source (provenance.source)."}
    rows = []
    for x in results or []:
        if not isinstance(x, dict) or x.get("outcome") not in OUTCOMES:
            return {"ok": False, "error": f"Each result has an outcome: {', '.join(OUTCOMES)}."}
        rows.append({k: x[k] for k in ("check", "obligation", "outcome", "detail", "artifact") if k in x})

    def apply(rec: dict[str, Any]) -> Optional[str]:
        asked = set(rec.get("checks") or []) | set(rec.get("obligations") or [])
        if bad := [str(x.get("check") or x.get("obligation")) for x in rows
                   if not (x.get("check") or x.get("obligation")) or str(x.get("check") or x.get("obligation")) not in asked]:
            return f"The request did not ask for {', '.join(bad)}."
        want = (rec.get("scope") or {}).get("commit")
        rec["returned"].append({"at": _now(now).isoformat(), "provenance": prov, "results": rows, "commit": commit,
                                "about_requested_revision": None if not (want and commit) else want == commit})
        rec["status"] = "returned"
        return None
    return _update(rid, apply)


def close(rid: str, by: str, *, cancel: bool = False, reason: str = "", where: Optional[cp.Where] = None,
          now: Optional[datetime] = None) -> dict[str, Any]:
    """A person closes a request (its evidence is in), or cancels it, saying why."""
    r = get(rid)
    if r is None or not _belongs(r, where, None):
        return {"ok": False, "error": "No verification request of this project has that id."}
    by = (by or "").strip()
    if not by:
        return {"ok": False, "error": "Say who closes the request."}
    if cancel and not reason.strip():
        return {"ok": False, "error": "Say why the request is cancelled."}

    def apply(rec: dict[str, Any]) -> Optional[str]:
        if rec["status"] in ("closed", "cancelled"):
            return f"The request is already {rec['status']}."
        rec["status"] = "cancelled" if cancel else "closed"
        rec["closed"] = {"by": by[:120], "at": _now(now).isoformat(), "reason": reason.strip()[:500]}
        return None
    return _update(rid, apply)
