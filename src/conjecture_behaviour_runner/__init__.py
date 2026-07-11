"""Conjecture Behaviour Runner — public package surface.

Deep Bot0 implementation lives in the monorepo
(``regression_suite/conjecture.py``). This package is the portable
extract: script model, cognition modes, adapter protocol, and
scenario/trajectory contracts.
"""
from __future__ import annotations

from conjecture_behaviour_runner.harness import run_script
from conjecture_behaviour_runner.modes import LlmMode
from conjecture_behaviour_runner.pins import CognitionPin
from conjecture_behaviour_runner.protocol import (
    ControlPlaneAdapter,
    NullControlPlaneAdapter,
    TurnObservation,
)
from conjecture_behaviour_runner.script import (
    ConjectureScript,
    DialogueTurn,
    InvariantSpec,
    LedgerEffect,
    RunResult,
)

__version__ = "0.1.0"

__all__ = [
    "CognitionPin",
    "ConjectureScript",
    "ControlPlaneAdapter",
    "DialogueTurn",
    "InvariantSpec",
    "LedgerEffect",
    "LlmMode",
    "NullControlPlaneAdapter",
    "RunResult",
    "TurnObservation",
    "run_script",
    "__version__",
]
