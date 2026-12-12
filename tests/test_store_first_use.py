"""A fresh installation's first reads arrive together: the database is migrated once, and every one of
them is answered (before, each thread migrated it itself and all but one failed on existing tables)."""
from __future__ import annotations

import threading

import pytest

pytest.importorskip("alembic")

import sqlalchemy  # noqa: E402

from conjecture_behaviour_runner.store import db  # noqa: E402


def test_simultaneous_first_reads_of_a_fresh_database_all_succeed(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'fresh.db'}"
    runs = []
    real = db.upgrade
    monkeypatch.setattr(db, "upgrade", lambda u=None, revision="head": (runs.append(u), real(u, revision))[1])
    errors, start = [], threading.Barrier(8)

    def read():
        start.wait()
        try:
            with db.operational(url) as s:
                s.execute(sqlalchemy.text("select 1"))
        except Exception as exc:  # noqa: BLE001
            errors.append(repr(exc))

    threads = [threading.Thread(target=read) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    assert runs == [url]


def test_two_processes_opening_one_new_database_both_succeed(tmp_path):
    import subprocess
    import sys
    url = f"sqlite:///{tmp_path / 'shared.db'}"
    code = ("import sys, sqlalchemy\nfrom conjecture_behaviour_runner.store import db\n"
            "with db.operational(sys.argv[1]) as s: s.execute(sqlalchemy.text('select 1'))\n")
    procs = [subprocess.Popen([sys.executable, "-c", code, url], stderr=subprocess.PIPE, text=True) for _ in range(4)]
    errs = [p.communicate(timeout=120)[1] for p in procs]
    assert [p.returncode for p in procs] == [0, 0, 0, 0], errs
