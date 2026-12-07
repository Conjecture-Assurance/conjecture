"""Settings say where each value comes from: environment, project file or default; secrets masked."""
from conjecture_behaviour_runner import console_admin


def _row(label):
    return next(r for r in console_admin.value_sources() if r["setting"] == label)


def test_an_environment_value_names_its_variable(monkeypatch):
    monkeypatch.setenv("CONJECTURE_HOST_TIMEOUT_S", "30")
    assert _row("Request timeout (s)") == {"setting": "Request timeout (s)", "source": "environment",
                                           "from": "CONJECTURE_HOST_TIMEOUT_S", "value": "30"}


def test_a_fallback_variable_is_named_when_it_is_the_one_set(monkeypatch):
    monkeypatch.delenv("CONJECTURE_INVENT_LLM_MODEL", raising=False)
    monkeypatch.setenv("OPENAI_MODEL", "m1")
    assert _row("Proposal model")["from"] == "OPENAI_MODEL"


def test_a_secret_is_never_returned(monkeypatch):
    monkeypatch.setenv("CONJECTURE_HOST_PASSWORD", "hunter2-secret")
    r = _row("Test account password")
    assert r["value"] == "set" and "hunter2" not in str(r)


def test_the_project_file_and_the_default(monkeypatch):
    monkeypatch.delenv("CONJECTURE_HOST_RUNNER", raising=False)
    monkeypatch.setattr(console_admin, "_project_driver", lambda: "my_host.driver")
    assert _row("Driver")["source"] == "project file"
    monkeypatch.setattr(console_admin, "_project_driver", lambda: "")
    monkeypatch.delenv("CONJECTURE_FINDINGS_REVIEWER", raising=False)
    assert _row("Driver")["source"] == "default"
    assert _row("Findings reviewer") == {"setting": "Findings reviewer", "source": "default",
                                         "from": "CONJECTURE_FINDINGS_REVIEWER", "value": "session"}


def test_the_test_account_can_live_in_the_project_file(monkeypatch, tmp_path):
    """The email is the project's, not the machine's: conjecture.yaml host.email, read by the
    console and by host_env alike; the environment still wins when set."""
    from conjecture_behaviour_runner import host_adapter, host_env
    f = tmp_path / "conjecture.yaml"
    f.write_text("project: p\nsystem: s\nhost:\n  email: tester@example.com\n", encoding="utf-8")
    monkeypatch.setattr(host_adapter, "_project_file", lambda: f)
    monkeypatch.delenv("CONJECTURE_HOST_EMAIL", raising=False)
    assert host_env.host_email() == "tester@example.com"
    assert _row("Test account email") == {"setting": "Test account email", "source": "project file",
                                          "from": "conjecture.yaml (host.email)", "value": "tester@example.com"}
    monkeypatch.setenv("CONJECTURE_HOST_EMAIL", "env@example.com")
    assert host_env.host_email() == "env@example.com"
