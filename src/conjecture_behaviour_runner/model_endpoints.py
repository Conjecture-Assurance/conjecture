"""Which model each of Conjecture's own agents uses: one resolver, provider-neutral, bring your own.

Conjecture ships no model and holds no credentials. A user points each agent at their own
OpenAI-compatible endpoint (a provider, a gateway, a local server). The endpoint is resolved per
agent, in this order, the first that is set winning:

1. the console's setting for that agent (Settings → Conjecture agents): base URL, model, timeout,
   and the NAME of the environment variable that holds the key — never the key itself;
2. the agent's own environment variables (``CONJECTURE_<AGENT>_LLM_*``);
3. the installation-wide ``CONJECTURE_LLM_*``;
4. ``OPENAI_*``.

A key is read from the environment at the moment of the call and never written anywhere, so a
secret is never stored in Conjecture's database or returned by its API (``resolve`` reports only
whether it is set).

Discovery reads its model through this resolver. Scenario invention and findings still read their
own variables (``candidate_author.invent_config``, ``findings_author``); moving them here is
recorded as follow-up work and needs no change to their behaviour.
"""
from __future__ import annotations

import json
import os
from typing import Any
from urllib.parse import urlparse

# The agents whose model is resolved here, and their environment prefix.
AGENTS: dict[str, str] = {"discovery": "CONJECTURE_DISCOVERY_LLM"}
_FIELDS = ("base_url", "model", "timeout_s", "api_key_env")
_LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1", "0.0.0.0", "host.docker.internal")


def _settings_file(create: bool = False):
    from .installation import home
    return home(create=create) / "model_endpoints.json"


def settings() -> dict[str, dict[str, Any]]:
    """The console's per-agent settings, as stored (never a key)."""
    f = _settings_file()
    try:
        data = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    except (OSError, ValueError):
        data = {}
    return {k: v for k, v in data.items() if k in AGENTS and isinstance(v, dict)}


def save(agent: str, values: dict[str, Any]) -> dict[str, Any]:
    """Store the console's setting for one agent; empty values fall back to the environment."""
    if agent not in AGENTS:
        return {"ok": False, "error": f"No agent {agent!r}; one of {', '.join(AGENTS)}."}
    row: dict[str, Any] = {}
    base = str(values.get("base_url") or "").strip().rstrip("/")
    if base:
        u = urlparse(base)
        if u.scheme not in ("http", "https") or not u.netloc:
            return {"ok": False, "error": "The endpoint is a URL such as https://api.example.com/v1."}
        row["base_url"] = base
    if str(values.get("model") or "").strip():
        row["model"] = str(values["model"]).strip()[:120]
    if values.get("timeout_s") not in (None, ""):
        try:
            t = float(values["timeout_s"])
        except (TypeError, ValueError):
            return {"ok": False, "error": "The timeout is a number of seconds."}
        if not 1 <= t <= 900:
            return {"ok": False, "error": "The timeout is between 1 and 900 seconds."}
        row["timeout_s"] = t
    env = str(values.get("api_key_env") or "").strip()
    if env:
        if not env.replace("_", "").isalnum() or not env[0].isalpha() or env.upper() != env:
            return {"ok": False, "error": "Name the environment variable that holds the key, e.g. MY_PROVIDER_KEY. The key itself is never stored."}
        row["api_key_env"] = env
    data = settings()
    data[agent] = row
    f = _settings_file(create=True)
    f.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return {"ok": True, "endpoint": resolve(agent)}


def _env(name: str) -> str:
    return (os.environ.get(name) or "").strip()


def _resolved(agent: str) -> dict[str, Any]:
    pre, own = AGENTS[agent], settings().get(agent) or {}
    chains = {
        "base_url": [("console", own.get("base_url")), (pre + "_BASE_URL", _env(pre + "_BASE_URL")),
                     ("CONJECTURE_LLM_BASE_URL", _env("CONJECTURE_LLM_BASE_URL")), ("OPENAI_BASE_URL", _env("OPENAI_BASE_URL"))],
        "model": [("console", own.get("model")), (pre + "_MODEL", _env(pre + "_MODEL")),
                  ("CONJECTURE_LLM_MODEL", _env("CONJECTURE_LLM_MODEL")), ("OPENAI_MODEL", _env("OPENAI_MODEL"))],
        "timeout_s": [("console", own.get("timeout_s")), (pre + "_TIMEOUT_S", _env(pre + "_TIMEOUT_S"))],
        "api_key_env": [("console", own.get("api_key_env")), (pre + "_API_KEY", pre + "_API_KEY" if _env(pre + "_API_KEY") else ""),
                        ("CONJECTURE_LLM_API_KEY", "CONJECTURE_LLM_API_KEY" if _env("CONJECTURE_LLM_API_KEY") else ""),
                        ("OPENAI_API_KEY", "OPENAI_API_KEY" if _env("OPENAI_API_KEY") else "")],
    }
    out: dict[str, Any] = {}
    for k, chain in chains.items():
        src, val = next(((s, v) for s, v in chain if v not in (None, "")), (None, None))
        out[k], out[k + "_from"] = val, src
    return out


def resolve(agent: str) -> dict[str, Any]:
    """What the agent would call, and where each value came from. Never the key: only whether the
    variable it is read from is set."""
    r = _resolved(agent)
    base = (r["base_url"] or "").rstrip("/") or None
    key_env = r["api_key_env"]
    host = urlparse(base).hostname if base else None
    return {"agent": agent, "base_url": base, "base_url_from": r["base_url_from"], "model": r["model"],
            "model_from": r["model_from"], "timeout_s": float(r["timeout_s"] or 120), "api_key_env": key_env,
            "api_key_set": bool(key_env and _env(key_env)), "host": host,
            "local": bool(host and host in _LOCAL_HOSTS),
            "configured": bool(base and r["model"] and key_env and _env(key_env))}


def complete(agent: str, prompt: str, *, system_prompt: str) -> str:
    """One chat completion through the agent's resolved endpoint (OpenAI-compatible)."""
    from .candidate_author.invent_config import InventConfig, env_llm_complete
    e = resolve(agent)
    if not e["configured"]:
        raise RuntimeError(f"No model is configured for the {agent} agent (Settings → Conjecture agents).")
    cfg = InventConfig(llm_base_url=e["base_url"], llm_model=e["model"], llm_api_key=_env(e["api_key_env"]),
                       llm_timeout_s=e["timeout_s"])
    return env_llm_complete(prompt, config=cfg, system_prompt=system_prompt)
