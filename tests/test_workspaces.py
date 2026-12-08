"""Workspaces decide what Conjecture may write, the same way natively, in a container and in CI.

Filesystem permission is necessary, never sufficient: every write into a repository (initialize,
apply an accepted proposal, install skills) is checked against the declared workspace, refuses links,
``..`` and ``.git``, and never touches the code Conjecture itself runs.
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from conjecture_behaviour_runner import agent_api, workspaces
from conjecture_behaviour_runner.apply import apply_proposal
from conjecture_behaviour_runner.project_init import initialize, plan_init
from conjecture_behaviour_runner.skills import install, plan_install


def _repo(path: Path) -> Path:
    path.mkdir(parents=True)
    (path / ".git").mkdir()
    return path


def _declare(monkeypatch, *entries: str) -> None:
    monkeypatch.setenv("CONJECTURE_WORKSPACE_ROOTS", os.pathsep.join(entries))


def test_access_is_declared_per_workspace_and_the_most_specific_wins(tmp_path, monkeypatch):
    _declare(monkeypatch, f"{tmp_path}", f"{tmp_path / 'ro'}=readable", f"{tmp_path / 'x'}=sideways")
    ws, problems = workspaces.workspaces()
    assert [(w.root, w.access) for w in ws] == [(tmp_path.resolve(), "writable"), ((tmp_path / "ro").resolve(), "readable")]
    assert problems and "sideways" in problems[0]
    assert workspaces.access_of(tmp_path / "a" / "b")[0] == "writable"
    assert workspaces.access_of(tmp_path / "ro" / "repo")[0] == "readable"
    assert workspaces.access_of("/somewhere/else")[0] is None


def test_a_write_cannot_escape_through_dots_links_or_git(tmp_path, monkeypatch):
    repo = _repo(tmp_path / "repo")
    outside = tmp_path.parent / (tmp_path.name + "-outside")
    outside.mkdir()
    (repo / "out").symlink_to(outside, target_is_directory=True)
    _declare(monkeypatch, str(tmp_path))
    assert workspaces.check_write(repo, "conjecture.yaml")[1] is None
    for rel in ("../x.yaml", "/etc/x", ".git/config", "out/x.yaml"):
        target, why = workspaces.check_write(repo, rel)
        assert target is None and why, rel
    with pytest.raises(PermissionError):
        workspaces.write_new(repo, "out/x.yaml", "x")
    assert not (outside / "x.yaml").exists()


def test_the_code_conjecture_runs_is_protected_even_when_reached_by_another_path(tmp_path, monkeypatch):
    runtime = tmp_path / "checkout" / "src" / "pkg"
    runtime.mkdir(parents=True)
    alias = tmp_path / "mounted-again"
    alias.symlink_to(tmp_path / "checkout", target_is_directory=True)
    monkeypatch.setattr(workspaces, "runtime_dir", lambda: runtime.resolve())
    _declare(monkeypatch, str(tmp_path))
    assert workspaces.access_of(alias / "src" / "pkg" / "x.py")[0] == "protected"
    assert workspaces.check_write(tmp_path / "checkout", "src/pkg/x.py")[0] is None
    assert workspaces.check_write(tmp_path / "checkout", "conjecture.yaml")[1] is None  # the rest of the checkout is not


def test_a_readable_workspace_is_registered_never_initialized(tmp_path, monkeypatch):
    repo = _repo(tmp_path / "ro" / "repo")
    _declare(monkeypatch, f"{tmp_path / 'ro'}=readable")
    plan = plan_init(str(repo), "demo", "Demo")
    assert plan["ok"] is False and any("readable" in p for p in plan["problems"])
    assert not (repo / "conjecture.yaml").exists()


def test_initialize_writes_only_what_was_previewed_in_a_writable_workspace(tmp_path, monkeypatch):
    repo = _repo(tmp_path / "repo")
    _declare(monkeypatch, str(tmp_path))
    plan = plan_init(str(repo), "demo", "Demo")
    assert plan["ok"], plan["problems"]
    assert initialize(str(repo), "wrong", "demo", "Demo", door="test")["ok"] is False
    out = initialize(str(repo), plan["digest"], "demo", "Demo", door="test")
    assert out["ok"] and (repo / "conjecture.yaml").is_file()


def test_a_path_outside_every_workspace_says_which_workspaces_there_are(tmp_path, monkeypatch):
    _declare(monkeypatch, f"{tmp_path / 'a'}=writable")
    problems = workspaces.where_is(str(tmp_path / "b"))
    assert problems and str((tmp_path / "a").resolve()) in problems[0] and "writable" in problems[0]


def _project(tmp_path: Path) -> str:
    repo = _repo(tmp_path / "proj")
    (repo / "conjecture.yaml").write_text("project: demo\nsystem: Demo\n")
    return str(repo / "conjecture.yaml")


def test_an_accepted_project_file_is_applied_as_the_diff_that_was_previewed(tmp_path, monkeypatch):
    _declare(monkeypatch, str(tmp_path))
    p = _project(tmp_path)
    out = agent_api.call("propose", {"kind": "project_file", "payload": {"content": "project: demo\nsystem: Demo system\n"},
                                     "project": p, "rationale": "r", "evidence": ["x"]})
    agent_api.decide_proposal(out["id"], "accepted", project=p)
    dry = apply_proposal(out["id"], dry_run=True, project=p)
    assert dry["ok"] and dry["writable"] and dry["file"] == "conjecture.yaml" and "+system: Demo system" in dry["diff"]
    assert apply_proposal(out["id"], project=p, digest="stale")["ok"] is False
    assert "Demo system" not in Path(p).read_text()
    assert apply_proposal(out["id"], project=p, digest=dry["digest"])["ok"]
    assert "system: Demo system" in Path(p).read_text()


def test_an_accepted_proposal_is_not_applied_into_a_readable_workspace(tmp_path, monkeypatch):
    p = _project(tmp_path)
    out = agent_api.call("propose", {"kind": "project_file", "payload": {"content": "project: demo\nsystem: Other\n"},
                                     "project": p, "rationale": "r", "evidence": ["x"]})
    agent_api.decide_proposal(out["id"], "accepted", project=p)
    _declare(monkeypatch, f"{tmp_path}=readable")
    dry = apply_proposal(out["id"], dry_run=True, project=p)
    assert dry["ok"] and dry["writable"] is False and dry["problems"]
    assert apply_proposal(out["id"], project=p, digest=dry["digest"])["ok"] is False
    assert "Other" not in Path(p).read_text()


def test_skills_install_from_a_preview_and_never_overwrite(tmp_path, monkeypatch):
    repo = _repo(tmp_path / "repo")
    _declare(monkeypatch, str(tmp_path))
    plan = plan_install(str(repo))
    assert plan["ok"] and plan["writes"] == len(plan["files"]) > 0
    assert install(str(repo), digest="wrong", door="test")["ok"] is False
    assert not (repo / ".claude").exists()
    out = install(str(repo), digest=plan["digest"], door="test")
    assert out["ok"] and len(out["written"]) == plan["writes"]
    first = repo / out["written"][0]
    first.write_text("edited by hand")
    again = plan_install(str(repo))
    assert again["writes"] == 0 and {f["state"] for f in again["files"]} == {"kept"}
    assert first.read_text() == "edited by hand"


def test_the_review_inbox_reads_and_decides_the_selected_projects_proposals(tmp_path, monkeypatch):
    """A proposal filed for another known project is listed, decided and applied for that project,
    never looked for in the console's own; a project the console does not know is refused."""
    from conjecture_behaviour_runner import project_init, ui_server

    home = _repo(tmp_path / "home")
    (home / ".conjecture").mkdir()
    (home / ".conjecture" / "conjecture.yaml").write_text("project: home\nsystem: home\n", encoding="utf-8")
    other = _repo(tmp_path / "other")
    (other / "conjecture.yaml").write_text("project: other\nsystem: other\n", encoding="utf-8")
    monkeypatch.chdir(home)
    project_init._remember("other", other / "conjecture.yaml")
    filed = agent_api.op_propose("project_file", {"content": "project: other\nsystem: Other system\n"},
                                 rationale="describe it", evidence=["README.md"], author="agent",
                                 project=str(other / "conjecture.yaml"))
    pid = filed["id"]

    known, pf = ui_server._proposal_project("other")
    assert known and pf == str(other / "conjecture.yaml")
    assert [p["id"] for p in agent_api.op_list_proposals(project=pf)["items"]] == [pid]
    assert agent_api.op_list_proposals()["items"] == []  # not the home project's
    assert ui_server._proposal_project("nobody") == (False, None)
    assert ui_server._proposal_project("") == (True, None)

    # Waiting for a decision, it can be previewed (the person decides on the diff) but not written.
    waiting = apply_proposal(pid, dry_run=True, project=pf)
    assert waiting["ok"] and "Other system" in waiting["diff"]
    assert not apply_proposal(pid, digest=waiting["digest"], project=pf)["ok"]
    # Initializing the repository again points to the inbox, where its waiting proposal is.
    assert plan_init(str(other))["waiting"] == {"project": "other", "count": 1}

    assert agent_api.decide_proposal(pid, "accepted", project=pf)["ok"]
    preview = apply_proposal(pid, dry_run=True, project=pf)
    assert preview["ok"] and "Other system" in preview["diff"]
    assert apply_proposal(pid, digest=preview["digest"], project=pf)["ok"]
    assert "Other system" in (other / "conjecture.yaml").read_text(encoding="utf-8")
