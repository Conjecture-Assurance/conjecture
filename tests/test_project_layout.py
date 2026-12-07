"""A project keeps conjecture.yaml at its root or in its .conjecture/ folder; never both unnamed."""
from pathlib import Path

import pytest

from conjecture_behaviour_runner import project_file
from conjecture_behaviour_runner.registry import load_project, locate_project_file, project_root

BODY = "project: p\nsystem: s\nengineering_context:\n  - {path: AGENTS.md, kind: agent_instructions}\n"


@pytest.fixture
def repo(tmp_path: Path, monkeypatch) -> Path:
    r = tmp_path / "acme-repo"
    r.mkdir()
    (r / "AGENTS.md").write_text("# rules\n", encoding="utf-8")
    monkeypatch.delenv("CONJECTURE_PROJECT", raising=False)
    monkeypatch.delenv("CONJECTURE_PROJECT_WRITE_PATH", raising=False)
    monkeypatch.setenv("CONJECTURE_PROJECT_HISTORY_DIR", str(tmp_path / "history"))
    monkeypatch.chdir(r)
    return r


def _dir_layout(repo: Path, body: str = BODY) -> Path:
    (repo / ".conjecture").mkdir(exist_ok=True)
    f = repo / ".conjecture" / "conjecture.yaml"
    f.write_text(body, encoding="utf-8")
    return f


def test_a_file_in_the_project_folder_is_found_and_paths_resolve_from_the_root(repo):
    f = _dir_layout(repo)
    assert locate_project_file() == (f.resolve(), None)
    assert project_root(f) == repo
    p = load_project()
    assert p.problems == [] and p.root == repo.resolve()
    assert p.context[0]["exists"] is True


def test_the_root_layout_still_works(repo):
    (repo / "conjecture.yaml").write_text(BODY, encoding="utf-8")
    p = load_project()
    assert p.problems == [] and p.root == repo.resolve() and p.context[0]["exists"] is True


def test_both_layouts_at_once_are_refused_not_guessed(repo):
    (repo / "conjecture.yaml").write_text(BODY, encoding="utf-8")
    _dir_layout(repo)
    f, why = locate_project_file()
    assert f is None and "ambiguous" in why
    assert any("ambiguous" in x for x in load_project().problems)
    assert project_file.read()["ok"] is False


def test_naming_the_file_settles_the_ambiguity_and_naming_the_folder_does_not(repo, monkeypatch):
    (repo / "conjecture.yaml").write_text(BODY, encoding="utf-8")
    f = _dir_layout(repo)
    monkeypatch.setenv("CONJECTURE_PROJECT", str(f))
    assert locate_project_file() == (f, None)
    monkeypatch.setenv("CONJECTURE_PROJECT", str(repo))
    assert locate_project_file()[0] is None


def test_a_save_reaches_the_live_file_after_it_was_replaced(repo):
    # The folder layout's point: a mounted folder shows the current file, so a save after Git
    # replaced the file (new inode) lands on the file everyone reads.
    f = _dir_layout(repo)
    f.unlink()
    f.write_text(BODY + "# replaced by a checkout\n", encoding="utf-8")
    new = BODY + "host:\n  email: tester@example.com\n"
    r = project_file.save(new, project_file.read()["digest"])
    assert r["ok"] is True and f.read_text(encoding="utf-8") == new
    assert sorted(x.name for x in f.parent.iterdir()) == ["conjecture.yaml"]
