"""Test bootstrap.

Public clones install the companion runtime via the ``[control-plane]`` extra.
When this tree sits next to a ``conversation-control-plane`` checkout (local
staging layout), put that package ``src/`` on ``sys.path`` so adapter tests run
without a prior install. Bare public clones without the extra skip those tests.
"""
from __future__ import annotations

import pathlib
import sys

# tests/ → package root; optional sibling: ../conversation-control-plane/src
_repo_root = pathlib.Path(__file__).resolve().parents[1]
_ccp_src = _repo_root.parent / "conversation-control-plane" / "src"
if _ccp_src.is_dir() and str(_ccp_src) not in sys.path:
    sys.path.insert(0, str(_ccp_src))


import pytest  # noqa: E402


@pytest.fixture(scope="session")
def _migrated_template(tmp_path_factory):
    """One SQLite database migrated to head per test run; each test gets a copy of it. Migrating
    per test is the same work 500 times (it took the suite from 20 seconds to over two minutes)."""
    from conjecture_behaviour_runner.store.db import upgrade
    f = tmp_path_factory.mktemp("template") / "conjecture.db"
    upgrade(f"sqlite:///{f}")
    return f


@pytest.fixture(autouse=True)
def _isolated_stores(tmp_path_factory, monkeypatch, _migrated_template):
    """Every test writes to its own stores — never the host's.

    Unset, ``resolve_backlog_dir`` walks up from the working directory and finds a host
    monorepo's real backlog, so a test run from inside one enqueued "demo_candidate"
    verdicts there: 20 of 32 "needs review" items on 11-12 were tests.

    The project's own records resolve the same way (``find_project_file`` walks up from the
    working directory; with no project file the working directory itself is the root), so the
    ledger and the proposals folder landed in the host too: on 12-05, 62 of the 106 records in
    the first adopter's ``.conjecture/operations.jsonl`` were ``door: test``, and in a bare
    checkout the run left ``.conjecture/`` in the tree. Each test therefore starts in an empty
    directory with no project and no database named. A test that needs a specific folder,
    project or database still sets its own (monkeypatch after this fixture wins).
    """
    root = tmp_path_factory.mktemp("stores")
    monkeypatch.setenv("CONJECTURE_BACKLOG_DIR", str(root / "backlog"))
    monkeypatch.setenv("CONJECTURE_CONTENT_REPORTS_DIR", str(root / "content-reports"))
    monkeypatch.delenv("CONJECTURE_PROJECT", raising=False)
    monkeypatch.delenv("CONJECTURE_DATABASE_URL", raising=False)
    # Each test has its own installation: its own operational database, never the machine's.
    monkeypatch.setenv("CONJECTURE_HOME", str(root / "installation"))
    import shutil

    from conjecture_behaviour_runner.store import db as _db
    (root / "installation").mkdir()
    shutil.copy(_migrated_template, root / "installation" / "conjecture.db")
    _db._ready.add(f"sqlite:///{(root / 'installation').resolve() / 'conjecture.db'}")
    # Tests write their repositories under pytest's temporary folder, outside the home directory a
    # native install declares by default: that folder is the run's one workspace, writable. A test
    # about workspaces sets its own.
    monkeypatch.setenv("CONJECTURE_WORKSPACE_ROOTS", str(tmp_path_factory.getbasetemp()))
    (root / "cwd").mkdir()
    monkeypatch.chdir(root / "cwd")
    yield
