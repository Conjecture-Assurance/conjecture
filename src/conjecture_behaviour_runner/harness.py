"""Portable multi-turn run loop."""
from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Union

from conjecture_behaviour_runner.budget import BudgetExceeded, RunBudget
from conjecture_behaviour_runner.cognition import (
    CognitionProvider,
    StubCognitionProvider,
    decision_environment,
    provider_for_mode,
)
from conjecture_behaviour_runner.modes import EVIDENCE_ENVIRONMENTS, LlmMode, evidence_environment
from conjecture_behaviour_runner.protocol import ControlPlaneAdapter, TurnObservation
from conjecture_behaviour_runner.script import (
    ConjectureScript,
    DialogueTurn,
    InvariantCheckSpec,
    RunResult,
)
from conjecture_behaviour_runner.temporal import run_trajectory_invariant_check


def _resolve_pin_legacy(turn: DialogueTurn) -> Any:
    """Legacy path: pin already on turn (no CognitionProvider)."""
    from conjecture_behaviour_runner.pins import CognitionPin

    if turn.pin is None:
        return None
    if isinstance(turn.pin, CognitionPin):
        return turn.pin
    if isinstance(turn.pin, dict):
        return CognitionPin.from_dict(turn.pin)
    raise TypeError(f"unsupported pin type: {type(turn.pin)!r}")


def _least_real(envs: list[str]) -> str:
    known = [e for e in envs if e in EVIDENCE_ENVIRONMENTS]
    return min(known, key=EVIDENCE_ENVIRONMENTS.index) if known else ""


