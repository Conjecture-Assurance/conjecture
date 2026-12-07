"""Quality Console API helpers for the portable local UI (port 8765).

The host (declared in conjecture.yaml host:) provides law_seek + registry; portable package degrades
gracefully when those modules are unavailable.
"""
from __future__ import annotations

import json
import os
import sys
import threading
from pathlib import Path
from typing import Any, Optional

# Coverage-battery cancel: Stop button sets the event; run_law_seek checks
# between phases. One battery at a time on this process.
_seek_cancel = threading.Event()
_seek_lock = threading.Lock()
_seek_active = False


def request_law_seek_stop() -> dict[str, Any]:
    """Signal an in-flight Coverage battery to stop after the current phase."""
    _seek_cancel.set()
    return {
        "ok": True,
        "stop_requested": True,
        "active": _seek_active,
        "hint": "Cancels between law_seek phases; long ratchet/script phase may finish first.",
    }


def _hm(slot: str, sub: str = ""):
    from conjecture_behaviour_runner.host_adapter import host_module
    return host_module(slot, sub)


def _hc(slot: str, args: str = ""):
    from conjecture_behaviour_runner.host_adapter import host_command
    return host_command(slot, args)


def law_seek_running() -> bool:
    return _seek_active


def _host_root() -> Optional[Path]:
    """The project root, from the project file (see ``host_adapter``)."""
    from conjecture_behaviour_runner.host_adapter import host_root
    return host_root()


def _ensure_host_on_sys_path() -> Optional[Path]:
    """Put monorepo root on sys.path so host packages import when ui is installed editable.

    ``conjecture ui`` often runs the *extract* package from site-packages / extract src
    while the process cwd is the monorepo — without this, importing the host extensions
    fails even though the tree is present on disk.
    """
    root = _host_root()
    if root is None:
        return None
    root_s = str(root)
    if root_s not in sys.path:
        sys.path.insert(0, root_s)
    return root


def host_quality_available() -> dict[str, Any]:
    root = _ensure_host_on_sys_path()
    if root is None:
        return {
            "ok": False,
            "available": False,
            "error": "host_monorepo_not_found",
            "hint": (
                "No project file found. Run `conjecture ui` from your project, or set "
                "CONJECTURE_PROJECT to its conjecture.yaml."
            ),
        }
    try:
        _hm("quality", "law_seek_harness")
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "available": False,
            "error": "law_seek_import_failed",
            "detail": str(exc),
            "root": str(root),
        }
    return {"ok": True, "available": True, "root": str(root)}


def get_law_seek(
    *,
    run: bool = False,
    live: bool = False,
    quick: bool = True,
    skip_scripts: bool = False,
) -> dict[str, Any]:
    """Return latest law_seek report or run the harness."""
    avail = host_quality_available()
    if not avail.get("available"):
        return avail

    _ls = _hm("quality", "law_seek_harness")
    ARTIFACT_DIR, format_law_seek_markdown, run_law_seek = (
        _ls.ARTIFACT_DIR, _ls.format_law_seek_markdown, _ls.run_law_seek)

    if run:
        global _seek_active
        with _seek_lock:
            if _seek_active:
                return {
                    "ok": False,
                    "available": True,
                    "ran": False,
                    "error": "seek_already_running",
                    "hint": "Use Stop, then start again.",
                }
            _seek_active = True
            _seek_cancel.clear()
        try:
            report = run_law_seek(
                live=live,
                quick=quick,
                skip_scripts=skip_scripts,
                write_artifact=True,
                cancel_check=_seek_cancel.is_set,
            )
            payload = report.to_dict()
            return {
                "ok": True,
                "available": True,
                "ran": True,
                "passed": payload.get("passed"),
                "cancelled": bool(payload.get("cancelled")),
                "report": payload,
                "markdown": format_law_seek_markdown(report),
                "artifact": "latest.json",
                "artifact_dir": str(ARTIFACT_DIR),
            }
        finally:
            with _seek_lock:
                _seek_active = False
                _seek_cancel.clear()

    latest = ARTIFACT_DIR / "latest.json"
    if latest.is_file():
        data = json.loads(latest.read_text(encoding="utf-8"))
        # The host reads its own stored records by what each check did (an execution
        # error is not a failed assertion), when it offers that reading.
        _reread = getattr(_ls, "reclassify_recorded", None)
        if callable(_reread):
            data = _reread(data)
        md_path = ARTIFACT_DIR / "latest.md"
        md = md_path.read_text(encoding="utf-8") if md_path.is_file() else ""
        return {
            "ok": True,
            "available": True,
            "ran": False,
            "passed": bool(data.get("passed")),
            "report": data,
            "markdown": md,
            "artifact": "latest.json",
            "artifact_dir": str(ARTIFACT_DIR),
        }
    return {
        "ok": False,
        "available": True,
        "ran": False,
        "error": "no_law_seek_artifact",
        "hint": (
            "POST /api/law-seek/run with {\"quick\": true} or CLI: "
            + (_hc("quality", "law_seek --quick") or "(no quality extension declared)")
        ),
        "artifact_dir": str(ARTIFACT_DIR),
    }


