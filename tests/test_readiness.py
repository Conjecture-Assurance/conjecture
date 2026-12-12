"""What is missing before a project's numbers mean something, and who acts: one list from the
record, read by the console, the agent (status) and the CLI. And a proposal that replaces another
retires it when a person accepts the replacement, so two are never left live for one decision."""
from __future__ import annotations

import subprocess
from pathlib import Path

from conjecture_behaviour_runner import agent_api
from conjecture_behaviour_runner.apply import apply_proposal
from conjecture_behaviour_runner.readiness import status

_DESCRIBED = """project: demo
system: Demo
packs: [engineering_practices]
risk_registries: [agentic_ai]
profile:
  capabilities:
    executes_external_actions: true
    conversational_interaction: false
"""


def _repo(tmp_path: Path, text: str) -> Path:
    root = tmp_path / "demo"
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / "conjecture.yaml").write_text(text, encoding="utf-8")
    return root


def _items(out):
    return {i["key"]: i for i in out["items"]}


def test_a_blank_project_says_what_is_missing_and_whose_step_it_is(tmp_path, monkeypatch):
    root = _repo(tmp_path, "project: demo\nsystem: demo\npacks: []\n")
    monkeypatch.chdir(root)
    out = status(str(root / "conjecture.yaml"))
    it = _items(out)
    assert not out["ready"]
    assert it["described"]["state"] == "missing" and it["described"]["actor"] == "agent"
    assert it["described"]["skill"] == "conjecture-adopt"
    assert it["committed"]["state"] == "missing" and it["committed"]["actor"] == "person"
    assert it["checks_bound"]["state"] == "missing" and "not failures" in it["checks_bound"]["detail"]
    assert it["campaign"]["route"] == "campaigns"
    assert out["next_for_person"] == "committed" and out["next_for_agent"] == "described"


def test_described_and_committed_move_to_done_and_an_unapplied_acceptance_is_named(tmp_path, monkeypatch):
    root = _repo(tmp_path, _DESCRIBED)
    subprocess.run(["git", "-C", str(root), "add", "conjecture.yaml"], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"], check=True)
    monkeypatch.chdir(root)
    pf = str(root / "conjecture.yaml")
    pid = agent_api.op_propose("project_file", {"content": _DESCRIBED.replace("Demo", "Demo 2")},
                               rationale="r", evidence=["conjecture.yaml"], project=pf)["id"]
    it = _items(status(pf))
    assert it["described"]["state"] == "done" and it["committed"]["state"] == "done"
    assert it["decided"]["state"] == "missing"
    agent_api.decide_proposal(pid, "accepted", project=pf)
    it = _items(status(pf))
    assert it["decided"]["state"] == "done"
    assert it["applied"]["state"] == "missing" and pid in it["applied"]["detail"]


def test_accepting_a_replacement_supersedes_the_one_it_names(tmp_path, monkeypatch):
    root = _repo(tmp_path, _DESCRIBED)
    monkeypatch.chdir(root)
    pf = str(root / "conjecture.yaml")
    first = agent_api.op_propose("project_file", {"content": _DESCRIBED + "# one\n"}, rationale="r",
                                 evidence=["x"], project=pf)["id"]
    agent_api.decide_proposal(first, "accepted", project=pf)
    # Only a proposal of the same kind, waiting or accepted and not applied, can be replaced.
    assert not agent_api.op_propose("rule", {"id": "r"}, supersedes=first, project=pf)["ok"]
    assert not agent_api.op_propose("project_file", {"content": "x"}, supersedes="prop_nope", project=pf)["ok"]
    second = agent_api.op_propose("project_file", {"content": _DESCRIBED + "# two\n"}, rationale="r",
                                  evidence=["x"], supersedes=first, project=pf)["id"]
    out = agent_api.decide_proposal(second, "accepted", project=pf)
    assert out["superseded"] == first
    rows = {p["id"]: p for p in agent_api.op_list_proposals(project=pf)["items"]}
    assert rows[first]["status"] == "superseded" and rows[first]["superseded_by"] == second
    assert not apply_proposal(first, dry_run=True, project=pf)["ok"]  # nothing of it is applied
    d = apply_proposal(second, dry_run=True, project=pf)
    assert apply_proposal(second, digest=d["digest"], project=pf)["ok"]
    assert _items(status(pf))["applied"]["state"] == "done"


def test_a_console_without_git_says_it_cannot_tell_rather_than_dropping_the_step(tmp_path, monkeypatch):
    from conjecture_behaviour_runner import readiness
    root = _repo(tmp_path, _DESCRIBED)
    monkeypatch.chdir(root)
    monkeypatch.setattr(readiness, "_git_state", lambda *_: None)
    out = status(str(root / "conjecture.yaml"))
    assert _items(out)["committed"]["state"] == "unknown" and out["unknown"] == 1 and not out["ready"]


def test_a_check_bound_to_a_test_needs_a_recorded_run_before_it_can_be_established(tmp_path, monkeypatch):
    home = _repo(tmp_path, _DESCRIBED.replace("demo", "home"))
    other = tmp_path / "other"
    other.mkdir()
    (other / "conjecture.yaml").write_text(_DESCRIBED + "checks:\n- uses: stale_write_refused\n  test:\n  - tests/test_store.py\n",
                                           encoding="utf-8")
    monkeypatch.chdir(home)  # the console's own project is home; "demo" at other/ hands its runs over
    it = _items(status(str(other / "conjecture.yaml")))
    assert it["evidence"]["state"] == "missing" and "no full test run is recorded" in it["evidence"]["detail"]
    assert "conjecture evidence record --project demo" in it["evidence"]["next"]


def test_a_part_of_the_engineering_context_with_no_document_is_named(tmp_path, monkeypatch):
    root = _repo(tmp_path, _DESCRIBED + "engineering_context:\n- {path: AGENTS.md, kind: agent_instructions}\n")
    (root / "AGENTS.md").write_text("# rules\n", encoding="utf-8")
    monkeypatch.chdir(root)
    it = _items(status(str(root / "conjecture.yaml")))["context"]
    assert it["state"] == "missing" and it["actor"] == "person" and it["route"] == "engineering-context"
    assert "Engineering governance" in it["detail"] and "Remediation discipline" in it["detail"]
    assert "Agent instructions" not in it["detail"] and "No rule in the constitution yet." in it["detail"]