def run_script(
    script: ConjectureScript,
    *,
    adapter: ControlPlaneAdapter,
    llm_mode: Union[LlmMode, str] = LlmMode.STUB,
    cognition: Optional[CognitionProvider] = None,
    freeze_dir: str | Path | None = None,
    budget: Optional[RunBudget] = None,
) -> RunResult:
    """Execute a Conjecture script against a control-plane adapter.

    Loop: resolve cognition → apply effects → observe → step verifiers →
    trajectory verifiers. Cognition is independent of the host adapter.

    Each turn records the environment its decision came from: the check's own pin (stub), a
    replayed recording (pinned cognition) or a live model. A turn with no decision was decided by the
    system under test; the adapter may declare how (``cognition_environment``), else it counts as
    stub, which never over-states. The run reports the least real environment of its turns.

    ``budget`` is checked before every turn; a run over it stops, failed, with the reason.
    """
    mode = llm_mode.value if isinstance(llm_mode, LlmMode) else str(llm_mode)
    started_at = datetime.now(timezone.utc).isoformat()
    t0 = time.monotonic()
    envs: list[str] = []

    def _result(**kw: Any) -> RunResult:
        try:
            default_env = evidence_environment(mode)
        except ValueError:
            default_env = ""
        return RunResult(script_id=script.script_id, llm_mode=mode, started_at=started_at,
                         seconds=round(time.monotonic() - t0, 3),
                         environment=_least_real(envs) or default_env, **kw)

    declared = str(getattr(adapter, "cognition_environment", "") or "")
    if declared and declared not in EVIDENCE_ENVIRONMENTS:
        return _result(passed=False, failures=[
            f"adapter declares cognition_environment={declared!r}, not one of {list(EVIDENCE_ENVIRONMENTS)}"])

    if cognition is None:
        try:
            if mode in ("local", "cloud"):
                # Fall back to turn pins if present (host-supplied).
                if not any(t.pin for t in script.turns):
                    return _result(
                        passed=False,
                        failures=[
                            f"llm_mode={mode} requires cognition=... provider "
                            "or host-supplied pins on every turn"
                        ],
                    )
                cognition = StubCognitionProvider()
            else:
                cognition = provider_for_mode(mode, freeze_dir=freeze_dir)
        except ValueError as exc:
            return _result(passed=False, failures=[str(exc)])

    context: dict[str, Any] = dict(script.initial_context or {})
    failures: list[str] = []
    turn_results: list[dict[str, Any]] = []
    observations: list[dict[str, Any]] = []

    for i, turn in enumerate(script.turns):
        if budget is not None:
            try:
                budget.check(f"turn[{i}]")
            except BudgetExceeded as exc:
                return _result(passed=False, failures=[f"turn[{i}] budget: {exc}"],
                               turn_results=turn_results,
                               artifact={"conversation_id": script.conversation_id})
        try:
            decision = cognition.resolve(
                turn,
                state=context,
                script_id=script.script_id,
                turn_index=i,
            )
            pin = decision.pin
        except Exception as exc:  # fail closed on cognition
            return _result(
                passed=False,
                failures=[f"turn[{i}] cognition: {exc}"],
                turn_results=turn_results,
                artifact={"conversation_id": script.conversation_id},
            )
        env = decision_environment(decision) or declared or "stub"
        envs.append(env)

        for effect in turn.effects:
            context = adapter.apply_effect(context, effect)

        obs: TurnObservation = adapter.observe_turn(
            context=context,
            user_text=turn.user_text,
            pin=pin,
        )
        if obs.context is not None:
            context = dict(obs.context)

        turn_failures: list[str] = []
        held: list[str] = []
        violated: list[str] = []

        def _check(spec: InvariantCheckSpec, label: str) -> None:
            msg = adapter.check_invariant(
                observation=obs, context=context, spec=spec
            )
            if msg:
                turn_failures.append(f"turn[{i}] {label}{spec.kind}: {msg}")
                violated.append(spec.kind)
            else:
                held.append(spec.kind)

        for inv in turn.invariants:
            _check(inv, "")

        # Outcome-specific invariant sets (branching contracts).
        if turn.outcome_invariants and obs.observed_outcome is not None:
            for inv in turn.outcome_invariants.get(obs.observed_outcome) or ():
                _check(inv, f"outcome[{obs.observed_outcome}].")

        if turn.allowed_outcomes:
            if obs.observed_outcome is None:
                turn_failures.append(
                    f"turn[{i}] allowed_outcomes declared "
                    f"{list(turn.allowed_outcomes)!r} but observed_outcome is None"
                )
            elif obs.observed_outcome not in turn.allowed_outcomes:
                turn_failures.append(
                    f"turn[{i}] outcome {obs.observed_outcome!r} not in "
                    f"allowed_outcomes={list(turn.allowed_outcomes)!r}"
                )

        obs_dict = {
            "exclusive_owner": obs.exclusive_owner,
            "active_kind": obs.active_kind,
            "pins": dict(obs.pins),
            "observed_outcome": obs.observed_outcome,
            "extras": dict(obs.extras or {}),
        }
        observations.append(obs_dict)

        turn_results.append(
            {
                "index": i,
                "actor": turn.actor,
                "user_text": turn.user_text,
                "cognition": decision.to_dict(),
                "environment": env,
                "observation": obs_dict,
                "invariants_held": held,
                "invariants_violated": violated,
                "failures": turn_failures,
            }
        )
        failures.extend(turn_failures)

    # Trajectory (cross-turn) verifier
    for inv in script.trajectory_invariants:
        msg = run_trajectory_invariant_check(observations, inv)
        if msg:
            failures.append(f"trajectory {inv.kind}: {msg}")

    artifact: dict[str, Any] = {
        "conversation_id": script.conversation_id,
        "description": script.description,
        "tags": list(script.tags),
        "final_context_keys": sorted(context.keys()),
        "observations": observations,
    }
    if script.scope is not None:
        artifact["scope"] = script.scope.to_dict()
    if freeze_dir is not None:
        artifact["freeze_dir"] = str(freeze_dir)

    return _result(
        passed=not failures,
        failures=failures,
        turn_results=turn_results,
        artifact=artifact,
    )
