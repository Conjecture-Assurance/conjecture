"""Conjecture as an MCP server (stdio) — every ``agent_api`` operation is one tool.

Register it with a coding agent, e.g. Claude Code::

    claude mcp add conjecture -- conjecture mcp

Dependency-free on purpose: the protocol surface used here (initialize, tools/list, tools/call,
ping) is small and stable, and a pinned SDK would be one more thing an adopter must match.
Messages are newline-delimited JSON-RPC 2.0 on stdin/stdout; logs go to stderr only.
"""
from __future__ import annotations

import json
import sys
from typing import Any, Optional

from conjecture_behaviour_runner import agent_api

PROTOCOL = "2025-06-18"

INSTRUCTIONS = (
    "Conjecture is an engineering assurance platform for agentic systems. Its own discovery agent and "
    "a project's coding agent both use these tools. Conjecture holds a body of "
    "knowledge (principles, laws, failure modes, anti-patterns, controls and checks, organised by "
    "an ontology), this project's engineering constitution, and the evidence and verdicts recorded "
    "against them. Start with survey and project to learn the repository and what is declared about "
    "it. Use search_failure_modes, get_failure_mode and list_rules to find what applies, and "
    "get_method and get_skill for the assurance method: get_skill returns a procedure; follow it. "
    "Use list_concepts and define to tell which concept a request means, and give the concept's key "
    "when you propose. To write a journey (a scenario across the system's surfaces), read "
    "journey_contract and follow the conjecture-author-journey skill; validate_journey checks a draft. To run the project's own tests and explain what they show, follow the conjecture-test-and-eval skill: runnable_checks, request_test_run, get_test_run. Operations that write (propose, note_gap, observe_surface, "
    "observe_capability, file_scan_results, propose_journey) record a proposal, an observation or scan evidence; "
    "none of them changes the registry, a verdict or a project file. A person accepts or rejects it in the Conjecture console. Never copy a "
    "repository's agent-instruction files into a proposal; cite their paths."
)


def _tools() -> list[dict[str, Any]]:
    out = []
    for name, op in agent_api.OPERATIONS.items():
        out.append({"name": name, "description": agent_api.description(name),
                    "inputSchema": {"type": "object", "properties": op["params"], "required": op["required"]},
                    "annotations": {"readOnlyHint": name not in agent_api.WRITE_OPERATIONS}})
    return out


def handle(msg: dict[str, Any], door: str = "mcp") -> Optional[dict[str, Any]]:
    """One JSON-RPC message in, one response out (None for a notification). ``door`` names who sent
    it in the operation log: an agent over stdio (``mcp``), or a person trying it in the console."""
    mid, method = msg.get("id"), msg.get("method")
    if mid is None:
        return None
    if method == "initialize":
        from conjecture_behaviour_runner import __version__
        res: Any = {"protocolVersion": (msg.get("params") or {}).get("protocolVersion") or PROTOCOL,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "conjecture", "version": __version__},
                    "instructions": INSTRUCTIONS}
    elif method == "ping":
        res = {}
    elif method == "tools/list":
        res = {"tools": _tools()}
    elif method == "tools/call":
        p = msg.get("params") or {}
        try:
            out = agent_api.call(str(p.get("name")), p.get("arguments") or {}, door=door)
            err = out.get("ok") is False
        except Exception as e:  # noqa: BLE001 — a tool error is reported, the server keeps serving
            out, err = {"ok": False, "error": f"{type(e).__name__}: {e}"}, True
        res = {"content": [{"type": "text", "text": json.dumps(out, default=str, indent=1)}],
               "structuredContent": out, "isError": err}
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": res}


CONSOLE_METHODS = ("initialize", "tools/list", "tools/call")


def console_exchange(method: str, params: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """The MCP inspector in the console: send one JSON-RPC message through the same handler an agent
    reaches over stdio, and return the request and the response exactly as exchanged. Only read-only
    tools are called from here; a tool that writes (propose) is an agent's act, not the console's."""
    if method not in CONSOLE_METHODS:
        return {"ok": False, "error": f"the console sends only {', '.join(CONSOLE_METHODS)}"}
    if method == "tools/call":
        name = str((params or {}).get("name") or "")
        tool = next((t for t in _tools() if t["name"] == name), None)
        if tool is None:
            return {"ok": False, "error": f"no tool {name!r}"}
        if not tool["annotations"]["readOnlyHint"]:
            return {"ok": False, "error": f"{name} writes; call it from an agent, where a person then reviews what it filed"}
    req = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
    return {"ok": True, "request": req, "response": handle(req, door="console")}


def serve(stdin=None, stdout=None) -> int:
    stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            resp: Optional[dict[str, Any]] = {"jsonrpc": "2.0", "id": None,
                                              "error": {"code": -32700, "message": "parse error"}}
        else:
            resp = handle(msg) if isinstance(msg, dict) else None
        if resp is not None:
            stdout.write(json.dumps(resp, default=str) + "\n")
            stdout.flush()
    return 0
