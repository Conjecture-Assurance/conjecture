"""Formations are the project's declaration: one arrangement instantiated within a boundary of its
system, with its participants and the authority and supervision the project states. Nothing infers
a formation, and what a project leaves unstated is not filled in."""
from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("yaml")

from conjecture_behaviour_runner.registry import load_project  # noqa: E402
from conjecture_behaviour_runner.registry_api import registry  # noqa: E402


def _project(tmp_path: Path, formations: str) -> Path:
    (tmp_path / "conjecture.yaml").write_text("""system: s
scope:
  surfaces:
    - {id: chat, name: Chat, paths: [.]}
agents:
  - {id: router, name: Router, surfaces: [chat]}
  - {id: advisor, name: Advisor, surfaces: [chat]}
""" + formations, encoding="utf-8")
    return tmp_path / "conjecture.yaml"


def test_a_project_declares_a_formation_and_the_console_reads_it(tmp_path):
    f = _project(tmp_path, """formations:
  - id: intake_routing
    name: Intake and routing
    arrangement: habitat.handoff
    participants: [router, advisor, "person:reviewer"]
    lead: router
    surfaces: [chat]
    authority: The router decides which agent owns the turn
""")
    p = load_project(f)
    assert not [q for q in p.problems if "formation" in q], p.problems
    (fm,) = p.formations
    assert fm["arrangement"] == "habitat.handoff" and fm["lead"] == "router"
    assert "supervision" not in fm  # unstated stays unstated
    assert [x["id"] for x in registry(str(f))["formations"]] == ["intake_routing"]


def test_a_formation_that_does_not_hold_together_is_a_problem(tmp_path):
    f = _project(tmp_path, """formations:
  - {id: a, arrangement: hub.boss, participants: [router, ghost], lead: advisor, surfaces: [email]}
  - {id: a, arrangement: path.sequential}
  - {id: b, participants: [router], formations: [a]}
  - {name: no id}
""")
    probs = [q for q in load_project(f).problems if "formation" in q]
    assert any("'hub.boss' is not one of" in q for q in probs)
    assert any("'ghost' is not a declared agent" in q for q in probs)
    assert any("lead 'advisor' is not one of its participants" in q for q in probs)
    assert any("'email' is not a declared product surface" in q for q in probs)
    assert any("a is declared twice" in q for q in probs)
    assert any("b names no arrangement" in q for q in probs)
    assert any("b nests formations" in q for q in probs)
    assert any("needs an id" in q for q in probs)


def test_a_project_that_declares_no_formation_has_none(tmp_path):
    assert load_project(_project(tmp_path, "")).formations == []
