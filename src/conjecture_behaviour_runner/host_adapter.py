"""The host adapter — what a project's own code plugs into Conjecture, declared, never assumed.

A host product extends Conjecture with its own modules (a path-faithful driver, quality
harnesses, an architecture audit, a security scanner, a regression inventory). The package
does not know any host by name: the project file declares them.

``conjecture.yaml``::

    host:
      python: .venv/bin/python          # interpreter for host commands (default: this one)
      reports:                          # where host extensions write what the console reads
        security_scans: build/conjecture        # security_scan_*.json
        surface_map: build/surface_map.html
        backlog: build/conjecture/backlog       # review backlog (items/ + index.json)
      driver: myproduct.conjecture_driver
      extensions:
        quality: myproduct.quality             # law_seek_harness, quality_console_snapshot
        architecture_audit: myproduct.audit    # registry, runner, doctrine_visibility, audit_prompts
        security_scan: myproduct.security_scan
        inventory: myproduct.regression_catalog
        snapshot: myproduct.quality            # builds the assurance snapshot

The driver module may expose ``run_candidate_host_http``, ``cleanup_conjecture_conversations``,
``product_limits_catalog`` and ``CONJECTURE_TITLE_PREFIXES``. ``CONJECTURE_HOST_RUNNER``
(``module:callable``) still overrides the runner. An undeclared slot is "not configured", and
the console says so instead of guessing a module name.
"""
from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Optional

__all__ = ["SLOTS", "host_config", "host_report", "host_root", "host_python", "host_module", "host_command",
           "driver_module", "driver_attr"]

SLOTS = ("quality", "architecture_audit", "security_scan", "inventory", "snapshot")

_cache: dict[str, Any] = {}


def _project_file() -> Optional[Path]:
    from conjecture_behaviour_runner.registry import find_project_file
    return find_project_file()


def host_config() -> dict[str, Any]:
    """The ``host:`` block of the project file, re-read when the file changes."""
    f = _project_file()
    if f is None:
        return {"root": None, "driver": None, "extensions": {}, "python": None, "reports": {}, "account": {}}
    key = f"{f}:{f.stat().st_mtime_ns}"
    if _cache.get("key") == key:
        return _cache["cfg"]
    import yaml  # PyYAML ships with the platform extra
    try:
        doc = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
    except (OSError, ValueError):
        doc = {}
    h = doc.get("host") if isinstance(doc.get("host"), dict) else {}
    ext = h.get("extensions") if isinstance(h.get("extensions"), dict) else {}
    from conjecture_behaviour_runner.registry import project_root
    root = project_root(f)
    cfg = {"root": root, "driver": h.get("driver") or None, "python": h.get("python") or None,
           "reports": {k: root / str(v) for k, v in (h.get("reports") or {}).items() if v}
           if isinstance(h.get("reports"), dict) else {},
           "extensions": {k: str(v) for k, v in ext.items() if k in SLOTS and v},
           # The test account the driver signs in as. Never a password: that stays in the environment.
           "account": {k: str(h[k]) for k in ("email", "base_url", "timeout_s") if h.get(k) not in (None, "")}}
    _cache.update(key=key, cfg=cfg)
    return cfg


def host_root() -> Optional[Path]:
    """The project root, put on ``sys.path`` so the declared host modules import."""
    root = host_config()["root"]
    if root is not None and str(root) not in sys.path:
        sys.path.insert(0, str(root))
    return root


def host_python() -> str:
    cfg = host_config()
    if cfg["python"] and cfg["root"] is not None:
        p = Path(cfg["root"]) / cfg["python"]
        if p.exists():
            return str(p)
    return sys.executable


def host_module(slot: str, sub: str = "") -> ModuleType:
    """Import a declared extension (``sub`` is a submodule of it). Raises ImportError naming the
    slot when the project did not declare one."""
    base = host_config()["extensions"].get(slot)
    if not base:
        raise ImportError(f"host extension {slot!r} is not declared (conjecture.yaml host.extensions.{slot})")
    host_root()
    return importlib.import_module(f"{base}.{sub}" if sub else base)


def host_command(slot: str, args: str = "") -> Optional[str]:
    """The shell command for a declared extension, for copy the console shows; None if undeclared."""
    base = host_config()["extensions"].get(slot)
    return f"python -m {base}{(' ' + args) if args else ''}" if base else None


def driver_module() -> Optional[ModuleType]:
    name = host_config()["driver"]
    if not name:
        return None
    host_root()
    try:
        return importlib.import_module(name)
    except Exception:  # noqa: BLE001
        return None


def driver_attr(attr: str) -> Any:
    mod = driver_module()
    return getattr(mod, attr, None) if mod is not None else None


def runner_specs() -> list[str]:
    """Where a path-faithful runner comes from: the env override, then the declared driver."""
    specs = []
    env = (os.environ.get("CONJECTURE_HOST_RUNNER") or "").strip()
    if env:
        specs.append(env)
    name = host_config()["driver"]
    if name:
        specs.append(f"{name}:run_candidate_host_http")
    return specs


def host_report(name: str) -> Optional[Path]:
    """A declared report location (``host.reports.<name>``), or None."""
    return host_config()["reports"].get(name)
