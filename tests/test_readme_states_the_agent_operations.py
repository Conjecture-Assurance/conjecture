"""The README's count of agent operations is the count the doors serve, so it cannot drift again
(it said 23 while there were 35)."""
from pathlib import Path

from conjecture_behaviour_runner.agent_api import OPERATIONS, WRITE_OPERATIONS


def test_readme_counts_the_operations_and_names_every_write():
    text = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    assert f"There are {len(OPERATIONS)} operations" in text
    assert f"{len(WRITE_OPERATIONS)} write" in text.replace("Eight write", "8 write")
    for op in WRITE_OPERATIONS:
        assert f"`{op}`" in text, op
