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
    "Conjecture is an engineering-assurance registry for agentic systems: failure modes, the "
    "project's engineering constitution, and the checks that prove them. Use survey and project "
    "to learn the repository, search_failure_modes / get_failure_mode / list_rules to find what "
    "applies, and propose to suggest a change. You propose; a person approves in the Conjecture "
    "console. Never copy a repository's agent-instruction files into a proposal — cite their paths."
)


def _tools() -> list[dict[str, Any]]:
    out = []
    for name, op in agent_api.OPERATIONS.items():
        out.append({"name": name, "description": agent_api.description(name),
                    "inputSchema": {"type": "object", "properties": op["params"], "required": op["required"]},
                    "annotations": {"readOnlyHint": name != "propose"}})
    return out


def handle(msg: dict[str, Any]) -> Optional[dict[str, Any]]:
    """One JSON-RPC message in, one response out (None for a notification)."""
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
            out = agent_api.call(str(p.get("name")), p.get("arguments") or {}, door="mcp")
            err = out.get("ok") is False
        except Exception as e:  # noqa: BLE001 — a tool error is reported, the server keeps serving
            out, err = {"ok": False, "error": f"{type(e).__name__}: {e}"}, True
        res = {"content": [{"type": "text", "text": json.dumps(out, default=str, indent=1)}],
               "structuredContent": out, "isError": err}
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": res}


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
