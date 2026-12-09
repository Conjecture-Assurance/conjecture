"""The project file's keys are one table: the schema an agent reads, and the keys the loader accepts.

A newcomer, or their coding agent, learns the file from ``project_file_schema``. Every shape it shows
must load clean, and a key or capability outside the table or taxonomy must be reported rather than
quietly do nothing."""
from __future__ import annotations

import subprocess
from pathlib import Path

from conjecture_behaviour_runner.registry import PROJECT_FILE_KEYS, load_project


def _repo(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    for d in ("vendor", "app/api", "assurance/skills", "journeys"):
        (tmp_path / d).mkdir(parents=True, exist_ok=True)
    files = {
        "AGENTS.md": "# How we build\n",
        # The documents the engineering_context example names.
        "assurance/constitution.yaml": "rules: []\n",
        "docs/principles.md": "Every write names its tenant.\n",
        "assurance/failure-modes.yaml": ("entries:\n  - {id: refund_without_approval, failure_mode: Refund issued without approval,\n"
                                         "     primary_domain: governance, failure_family: Authority bypass}\n"),
        "assurance/families.yaml": "families: []\n",
        "assurance/programs.yaml": "programs:\n  - {id: approvals, name: Approvals}\n",
        "assurance/release.yaml": "gates: {}\n",
        "tests/test_store.py": "def test_x():\n    pass\n",
    }
    for rel, text in files.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(text, encoding="utf-8")
    from conjecture_behaviour_runner import stack
    stack.write(tmp_path / "assurance/stack.cdx.json", stack.scan(tmp_path))
    return tmp_path


def test_every_shape_the_schema_shows_loads_clean(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    shapes = {k: v["shape"] for k, v in PROJECT_FILE_KEYS.items() if k != "foundation"}
    (root / "conjecture.yaml").write_text("".join(f"{k}: {v}\n" for k, v in shapes.items()), encoding="utf-8")
    assert load_project(root / "conjecture.yaml").problems == []


def test_a_key_outside_the_table_is_reported(tmp_path: Path) -> None:
    (tmp_path / "conjecture.yaml").write_text("project: demo\nsystem: Demo\nrisk_registry: [agentic_ai]\n")
    probs = load_project(tmp_path / "conjecture.yaml").problems
    assert any("'risk_registry' is not a project-file key" in p for p in probs), probs


def test_a_capability_outside_the_taxonomy_is_reported(tmp_path: Path) -> None:
    (tmp_path / "conjecture.yaml").write_text(
        "project: demo\nsystem: Demo\nprofile:\n  capabilities: {persistent_state: true, persistent_task_state: maybe}\n")
    probs = load_project(tmp_path / "conjecture.yaml").problems
    assert any("'persistent_state' is not a capability in the taxonomy" in p for p in probs), probs
    assert any("persistent_task_state: true or false" in p for p in probs), probs


def test_an_agent_reads_the_schema_and_the_registries_it_can_adopt() -> None:
    from conjecture_behaviour_runner.agent_api import call
    sch = call("project_file_schema", {})
    assert sch["ok"] and set(sch["keys"]) == set(PROJECT_FILE_KEYS)
    assert "list_system_types" in sch["capabilities"]
    regs = call("list_risk_registries", {})
    assert regs["ok"] and any(r["name"] == "agentic_ai" and r["risks"] > 0 for r in regs["items"])


def test_the_readme_example_uses_taxonomy_capabilities() -> None:
    import re
    import yaml
    from conjecture_behaviour_runner.registry import taxonomy
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    for block in re.findall(r"```yaml\n(.*?)```", readme, re.S):
        doc = yaml.safe_load(block)
        caps = ((doc or {}).get("profile") or {}).get("capabilities") if isinstance(doc, dict) else None
        for k in (caps or {}):
            assert k in taxonomy()["capabilities"], f"README declares {k!r}, which is not a taxonomy capability"


def test_every_capability_has_a_definition_to_decide_it_by() -> None:
    from conjecture_behaviour_runner.registry import taxonomy
    missing = [k for k, c in taxonomy()["capabilities"].items() if not str(c.get("definition") or "").strip()]
    assert missing == [], f"capabilities with no definition: {missing}"


def test_a_repository_inside_another_is_not_the_outer_repositorys_project(tmp_path, monkeypatch) -> None:
    from conjecture_behaviour_runner.agent_api import call
    from conjecture_behaviour_runner.registry import locate_project_file
    monkeypatch.delenv("CONJECTURE_PROJECT", raising=False)
    outer = tmp_path / "outer"
    (outer / ".git").mkdir(parents=True)
    (outer / "conjecture.yaml").write_text("project: outer\nsystem: Outer\n")
    inner = outer / "vendor" / "inner"
    (inner / ".git").mkdir(parents=True)
    (inner / "app").mkdir()
    assert locate_project_file(inner / "app") == (None, None)                     # stops at inner's root
    assert locate_project_file(outer / "vendor")[0] == outer / "conjecture.yaml"  # still found within outer
    monkeypatch.chdir(inner / "app")                                               # an agent in a subfolder
    out = call("propose", {"kind": "project_file", "payload": {"content": "project: inner\nsystem: Inner\n"}, "author": "agent"})
    from conjecture_behaviour_runner import proposal_store
    assert out["ok"] and proposal_store.get(inner, out["id"]) is not None     # filed under the inner repository
    assert proposal_store.items(outer) == []
    assert not (outer / ".conjecture").exists(), "the proposal must not land in the outer project's inbox"
