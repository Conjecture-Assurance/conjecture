"""An accepted link is written into a list however the file writes it: inline, or one ``- item`` per
line (with or without an anchor). Bot0's failure-mode registry writes every ``regressions`` list as a
block, most with an anchor that ``coverage.ratchets`` aliases, so a binding there was refused."""
import yaml

from conjecture_behaviour_runner.apply import _add_to_item

REG = """entries:
- id: owner_steal
  family: ownership
  regressions: &id001
  - regression_suite/test_steal.py
  neighbors:
  - pin_drop
  coverage:
    ratchets: *id001
- id: pin_drop
  regressions:
    - tests/test_pin.py
  family: ownership
"""


def _apply(tmp_path, key, field, items):
    f = tmp_path / "reg.yaml"
    f.write_text(REG)
    _, text, why = _add_to_item(f, key, field, items)
    return text, why


def test_an_item_is_appended_to_an_anchored_block_list_and_its_alias_reads_it(tmp_path):
    text, why = _apply(tmp_path, "owner_steal", "regressions", ["tests/test_new.py", "regression_suite/test_steal.py"])
    assert why is None
    e = yaml.safe_load(text)["entries"][0]
    assert e["regressions"] == ["regression_suite/test_steal.py", "tests/test_new.py"]
    assert e["coverage"]["ratchets"] == e["regressions"] and e["neighbors"] == ["pin_drop"]


def test_an_item_is_appended_to_an_indented_block_list(tmp_path):
    text, why = _apply(tmp_path, "pin_drop", "regressions", ["tests/test_pin_2.py"])
    assert why is None
    e = yaml.safe_load(text)["entries"][1]
    assert e["regressions"] == ["tests/test_pin.py", "tests/test_pin_2.py"] and e["family"] == "ownership"


def test_a_block_of_mappings_is_still_left_for_a_person(tmp_path):
    f = tmp_path / "reg.yaml"
    f.write_text("entries:\n- id: a\n  relations:\n  - {type: x, to: y}\n")
    _, text, why = _add_to_item(f, "a", "relations", ["z"])
    assert text is None and "edit it by hand" in why
