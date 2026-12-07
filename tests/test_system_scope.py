"""The system under test is a repository, or the part of one its scope names.

A project's scope (conjecture.yaml ``scope``) narrows the repository to the paths that are the
system, and declares the product surfaces being evaluated. Undeclared, the whole repository is in
scope. Every path is relative to the repository root and must stay inside it.
"""
from __future__ import annotations

from pathlib import Path

from conjecture_behaviour_runner.registry import load_project
from conjecture_behaviour_runner.registry_api import _from_files


def _repo(tmp_path: Path, scope: str = "") -> Path:
    (tmp_path / "app" / "chat").mkdir(parents=True)
    (tmp_path / "app" / "api").mkdir(parents=True)
    (tmp_path / "docs").mkdir()
    f = tmp_path / "conjecture.yaml"
    f.write_text("project: demo\nsystem: demo\n" + scope, encoding="utf-8")
    return f


def test_an_undeclared_scope_is_the_whole_repository(tmp_path: Path) -> None:
    p = load_project(_repo(tmp_path))
    assert p.scope == {"declared": False, "include": [], "exclude": [], "surfaces": []}
    assert not [x for x in p.problems if x.startswith("scope")]


def test_a_scope_narrows_the_repository_and_declares_its_surfaces(tmp_path: Path) -> None:
    p = load_project(_repo(tmp_path, """scope:
  description: The conversational product only
  include: [app/]
  exclude: [docs]
  surfaces:
    - {name: Chat, paths: [app/chat], description: The assistant conversation}
    - API
"""))
    assert p.scope["declared"] is True
    assert p.scope["include"] == ["app"] and p.scope["exclude"] == ["docs"]
    assert [s["name"] for s in p.scope["surfaces"]] == ["Chat", "API"]
    assert p.scope["surfaces"][0]["paths"] == ["app/chat"]
    assert not [x for x in p.problems if x.startswith("scope")]


def test_a_scope_path_must_stay_inside_the_repository_and_exist(tmp_path: Path) -> None:
    p = load_project(_repo(tmp_path, """scope:
  include: [../elsewhere, /etc, app/missing]
  surfaces:
    - {description: no name}
    - Chat
    - Chat
"""))
    probs = [x for x in p.problems if x.startswith("scope")]
    assert any("../elsewhere: outside the repository" in x for x in probs)
    assert any("/etc: a path is relative to the repository root" in x for x in probs)
    assert any("app/missing: not found in the repository" in x for x in probs)
    assert any("scope.surfaces[0]: needs a name" in x for x in probs)
    assert any("'Chat' is declared more than once" in x for x in probs)
    # Outside or absolute paths are dropped; a missing one is kept and reported.
    assert p.scope["include"] == ["app/missing"]


def test_the_registry_serves_the_scope_and_the_repository(tmp_path: Path) -> None:
    d = _from_files(_repo(tmp_path, "scope:\n  include: [app]\n"))
    assert d["scope"]["include"] == ["app"]
    assert d["repository"] == tmp_path.name


def test_the_repository_is_named_from_its_origin_not_its_mount(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text('[remote "origin"]\n\turl = git@example.com:team/product-x.git\n', encoding="utf-8")
    assert _from_files(_repo(tmp_path))["repository"] == "product-x"
