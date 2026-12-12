"""What accepting a project-file proposal changes, in the terms a reviewer decides on.

A project-file proposal carries a whole revised ``conjecture.yaml``; its diff is text. This reads the
current file and the proposed one and says what moves: which knowledge sources are declared or
dropped (and what each holds), which checks are bound, rebound or unbound, which other parts of the
declaration change, and what the acceptance becomes (the next baseline version). Nothing here
decides or writes; it is the reviewer's summary, the diff stays the record.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import yaml

from . import yaml_io
from .registry import project_root

# The parts of a project file summarised by item; every other top-level key is reported as a whole.
_ITEMIZED = ("registries", "checks")


_PARSED: dict[str, bytes] = {}


def _load(text: str) -> dict[str, Any]:
    """The project file a text holds. It depends on the text alone, so each text is parsed once;
    every caller gets its own copy."""
    import hashlib
    import pickle
    key = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if key not in _PARSED:
        try:
            doc = yaml_io.safe_load(text) or {}
        except yaml.YAMLError:
            doc = {}
        if len(_PARSED) > 256:
            _PARSED.clear()
        _PARSED[key] = pickle.dumps(doc if isinstance(doc, dict) else {})
    return pickle.loads(_PARSED[key])


def _paths(doc: dict[str, Any]) -> list[str]:
    out = []
    for r in doc.get("registries") or []:
        p = r.get("path") if isinstance(r, dict) else r
        if isinstance(p, str) and p:
            out.append(p)
    return out


def _source(root: Path, path: str) -> dict[str, Any]:
    """What a declared knowledge source holds: its entries, how many only attach to entries defined
    elsewhere, and its links by relation."""
    out: dict[str, Any] = {"path": path}
    f = root / path
    if not f.is_file():
        return {**out, "exists": False}
    try:
        doc = yaml_io.safe_load(f.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return {**out, "exists": True, "readable": False}
    entries: list[dict[str, Any]] = []
    for v in (doc.values() if isinstance(doc, dict) else [doc]):
        if isinstance(v, list):
            entries += [e for e in v if isinstance(e, dict)]
    links: dict[str, int] = {}
    attach = 0
    for e in entries:
        lists = {k: v for k, v in e.items() if isinstance(v, list) and all(isinstance(x, str) for x in v)}
        for k, v in lists.items():
            links[k] = links.get(k, 0) + len(v)
        if set(e) - set(lists) <= {"id", "key"}:
            attach += 1
    return {**out, "exists": True, "entries": len(entries), "attachment_only": attach, "links": links}


def _checks(doc: dict[str, Any]) -> dict[str, Any]:
    out = {}
    for c in doc.get("checks") or []:
        if isinstance(c, dict) and c.get("uses"):
            out[str(c["uses"])] = {k: v for k, v in c.items() if k != "uses"}
    return out


def project_file_effect(file: Optional[str], content: str) -> dict[str, Any]:
    """The change from the project file as it stands to ``content``, by part."""
    if not file:
        return {}
    f = Path(file)
    try:
        before = _load(f.read_text(encoding="utf-8"))
    except OSError:
        before = {}
    after = _load(content)
    if not after:
        return {"readable": False}
    root = project_root(f)
    pb, pa = _paths(before), _paths(after)
    cb, ca = _checks(before), _checks(after)
    keys = sorted((set(before) | set(after)) - set(_ITEMIZED))
    return {
        "readable": True,
        "sources": {"added": [_source(root, p) for p in pa if p not in pb],
                    "removed": [{"path": p} for p in pb if p not in pa]},
        "checks": {"added": sorted(set(ca) - set(cb)), "removed": sorted(set(cb) - set(ca)),
                   "changed": sorted(k for k in set(ca) & set(cb) if ca[k] != cb[k])},
        "parts": {"added": [k for k in keys if k not in before],
                  "removed": [k for k in keys if k not in after],
                  "changed": [k for k in keys if k in before and k in after and before[k] != after[k]]},
        "baseline": _next_baseline(file),
    }


def _next_baseline(file: str) -> dict[str, Any]:
    try:
        from .campaigns import baseline_versions
        vs = baseline_versions(file)
    except Exception:  # noqa: BLE001 — no operational store: say nothing about versions
        return {}
    return {"current": vs[0]["version"] if vs else None, "next": (vs[0]["version"] + 1) if vs else 1}