def _seek_newer_than_snapshot(snapshot_path: Path) -> bool:
    """True when the latest law_seek result was written after the cached snapshot."""
    try:
        ARTIFACT_DIR = _hm("quality", "law_seek_harness").ARTIFACT_DIR
        seek = Path(ARTIFACT_DIR) / "latest.json"
        return seek.is_file() and snapshot_path.is_file() and seek.stat().st_mtime > snapshot_path.stat().st_mtime
    except Exception:  # noqa: BLE001 — a stale header is better than a broken console
        return False


def get_quality_snapshot(
    *,
    rebuild: bool = False,
    run_seek: bool = False,
    live: bool = False,
    quick: bool = True,
) -> dict[str, Any]:
    """Return QualityConsoleSnapshot (prefer cached; rebuild on demand)."""
    avail = host_quality_available()
    if not avail.get("available"):
        return avail

    _qs = _hm("quality", "quality_console_snapshot")
    SNAPSHOT_DIR, build_quality_console_snapshot, load_latest_snapshot = (
        _qs.SNAPSHOT_DIR, _qs.build_quality_console_snapshot, _qs.load_latest_snapshot)

    if not rebuild and not run_seek:
        cached = load_latest_snapshot()
        # A sweep run since the snapshot was built makes the cache stale: the console header
        # read "law_seek: FAIL · 2026-08-07" on 11-12 after a passing sweep that day. Rebuild
        # from the newest result (no re-run of the battery).
        if cached is not None and _seek_newer_than_snapshot(SNAPSHOT_DIR / "latest.json"):
            cached = None
            snap = build_quality_console_snapshot(run_seek=False, write_artifact=True)
            return {
                "ok": True,
                "available": True,
                "rebuilt": True,
                "rebuilt_reason": "newer_law_seek",
                "snapshot": snap,
                "artifact": snap.get("artifact"),
            }
        if cached is not None:
            return {
                "ok": True,
                "available": True,
                "rebuilt": False,
                "snapshot": cached,
                "artifact": str(SNAPSHOT_DIR / "latest.json"),
            }
        # No cache: build from latest law_seek without re-running battery
        snap = build_quality_console_snapshot(
            run_seek=False,
            write_artifact=True,
        )
        return {
            "ok": True,
            "available": True,
            "rebuilt": True,
            "snapshot": snap,
            "artifact": snap.get("artifact"),
        }

    snap = build_quality_console_snapshot(
        run_seek=run_seek,
        live=live,
        quick=quick,
        write_artifact=True,
    )
    return {
        "ok": True,
        "available": True,
        "rebuilt": True,
        "ran_seek": run_seek,
        "snapshot": snap,
        "artifact": snap.get("artifact"),
    }


