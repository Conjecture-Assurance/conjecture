"""Deleting a project: previewed, authorized by the preview's digest, irreversible, and limited to what
this installation recorded. The project's repository is never touched."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from sqlalchemy import func, select

from conjecture_behaviour_runner import project_init as pi
from conjecture_behaviour_runner.store.db import operational
from conjecture_behaviour_runner.store.models import Actor, Campaign, Project, Proposal, ProposalEvent


@pytest.fixture()
def ws(tmp_path, monkeypatch):
    """A workspace root holding one repository, and the console's own project elsewhere."""
    root = tmp_path / "ws"
    (root / "repo" / ".git").mkdir(parents=True)
    console = tmp_path / "console"
    console.mkdir()
    monkeypatch.setenv("CONJECTURE_WORKSPACE_ROOTS", str(root))
    monkeypatch.delenv("CONJECTURE_DATABASE_URL", raising=False)
    monkeypatch.chdir(console)
    return root


def _project_with_records(ws: Path, name: str = "demo") -> Path:
    """An initialized project holding a campaign and a proposal with its history."""
    plan = pi.plan_init(str(ws / "repo"), project=name)
    assert pi.initialize(str(ws / "repo"), plan["digest"], project=name, door="cli")["ok"]
    with operational() as s, s.begin():
        pid = s.scalar(select(Project.id).where(Project.slug == name))
        if s.get(Actor, "agent:test") is None:
            s.add(Actor(id="agent:test", kind="agent", name="test"))
        s.add(Campaign(project_id=pid, campaign_id="release", definition={}))
        s.add(Proposal(id=f"prop_{name}", project_id=pid, kind="campaign", author_id="agent:test"))
        s.flush()
        s.add(ProposalEvent(proposal_id=f"prop_{name}", event="proposed", actor_id="agent:test"))
    return ws / "repo" / "conjecture.yaml"


def _count(model, **where) -> int:
    with operational() as s:
        q = select(func.count()).select_from(model)
        for k, v in where.items():
            q = q.where(getattr(model, k) == v)
        return s.scalar(q)


def test_the_preview_names_what_goes_and_removes_nothing(ws: Path) -> None:
    _project_with_records(ws)
    plan = pi.plan_delete("demo")
    assert plan["ok"], plan["problems"]
    assert plan["rows"]["campaigns"] == 1 and plan["rows"]["proposals"] == 1
    assert plan["rows"]["proposal_events"] == 1
    assert "demo" in pi.known_projects() and _count(Campaign) == 1


def test_a_delete_removes_the_project_and_everything_recorded_for_it_but_not_its_file(ws: Path) -> None:
    f = _project_with_records(ws)
    plan = pi.plan_delete("demo")
    assert pi.delete("demo", "not-the-digest", door="console")["ok"] is False
    assert _count(Project, slug="demo") == 1  # a wrong digest removes nothing
    out = pi.delete("demo", plan["digest"], door="console")
    assert out["ok"], out
    assert _count(Project, slug="demo") == 0
    assert _count(Campaign) == _count(Proposal) == _count(ProposalEvent) == 0
    assert "demo" not in pi.known_projects()
    assert f.is_file()  # the repository is Git's


def test_a_delete_touches_no_other_project(ws: Path, tmp_path: Path, monkeypatch) -> None:
    _project_with_records(ws, "demo")
    (ws / "repo2" / ".git").mkdir(parents=True)
    plan = pi.plan_init(str(ws / "repo2"), project="keep")
    assert pi.initialize(str(ws / "repo2"), plan["digest"], project="keep", door="cli")["ok"]
    with operational() as s, s.begin():
        s.add(Campaign(project_id=s.scalar(select(Project.id).where(Project.slug == "keep")), campaign_id="c", definition={}))
    assert pi.delete("demo", pi.plan_delete("demo")["digest"], door="cli")["ok"]
    assert "keep" in pi.known_projects() and _count(Campaign) == 1


def test_a_deleted_project_is_not_imported_again_from_the_old_project_list(ws: Path) -> None:
    f = _project_with_records(ws)
    from conjecture_behaviour_runner.ledger import _dir
    (_dir() / pi.KNOWN_PROJECTS).write_text(json.dumps({"demo": str(f)}), encoding="utf-8")
    assert pi.delete("demo", pi.plan_delete("demo")["digest"], door="cli")["ok"]
    assert json.loads((_dir() / pi.KNOWN_PROJECTS).read_text()) == {}
    pi._known_imported.clear()  # as after a restart
    assert "demo" not in pi.known_projects()


def test_an_unknown_project_and_the_consoles_own_cannot_be_deleted(ws: Path, monkeypatch) -> None:
    assert not pi.plan_delete("nope")["ok"]
    f = _project_with_records(ws)
    monkeypatch.chdir(f.parent)  # the console now runs from the project's own repository
    plan = pi.plan_delete("demo")
    assert not plan["ok"] and "own project" in " ".join(plan["problems"])


def test_the_cli_deletes_through_the_same_service(ws: Path) -> None:
    from conjecture_behaviour_runner.cli import main
    _project_with_records(ws)
    assert main(["registry", "delete", "demo", "--yes"]) == 0
    assert _count(Project, slug="demo") == 0
