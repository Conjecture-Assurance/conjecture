"""Which model each of Conjecture's own agents uses: one resolver, provider-neutral, bring your own.

Conjecture ships no model and holds no credentials. A user points each agent at their own
OpenAI-compatible endpoint (a provider, a gateway, a local server). The endpoint is resolved per
agent, in this order, the first that is set winning:

1. the console's setting for that agent (Settings → Conjecture agents): base URL, model, timeout,
   and the NAME of the environment variable that holds the key — never the key itself;
2. the agent's own environment variables (``CONJECTURE_<AGENT>_LLM_*``);
3. for an agent that falls back to another (findings → the scenario inventor), that agent's console
   setting and variables;
4. the installation-wide ``CONJECTURE_LLM_*``;
5. ``OPENAI_*``;
6. for the scenario inventor and findings only, the public OpenAI endpoint and ``gpt-4o`` when a key
   is set and nothing names an endpoint or model (a single ``OPENAI_API_KEY`` is enough for them, as
   it always was). Discovery has no such default: it sends code excerpts, so its endpoint is named.

A key is read from the environment at the moment of the call and never written anywhere, so a
secret is never stored in Conjecture's database or returned by its API (``resolve`` reports only
whether it is set).

Every agent reads its model through this resolver: discovery, scenario invention
(``candidate_author.invent_config``) and findings (``findings_author``).
"""
from __future__ import annotations

import json
import os
from typing import Any
from urllib.parse import urlparse

# The agents whose model is resolved here, and their environment prefix.
AGENTS: dict[str, str] = {"discovery": "CONJECTURE_DISCOVERY_LLM", "invent": "CONJECTURE_INVENT_LLM",
                          "findings": "CONJECTURE_FINDINGS_LLM"}
# An agent whose own setting is empty uses another's before the installation-wide values.
FALLS_BACK_TO: dict[str, str] = {"findings": "invent"}
# Used only when a key is set and nothing names the endpoint or model (see the module docstring).
_KEY_ONLY_DEFAULT: dict[str, tuple[str, str]] = {"invent": ("https://api.openai.com/v1", "gpt-4o"),
                                                 "findings": ("https://api.openai.com/v1", "gpt-4o")}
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


def _own_chain(agent: str, field: str) -> list[tuple[str, Any]]:
    pre, own = AGENTS[agent], settings().get(agent) or {}
    console = ("console", own.get(field))
    if field == "api_key_env":
        return [console, (pre + "_API_KEY", pre + "_API_KEY" if _env(pre + "_API_KEY") else "")]
    suffix = {"base_url": "_BASE_URL", "model": "_MODEL", "timeout_s": "_TIMEOUT_S"}[field]
    return [console, (pre + suffix, _env(pre + suffix))]


def _resolved(agent: str) -> dict[str, Any]:
    shared = {
        "base_url": [("CONJECTURE_LLM_BASE_URL", _env("CONJECTURE_LLM_BASE_URL")), ("OPENAI_BASE_URL", _env("OPENAI_BASE_URL"))],
        "model": [("CONJECTURE_LLM_MODEL", _env("CONJECTURE_LLM_MODEL")), ("OPENAI_MODEL", _env("OPENAI_MODEL"))],
        "timeout_s": [],
        "api_key_env": [("CONJECTURE_LLM_API_KEY", "CONJECTURE_LLM_API_KEY" if _env("CONJECTURE_LLM_API_KEY") else ""),
                        ("OPENAI_API_KEY", "OPENAI_API_KEY" if _env("OPENAI_API_KEY") else "")],
    }
    out: dict[str, Any] = {}
    for k in shared:
        chain = _own_chain(agent, k)
        if agent in FALLS_BACK_TO:
            other = FALLS_BACK_TO[agent]
            chain += [(f"{other}: {src}", v) for src, v in _own_chain(other, k)]
        chain += shared[k]
        src, val = next(((s, v) for s, v in chain if v not in (None, "")), (None, None))
        out[k], out[k + "_from"] = val, src
    default = _KEY_ONLY_DEFAULT.get(agent)
    if default and out["api_key_env"] and _env(out["api_key_env"]):
        for k, v in zip(("base_url", "model"), default):
            if not out[k]:
                out[k], out[k + "_from"] = v, "default (a key alone)"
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


def complete(agent: str, prompt: str, *, system_prompt: str | None = None) -> str:
    """One chat completion through the agent's resolved endpoint (OpenAI-compatible)."""
    from .candidate_author.invent_config import InventConfig, env_llm_complete
    e = resolve(agent)
    if not e["configured"]:
        raise RuntimeError(f"No model is configured for the {agent} agent (Settings → Conjecture agents).")
    cfg = InventConfig(llm_base_url=e["base_url"], llm_model=e["model"], llm_api_key=_env(e["api_key_env"]),
                       llm_timeout_s=e["timeout_s"])
    return env_llm_complete(prompt, config=cfg, system_prompt=system_prompt)
