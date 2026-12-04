"""The agent doors: one operation catalog, served by the JSON CLI and the MCP server. The agent
proposes; only a person decides (there is no decide operation for agents)."""
from __future__ import annotations

import io
import json

from conjecture_behaviour_runner import agent_api, mcp_server


def _project(tmp_path):
    (tmp_path / "reg.yaml").write_text(
        "entries:\n  - id: pin_drop\n    name: Pin drop\n    definition: Mid-flight continue keeps identity pin.\n"
        "    domain: knowledge\n    family: state_integrity_failure\n")
    f = tmp_path / "conjecture.yaml"
    f.write_text("project: demo\nsystem: demo\nregistries: [reg.yaml]\n")
    return str(f)


def test_search_and_get(tmp_path):
    p = _project(tmp_path)
    found = agent_api.call("search_failure_modes", {"query": "identity pin", "project": p})
    assert [m["key"] for m in found["items"]] == ["pin_drop"]
    assert agent_api.call("get_failure_mode", {"id": "pin_drop", "project": p})["name"] == "Pin drop"
    assert agent_api.call("get_failure_mode", {"id": "nope", "project": p})["ok"] is False


def test_an_agent_can_propose_but_not_decide(tmp_path):
    p = _project(tmp_path)
    out = agent_api.call("propose", {"kind": "guards", "payload": {"rule": "r", "failure_modes": ["pin_drop"]},
                                     "rationale": "why", "evidence": ["reg.yaml"], "project": p})
    assert out["ok"] and (tmp_path / ".conjecture" / "proposals").is_dir()
    assert "decide_proposal" not in {op["fn"].__name__ for op in agent_api.OPERATIONS.values()}
    assert agent_api.call("propose", {"kind": "anything", "payload": {}, "project": p})["ok"] is False
    assert agent_api.decide_proposal(out["id"], "accepted", project=p)["status"] == "accepted"
    assert agent_api.call("list_proposals", {"status": "accepted", "project": p})["count"] == 1


def test_mcp_serves_every_operation(tmp_path):
    p = _project(tmp_path)
    lines = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
             {"jsonrpc": "2.0", "method": "notifications/initialized"},
             {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
             {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
              "params": {"name": "search_failure_modes", "arguments": {"query": "pin", "project": p}}}]
    out = io.StringIO()
    mcp_server.serve(io.StringIO("\n".join(json.dumps(m) for m in lines) + "\n"), out)
    resp = [json.loads(x) for x in out.getvalue().splitlines()]
    assert [r["id"] for r in resp] == [1, 2, 3]
    assert {t["name"] for t in resp[1]["result"]["tools"]} == set(agent_api.OPERATIONS)
    assert resp[2]["result"]["structuredContent"]["count"] == 1
    ro = {t["name"]: t["annotations"]["readOnlyHint"] for t in resp[1]["result"]["tools"]}
    assert [n for n, r in ro.items() if not r] == ["propose"]
