"""Regression inventory, fixtures and regression runs — read by the console's Regressions and Fixtures pages.

A host writes plain JSON; the console only reads it:

* ``CONJECTURE_INVENTORY_DIR`` (default ``~/.cache/conjecture/inventory``):
  ``regressions.json`` (``files``, ``tests``, ``items``: one per test file with ``file``, ``tests``,
  ``description``, ``always_scoped``, ``failure_modes``) and ``fixtures.json`` (``items``: ``path``,
  ``kind``, ``description``, ``files``, ``bytes``, ``used_by``, ``run_by``, ``failure_modes``).
* ``CONJECTURE_REGRESSION_RUNS_DIR`` (default ``~/.cache/conjecture/regression-runs``): one JSON
  per run — ``mode`` (scoped | full), ``source`` (local | nightly), ``ran_at``, ``tests_run``,
  ``failures``, ``errors``, ``failed``, ``errored``, ``scope``, ``commit``, ``baseline``.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Optional

__all__ = ["inventory", "regression_runs", "regression_run"]


def _dir(env: str, default: str) -> Path:
    return Path(os.path.expanduser(os.getenv(env) or default))


def inventory_dir() -> Path:
    return _dir("CONJECTURE_INVENTORY_DIR", "~/.cache/conjecture/inventory")


def runs_dir() -> Path:
    return _dir("CONJECTURE_REGRESSION_RUNS_DIR", "~/.cache/conjecture/regression-runs")


def _inv_cmd() -> Optional[str]:
    from conjecture_behaviour_runner.host_adapter import host_command
    return host_command("inventory", "inventory")


def inventory(kind: str) -> dict[str, Any]:
    """``regressions`` or ``fixtures``; a missing file says how to make it."""
    if kind not in ("regressions", "fixtures"):
        return {"available": False, "error": "unknown inventory"}
    p = inventory_dir() / f"{kind}.json"
    if not p.is_file():
        return {"available": False, "dir": str(inventory_dir()),
                "hint": "No inventory yet. The host writes it: "
                        + (_inv_cmd() or "declare host.extensions.inventory in conjecture.yaml")}
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"available": False, "error": "inventory unreadable"}
    d["available"] = True
    return d


def regression_runs(limit: int = 100) -> dict[str, Any]:
    root = runs_dir()
    rows: list[dict[str, Any]] = []
    files = sorted(root.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True) if root.is_dir() else []
    for p in files[: max(1, limit)]:
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        rows.append({"file": p.name, **{k: d.get(k) for k in (
            "mode", "source", "hook", "ran_at", "commit", "tests_run", "failures", "errors", "modules",
            "changed_paths", "baseline", "complete", "url", "conclusion", "note")}})
    by_mode = {m: next((r for r in rows if r.get("mode") == m), None) for m in ("scoped", "full")}
    return {"dir": str(root), "count": len(rows), "items": rows, "latest": by_mode}


def regression_run(name: str) -> Optional[dict[str, Any]]:
    if not name or "/" in name or "\\" in name or name.startswith(".") or not name.endswith(".json"):
        return None
    p = runs_dir() / name
    if not p.is_file():
        return None
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    d["file"] = p.name
    return d
