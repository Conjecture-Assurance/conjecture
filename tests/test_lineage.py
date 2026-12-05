"""Nothing published is lost without a record.

Conjecture 0.1.7 (2026-11-12) was a behaviour runner with a Quality Console. The project has since
become an assurance platform, and some of what 0.1.7 published has moved, been superseded or been
withdrawn. `docs/history/lineage.yaml` lists every path 0.1.7 published and says where it is now.
This file holds the record to the tree: a published path that disappears without its row changing,
a successor that does not exist, or a planned move that names no step, fails here.

That the record lists *every* published path is checked against the source history by the
adopting project's own test, which can read the commit the release was published from.
"""
from __future__ import annotations

from pathlib import Path

import yaml

PKG_ROOT = Path(__file__).resolve().parents[1]
LINEAGE = PKG_ROOT / "docs" / "history" / "lineage.yaml"
STATUSES = {"present", "superseded", "withdrawn"}


def _lineage() -> dict:
    return yaml.safe_load(LINEAGE.read_text(encoding="utf-8"))


def test_every_row_has_a_known_status_and_no_path_is_listed_twice():
    rows = _lineage()["paths"]
    paths = [r["path"] for r in rows]
    assert len(paths) == len(set(paths)), "a path is listed twice"
    bad = [r["path"] for r in rows if r.get("status") not in STATUSES]
    assert not bad, f"unknown status on: {bad}"


def test_each_status_matches_the_tree():
    wrong = []
    for r in _lineage()["paths"]:
        exists = (PKG_ROOT / r["path"]).exists()
        if r["status"] == "present" and not exists:
            wrong.append(f"{r['path']}: marked present, but it is gone. Record where it went.")
        if r["status"] in ("superseded", "withdrawn") and exists:
            wrong.append(f"{r['path']}: marked {r['status']}, but it is still in the tree.")
        if r["status"] in ("superseded", "withdrawn") and not str(r.get("reason", "")).strip():
            wrong.append(f"{r['path']}: {r['status']} with no reason.")
        if r["status"] == "superseded":
            succ = r.get("superseded_by")
            if not succ or not (PKG_ROOT / succ).exists():
                wrong.append(f"{r['path']}: its successor {succ!r} does not exist.")
        kept = r.get("text_kept_at")
        if kept is not None and (r["status"] != "present" or not (PKG_ROOT / str(kept)).is_file()):
            wrong.append(f"{r['path']}: its 0.1.7 text is said to be kept at {kept!r}, which is not a file "
                         "beside a present path.")
    assert not wrong, "\n".join(wrong)


def test_a_planned_move_names_a_declared_step_and_every_step_has_work():
    data = _lineage()
    steps = {s["name"] for s in data["steps"]}
    used = set()
    wrong = []
    for r in data["paths"]:
        plan = r.get("planned")
        if plan is None:
            continue
        if plan.get("step") not in steps:
            wrong.append(f"{r['path']}: planned step {plan.get('step')!r} is not declared")
        if not str(plan.get("to", "")).strip():
            wrong.append(f"{r['path']}: a planned move must say where it goes")
        used.add(plan.get("step"))
    wrong += [f"step {s!r} plans nothing: remove it or record its work" for s in sorted(steps - used)]
    assert not wrong, "\n".join(wrong)


def test_the_baseline_says_where_it_was_published_from():
    base = _lineage()["baseline"]
    for key in ("version", "public_commit", "source_commit", "publish_delta"):
        assert base.get(key), f"baseline.{key} is missing"
