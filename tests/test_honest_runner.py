"""The runner's results are honest, and they bind a release gate.

0.1.7's runner could pass on things nobody established: a stub turn with no decision got an
invented "continue"; a freeze recorded for one script replayed into another; a script file that did
not load was dropped without a word; nothing capped a run's time; and its JUnit named no file and
no time, so a release gate could never bind it (two of the first adopter's failure modes were
verified only by runner scripts and could never be better than "missing"). Each of these replaced a
silent pass; this file holds every one.
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest

from conjecture_behaviour_runner import cli, gate
from conjecture_behaviour_runner.budget import RunBudget
from conjecture_behaviour_runner.cognition import (
    CognitionDecision,
    FreezeCognitionProvider,
    FreezeStore,
    RecordCognitionProvider,
)
from conjecture_behaviour_runner.harness import run_script
from conjecture_behaviour_runner.path_faithful import MiniAppAdapter, MiniChatApp, sole_continue_script
from conjecture_behaviour_runner.pins import CognitionPin
from conjecture_behaviour_runner.protocol import NullControlPlaneAdapter
from conjecture_behaviour_runner.script import ConjectureScript, DialogueTurn, InvariantSpec

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "gate"
SHA = "c" * 40


@pytest.fixture
def project(tmp_path, monkeypatch):
    dest = tmp_path / "gate"
    shutil.copytree(EXAMPLE, dest)
    monkeypatch.chdir(dest)
    return dest


def _run(project: Path, *extra: str) -> tuple[int, Path]:
    out = project / "out" / "conjecture.xml"
    out.parent.mkdir(exist_ok=True)
    code = cli.main(["run", "scripts/", "--adapter", "path-faithful", "--junit", str(out), *extra])
    return code, out


def _judge(project: Path, evidence: Path) -> dict:
    return gate.evaluate("merge", evidence=[str(evidence)], commit=SHA, project=str(project / "conjecture.yaml"))


# ── the runner's result binds the gate ────────────────────────────────────────────────────────


def test_a_passing_run_meets_the_gate(project):
    code, junit = _run(project)
    assert code == 0
    xml = junit.read_text()
    assert 'file="scripts/sole_continue.json"' in xml and "timestamp=" in xml
    result = _judge(project, junit)
    assert (result["decision"], result["exit_code"]) == ("MET", 0)


def test_the_readme_command_runs_in_a_fresh_checkout(project):
    """The example's README names ``--junit out/conjecture.xml``, and a fresh checkout has no
    ``out/``. A standalone install raised FileNotFoundError there (found installing the package
    with nothing but its own dependencies); the fixture above had always created the directory."""
    assert not (project / "out").exists()
    code = cli.main(["run", "scripts/", "--adapter", "path-faithful", "--junit", "out/conjecture.xml"])
    assert code == 0 and (project / "out" / "conjecture.xml").is_file()


def test_a_planted_fault_does_not_meet_the_gate(project):
    code, junit = _run(project, "--bug", "owner_steal")
    assert code == 1
    result = _judge(project, junit)
    assert (result["decision"], result["exit_code"]) == ("NOT_MET", 1)


def test_a_report_that_states_no_time_is_insufficient(project):
    _, junit = _run(project)
    junit.write_text(re.sub(r' timestamp="[^"]*"', "", junit.read_text()))
    result = _judge(project, junit)
    assert (result["decision"], result["exit_code"]) == ("INSUFFICIENT", 3)
    rule = next(s for s in result["subjects"] if s["key"] == "continue_keeps_its_owner")
    assert rule["requirements"][0]["status"] == "stale"   # it bound (the file is named), and states no time


# ── environment: where each decision came from ────────────────────────────────────────────────


def test_local_mode_with_pins_on_every_turn_reports_stub():
    r = run_script(sole_continue_script(), adapter=MiniAppAdapter(MiniChatApp()), llm_mode="local")
    assert r.passed and r.environment == "stub"
    assert {t["environment"] for t in r.turn_results} == {"stub"}


def _one_turn(script_id: str = "s", text: str = "hi", **turn) -> ConjectureScript:
    return ConjectureScript(script_id=script_id, description="d", conversation_id="c",
                            turns=[DialogueTurn(user_text=text, invariants=[InvariantSpec(kind="always_true")], **turn)])


def test_a_stub_turn_with_no_pin_gets_no_invented_decision():
    r = run_script(_one_turn(), adapter=NullControlPlaneAdapter())
    cog = r.turn_results[0]["cognition"]
    assert cog["pin"] is None and cog["source"] == "none"     # 0.1.7 invented task_intent=continue here
    assert r.environment == "stub"                             # undeclared: never over-stated


def test_an_adapter_may_declare_how_its_system_decides():
    class LiveApp(NullControlPlaneAdapter):
        cognition_environment = "live_cognition"

    class Wrong(NullControlPlaneAdapter):
        cognition_environment = "very_live"

    assert run_script(_one_turn(), adapter=LiveApp()).environment == "live_cognition"
    # A pin written into the check is the check's decision, whatever the adapter says.
    pinned = _one_turn(pin=CognitionPin(task_intent="continue"))
    assert run_script(pinned, adapter=LiveApp()).environment == "stub"
    bad = run_script(_one_turn(), adapter=Wrong())
    assert not bad.passed and "cognition_environment" in bad.failures[0]


def test_recording_keeps_where_a_decision_came_from(tmp_path):
    class HostModel:  # a host provider: any source other than stub or freeze is a live model
        def resolve(self, turn, *, state, script_id="", turn_index=0):
            return CognitionDecision(pin=CognitionPin(task_intent="continue"), source="host")

    store = FreezeStore(tmp_path)
    script = _one_turn("rec", freeze_key="k")
    recorded = run_script(script, adapter=NullControlPlaneAdapter(),
                          cognition=RecordCognitionProvider(store, base=HostModel()))
    assert recorded.environment == "live_cognition"
    replayed = run_script(script, adapter=NullControlPlaneAdapter(), cognition=FreezeCognitionProvider(store))
    assert replayed.environment == "pinned_cognition"


def test_a_run_is_as_real_as_its_least_real_turn(tmp_path):
    store = FreezeStore(tmp_path)
    rec = RecordCognitionProvider(store)
    rec.record(CognitionDecision(pin=CognitionPin(task_intent="continue"), source="host", freeze_key="model"),
               script_id="mix", turn_index=0, user_text="one")
    rec.record(CognitionDecision(pin=CognitionPin(task_intent="continue"), source="stub", environment="stub",
                                 freeze_key="written"), script_id="mix", turn_index=1, user_text="two")
    mixed = ConjectureScript(script_id="mix", description="d", conversation_id="c", turns=[
        DialogueTurn(user_text="one", freeze_key="model", invariants=[InvariantSpec(kind="always_true")]),
        DialogueTurn(user_text="two", freeze_key="written", invariants=[InvariantSpec(kind="always_true")])])
    r = run_script(mixed, adapter=NullControlPlaneAdapter(), cognition=FreezeCognitionProvider(store))
    assert [t["environment"] for t in r.turn_results] == ["pinned_cognition", "stub"]
    assert r.environment == "stub"


# ── freezes: a decision replayed only onto the turn it was made for ───────────────────────────


def test_a_freeze_recorded_for_another_script_or_other_text_is_refused(tmp_path):
    store = FreezeStore(tmp_path)
    rec = RecordCognitionProvider(store)
    original = _one_turn("first", pin=CognitionPin(task_intent="continue"), freeze_key="k")
    assert run_script(original, adapter=NullControlPlaneAdapter(), cognition=rec).passed
    replay = FreezeCognitionProvider(store)
    assert run_script(_one_turn("first", freeze_key="k"), adapter=NullControlPlaneAdapter(), cognition=replay).passed
    foreign = run_script(_one_turn("second", freeze_key="k"), adapter=NullControlPlaneAdapter(), cognition=replay)
    assert not foreign.passed and "recorded for script 'first'" in foreign.failures[0]
    edited = run_script(_one_turn("first", text="hello there", freeze_key="k"),
                        adapter=NullControlPlaneAdapter(), cognition=replay)
    assert not edited.passed and "different turn text" in edited.failures[0]


# ── budget ─────────────────────────────────────────────────────────────────────────────────────


def test_a_run_over_its_budget_stops_with_the_reason():
    calls = {"n": 0}
    over = RunBudget(model_calls=lambda: calls["n"], max_model_calls=0)
    calls["n"] = 1
    r = run_script(sole_continue_script(), adapter=MiniAppAdapter(MiniChatApp()), budget=over)
    assert not r.passed and "budget" in r.failures[0] and "model-call budget exceeded" in r.failures[0]
    blind = RunBudget(model_calls=None, max_model_calls=0)
    r = run_script(sole_continue_script(), adapter=MiniAppAdapter(MiniChatApp()), budget=blind)
    assert not r.passed and "unmeasurable" in r.failures[0]


# ── files that did not load are reported, never dropped ───────────────────────────────────────


def test_a_script_that_does_not_load_fails_the_run_and_shows_in_the_report(project, capsys):
    (project / "scripts" / "broken.json").write_text('{"script_id": "broken", "turns": "not a list"}')
    (project / "scripts" / "notes.json").write_text('{"about": "a report, not a script"}')
    code, junit = _run(project)
    err = capsys.readouterr().err
    assert code == 1
    assert "broken.json" in err and "1 other file(s)" in err
    xml = junit.read_text()
    assert 'file="scripts/broken.json"' in xml and "<error" in xml
    assert _judge(project, junit)["decision"] == "MET"   # the broken file guards nothing here…
    rules = project / "rules.yaml"
    rules.write_text(rules.read_text().replace("[scripts/sole_continue.json]", "[scripts/broken.json]", 1))
    assert _judge(project, junit)["decision"] == "NOT_MET"   # …and refutes a rule that names it
