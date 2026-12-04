"""Cognition modes for Conjecture runs, and the evidence environment each one produces."""
from __future__ import annotations

from enum import Enum


class LlmMode(str, Enum):
    """How cognition (labels / router enums) is supplied per turn.

    * ``stub`` — pin on the turn; no model calls (default, CI-safe).
    * ``freeze`` — load a recorded pin JSON by key.
    * ``record`` — capture live labels into freeze files (host provides recorder).
    * ``local`` — host routes a real bounded classifier (private/local endpoint).
    * ``cloud`` — host routes cloud cognition (soak only; not default CI).
    """

    STUB = "stub"
    FREEZE = "freeze"
    RECORD = "record"
    LOCAL = "local"
    CLOUD = "cloud"


#: How close to the real path evidence was produced, least real first (order is meaning: a
#: requirement that demands an environment accepts it and every one after it).
#:
#: * ``stub`` — the decision a model would make is written into the check itself.
#: * ``pinned_cognition`` — a model's recorded decisions are replayed.
#: * ``live_cognition`` — a model decided during the run.
#: * ``operational`` — observed in real use, outside any check.
EVIDENCE_ENVIRONMENTS = ("stub", "pinned_cognition", "live_cognition", "operational")

_ENVIRONMENT_BY_MODE = {
    LlmMode.STUB: "stub",
    LlmMode.FREEZE: "pinned_cognition",
    # Recording runs a live model; the decisions it saves become a fixture for later runs.
    LlmMode.RECORD: "live_cognition",
    LlmMode.LOCAL: "live_cognition",
    LlmMode.CLOUD: "live_cognition",
}


def evidence_environment(mode: "LlmMode | str") -> str:
    """The environment a run in ``mode`` produces evidence in by default.

    It is only the default. A turn that carries its own decision in a live mode was decided by the
    check, not the model, so a run's evidence must report the least real environment any of its
    turns actually used."""
    return _ENVIRONMENT_BY_MODE[LlmMode(mode)]
