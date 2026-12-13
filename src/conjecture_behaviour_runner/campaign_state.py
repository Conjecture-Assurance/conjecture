"""Where a campaign stands: its stage, its counts, the next action and who owes it.

A campaign moves through six stages — Baseline, Plan, Evidence, Execute, Assess, Decide
(docs/console-assurance-lifecycle.md §5) — and loops: a re-run returns to Evidence, and to Baseline
when a fix changes the declaration. Which stage it is at is read from its records, here, once; the
console renders the answer and never decides state itself.

Each stage is ``done``, ``current`` (where the next action is), ``attention`` (done before, now
asking for a look without blocking), or ``upcoming``. The next action names who owes it, by role:

    assurance_owner   accepts the baseline, confirms the plan, requests verification, executes,
                      reviews findings and decides
    verifier          returns the evidence a verification request asked for (its assignee, when named)
    release_authority records the release decision (Conjecture records it; it does not own release)
    reviewer          decides the proposals in Review that would change what an unconfirmed plan uses

An unconfirmed plan names the step that has to come first. Proposals in Review that would change what
it uses are decided first (accepting one changes the declaration); then a changed declaration is
accepted as a new baseline version; then the plan is confirmed. Naming "Confirm the plan" while either
is open would send a person to a step that cannot be taken yet: confirm_plan refuses a plan whose
baseline has moved.

Governance decisions (waivers, risk acceptances, release decisions; governance.py) never change the
counts. They are read for one thing: whether the organisation has responded. Assess is answered when
every failed obligation has an active waiver or risk acceptance, and Decide is done when a release
decision stands for the current execution.
"""
from __future__ import annotations

from typing import Any, Optional

from . import campaigns as cp
from . import evaluation as evl
from . import governance as gv
from . import verification_requests as vr

STAGES = ("baseline", "plan", "evidence", "execute", "assess", "decide")
# What each stage rests on (agreed 2026-12-09): a plan is confirmed against an accepted baseline;
# evidence is gathered and an execution recorded against a confirmed plan; assessment reads a current
# execution; a decision is taken on an assessment. A stage whose prerequisite is not satisfied never
# reads as done: it is blocked, naming what it waits for. Records are untouched; only the reading is.
PREREQUISITE = {"plan": "baseline", "evidence": "plan", "execute": "plan", "assess": "execute", "decide": "assess"}
STAGE_LABELS = {"baseline": "Baseline", "plan": "Plan", "evidence": "Evidence", "execute": "Execute",
                "assess": "Assess", "decide": "Decide"}
OWNERS = ("assurance_owner", "verifier", "release_authority", "reviewer")


def _next(action: str, owner: str, why: str, *, assignee: Optional[str] = None, ref: Optional[str] = None) -> dict[str, Any]:
    out = {"action": action, "owner": owner, "why": why}
    if assignee:
        out["assignee"] = assignee
    if ref:
        out["ref"] = ref
    return out


def execution_drift(latest: Optional[dict[str, Any]], st: dict[str, Any], ob: dict[str, Any]) -> dict[str, Any]:
    """Whether the latest execution still speaks for the campaign, and if not, exactly what moved.

    An execution goes out of date only when something RELEVANT to what it recorded changed: the plan
    it ran (a new version, or a change to what the plan uses from the declaration, which unconfirms
    it), the obligations in scope (applicability), or the outcome of an obligation (established or
    failed). New evidence that changes no outcome, a change to a part of the declaration the plan does
    not use, and a new software commit with no new evidence do not: they would only re-record the same
    evaluation. A moved software revision is reported beside the answer, never as the reason."""
    if latest is None:
        return {"current": False, "reasons": ["the campaign has not been executed"], "changed": {}}
    reasons: list[str] = []
    if latest.get("plan_version") != st["plan_version"]:
        reasons.append(f"the last execution ran plan version {latest.get('plan_version')}, not {st['plan_version']}")
    elif not st.get("plan_confirmed") and st.get("plan_baseline_changed"):
        reasons.append("what the plan uses from the declaration changed: " + ", ".join(st["plan_baseline_changed"]))
    lo = latest.get("obligations") or {}
    then_inc, now_inc = set(lo.get("included_keys") or []), set(ob.get("included_keys") or [])
    changed: dict[str, list[str]] = {}
    if lo.get("included_keys") is not None and then_inc != now_inc:
        changed["entered_scope"], changed["left_scope"] = sorted(now_inc - then_inc), sorted(then_inc - now_inc)
        reasons.append("the obligations in scope changed")
    then_est, now_est = set(lo.get("established_keys") or []), set(ob["established_keys"])
    then_fail = set((lo.get("assurance") or {}).get("failed_keys") or [])
    now_fail = set(ob["assurance"]["failed_keys"])
    moved = {"now_established": sorted(now_est - then_est), "no_longer_established": sorted(then_est - now_est),
             "now_failed": sorted(now_fail - then_fail), "no_longer_failed": sorted(then_fail - now_fail)}
    moved = {k: v for k, v in moved.items() if v}
    if moved:
        changed.update(moved)
        reasons.append("the evidence now changes the outcome of " + ", ".join(sorted({k for v in moved.values() for k in v})))
    if (latest.get("posture") or {}).get("acceptance") != ob["acceptance"]["verdict"]:
        reasons.append("the acceptance result changed")
    return {"current": not reasons, "reasons": reasons, "changed": changed}


