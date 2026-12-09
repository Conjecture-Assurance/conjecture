"""Agents propose; people decide. The agent doors (the CLI's `conjecture agent`, MCP) have no
operation that decides, and record whatever they file as an agent's, whatever name it states. A
decision made from the CLI is a person's only with that person's console password."""
from __future__ import annotations

import io

from conjecture_behaviour_runner import agent_api, console_auth, proposal_store
from conjecture_behaviour_runner.cli import main


def _repo(tmp_path):
    (tmp_path / "conjecture.yaml").write_text("project: demo\nsystem: demo\n")
    return str(tmp_path / "conjecture.yaml")


def _propose(p, author):
    return agent_api.call("propose", {"kind": "guards", "payload": {"rule": "r1", "failure_modes": ["x"]},
                                      "rationale": "why", "evidence": ["conjecture.yaml"], "author": author,
                                      "project": p})["id"]


def test_no_agent_operation_decides():
    deciding = {n for n in agent_api.OPERATIONS if any(w in n for w in ("decide", "accept", "reject", "apply", "verdict"))}
    assert deciding <= {"list_verdicts"}, deciding


def test_an_agent_cannot_file_as_a_person_or_as_conjectures_own_agent(tmp_path):
    p = _repo(tmp_path)
    pid = _propose(p, "person:ana")
    rec = proposal_store.get(tmp_path, pid)
    from conjecture_behaviour_runner.store.db import operational
    from conjecture_behaviour_runner.store.models import Proposal
    with operational() as s:
        author_id = s.get(Proposal, pid).author_id if s.get(Proposal, pid) is not None else None
        if author_id is None:  # keyed by seq: find it by its id
            from sqlalchemy import select
            author_id = s.scalar(select(Proposal.author_id).where(Proposal.id == pid))
    assert rec["author"] == "ana" and author_id == "agent:ana"
    out = agent_api.call("observe_capability", {"capability": "plans_and_decomposes", "state": "present", "reason": "plans its steps",
                                                "evidence": ["conjecture.yaml"], "author": "conjecture:discovery",
                                                "observer": "conjecture_agent", "project": p})
    assert out.get("ok") is not False, out
    obs = proposal_store.get(tmp_path, out["id"])
    assert obs["payload"]["observed_by"] == {"kind": "project_agent", "name": "discovery"}


def _decide(argv, password):
    import sys
    old = sys.stdin
    sys.stdin = io.StringIO(password + "\n")
    try:
        return main(argv)
    finally:
        sys.stdin = old


def test_a_cli_decision_needs_the_persons_console_password(tmp_path, monkeypatch):
    p = _repo(tmp_path)
    monkeypatch.chdir(tmp_path)
    console_auth.set_password("ana", "ana-password")
    pid = _propose(p, "claude")
    assert _decide(["proposals", "accept", pid], "") == 2, "no name"
    assert _decide(["proposals", "accept", pid, "--as", "ana", "--password-stdin"], "wrong") == 2
    assert proposal_store.get(tmp_path, pid)["status"] == "proposed"
    assert _decide(["proposals", "accept", pid, "--as", "ana", "--password-stdin"], "ana-password") == 0
    rec = proposal_store.get(tmp_path, pid)
    assert rec["status"] == "accepted" and rec["decided_by"] == "ana"
