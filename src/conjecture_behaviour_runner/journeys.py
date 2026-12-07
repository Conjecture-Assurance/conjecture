"""Journeys and their runs on disk — read by the console's **Journeys** view.

A *journey* is a scenario file (YAML) with ordered ``steps``; each step names an
``actor``, a ``control_point`` and a ``maneuver``, and may state what must hold
(``nondeterminism.required_invariants``, ``evidence``). A host's journey driver
runs one and writes a *run folder*: ``trajectory.json`` (one result per step) and,
optionally, ``run.json`` (a short summary that names the journey file).

Two directories, both configurable:

- ``CONJECTURE_JOURNEYS_DIR`` — the journey files (scanned recursively; the first
  folder under it is the journey's **use case**, top-level files are "general").
- ``CONJECTURE_JOURNEY_RUNS_DIR`` — the run folders, default
  ``~/.cache/conjecture/journey-runs``.

The console reads both and never runs a journey itself: a journey spends model calls
and writes into the host, and that belongs on the command line with a stated budget.

**Storage.** Runs accumulate on the machine that runs them. ``storage()`` reports what
each managed directory holds; ``cleanup()`` deletes run folders (and content reports)
by age or by keeping the newest N per journey, and only inside those directories.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import time
from pathlib import Path
from typing import Any, Iterable, Optional

__all__ = [
    "DEFAULT_RUNS_DIR",
    "cleanup",
    "get_journey",
    "get_run",
    "get_run_file",
    "journeys_dir",
    "list_journeys",
    "runs_dir",
    "storage",
]

DEFAULT_RUNS_DIR = "~/.cache/conjecture/journey-runs"
_SAFE = re.compile(r"^[A-Za-z0-9._-]{1,200}$")
_STEP_LINE = re.compile(r"^\s*-\s+id:\s*['\"]?([A-Za-z0-9_.-]+)")


def journeys_dir() -> Optional[Path]:
    from .journey_agent import settings
    raw = str(settings()["dir"]["value"] or "").strip()
    if not raw:
        return None
    p = Path(raw).expanduser()
    return p if p.is_dir() else None


def runs_dir() -> Path:
    from .journey_agent import settings
    return Path(os.path.expanduser(str(settings()["runs_dir"]["value"] or DEFAULT_RUNS_DIR)))


# ── journeys (the files) ─────────────────────────────────────────────────────

def _leading_comment(lines: list[str]) -> str:
    out = []
    for ln in lines:
        s = ln.strip()
        if s.startswith("#"):
            out.append(s.lstrip("#").strip())
        elif s:
            break
    return "\n".join(out).strip()


def _step_comments(text: str) -> dict[str, str]:
    """The comment block written directly above each ``- id:`` line, keyed by step id."""
    lines = text.splitlines()
    found: dict[str, str] = {}
    for i, ln in enumerate(lines):
        m = _STEP_LINE.match(ln)
        if not m:
            continue
        block: list[str] = []
        j = i - 1
        while j >= 0 and lines[j].strip().startswith("#"):
            block.insert(0, lines[j].strip().lstrip("#").strip())
            j -= 1
        if block:
            found[m.group(1)] = "\n".join(block)
    return found


def _what(payload: Any) -> str:
    """One line saying what a step sends or touches, from its payload."""
    if not isinstance(payload, dict):
        return ""
    for key in ("message", "text", "send_text", "chip", "path", "url", "message_file", "selector", "route"):
        v = payload.get(key)
        if isinstance(v, str) and v.strip():
            v = " ".join(v.split())
            return f"{key}: {v[:160]}{'…' if len(v) > 160 else ''}"
    method = payload.get("method")
    if isinstance(method, str):
        return f"{method} {payload.get('path') or ''}".strip()
    if isinstance(payload.get("vars"), dict):
        return "sets " + ", ".join(sorted(payload["vars"]))[:160]
    return ""


def _checks(step: dict[str, Any]) -> list[str]:
    nd = step.get("nondeterminism") or {}
    out = [str(x) for x in (nd.get("required_invariants") or [])]
    for ev in step.get("evidence") or []:
        if isinstance(ev, dict):
            out.append(f"{ev.get('type', 'evidence')}: {ev.get('assertion') or ev.get('path') or ''}".strip())
    for key in ("postconditions",):
        out.extend(f"{key[:-1]}: {x}" for x in (step.get(key) or []))
    return out


def _load(path: Path) -> Optional[dict[str, Any]]:
    try:
        import yaml
    except ImportError:  # pragma: no cover - the console lists nothing without PyYAML
        return None
    try:
        text = path.read_text(encoding="utf-8")
        data = yaml.safe_load(text)
    except Exception:  # noqa: BLE001 - a malformed file is skipped, never fatal
        return None
    if not isinstance(data, dict) or not isinstance(data.get("steps"), list):
        return None
    data["_text"] = text
    return data


def _journey_id(root: Path, path: Path) -> str:
    return path.relative_to(root).with_suffix("").as_posix()


def _use_case(journey_id: str) -> str:
    return journey_id.split("/", 1)[0] if "/" in journey_id else "general"


def _journey_files(root: Path) -> Iterable[Path]:
    return sorted(p for p in root.rglob("*.y*ml") if p.suffix in (".yaml", ".yml") and p.is_file())


def get_journey(journey_id: str) -> Optional[dict[str, Any]]:
    root = journeys_dir()
    if root is None or ".." in journey_id.split("/"):
        return None
    path = None
    for suffix in (".yaml", ".yml"):
        cand = (root / journey_id).with_suffix(suffix)
        if cand.is_file() and root.resolve() in cand.resolve().parents:
            path = cand
            break
    if path is None:
        return None
    data = _load(path)
    if data is None:
        return None
    notes = _step_comments(data["_text"])
    steps = []
    for st in data["steps"]:
        if not isinstance(st, dict):
            continue
        sid = str(st.get("id") or "")
        steps.append({
            "id": sid,
            "actor": st.get("actor"),
            "control_point": st.get("control_point"),
            "maneuver": st.get("maneuver"),
            "what": _what(st.get("payload")),
            "note": notes.get(sid, ""),
            "checks": _checks(st),
            "llm": ((st.get("nondeterminism") or {}).get("type") == "llm"),
        })
    runs = [r for r in _all_runs() if r.get("journey") == journey_id or (
        not r.get("journey") and r.get("scenario_id") == data.get("scenario_id"))]
    return {
        "id": journey_id,
        "file": path.relative_to(root).as_posix(),
        "use_case": _use_case(journey_id),
        "scenario_id": data.get("scenario_id"),
        "about": _leading_comment(data["_text"].splitlines()),
        "goal_state": data.get("goal_state") or [],
        "writes": data.get("writes"),
        "steps": steps,
        "runs": runs,
        "check": _check(data["_text"]),
    }


def _check(text: str) -> dict[str, Any]:
    from .journey_agent import validate
    try:
        return validate(text)
    except Exception as e:  # noqa: BLE001 -- a check that cannot run says so, it does not pass
        return {"ok": False, "problems": [f"The check could not run ({e.__class__.__name__})."], "warnings": []}


def list_journeys() -> dict[str, Any]:
    root = journeys_dir()
    if root is None:
        return {"dir": None, "count": 0, "use_cases": [],
                "hint": "Set CONJECTURE_JOURNEYS_DIR to the folder of journey files."}
    runs = _all_runs()
    by_journey: dict[str, list[dict[str, Any]]] = {}
    by_scenario: dict[str, list[dict[str, Any]]] = {}
    for r in runs:
        if r.get("journey"):
            by_journey.setdefault(r["journey"], []).append(r)
        elif r.get("scenario_id"):
            by_scenario.setdefault(r["scenario_id"], []).append(r)
    groups: dict[str, list[dict[str, Any]]] = {}
    count = 0
    for path in _journey_files(root):
        data = _load(path)
        if data is None:
            continue
        jid = _journey_id(root, path)
        mine = by_journey.get(jid) or by_scenario.get(str(data.get("scenario_id"))) or []
        last = mine[0] if mine else None
        maneuvers: dict[str, int] = {}
        for st in data["steps"]:
            if isinstance(st, dict):
                maneuvers[str(st.get("maneuver"))] = maneuvers.get(str(st.get("maneuver")), 0) + 1
        about = _leading_comment(data["_text"].splitlines())
        groups.setdefault(_use_case(jid), []).append({
            "id": jid,
            "scenario_id": data.get("scenario_id"),
            "title": (about.split("\n", 1)[0] if about else jid.rsplit("/", 1)[-1])[:200],
            "steps": len(data["steps"]),
            "maneuvers": maneuvers,
            "runs": len(mine),
            "last_run": last and {k: last.get(k) for k in ("run", "started_at", "overall_pass", "bucket",
                                                          "steps_passed", "steps_run", "llm_calls")},
        })
        count += 1
    use_cases = [{"name": k, "journeys": v} for k, v in sorted(groups.items(), key=lambda kv: (kv[0] == "general", kv[0]))]
    return {"dir": str(root), "runs_dir": str(runs_dir()), "count": count, "runs": len(runs), "use_cases": use_cases}


# ── runs (the folders) ───────────────────────────────────────────────────────

def _dir_size(p: Path) -> int:
    total = 0
    for f in p.rglob("*"):
        try:
            if f.is_file():
                total += f.stat().st_size
        except OSError:
            pass
    return total


def _summary(folder: Path) -> Optional[dict[str, Any]]:
    """A run folder's summary: ``run.json`` when the driver wrote one, else read from the trajectory."""
    traj_path = folder / "trajectory.json"
    run_path = folder / "run.json"
    if not traj_path.is_file() and not run_path.is_file():
        return None
    out: dict[str, Any] = {"run": folder.name}
    try:
        if run_path.is_file():
            out.update(json.loads(run_path.read_text(encoding="utf-8")))
        elif traj_path.is_file():
            t = json.loads(traj_path.read_text(encoding="utf-8"))
            steps = t.get("step_results") or []
            out.update({
                "scenario_id": t.get("scenario_id"),
                "started_at": t.get("started_at"),
                "finished_at": t.get("finished_at"),
                "overall_pass": t.get("overall_pass"),
                "bucket": t.get("terminal_bucket"),
                "steps_run": len(steps),
                "steps_passed": sum(1 for s in steps if s.get("passed")),
                "llm_calls": sum(int(((s.get("runner_notes") or {}).get("llm") or {}).get("calls") or 0)
                                 for s in steps),
            })
    except Exception:  # noqa: BLE001 - an unreadable run is listed as such
        out["error"] = "unreadable"
    out["run"] = folder.name
    out["bytes"] = _dir_size(folder)
    out.setdefault("started_at", time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(folder.stat().st_mtime)))
    return out


