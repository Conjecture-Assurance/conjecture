"""Assurance programs are the project's declaration: how it systematically assures each concern.
Nothing infers a program, and a project that declares none says so rather than borrowing another's."""
from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("yaml")

from conjecture_behaviour_runner.registry import load_project  # noqa: E402
from conjecture_behaviour_runner.registry_api import registry  # noqa: E402


def _w(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _project(tmp_path: Path, programs: str) -> Path:
    _w(tmp_path / "mine.yaml", """
entries:
  - {id: act_reinterpreted, failure_mode: Act reinterpreted downstream}
""")
    _w(tmp_path / "conjecture.yaml", "system: s\nregistries: [mine.yaml]\n" + programs)
    return tmp_path / "conjecture.yaml"


def test_a_project_declares_its_programs_inline_and_the_console_reads_them(tmp_path):
    f = _project(tmp_path, """programs:
  - id: authority
    name: Authority assurance
    concern: Decision rights and task ownership
    failure_modes: [act_reinterpreted]
  - {id: seal, name: Seal integrity, role: method}
""")
    p = load_project(f)
    assert [x["id"] for x in p.programs] == ["authority", "seal"]
    assert p.programs[0]["failure_modes"] == ["act_reinterpreted"]
    assert p.programs[1]["role"] == "method" and p.programs[0]["role"] == "architectural"
    assert not [q for q in p.problems if "program" in q]
    assert [x["id"] for x in registry(str(f))["programs"]] == ["authority", "seal"]


def test_programs_read_from_a_file_of_their_own(tmp_path):
    _w(tmp_path / "assurance" / "programs.yaml", "programs:\n  - {id: memory, name: Memory assurance, short: memory}\n")
    p = load_project(_project(tmp_path, "programs: {path: assurance/programs.yaml}\n"))
    assert [(x["id"], x["short"]) for x in p.programs] == [("memory", "memory")]


def test_a_program_naming_an_unknown_failure_mode_or_role_is_a_problem_not_a_guess(tmp_path):
    p = load_project(_project(tmp_path, """programs:
  - {id: authority, failure_modes: [no_such_mode]}
  - {id: odd, role: judge}
  - {name: no id}
  - {id: authority}
"""))
    probs = " | ".join(p.problems)
    assert "no_such_mode" in probs and "judge" in probs and "needs an id" in probs and "declared twice" in probs


def test_a_project_that_declares_no_programs_has_none(tmp_path):
    p = load_project(_project(tmp_path, ""))
    assert p.programs == []