def get_laws(*, registry_id: Optional[str] = None) -> dict[str, Any]:
    """Registry mode board for Laws tab (from snapshot / live build)."""
    payload = get_quality_snapshot(rebuild=False, run_seek=False)
    if not payload.get("ok"):
        return payload
    snap = payload.get("snapshot") or {}
    laws = list(snap.get("laws") or [])
    if registry_id:
        laws = [r for r in laws if r.get("registry_id") == registry_id]
        if not laws:
            return {
                "ok": False,
                "available": True,
                "error": "mode_not_found",
                "registry_id": registry_id,
            }
        return {
            "ok": True,
            "available": True,
            "mode": laws[0],
            "summary": snap.get("summary"),
        }
    return {
        "ok": True,
        "available": True,
        "laws": laws,
        "summary": snap.get("summary"),
        "chrome": (snap.get("nav") or {}).get("chrome"),
        "stack": snap.get("stack"),
    }


def get_architecture_audit(
    *,
    run: bool = False,
    subject: str = "host",
    concept_id: Optional[str] = None,
) -> dict[str, Any]:
    """Architecture Audit (Offer 2) — inventory registry + dogfood concept runners.

    Does **not** require law_seek / Offer-1 quality stack — only host architecture_audit
    package (or degrades with a clear error).
    """
    root = _ensure_host_on_sys_path()
    try:
        _ar = _hm("architecture_audit", "registry")
        ARTIFACT_DIR, inventory_summary, load_inventory_registry = (
            _ar.ARTIFACT_DIR, _ar.inventory_summary, _ar.load_inventory_registry)
        _ru = _hm("architecture_audit", "runner")
        load_latest_report, run_architecture_audit = _ru.load_latest_report, _ru.run_architecture_audit
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "available": False,
            "error": "architecture_audit_import_failed",
            "detail": str(exc),
            "root": str(root) if root else None,
            "hint": (
                "Declare host.extensions.architecture_audit in conjecture.yaml. "
                "Offer 2 does not need law_seek."
            ),
        }

    reg = load_inventory_registry()
    summary = inventory_summary(reg)
    try:
        doctrine_visibility_bundle = _hm("architecture_audit", "doctrine_visibility").doctrine_visibility_bundle

        doctrine = doctrine_visibility_bundle()
    except Exception:  # noqa: BLE001
        doctrine = {"version": 0, "panels": []}

    if run:
        concept_ids = [concept_id] if concept_id else None
        report = run_architecture_audit(
            concept_ids=concept_ids,
            subject=subject or "host",
            implemented_only=concept_id is None,
            write_artifact=True,
        )
        return {
            "ok": True,
            "available": True,
            "ran": True,
            "root": str(root) if root else None,
            "registry": reg,
            "summary": summary,
            "doctrine_visibility": doctrine,
            "report": report,
            "artifact": report.get("artifact"),
        }

    latest = load_latest_report()
    return {
        "ok": True,
        "available": True,
        "ran": False,
        "root": str(root) if root else None,
        "registry": reg,
        "summary": summary,
        "doctrine_visibility": doctrine,
        "report": latest,
        "artifact": str(ARTIFACT_DIR / "latest.json") if latest else None,
        "hint": (
            "POST /api/architecture-audit/run for dogfood. "
            "doctrine_visibility panels (memory L1–L6 relation) always load with inventory."
        ),
    }


def get_architecture_audit_depth_prompt() -> dict[str, Any]:
    """Back-compat: Architecture Audit Review prompt v1."""
    return get_architecture_audit_prompt(mode="audit_review", version=1)


def get_architecture_audit_prompt(
    *,
    mode: str = "audit_review",
    version: Optional[int] = None,
) -> dict[str, Any]:
    """Versioned Architecture Audit LLM prompts (console-visible).

    Live: audit_review v1. Planned: invent · compare · interrogate.
    """
    root = _ensure_host_on_sys_path()
    try:
        _ap = _hm("architecture_audit", "audit_prompts")
        build_audit_prompt, list_prompts = _ap.build_audit_prompt, _ap.list_prompts
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "available": False,
            "error": "audit_prompt_import_failed",
            "detail": str(exc),
            "root": str(root) if root else None,
            "catalog": [],
        }
    try:
        payload = build_audit_prompt(mode=mode, version=version)
        if isinstance(payload, dict) and "catalog" not in payload:
            payload["catalog"] = list_prompts()
        return payload
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "available": False,
            "error": "audit_prompt_build_failed",
            "detail": str(exc),
            "root": str(root) if root else None,
        }


