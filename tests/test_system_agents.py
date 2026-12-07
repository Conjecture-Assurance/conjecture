"""A project declares its agents: each with the ways a person uses it (skills, with their tools or
none), its tools and its prompts. Conjecture records where a prompt lives, never its text."""
from __future__ import annotations

from pathlib import Path

from conjecture_behaviour_runner.registry import load_project

BASE = "project: p\nsystem: s\npacks: []\n"


def _load(tmp_path: Path, body: str):
    f = tmp_path / "conjecture.yaml"
    f.write_text(BASE + body)
    return load_project(f)


def test_agents_are_read_with_skills_tools_and_prompts(tmp_path):
    p = _load(tmp_path, """
scope: {surfaces: [{name: Chat}]}
agent_registry: {path: app/agents.py, symbol: AGENTS}
agents:
  - name: Builder
    id: builder
    surfaces: [Chat]
    tools: [draft, save]
    skills:
      - {name: Draft from a description, tools: [draft]}
      - {name: Explain a draft}
    prompts:
      - {key: builder.system, role: system, where: prompt library}
""")
    assert p.problems == []
    a = p.agents
    assert a["declared"] and a["registry"] == {"path": "app/agents.py", "symbol": "AGENTS"}
    (b,) = a["list"]
    assert b["tools"] == ["draft", "save"] and b["surfaces"] == ["Chat"]
    assert [s["tools"] for s in b["skills"]] == [["draft"], []]  # none: used without tools
    assert b["prompts"] == [{"key": "builder.system", "role": "system", "where": "prompt library"}]
    assert p.summary()["agents"] == 1


def test_undeclared_is_not_none(tmp_path):
    assert _load(tmp_path, "").agents["declared"] is False
    p = _load(tmp_path, "agents: []\n")
    assert p.agents["declared"] is True and p.agents["list"] == [] and p.problems == []


def test_each_agent_is_checked(tmp_path):
    p = _load(tmp_path, """
agents:
  - name: A
    tools: [t1]
    surfaces: [Nowhere]
    skills: [{name: S, tools: [t2]}, {name: S}]
    prompts: [{role: system}]
  - name: A
  - description: no name
""")
    text = " | ".join(p.problems)
    for needle in ("surface 'Nowhere' is not declared", "uses 't2', which is not one of the agent's tools",
                   "skill 'S' is declared more than once", "prompts[0] needs a key",
                   "'A' is declared more than once", "agents[2]: needs a name"):
        assert needle in text, needle
