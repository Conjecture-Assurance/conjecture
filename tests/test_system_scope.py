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


# ── capabilities per product surface ───────────────────────────────────────────────────────────

def test_a_surface_states_its_own_capabilities_and_each_is_checked(tmp_path: Path) -> None:
    p = load_project(_repo(tmp_path, """profile:
  capabilities: {modifies_source_code: false}
scope:
  surfaces:
    - name: Chat
      capabilities: {conversational_interaction: true, persistent_task_state: false}
    - name: Bad
      capabilities: {reads_minds: true, runs_asynchronously: maybe, modifies_source_code: true}
"""))
    chat, bad = p.scope["surfaces"]
    assert chat["capabilities"] == {"conversational_interaction": True, "persistent_task_state": False}
    assert bad["capabilities"] == {"modifies_source_code": True}
    probs = " | ".join(p.problems)
    assert "'reads_minds' is not a capability" in probs and "runs_asynchronously must be true or false" in probs
    assert "declares modifies_source_code present, but profile.capabilities declares it absent" in probs


def test_applicability_is_computed_at_each_surface_by_its_own_capabilities() -> None:
    from conjecture_behaviour_runner.registry import surface_applicability
    prof = {"capabilities": {"modifies_source_code": False, "conversational_interaction": True}}
    chat = {"name": "Chat", "capabilities": {"conversational_interaction": True}}
    api = {"name": "API", "capabilities": {"conversational_interaction": False}}
    state = lambda req, sf, pr=prof: surface_applicability(req, sf, pr)["applicability_state"]  # noqa: E731
    assert state(["conversational_interaction"], chat) == "applicable"
    assert state(["conversational_interaction"], api) == "not_applicable"
    # Absent from the whole system is absent at every surface; unstated at a surface is open there.
    assert state(["modifies_source_code"], chat) == "not_applicable"
    assert state(["persistent_task_state"], chat) == "undetermined"
    # Observed present at that surface contests the declared absence there, never narrows.
    seen = {**prof, "observed_present_at": {"API": ["conversational_interaction"]}}
    assert state(["conversational_interaction"], api, seen) == "undetermined"


def test_the_registry_says_where_each_entry_applies(tmp_path: Path) -> None:
    from conjecture_behaviour_runner.registry_api import registry
    f = _repo(tmp_path, "scope:\n  surfaces:\n    - {name: Chat, capabilities: {conversational_interaction: true}}\n")
    d = registry(str(f))
    assert all(set(m["surface_applicability"]) == {"Chat"} for m in d["failure_modes"])


def test_conjecture_declares_itself_and_its_agentic_surface() -> None:
    # The package is a Conjecture project too; its declaration must stay valid as the code moves.
    own = Path(__file__).resolve().parents[1] / "conjecture.yaml"
    p = load_project(own)
    assert p.problems == [], p.problems
    names = [s["name"] for s in p.scope["surfaces"]]
    assert "Agent access" in names and "HTTP API" in names
    agents = next(s for s in p.scope["surfaces"] if s["name"] == "Agent access")
    assert agents["capabilities"]["modifies_source_code"] is False  # proposes; a person applies
