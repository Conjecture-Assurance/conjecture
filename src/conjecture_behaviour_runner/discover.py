"""Script discovery for the CLI runner."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator, Sequence

from conjecture_behaviour_runner.script import ConjectureScript, script_from_dict


def iter_script_paths(
    roots: Sequence[str | Path],
    *,
    pattern: str = "*.json",
) -> Iterator[Path]:
    for root in roots:
        p = Path(root)
        if p.is_file() and p.suffix in {".json", ".yaml", ".yml"}:
            yield p
            continue
        if p.is_dir():
            yield from sorted(p.rglob(pattern))
            for yaml_pat in ("*.yaml", "*.yml"):
                yield from sorted(p.rglob(yaml_pat))


def _read(path: Path) -> object:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in {".yaml", ".yml"}:
        import yaml

        return yaml.safe_load(text)
    return json.loads(text)


def load_script_path(path: Path) -> ConjectureScript:
    data = _read(path)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be a mapping")
    return script_from_dict(data)


# A file is a script when it says so: a mapping with turns or a script id. Anything else under a
# scripts folder (a report, a freeze, a trajectory) is not one, and is counted, not run.
_SCRIPT_MARKERS = ("turns", "script_id")


def discover_scripts_with_skips(
    roots: Sequence[str | Path],
    *,
    tags: Sequence[str] = (),
    script_id_prefix: str = "",
) -> tuple[list[tuple[Path, ConjectureScript]], list[dict[str, str]]]:
    """Load scripts under roots and say what was not loaded, and why.

    Each skipped file is ``{"path", "reason", "kind"}``: kind ``error`` is a file that is meant to
    be a script (or cannot be read at all) and did not load — a check that never ran, which a run
    must report; kind ``not_a_script`` is a readable file that is not a script."""
    seen: set[Path] = set()
    out: list[tuple[Path, ConjectureScript]] = []
    skipped: list[dict[str, str]] = []
    for path in iter_script_paths(roots):
        path = path.resolve()
        if path in seen:
            continue
        seen.add(path)
        try:
            data = _read(path)
        except Exception as exc:  # noqa: BLE001 — the reason is reported, never swallowed
            skipped.append({"path": str(path), "kind": "error", "reason": f"unreadable: {exc}"})
            continue
        if not isinstance(data, dict) or not any(k in data for k in _SCRIPT_MARKERS):
            skipped.append({"path": str(path), "kind": "not_a_script", "reason": "no turns or script_id"})
            continue
        try:
            script = script_from_dict(data)
        except Exception as exc:  # noqa: BLE001
            skipped.append({"path": str(path), "kind": "error", "reason": f"not a valid script: {exc}"})
            continue
        if script_id_prefix and not script.script_id.startswith(script_id_prefix):
            continue
        if tags:
            stags = set(script.tags)
            if not all(t in stags for t in tags):
                continue
        out.append((path, script))
    return out, skipped


def discover_scripts(
    roots: Sequence[str | Path],
    *,
    tags: Sequence[str] = (),
    script_id_prefix: str = "",
) -> list[tuple[Path, ConjectureScript]]:
    """Load scripts under roots; optional tag filter (all tags must match). What was not loaded is
    dropped here; ``discover_scripts_with_skips`` reports it."""
    return discover_scripts_with_skips(roots, tags=tags, script_id_prefix=script_id_prefix)[0]
