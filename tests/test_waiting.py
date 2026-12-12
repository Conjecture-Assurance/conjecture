"""What waits for a person is announced where they are, and is a campaign's step only where it
changes that campaign (waiting.py)."""
from __future__ import annotations

import shutil
from pathlib import Path

from conjecture_behaviour_runner import agent_api, alignment, waiting
from conjecture_behaviour_runner.registry import load_project

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "gate"


def test_only_a_proposal_that_changes_the_plan_is_a_campaigns_step(tmp_path: Path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    shutil.copytree(EXAMPLE, repo)
    monkeypatch.chdir(repo)
    pf = str(repo / "conjecture.yaml")
    rule = agent_api.call("propose", {"kind": "rule", "payload": {"id": "every_run_states_its_budget", "principle": "Every run states its budget."},
                                      "rationale": "the team states it", "evidence": ["rules.yaml"], "project": pf})
    assert rule.get("ok"), rule
    target = next(iter(alignment._obligations(load_project(Path(pf)))))
    al = agent_api.call("propose", {"kind": "alignment", "payload": {"relation": "no_counterpart", "target": target},
                                    "rationale": "assessed; no rule restates it", "evidence": ["rules.yaml"], "project": pf})
    assert al.get("ok"), al
    bearing = waiting.bearing_on(pf, set())
    assert [b["kind"] for b in bearing] == ["rule"], "an alignment proposal waits in Review without being a campaign step"
    w = waiting.for_person(pf, None, "ana", ["reviewer"])
    assert w["review"]["count"] == 2 and w["review"]["yours"] and w["for_you"] == 2
    assert waiting.for_person(pf, None, "bo", [])["for_you"] == 0
