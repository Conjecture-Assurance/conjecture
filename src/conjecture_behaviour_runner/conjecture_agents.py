"""Conjecture's own agents: what each does, what it may and may not do, which model it uses and
where what it produces goes. The console's Settings → Conjecture agents reads this, so the person
who runs Conjecture can see every agent acting on their behalf. It is a list, not a runtime: each
agent is a bounded job in its own module, and none decides anything a person decides.

The skills are different: they are instructions Conjecture gives to a project's own coding agent
(skills.py), which then works through Conjecture's tools. They are listed beside the agents because
the same person answers for both.
"""
from __future__ import annotations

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
     "results_go_to": "the run's findings, for a person to read", "model": "findings",
     "started_from": "after a candidate run, when a findings model is configured"},
    {"key": "invent", "name": "Scenario inventor", "module": "candidate_author",
     "does": "Proposes candidate test scenarios (geometry) from a project's vocabulary.",
     "may": ["propose candidate scenarios"],
     "may_not": ["run them, or accept them as tests"],
     "results_go_to": "candidates, for a person to review", "model": "invent",
     "started_from": "the candidates workspace"},
]


def listing() -> dict[str, Any]:
    """Every Conjecture agent with its model as resolved now, and the skills given to coding agents."""
    from .model_endpoints import AGENTS as AGENTS_ENV, FALLS_BACK_TO, resolve
    from .skills import list_skills
    out = []
    for a in AGENTS:
        m = a["model"]
        then = f"{AGENTS_ENV[m]}_*" + (f", then the {FALLS_BACK_TO[m]} agent's" if m in FALLS_BACK_TO else "")
        model = {**resolve(m), "editable": True, "configured_by": f"Settings, then {then}, CONJECTURE_LLM_*, OPENAI_*"}
        out.append({**{k: v for k, v in a.items() if k != "model"}, "model": model})
    try:
        skills = [{"name": s.get("name"), "description": s.get("description"), "provenance": s.get("provenance")} for s in list_skills()]
    except Exception:  # noqa: BLE001 — the agents still list when the skills cannot be read
        skills = []
    return {"agents": out, "skills": skills}
