"""The operational store runs on SQLite (the default) and on PostgreSQL, from the same migrations.
Portability is tested, not assumed: PostgreSQL runs when CONJECTURE_TEST_POSTGRES_URL names a
disposable database (CI provides one); SQLite always runs."""
from __future__ import annotations

import os

import pytest
from sqlalchemy import create_engine, inspect, text

from conjecture_behaviour_runner.store.db import upgrade

PG = os.environ.get("CONJECTURE_TEST_POSTGRES_URL", "")


def _engines(tmp_path):
    yield "sqlite", f"sqlite:///{tmp_path / 'conjecture.db'}"
    if PG:
        eng = create_engine(PG)
        with eng.begin() as c:  # a disposable database: start from nothing
            c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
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
