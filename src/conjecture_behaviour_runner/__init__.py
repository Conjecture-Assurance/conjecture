"""Conjecture — Agentic Engineering Assurance: the public package surface.

The import name is the historical one (0.1.x was a behaviour runner). Behavioural
verification lives here: script model, cognition providers, invariant +
trajectory verifiers, adapter protocol. Hosts bind a
``ControlPlaneAdapter`` (or path-faithful driver) to their system.
"""
from __future__ import annotations

from conjecture_behaviour_runner.cognition import (
    CognitionDecision,
    CognitionProvider,
    FreezeArtifact,
    FreezeCognitionProvider,
    FreezeStore,
    RecordCognitionProvider,
    StubCognitionProvider,
    provider_for_mode,
)
from conjecture_behaviour_runner.content import (
    CONTENT_INVARIANT_CHECK_KINDS,
    CONTENT_INVARIANT_KINDS,
    ContentJudge,
    GoldenCase,
    JudgeScore,
    case_script,
    check_content_invariant,
    load_golden_cases,
    run_content_invariant_check,
    summarize,
)
from conjecture_behaviour_runner.harness import run_script
from conjecture_behaviour_runner.invariants import (
    STANDARD_INVARIANT_CHECK_KINDS,
    STANDARD_INVARIANT_KINDS,
    BaseControlPlaneAdapter,
    check_standard_invariant,
    run_standard_invariant_check,
)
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
    InvariantCheckSpec,
    InvariantSpec,
    LedgerEffect,
    RunResult,
    ScriptScope,
    load_script_json,
    load_script_yaml,
    script_from_dict,
)
from conjecture_behaviour_runner.templates import (
    TemplateStreamAdapter,
    demo_scripts,
    reorient_keeps_owner_script,
    sole_continue_script,
)
# candidate_author is a subpackage — import from
# conjecture_behaviour_runner.candidate_author (host vocabulary stays outside).
# pipeline_tracker: shared stage ladder for discovery / IR dialogue progress.
from conjecture_behaviour_runner.temporal import (
    TRAJECTORY_INVARIANT_CHECK_KINDS,
    TRAJECTORY_INVARIANT_KINDS,
    check_trajectory_invariant,
    run_trajectory_invariant_check,
)
from conjecture_behaviour_runner._version import __version__, get_version

__all__ = [
    # the names before the rename to invariant check, kept so existing code keeps working
    "STANDARD_INVARIANT_KINDS",
    "TRAJECTORY_INVARIANT_KINDS",
    "CONTENT_INVARIANT_KINDS",
    "InvariantSpec",
    "check_standard_invariant",
    "check_trajectory_invariant",
    "check_content_invariant",
    "STANDARD_INVARIANT_CHECK_KINDS",
    "TRAJECTORY_INVARIANT_CHECK_KINDS",
    "CONTENT_INVARIANT_CHECK_KINDS",
    "BaseControlPlaneAdapter",
    "ContentJudge",
    "GoldenCase",
    "JudgeScore",
    "case_script",
    "run_content_invariant_check",
    "load_golden_cases",
    "summarize",
    "CognitionDecision",
    "CognitionPin",
    "CognitionProvider",
    "ConjectureScript",
    "ControlPlaneAdapter",
    "DialogueTurn",
    "FreezeArtifact",
    "FreezeCognitionProvider",
    "FreezeStore",
    "InvariantCheckSpec",
    "LedgerEffect",
    "LlmMode",
    "NullControlPlaneAdapter",
    "RecordCognitionProvider",
    "RunResult",
    "ScriptScope",
    "StubCognitionProvider",
    "TemplateStreamAdapter",
    "TurnObservation",
    "run_standard_invariant_check",
    "run_trajectory_invariant_check",
    "demo_scripts",
    "load_script_json",
    "load_script_yaml",
    "provider_for_mode",
    "reorient_keeps_owner_script",
    "run_script",
    "script_from_dict",
    "sole_continue_script",
    "__version__",
    "get_version",
]
