"""The operational store runs on SQLite (the default) and on PostgreSQL, from the same migrations.
Portability is tested, not assumed: PostgreSQL runs when CONJECTURE_TEST_POSTGRES_URL names a
disposable database (CI provides one); SQLite always runs."""
from __future__ import annotations

import os

import pytest
from sqlalchemy import create_engine, inspect, text

from conjecture_behaviour_runner.store import db as _db
from conjecture_behaviour_runner.store.db import upgrade

PG = os.environ.get("CONJECTURE_TEST_POSTGRES_URL", "")


def _engines(tmp_path):
    yield "sqlite", f"sqlite:///{tmp_path / 'conjecture.db'}"
    if PG:
        eng = create_engine(PG)
        with eng.begin() as c:  # a disposable database: start from nothing
            c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
        _db._ready.discard(PG)  # the schema is gone: migrate it again on next use
        yield "postgresql", PG


def test_the_migrations_build_the_same_tables_on_every_engine(tmp_path):
    tables = {}
    for name, url in _engines(tmp_path):
        upgrade(url)
        upgrade(url)  # a second run changes nothing
        tables[name] = set(inspect(create_engine(url)).get_table_names())
    assert {"projects", "verdict_events", "operation_events", "conjecture_alembic_version"} <= tables["sqlite"]
    if PG:
        assert tables["postgresql"] == tables["sqlite"]


@pytest.mark.skipif(not PG, reason="no disposable PostgreSQL (CONJECTURE_TEST_POSTGRES_URL)")
def test_json_columns_are_jsonb_on_postgresql():
    with create_engine(PG).connect() as c:
        kinds = {r[0] for r in c.execute(text(
            "select data_type from information_schema.columns where column_name in ('profile', 'evidence', 'detail')"))}
    assert kinds == {"jsonb"}


def test_two_people_deciding_one_proposal_at_once_get_one_decision(tmp_path, monkeypatch):
    """Both read version 1 and decide together: exactly one decision is recorded, the other is told
    the proposal changed. On SQLite (WAL, busy timeout) and on PostgreSQL."""
    import threading

    from conjecture_behaviour_runner import agent_api, proposal_store

    for name, url in _engines(tmp_path):
        monkeypatch.setenv("CONJECTURE_DATABASE_URL", url)
        repo = tmp_path / name
        repo.mkdir()
        (repo / "conjecture.yaml").write_text(f"project: race-{name}\nsystem: demo\n")
        p = str(repo / "conjecture.yaml")
        for _ in range(5):
            pid = agent_api.call("propose", {"kind": "guards", "payload": {"rule": "r", "failure_modes": ["x"]},
                                             "rationale": "why", "evidence": ["conjecture.yaml"], "project": p})["id"]
            go, results = threading.Barrier(2), []

            def decide(decision, who):
                go.wait()
                results.append(agent_api.decide_proposal(pid, decision, project=p, decided_by=who, version=1))

            ts = [threading.Thread(target=decide, args=("accepted", "person:ana")),
                  threading.Thread(target=decide, args=("rejected", "person:bo"))]
            for t in ts:
                t.start()
            for t in ts:
                t.join()
            assert sorted(bool(r.get("ok")) for r in results) == [False, True], (name, results)
            loser = next(r for r in results if not r.get("ok"))
            assert loser.get("stale"), (name, loser)
            rec = proposal_store.get(repo, pid)
            assert rec["version"] == 2
            assert len([h for h in rec.get("history", []) if h.get("event") in ("accepted", "rejected")]) <= 1


def test_every_revision_id_fits_the_version_table():
    """Alembic keeps the revision id in VARCHAR(32). SQLite does not enforce the length, so a longer
    id passes every SQLite run and fails the first PostgreSQL upgrade (c0007 did)."""
    import re
    from pathlib import Path

    import conjecture_behaviour_runner.store as store
    versions = Path(store.__file__).parent / "migrations" / "versions"
    ids = [re.search(r'^revision = "([^"]+)"', f.read_text(), re.M).group(1) for f in versions.glob("c*.py")]
    assert ids and all(len(i) <= 32 for i in ids), [i for i in ids if len(i) > 32]
