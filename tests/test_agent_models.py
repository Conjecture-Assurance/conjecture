"""Every Conjecture agent's model comes from one resolver: the console's setting first, then the
agent's own variables, then (findings) the scenario inventor's, then the installation-wide ones."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from conjecture_behaviour_runner import conjecture_agents, findings_author, model_endpoints
from conjecture_behaviour_runner.candidate_author import invent_config

_VARS = [f"{p}_{s}" for p in ("CONJECTURE_INVENT_LLM", "CONJECTURE_FINDINGS_LLM", "CONJECTURE_DISCOVERY_LLM", "CONJECTURE_LLM")
         for s in ("BASE_URL", "MODEL", "API_KEY", "TIMEOUT_S")] + ["OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_MODEL"]


@pytest.fixture(autouse=True)
def clean(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CONJECTURE_HOME", str(tmp_path))
    for v in _VARS:
        monkeypatch.delenv(v, raising=False)


def test_the_console_setting_decides_the_inventors_model(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CONJECTURE_INVENT_LLM_MODEL", "from-env")
    monkeypatch.setenv("MY_KEY", "sk-secret")
    assert model_endpoints.save("invent", {"base_url": "https://models.example.com/v1", "model": "from-console",
                                           "api_key_env": "MY_KEY"})["ok"]
    cfg = invent_config.load_invent_config()
    assert (cfg.llm_base_url, cfg.llm_model, cfg.llm_api_key) == ("https://models.example.com/v1", "from-console", "sk-secret")
    listed = {a["key"]: a["model"] for a in conjecture_agents.listing()["agents"]}
    assert listed["invent"]["editable"] and listed["invent"]["model"] == "from-console"
    assert "sk-secret" not in json.dumps(listed)


def test_a_key_alone_still_reaches_the_public_endpoint_for_the_inventor_but_not_discovery(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-x")
    cfg = invent_config.load_invent_config()
    assert (cfg.llm_base_url, cfg.llm_model) == ("https://api.openai.com/v1", "gpt-4o")
    assert not model_endpoints.resolve("discovery")["configured"]


def test_findings_falls_back_to_the_inventor_and_calls_with_its_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CONJECTURE_INVENT_LLM_API_KEY", "sk-i")
    model_endpoints.save("invent", {"base_url": "https://inv.example.com/v1", "model": "inv-m"})
    e = model_endpoints.resolve("findings")
    assert e["configured"] and e["model"] == "inv-m" and e["model_from"] == "invent: console"
    assert findings_author._findings_llm_configured()
    seen = {}

    def fake(prompt, *, config=None, system_prompt=None):  # the call that once passed cfg= and failed
        seen.update(model=config.llm_model, key=config.llm_api_key)
        return "{}"

    monkeypatch.setattr(invent_config, "env_llm_complete", fake)
    assert findings_author._env_llm_complete("p") == "{}"
    assert seen == {"model": "inv-m", "key": "sk-i"}