def _execution_current(latest: Optional[dict[str, Any]], st: dict[str, Any], ob: dict[str, Any],
                       decl: Optional[dict[str, Any]] = None) -> tuple[bool, str]:
    """``execution_drift`` as (current, why)."""
    d = execution_drift(latest, st, ob)
    return d["current"], "; ".join(d["reasons"])


def state(where: cp.Where, cid: str, proj: Any, reg: dict[str, Any], assess_fn: Any, *,
          assessment: Optional[dict[str, Any]] = None,
          obligations: Optional[dict[str, Any]] = None,
          review_bearing: Optional[list[dict[str, Any]]] = None) -> Optional[dict[str, Any]]:
    """The campaign's stage, its counts, the next action and who owes it. None for no such campaign.
    ``assessment``: the campaign's assessment when the caller has it already, so it is not run twice.
    ``review_bearing``: the proposals waiting in Review that would change what this plan uses
    (``waiting.bearing_on``); while the plan is unconfirmed, deciding them is the next action."""
    c = cp.load(where, cid)
    if c is None:
        return None
    decl = cp.declaration(proj)
    st = cp.plan_state(c, decl)
    bs = cp.baseline_state(where, proj)
    reqs = vr.requests(where, cid)
    # The same evaluator as the standing posture; only the requirements differ (the confirmed plan).
    ob = obligations if obligations is not None else evl.evaluate(
        proj, reg, assess_fn, campaign=c, requests=reqs, assessment=assessment)["obligations"]
    ex = cp.executions(where, cid)
    latest = ex[0] if ex else None
    ev, asr = ob["evidence"], ob["assurance"]
    open_reqs = [q for q in reqs if q.get("status") == "open"]
    decs = gv.decisions(where, cid)
    answered = gv.responses(decs)
    problems = cp.check_definition(c) + cp.reference_problems(c, reg, proj)
    status = {s: "upcoming" for s in STAGES}
    summary: dict[str, str] = {}
    nxt: Optional[dict[str, Any]] = None

    def at(stage: str, n: dict[str, Any]) -> None:
        nonlocal nxt
        if nxt is None:
            status[stage], nxt = "current", n

    # Baseline: what is being assured.
    if bs.get("version") is None:
        summary["baseline"] = "no baseline accepted yet"
        at("baseline", _next("Accept the baseline", "assurance_owner",
                             "Nothing has been accepted as the system under assurance yet."))
    else:
        status["baseline"] = "attention" if bs.get("pending") else "done"
        summary["baseline"] = f"v{bs['version']}" + (" · the declaration changed since" if bs.get("pending") else "")
    # Plan: what must be established.
    if c.get("status") == "retired":
        return {"campaign": cid, "stage": None, "stages": [], "next": None, "retired": True}
    if problems:
        summary["plan"] = f"{len(problems)} problem{'s' if len(problems) > 1 else ''}"
        at("plan", _next("Resolve the plan's problems", "assurance_owner", problems[0]))
    elif not st["plan_confirmed"]:
        moved = st.get("plan_baseline_changed") or []
        summary["plan"] = f"v{st['plan_version']} not confirmed"
        n_rev = len(review_bearing or [])
        if n_rev:
            at("plan", _next(f"Decide the {n_rev} proposal{'s' if n_rev > 1 else ''} in Review", "reviewer",
                             f"{'They' if n_rev > 1 else 'It'} would change what this plan uses. Decide "
                             f"{'them' if n_rev > 1 else 'it'} first; then accept the baseline change and confirm the plan."))
        elif bs.get("pending") and bs.get("version") is not None:
            at("baseline", _next("Accept the baseline change", "assurance_owner",
                                 f"The declaration changed since Baseline v{bs['version']}. A plan is confirmed against an "
                                 "accepted baseline: accept the change as a new baseline version, or revert it, then confirm the plan."))
        at("plan", _next("Confirm the plan again" if moved else "Confirm the plan", "assurance_owner",
                         f"What it uses changed since it was confirmed: {', '.join(moved)}." if moved
                         else "An execution always names a plan a person confirmed."))
    else:
        status["plan"] = "done"
        summary["plan"] = f"v{st['plan_version']} confirmed by {st['plan_confirmed'].get('by')}"
    # Evidence: obtain what is needed.
    summary["evidence"] = f"{ev['eligible']} of {ev['required']} eligible · {ev['outstanding']} outstanding"
    if ev["outstanding"] == 0:
        status["evidence"] = "done" if status["plan"] == "done" else status["evidence"]
    elif nxt is None:
        waiting = [q for q in open_reqs if set(q.get("obligations") or []) & set(ev["outstanding_keys"])]
        asked = set().union(*[set(q.get("obligations") or []) for q in waiting]) if waiting else set()
        unasked = sorted(set(ev["outstanding_keys"]) - asked)
        if unasked:
            at("evidence", _next(f"Request verification of {len(unasked)} outstanding obligation{'s' if len(unasked) > 1 else ''}",
                                 "assurance_owner", "No eligible evidence is on record for them, and no open request asks for it."))
        else:
            q = waiting[0]
            at("evidence", _next("Return the requested evidence", "verifier",
                                 f"{len(waiting)} open verification request{'s await' if len(waiting) > 1 else ' awaits'} evidence.",
                                 assignee=q.get("assignee") or None, ref=q.get("id")))
    # Execute: evaluate the evidence.
    drift = execution_drift(latest, st, ob)
    current, why = drift["current"], "; ".join(drift["reasons"])
    summary["execute"] = (f"{len(ex)} execution{'s' if len(ex) != 1 else ''}" + (", the last up to date" if current else "")) if ex else "not executed"
    if current:
        status["execute"] = "done"
    else:
        if latest is not None and status["execute"] == "upcoming" and nxt is not None:
            status["execute"] = "attention"
        at("execute", _next("Execute the campaign", "assurance_owner", why[:1].upper() + why[1:] + "."))
    # Assess: understand the results.
    lp = (latest or {}).get("posture") or {}
    summary["assess"] = f"{asr['established']} established · {asr['failed']} failed · {asr['unproven']} unproven"
    # A failed obligation stays failed; a waiver or risk acceptance answers what to do about it.
    unanswered = [k for k in asr["failed_keys"] if k not in answered]
    if asr["failed"] and len(unanswered) < asr["failed"]:
        summary["assess"] += f" · {asr['failed'] - len(unanswered)} failed with a governance response"
    if current and unanswered:
        n = len(unanswered)
        at("assess", _next(f"Review the {n} failed obligation{'s' if n > 1 else ''}" + (" with no response" if n < asr["failed"] else ""),
                           "assurance_owner",
                           "Eligible evidence fails them: remediate, re-verify, or carry the finding to a decision."))
    elif current:
        status["assess"] = "done"
    # Decide: determine what to do.
    release = gv.standing_release(decs, (latest or {}).get("id")) if current else None
    if release is not None:
        status["decide"] = "done"
        summary["decide"] = f"release {release['decision']} by {release['authority']['name']}"
    elif current:
        verdict = lp.get("acceptance")
        summary["decide"] = {"met": "acceptance met", "not_met": "acceptance not met"}.get(verdict, "no acceptance rule stated")
        at("decide", _next("Record the release decision", "release_authority",
                           "The campaign's acceptance is met." if verdict == "met"
                           else "The acceptance is not met: remediate and re-run, or decide with the findings open."
                           if verdict == "not_met" else "The plan states no acceptance rule; the decision is a person's."))
    waits: dict[str, str] = {}
    for s_ in STAGES[1:]:
        pre = PREREQUISITE[s_]
        # A baseline the declaration has moved past still stands until a person accepts or reverts
        # the change; the plan says so itself when what it uses moved.
        ok = status[pre] == "done" or (pre == "baseline" and status[pre] == "attention")
        if not ok and status[s_] in ("done", "attention"):
            status[s_] = "blocked"
        if not ok and status[s_] in ("blocked", "upcoming"):
            waits[s_] = pre
    stage = next((s for s in STAGES if status[s] == "current"), None)
    return {"campaign": cid, "stage": stage,
            "stages": [{"key": s, "label": STAGE_LABELS[s], "status": status[s], "summary": summary.get(s, ""),
                        **({"waits_for": waits[s]} if s in waits else {})} for s in STAGES],
            "next": nxt,
            # The identities in the campaign header: Plan v3 · Baseline v7 · Execution #24.
            "identities": {"plan_version": st["plan_version"], "plan_confirmed": bool(st["plan_confirmed"]),
                           "baseline_version": bs.get("version"), "baseline_pending": bool(bs.get("pending")),
                           "execution": len(ex), "execution_id": (latest or {}).get("id"),
                           # What is assured (the software) is named apart from what must be (the baseline).
                           "target_revision": evl.target_revision(proj),
                           # The software revision the last execution evaluated: a later commit alone
                           # does not make it out of date, but the two are shown apart.
                           "evaluated_revision": ((latest or {}).get("system") or {}).get("commit")},
            "execution_drift": drift,
            "counts": {"evidence": {k: ev[k] for k in ("required", "present", "eligible", "outstanding")},
                       "assurance": {k: asr[k] for k in ("established", "failed", "unproven")},
                       "open_requests": len(open_reqs), "reference_problems": len(problems),
                       "governance": {k: sum(1 for d in decs if d["kind"] == k and d["active"]) for k in gv.KINDS}},
            "release": None if release is None else {k: release.get(k) for k in ("id", "decision", "authority", "recorded")}}
