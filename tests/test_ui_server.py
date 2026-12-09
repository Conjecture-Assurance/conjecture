"""Local UI server — candidate Scenarios API (stdlib HTTP)."""
from __future__ import annotations

import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from conjecture_behaviour_runner.ui_server import _make_handler


def test_the_retired_demo_page_is_not_served() -> None:
    """The mini-app demo left the console; the planted-bug proof lives on the CLI
    (`conjecture path-faithful --prove-bugs`, test_cli)."""
    import urllib.error
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(sign_in=False))
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        for method, path in (("GET", "/api/story"), ("POST", "/api/prove-bugs"), ("POST", "/api/run-healthy")):
            req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", method=method, data=b"{}" if method == "POST" else None)
            try:
                urllib.request.urlopen(req)
                raise AssertionError(f"{path} is still served")
            except urllib.error.HTTPError as e:
                assert e.code == 404, (path, e.code)
    finally:
        httpd.shutdown()


def test_ui_candidates_api(tmp_path: Path, monkeypatch) -> None:
    """Candidate Scenario list/detail when CONJECTURE_CANDIDATES_DIR is set."""
    # Minimal manifest + one Scenario YAML
    (tmp_path / "manifest.json").write_text(
        json.dumps(
            {
                "role": "Scenario precursor to Script",
                "scenarios": [
                    {
                        "scenario_id": "demo_candidate",
                        "path_id": "scx.demo",
                        "seal_status": "open",
                        "priority": "high",
                        "source": "residual_heuristic",
                        "file": "demo_candidate.yaml",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "demo_candidate.yaml").write_text(
        "scenario_id: demo_candidate\n"
        "scenario_class: candidate_soak_precursor\n"
        "goal_state: [owner_holds]\n"
        "execution_profiles:\n"
        "  - id: ci\n"
        "    device: desktop\n"
        "    network: low_latency\n"
        "steps:\n"
        "  - id: t0\n"
        "    actor: user\n"
        "    control_point: chat_input\n"
        "    maneuver: continue_mid_flight\n"
        "    payload:\n"
        "      user_text: continue\n"
        "      pin: {task_intent: continue}\n"
        "    wait:\n"
        "      type: stream_wait\n"
        "      settle_condition: agent_turn_complete\n"
        "      timeout_ms: 1000\n"
        "terminal_states:\n"
        "  expected: [continue_owned]\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("CONJECTURE_CANDIDATES_DIR", str(tmp_path))

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(sign_in=False))
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/api/candidates?seal=open"
        ) as resp:
            listing = json.load(resp)
        assert listing.get("ok") is True
        assert listing.get("count") == 1
        assert listing["scenarios"][0]["scenario_id"] == "demo_candidate"

        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/api/candidates/demo_candidate"
        ) as resp:
            detail = json.load(resp)
        assert detail.get("ok") is True
        assert "user_text" in (detail.get("yaml") or "")
        assert detail.get("scenario", {}).get("scenario_id") == "demo_candidate"

        # Batch run (geometry) — all filtered → report card
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/candidates/run-batch",
            data=json.dumps(
                {
                    "selection": "all",
                    "adapter": "geometry",
                    "filters": {"q": "demo"},
                    "max_scenarios": 5,
                }
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req) as resp:
            report = json.load(resp)
        assert report.get("ok") is True
        assert report.get("adapter") == "geometry"
        assert (report.get("summary") or {}).get("total") >= 1
        assert (report.get("results") or [])[0].get("scenario_id") == "demo_candidate"

        # Selected list
        req2 = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/candidates/run-batch",
            data=json.dumps(
                {
                    "selection": "ids",
                    "ids": ["demo_candidate"],
                    "adapter": "geometry",
                }
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req2) as resp:
            report2 = json.load(resp)
        assert report2.get("summary", {}).get("total") == 1

        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/api/host-runner"
        ) as resp:
            host = json.load(resp)
        assert host.get("ok") is True
        assert "available" in host
    finally:
        httpd.shutdown()
        monkeypatch.delenv("CONJECTURE_CANDIDATES_DIR", raising=False)
