"""The project file can be read and edited from the console without being broken."""
from pathlib import Path

import pytest

from conjecture_behaviour_runner import project_file

BASE = "project: p\nsystem: s\n"


@pytest.fixture
def proj(tmp_path: Path, monkeypatch) -> Path:
    f = tmp_path / "conjecture.yaml"
    f.write_text(BASE, encoding="utf-8")
    monkeypatch.setenv("CONJECTURE_PROJECT", str(f))
    return f


def test_read_gives_the_text_its_version_and_whether_it_can_be_written(proj):
    d = project_file.read()
    assert d["ok"] and d["text"] == BASE and d["writable"] is True and len(d["digest"]) == 16


def test_invalid_yaml_is_refused_with_its_line(proj):
    r = project_file.check("project: p\nsystem: [s\n")
    assert r["ok"] is False and "line" in r["yaml_error"] and r["line"]
    assert project_file.save("project: p\nsystem: [s\n", project_file.read()["digest"])["ok"] is False
    assert proj.read_text(encoding="utf-8") == BASE


def test_a_top_level_that_is_not_a_mapping_is_refused(proj):
    assert project_file.check("- a\n- b\n")["ok"] is False


def test_an_edit_that_adds_a_problem_is_not_saved(proj):
    bad = BASE + "scope:\n  surfaces:\n    - {name: Chat}\n"
    r = project_file.save(bad, project_file.read()["digest"])
    assert r["ok"] is False and r["new_problems"]
    assert proj.read_text(encoding="utf-8") == BASE


def test_a_sound_edit_is_saved_in_place(proj):
    before = proj.stat().st_ino
    good = BASE + "host:\n  email: tester@example.com\n"
    r = project_file.save(good, project_file.read()["digest"])
    assert r["ok"] is True and proj.read_text(encoding="utf-8") == good
    assert proj.stat().st_ino == before


def test_a_save_over_a_newer_file_is_refused(proj):
    stale = project_file.read()["digest"]
    proj.write_text(BASE + "# changed in an editor\n", encoding="utf-8")
    r = project_file.save(BASE + "host:\n  email: x@example.com\n", stale)
    assert r["ok"] is False and r["conflict"] is True
    assert "changed in an editor" in proj.read_text(encoding="utf-8")
