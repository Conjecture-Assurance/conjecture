"""Incident → pattern library: playbook + portable seed scripts load."""
from __future__ import annotations

import unittest
from pathlib import Path

from conjecture_behaviour_runner import LlmMode, load_script_json, run_script
from conjecture_behaviour_runner.path_faithful import MiniAppAdapter, MiniChatApp

ROOT = Path(__file__).resolve().parents[1]
INCIDENTS = ROOT / "incidents"
PATTERNS = INCIDENTS / "patterns"


class IncidentLibraryTests(unittest.TestCase):
    def test_playbook_and_catalog_exist(self) -> None:
        self.assertTrue((INCIDENTS / "README.md").is_file())
        self.assertTrue((INCIDENTS / "CATALOG.md").is_file())
        self.assertTrue((INCIDENTS / "_template" / "script.json").is_file())
        self.assertTrue((INCIDENTS / "_template" / "INCIDENT.md").is_file())
        readme = (INCIDENTS / "README.md").read_text(encoding="utf-8")
        self.assertIn("Conjecture-type", readme)
        self.assertIn("Scenario", readme)
        self.assertIn("script.json", readme)
        self.assertIn("CATALOG", readme)

    def test_owner_steal_seed_passes_on_healthy_app(self) -> None:
        path = PATTERNS / "owner_steal_mid_continue" / "script.json"
        self.assertTrue(path.is_file(), path)
        script = load_script_json(str(path))
        result = run_script(
            script,
            adapter=MiniAppAdapter(MiniChatApp()),
            llm_mode=LlmMode.STUB,
        )
        self.assertTrue(result.passed, result.failures)

    def test_owner_steal_seed_fails_on_planted_bug(self) -> None:
        path = PATTERNS / "owner_steal_mid_continue" / "script.json"
        script = load_script_json(str(path))
        result = run_script(
            script,
            adapter=MiniAppAdapter(MiniChatApp(bug="owner_steal")),
            llm_mode=LlmMode.STUB,
        )
        self.assertFalse(result.passed)
        self.assertTrue(any("exclusive_owner" in f for f in result.failures))

    def test_catalog_lists_seed_slug(self) -> None:
        catalog = (INCIDENTS / "CATALOG.md").read_text(encoding="utf-8")
        self.assertIn("owner_steal_mid_continue", catalog)


if __name__ == "__main__":
    unittest.main()
