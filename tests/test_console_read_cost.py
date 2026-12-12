"""A console read does each piece of work once, and never trades correctness for it.

Measured 2026-12-11 on Bot0's project: one /api/status built the project 17 times and parsed YAML
731 times (4.6 s); the test inventory compared 3,177 run modules with 234 declared tests one pair
at a time (1.5 million comparisons); the Review inbox ran one query per proposal. These tests hold
the shape, not a timing: the project is built once per read, an edit between reads is seen, and
each lookup gives exactly what the scan it replaced gave.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from conjecture_behaviour_runner import regime, registry
from conjecture_behaviour_runner.evidence import _binds, ids_bound
from conjecture_behaviour_runner.readiness import status
from conjecture_behaviour_runner.request_scope import read_scope
from conjecture_behaviour_runner.stack import manifests

_PROJECT = """project: demo
system: Demo
packs: [engineering_practices]
risk_registries: [agentic_ai]
profile:
  capabilities:
    executes_external_actions: true
"""


def _repo(tmp_path: Path) -> Path:
    root = tmp_path / "demo"
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / "conjecture.yaml").write_text(_PROJECT, encoding="utf-8")
    return root


def _count_builds(monkeypatch) -> list[int]:
    builds = [0]
    real = registry._load_project

    def counted(*a, **k):
        builds[0] += 1
        return real(*a, **k)
    monkeypatch.setattr(registry, "_load_project", counted)
    return builds


def test_one_read_builds_the_project_once(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    monkeypatch.chdir(root)
    builds = _count_builds(monkeypatch)
    with read_scope():
        status(str(root / "conjecture.yaml"))
    # The home project and the same file named by its path are one project.
    assert builds[0] == 1


def test_an_edit_between_two_reads_is_seen(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    monkeypatch.chdir(root)
    with read_scope():
        assert registry.load_project().system == "Demo"
    f = root / "conjecture.yaml"
    f.write_text(_PROJECT.replace("system: Demo", "system: Renamed"), encoding="utf-8")
    st = f.stat()
    os.utime(f, ns=(st.st_atime_ns, st.st_mtime_ns + 1))  # a rewrite within one tick still differs
    with read_scope():
        assert registry.load_project().system == "Renamed"


def test_what_one_caller_changes_is_not_what_the_next_reads(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    monkeypatch.chdir(root)
    with read_scope():
        first = registry.load_project()
        assert first.knowledge
        first.knowledge.clear()
        first.system = "changed by a caller"
        again = registry.load_project()
    assert again.system == "Demo" and again.knowledge


def test_outside_a_read_every_call_builds_afresh(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    monkeypatch.chdir(root)
    builds = _count_builds(monkeypatch)
    registry.load_project()
    registry.load_project()
    assert builds[0] == 2  # a write path reads what it just wrote


def test_the_inventory_maps_each_module_as_the_pairwise_rule_does():
    links_named = ["test_a", "test_ab", "sub.test_c", "test_c", "tests/test_d", "test_d", "nowhere"]

    class Proj:
        checks = [{"kind": "test", "id": f"c{i}", "test": [f"tests/{n.split('/')[-1]}.py"]} for i, n in enumerate(links_named)]
        modes, knowledge, rules = [], [], []
    run = {"outcomes": {m: {"passed": 1} for m in [
        "tests.test_a", "tests.test_ab", "pkg.sub.test_c", "other/test_c", "tests/test_d", "test_d",
        "tests.test_a.inner", "xtest_a", "a.b.c.test_ab"]}}
    inv = regime.inventory(Proj(), home=True, run=run)
    links = regime._links(Proj())
    for row in inv["modules"]:
        want = [x for n, x in links if regime._matches(row["module"], n)]
        assert sorted(map(str, row["mapped_to"])) == sorted(map(str, want)), row["module"]
    named_not_run = {n for n, _ in links if not any(regime._matches(m, n) for m in run["outcomes"])}
    assert {r["module"] for r in inv["named_not_run"]} == named_not_run


def test_a_case_selector_binds_by_lookup_exactly_what_the_scan_bound():
    ids = [f"{m}.{c}" for m in ("tests.test_a", "tests.test_ab", "pkg.sub.test_c", "tests.test_a2")
           for c in ("T.t1", "T.t1[x]", "T.t10", "T.t1.sub", "U.t2", "t3")] + ["tests.test_a", "tests", "pkg.sub"]
    sels = [f"{m}::{n}" for m in ("tests/test_a.py", "tests/test_ab.py", "pkg/sub/test_c.py")
            for n in ("T::t1", "T::t1[x]", "U::t2", "t3", "T")] + ["tests/test_a.py", "pkg/sub/test_c.py", "scenario_x"]
    for s in sels:
        assert ids_bound(s, sorted(ids)) == sorted(i for i in ids if _binds(s, {"id": i})), s


def test_a_manifest_added_after_a_walk_is_found(tmp_path):
    (tmp_path / "svc").mkdir()
    (tmp_path / "svc" / "requirements.txt").write_text("x==1\n", encoding="utf-8")
    assert manifests(tmp_path) == [("svc/requirements.txt", "python_requirements")]
    (tmp_path / "svc" / "Dockerfile").write_text("FROM x\n", encoding="utf-8")
    d = tmp_path / "svc"
    st = d.stat()
    os.utime(d, ns=(st.st_atime_ns, st.st_mtime_ns + 1))
    assert ("svc/Dockerfile", "dockerfile") in manifests(tmp_path)


# ── a build kept across reads is reused only while nothing it was built from has changed ──────────

def _bump(f: Path) -> None:
    st = f.stat()
    os.utime(f, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000))


def test_an_unchanged_project_is_built_once_across_reads(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    monkeypatch.chdir(root)
    builds = _count_builds(monkeypatch)
    for _ in range(3):
        with read_scope():
            assert registry.load_project().system == "Demo"
    assert builds[0] == 1


def test_simultaneous_reads_wait_for_one_build(tmp_path, monkeypatch):
    import threading
    root = _repo(tmp_path)
    monkeypatch.chdir(root)
    f = root / "conjecture.yaml"
    builds = _count_builds(monkeypatch)
    got: list[str] = []

    def read():
        with read_scope():
            got.append(registry.load_project(f).system)
    threads = [threading.Thread(target=read) for _ in range(6)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert got == ["Demo"] * 6 and builds[0] == 1


def test_an_edited_project_file_is_rebuilt(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    monkeypatch.chdir(root)
    with read_scope():
        registry.load_project()
    f = root / "conjecture.yaml"
    f.write_text(_PROJECT.replace("system: Demo", "system: Edited"), encoding="utf-8")
    _bump(f)
    with read_scope():
        assert registry.load_project().system == "Edited"


def test_a_file_that_appears_is_seen(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    (root / "conjecture.yaml").write_text(_PROJECT + "scope:\n  include: [src]\n", encoding="utf-8")
    monkeypatch.chdir(root)
    with read_scope():
        assert any("src: not found" in p for p in registry.load_project().problems)
    (root / "src").mkdir()
    with read_scope():
        assert not any("src: not found" in p for p in registry.load_project().problems)


def test_an_edited_context_document_is_rebuilt(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    doc = root / "AGENTS.md"
    doc.write_text("one\n", encoding="utf-8")
    (root / "conjecture.yaml").write_text(_PROJECT + "engineering_context:\n- {path: AGENTS.md, kind: practices}\n", encoding="utf-8")
    monkeypatch.chdir(root)
    with read_scope():
        before = registry.load_project().context[0]["digest"]
    doc.write_text("two, longer\n", encoding="utf-8")
    with read_scope():
        assert registry.load_project().context[0]["digest"] != before


def test_a_decision_on_record_is_seen(tmp_path, monkeypatch):
    from conjecture_behaviour_runner import agent_api
    root = _repo(tmp_path)
    monkeypatch.chdir(root)
    pf = str(root / "conjecture.yaml")
    builds = _count_builds(monkeypatch)

    def read_builds() -> int:
        before = builds[0]
        with read_scope():
            registry.load_project()
        return builds[0] - before
    read_builds()
    assert read_builds() == 0  # nothing changed: the kept build
    pid = agent_api.op_propose("project_file", {"content": _PROJECT.replace("Demo", "Demo 2")},
                               rationale="r", evidence=["conjecture.yaml"], project=pf)["id"]
    assert read_builds() == 1  # a proposal was filed
    agent_api.decide_proposal(pid, "rejected", project=pf)
    assert read_builds() == 1  # it was decided
    assert read_builds() == 0
