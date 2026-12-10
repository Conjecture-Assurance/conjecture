"""Conjecture's own agents: what each does, what it may and may not do, which model it uses and
where what it produces goes. The console's Settings → Conjecture agents reads this, so the person
who runs Conjecture can see every agent acting on their behalf. It is a list, not a runtime: each
agent is a bounded job in its own module, and none decides anything a person decides.

The skills are different: they are instructions Conjecture gives to a project's own coding agent
(skills.py), which then works through Conjecture's tools. They are listed beside the agents because
the same person answers for both.
"""
from __future__ import annotations

import os
from typing import Any

AGENTS: list[dict[str, Any]] = [
    {"key": "discovery", "name": "Discovery agent", "module": "discovery_agent",
     "does": "Examines a project's repository independently of the project and files what it finds: the ways in, "
             "how they match the declared surfaces, and (agent-assisted) whether each capability is present.",
     "may": ["read the files a project's policy permits, read-only",
             "file capability and surface observations and gaps for review"],
     "may_not": ["write a file, run code, or reach any network but the authorised model",
                 "declare a capability, decide applicability, record a verdict or propose a project file"],
     "results_go_to": "Review (Baseline): each observation waits for a person", "model": "discovery",
     "started_from": "System & Baseline → Overview, the set-up path's discover step"},
    {"key": "findings", "name": "Findings author", "module": "findings_author",
     "does": "After a candidate run, drafts the analytical findings (expected against observed, root cause, seal "
             "recommendation); code checks their shape.",
     "may": ["read the run's evidence", "draft findings that code validates"],
     "may_not": ["record a verdict or change a run's outcome"],
     "results_go_to": "the run's findings, for a person to read", "model": "env:CONJECTURE_FINDINGS_LLM",
     "started_from": "after a candidate run, when a findings model is configured"},
    {"key": "invent", "name": "Scenario inventor", "module": "candidate_author",
     "does": "Proposes candidate test scenarios (geometry) from a project's vocabulary.",
     "may": ["propose candidate scenarios"],
     "may_not": ["run them, or accept them as tests"],
     "results_go_to": "candidates, for a person to review", "model": "env:CONJECTURE_INVENT_LLM",
     "started_from": "the candidates workspace"},
]


def _env_model(prefix: str) -> dict[str, Any]:
    """The model an agent still configured by its own variables uses (never the key)."""
    base = (os.environ.get(prefix + "_BASE_URL") or "").strip()
    model = (os.environ.get(prefix + "_MODEL") or "").strip()
    if prefix.endswith("FINDINGS_LLM") and not base:
        from .candidate_author.invent_config import load_invent_config
        inv = load_invent_config()
        base, model = inv.llm_base_url or "", model or inv.llm_model or ""
    if prefix.endswith("INVENT_LLM"):
        from .candidate_author.invent_config import load_invent_config
        inv = load_invent_config()
        base, model = inv.llm_base_url or "", inv.llm_model or ""
    return {"base_url": base or None, "model": model or None, "configured": bool(base and model),
            "editable": False, "configured_by": prefix + "_* environment variables"}


def listing() -> dict[str, Any]:
    """Every Conjecture agent with its model as resolved now, and the skills given to coding agents."""
    from .model_endpoints import resolve
    from .skills import list_skills
    out = []
    for a in AGENTS:
        m = a["model"]
        model = ({**resolve(m), "editable": True, "configured_by": "Settings, then CONJECTURE_DISCOVERY_LLM_*, "
                  "CONJECTURE_LLM_*, OPENAI_*"} if not m.startswith("env:") else _env_model(m[4:]))
        out.append({**{k: v for k, v in a.items() if k != "model"}, "model": model})
    try:
        skills = [{"name": s.get("name"), "description": s.get("description"), "provenance": s.get("provenance")} for s in list_skills()]
    except Exception:  # noqa: BLE001 — the agents still list when the skills cannot be read
        skills = []
    return {"agents": out, "skills": skills}
