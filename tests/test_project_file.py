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
    monkeypatch.setenv("CONJECTURE_PROJECT_HISTORY_DIR", str(tmp_path / "history"))
    monkeypatch.delenv("CONJECTURE_PROJECT_WRITE_PATH", raising=False)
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


def test_a_sound_edit_is_saved_whole_and_leaves_nothing_beside_it(proj):
    proj.chmod(0o640)
    good = BASE + "host:\n  email: tester@example.com\n"
    r = project_file.save(good, project_file.read()["digest"])
    assert r["ok"] is True and proj.read_text(encoding="utf-8") == good
    assert proj.stat().st_mode & 0o777 == 0o640
    assert sorted(x.name for x in proj.parent.iterdir()) == ["conjecture.yaml", "history"]


def test_a_save_over_a_newer_file_is_refused(proj):
    stale = project_file.read()["digest"]
    proj.write_text(BASE + "# changed in an editor\n", encoding="utf-8")
    r = project_file.save(BASE + "host:\n  email: x@example.com\n", stale)
    assert r["ok"] is False and r["conflict"] is True
    assert "changed in an editor" in proj.read_text(encoding="utf-8")


def test_leaving_a_foundation_entry_out_keeps_every_other_line(proj):
    text = BASE + "# a comment the person wrote\npacks: []\n"
    r = project_file.with_foundation_exclusion(text, "work_is_bounded", "this system makes no model calls")
    assert r["ok"] and r["text"].startswith(text)  # nothing before it moved
    assert project_file.check(r["text"])["ok"]
    from conjecture_behaviour_runner.registry import load_project
    p = load_project(text=r["text"])
    assert [x["key"] for x in p.exclusions] == ["work_is_bounded"]
    back = project_file.with_foundation_exclusion(r["text"], "work_is_bounded", None)
    assert back["ok"] and not load_project(text=back["text"]).exclusions


def test_an_exclusion_needs_a_reason_and_a_known_shape(proj):
    assert not project_file.with_foundation_exclusion(BASE, "work_is_bounded", "   ")["ok"]
    flow = BASE + "foundation: {exclude: []}\n"
    assert "does not edit" in project_file.with_foundation_exclusion(flow, "work_is_bounded", "r")["error"]


def test_an_exclusion_of_an_unknown_id_is_refused_by_the_check(proj):
    r = project_file.with_foundation_exclusion(BASE, "no_such_entry", "r")
    assert r["ok"]  # the text edit is made...
    assert project_file.check(r["text"])["ok"] is False  # ...and the check refuses what it would add


def test_adopting_a_pack_adds_one_line_and_stopping_takes_it_back(proj):
    text = BASE + "# the person's comment\npacks:\n  - name: engineering_practices\nregistries: []\n"
    r = project_file.with_pack(text, "performance_engineering", True)
    assert r["ok"] and r["text"] == text.replace("practices\n", "practices\n  - name: performance_engineering\n")
    assert project_file.check(r["text"])["ok"]
    from conjecture_behaviour_runner.registry import load_project
    assert "performance_engineering" in [p.get("name") for p in load_project(text=r["text"]).packs]
    back = project_file.with_pack(r["text"], "performance_engineering", False)
    assert back["ok"] and back["text"] == text
    assert "already adopted" in project_file.with_pack(r["text"], "performance_engineering", True)["error"]


def test_a_pack_is_adopted_into_a_file_with_no_packs_list(proj):
    r = project_file.with_pack(BASE, "performance_engineering", True)
    assert r["ok"] and r["text"].startswith(BASE) and r["text"].endswith("packs:\n  - name: performance_engineering\n")


def test_a_pack_carrying_its_own_exclusions_is_not_dropped_here(proj):
    text = BASE + "packs:\n  - name: engineering_practices\n    exclude:\n      - {id: x, reason: r}\n"
    assert "reasons are not lost" in project_file.with_pack(text, "engineering_practices", False)["error"]
    assert "does not edit" in project_file.with_pack(BASE + "packs: []\n", "performance_engineering", True)["error"]


def test_a_save_keeps_the_version_it_replaces_and_can_be_undone(proj):
    good = BASE + "host:\n  email: tester@example.com\n"
    r = project_file.save(good, project_file.read()["digest"])
    assert r["ok"] and r["previous"]
    versions = project_file.history()
    assert len(versions) == 1 and versions[0]["name"] == r["previous"]
    back = project_file.restore(r["previous"], project_file.read()["digest"])
    assert back["ok"] and proj.read_text(encoding="utf-8") == BASE
    assert len(project_file.history()) == 2  # the restore kept the version it replaced too


def test_restore_refuses_a_name_it_did_not_keep(proj):
    assert project_file.restore("../../etc/passwd", project_file.read()["digest"])["ok"] is False


def test_a_separate_write_path_is_used_and_a_stale_one_is_refused(proj, tmp_path, monkeypatch):
    # The writable path stands for a single-file mount; the project file for the live repository view.
    w = tmp_path / "rw" / "conjecture.yaml"
    w.parent.mkdir()
    import os
    os.link(proj, w)  # the same file, as a fresh single-file mount sees it
    monkeypatch.setenv("CONJECTURE_PROJECT_WRITE_PATH", str(w))
    good = BASE + "host:\n  email: tester@example.com\n"
    assert project_file.save(good, project_file.read()["digest"])["ok"]
    assert proj.read_text(encoding="utf-8") == good
    # Git or an editor replaces the live file: the mount still shows the old one.
    proj.unlink()
    proj.write_text(BASE + "# replaced by a checkout\n", encoding="utf-8")
    r = project_file.save(BASE, project_file.read()["digest"])
    assert r["ok"] is False and r["stale_mount"] is True
    assert "replaced by a checkout" in proj.read_text(encoding="utf-8")