def _all_runs() -> list[dict[str, Any]]:
    root = runs_dir()
    if not root.is_dir():
        return []
    runs = [s for s in (_summary(p) for p in root.iterdir() if p.is_dir()) if s]
    runs.sort(key=lambda r: str(r.get("started_at") or ""), reverse=True)
    return runs


def _run_folder(name: str) -> Optional[Path]:
    if not name or not _SAFE.match(name) or name.startswith("."):
        return None
    p = runs_dir() / name
    return p if p.is_dir() else None


def get_run(name: str) -> Optional[dict[str, Any]]:
    folder = _run_folder(name)
    if folder is None:
        return None
    out = _summary(folder) or {"run": name}
    try:
        out["trajectory"] = json.loads((folder / "trajectory.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        out["trajectory"] = None
    out["files"] = [{"name": f.relative_to(folder).as_posix(), "bytes": f.stat().st_size}
                    for f in sorted(folder.rglob("*")) if f.is_file()]
    return out


def get_run_file(name: str, file: str) -> Optional[Any]:
    """One JSON file inside a run folder (a step's saved response), never a path outside it."""
    folder = _run_folder(name)
    if folder is None or not file or ".." in file.split("/") or file.startswith("/") or not file.endswith(".json"):
        return None
    p = folder / file
    if not p.is_file() or folder.resolve() not in p.resolve().parents:
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None


# ── storage and clean-up ─────────────────────────────────────────────────────

def _content_reports_dir() -> Path:
    from conjecture_behaviour_runner.content_reports import reports_dir

    return reports_dir()


def storage() -> dict[str, Any]:
    """What each managed directory holds, so a person can decide what to clear."""
    runs = _all_runs()
    reports_root = _content_reports_dir()
    reports = sorted(reports_root.glob("*.json")) if reports_root.is_dir() else []
    oldest = min((str(r.get("started_at") or "") for r in runs), default=None)
    return {
        "journey_runs": {"dir": str(runs_dir()), "count": len(runs), "bytes": sum(r.get("bytes", 0) for r in runs),
                         "oldest": oldest},
        "content_reports": {"dir": str(reports_root), "count": len(reports),
                            "bytes": sum(p.stat().st_size for p in reports)},
    }


def cleanup(*, keep_last: Optional[int] = None, older_than_days: Optional[float] = None,
            everything: bool = False, include_reports: bool = True, dry_run: bool = True) -> dict[str, Any]:
    """Delete run folders (and content reports) — never anything outside the managed directories.

    A run goes when it is older than ``older_than_days``, or beyond the newest ``keep_last`` runs of its
    journey, or when ``everything`` is set. With no rule nothing is deleted. ``dry_run`` (the default)
    reports what would go without deleting it.
    """
    if not everything and keep_last is None and older_than_days is None:
        return {"ok": False, "error": "say what to delete: keep_last, older_than_days or everything"}
    cutoff = time.time() - older_than_days * 86400 if older_than_days is not None else None
    doomed: list[tuple[Path, int, str]] = []
    root = runs_dir()
    if root.is_dir():
        seen: dict[str, int] = {}
        folders = sorted((p for p in root.iterdir() if p.is_dir()), key=lambda p: p.stat().st_mtime, reverse=True)
        for p in folders:
            s = _summary(p) or {}
            key = str(s.get("journey") or s.get("scenario_id") or p.name)
            seen[key] = seen.get(key, 0) + 1
            if (everything or (cutoff is not None and p.stat().st_mtime < cutoff)
                    or (keep_last is not None and seen[key] > keep_last)):
                doomed.append((p, _dir_size(p), "run"))
    if include_reports:
        rroot = _content_reports_dir()
        if rroot.is_dir():
            seen_r: dict[str, int] = {}
            for p in sorted(rroot.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
                kind = re.sub(r"-\d{8}T?\d{6}.*$", "", p.stem)
                seen_r[kind] = seen_r.get(kind, 0) + 1
                if (everything or (cutoff is not None and p.stat().st_mtime < cutoff)
                        or (keep_last is not None and seen_r[kind] > keep_last)):
                    doomed.append((p, p.stat().st_size, "report"))
    freed = 0
    if not dry_run:
        managed = [runs_dir().resolve(), _content_reports_dir().resolve()]
        for path, size, _ in doomed:
            real = path.resolve()
            if not any(m in real.parents for m in managed):
                continue  # never outside a managed directory, whatever a symlink says
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)
            freed += size
    return {
        "ok": True,
        "dry_run": dry_run,
        "runs": sum(1 for _, _, k in doomed if k == "run"),
        "reports": sum(1 for _, _, k in doomed if k == "report"),
        "bytes": sum(s for _, s, _ in doomed),
        "freed": freed,
        "items": [{"name": p.name, "kind": k, "bytes": s} for p, s, k in doomed[:200]],
    }