__all__ = [
    "host_quality_available",
    "get_law_seek",
    "get_quality_snapshot",
    "get_laws",
    "law_seek_running",
    "request_law_seek_stop",
    "get_architecture_audit",
    "get_architecture_audit_depth_prompt",
    "get_architecture_audit_prompt",
]


# ── Security scans: quality and security live in the console, not in the product under test.
# The host writes security_scan_*.json reports into ``host.reports.security_scans`` (its declared
# ``security_scan`` extension); the console lists, opens and starts them.
# Portable: with no host root the view says the scanner is unavailable.
_scan_proc: Any = None


def latest_process_measure() -> dict[str, Any]:
    """The newest version-history measurement the project filed (``host.reports.process_measures``)."""
    from conjecture_behaviour_runner.host_adapter import host_report
    from conjecture_behaviour_runner.process_measures import latest_report

    d = host_report("process_measures")
    rep = latest_report(d)
    if rep is None:
        return {"available": False, "hint": "Run: conjecture measure fix-loops --out " + (str(d) if d else "<host.reports.process_measures>")}
    return {"available": True, **rep}


def _security_dir() -> Optional[Path]:
    from conjecture_behaviour_runner.host_adapter import host_report
    return host_report("security_scans")


def list_security_scans(limit: int = 50) -> dict[str, Any]:
    d = _security_dir()
    running = bool(_scan_proc is not None and _scan_proc.poll() is None)
    if d is None or not d.is_dir():
        return {"available": d is not None, "scans": [], "running": running,
                "hint": "Run: " + (_hc("security_scan") or "declare host.extensions.security_scan and host.reports.security_scans")}
    rows = []
    for p in sorted(d.glob("security_scan_*.json"), key=lambda x: x.stat().st_mtime, reverse=True)[:limit]:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        rows.append({"name": p.name, "created_at": data.get("created_at"), "passed": data.get("passed"),
                     "summary": (data.get("summary") or {}).get("by_severity"),
                     "total": (data.get("summary") or {}).get("total")})
    return {"available": True, "scans": rows, "running": running}


def get_security_scan(name: str) -> Optional[dict[str, Any]]:
    import re

    if not re.fullmatch(r"security_scan_[0-9_]+\.json", name or ""):
        return None
    d = _security_dir()
    if d is None:
        return None
    p = (d / name).resolve()
    if not str(p).startswith(str(d.resolve())) or not p.is_file():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def start_security_scan() -> dict[str, Any]:
    """Start the host scan in the background; the list shows the new report when it lands."""
    global _scan_proc
    import subprocess

    # When the scanners live in their own container, the console cannot start them (it is not given
    # the Docker socket on purpose); it says the command instead of running a scan that finds no tools.
    run_with = (os.getenv("CONJECTURE_SECURITY_SCAN_RUN_WITH") or "").strip()
    if run_with:
        return {"ok": False, "run_with": run_with,
                "error": "The scanners run in their own container. Run: " + run_with}
    root = _host_root()
    if root is None:
        return {"ok": False, "error": "No project file: the scanner is a host extension."}
    if _scan_proc is not None and _scan_proc.poll() is None:
        return {"ok": True, "running": True, "already": True}
    from conjecture_behaviour_runner.host_adapter import host_config, host_python
    mod = host_config()["extensions"].get("security_scan")
    if not mod:
        return {"ok": False, "error": "No security scanner declared (host.extensions.security_scan)."}
    _scan_proc = subprocess.Popen([host_python(), "-m", mod], cwd=str(root),
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return {"ok": True, "running": True, "hint": "A full scan takes about 3-4 minutes."}
