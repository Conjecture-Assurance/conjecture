"""The AI-assisted engineering pack: anti-patterns of building with AI agents, each with its locus.

An anti-pattern is a way of working, not a failure mode: none is given an invented failure mode to
connect it, each relates to the foundation entry it works against, and its locus says whether it is a
person's behaviour, an agent's, or the interaction between them.
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from conjecture_behaviour_runner.registry import ANTI_PATTERN_LOCI, available_packs, load_project

# The pack points at these entries; they are defined on a library shelf (docs/adr/0002).
PACK = Path(__file__).resolve().parents[1] / "src" / "conjecture_behaviour_runner" / "knowledge" / "library" / "ai_assisted_engineering_anti_patterns.yaml"
EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "gate"


def _adopting(tmp_path: Path, extra: str = "") -> Path:
    shutil.copytree(EXAMPLE, tmp_path / "r")
    f = tmp_path / "r" / "conjecture.yaml"
    f.write_text(f.read_text().replace("registries: [failure-modes.yaml]",
                                       "registries: [failure-modes.yaml" + extra + "]\npacks: [ai_assisted_engineering]"))
    return f


def test_the_pack_is_installed_and_adopts_cleanly(tmp_path: Path) -> None:
    assert "ai_assisted_engineering" in {p["name"] for p in available_packs()}
    proj = load_project(_adopting(tmp_path))
    assert not proj.problems, proj.problems
    mine = [m for m in proj.knowledge if m["provenance"] == "pack:ai_assisted_engineering"]
    assert len(mine) == 19
    assert {m["type"] for m in mine} == {"anti_pattern"}
    assert {m["locus"] for m in mine} == set(ANTI_PATTERN_LOCI)
    foundation = {m["key"] for m in proj.knowledge if m["provenance"] == "foundation"}
    # Each relates only to the foundation (present in every project), never to a failure mode it would invent.
    assert all(r["to"] in foundation and r["type"] == "undermines" for m in mine for r in m["relations"])


def test_symptom_driven_engineering_is_the_foundations_not_a_copy() -> None:
    ids = {e["id"] for e in yaml.safe_load(PACK.read_text())["entries"]}
    assert "symptom_patch" not in ids and not any("symptom" in i for i in ids)


@pytest.mark.parametrize("entry, says", [
    ("{id: x_ap, type: anti_pattern, name: X, definition: d, locus: robot}", "locus 'robot' is not one of"),
    ("{id: x_law, type: law, name: X, definition: d, locus: human}", "only an anti-pattern carries"),
])
def test_locus_is_a_closed_set_carried_only_by_an_anti_pattern(tmp_path: Path, entry: str, says: str) -> None:
    f = _adopting(tmp_path, ", own.yaml")
    (f.parent / "own.yaml").write_text("entries:\n  - " + entry + "\n")
    assert any(says in p for p in load_project(f).problems)
