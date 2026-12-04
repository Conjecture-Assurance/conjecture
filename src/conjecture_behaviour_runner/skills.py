"""Skills — the assurance method, as procedures a coding agent can follow (spec §37).

A skill is a ``SKILL.md`` (the format coding agents already load: frontmatter ``name`` and
``description``, then the procedure). Conjecture adds a ``metadata`` block: the method ``stages`` it
serves, a ``version``, and ``draws_on`` — the kinds of engineering context it reads. Skills come
from two places: the ones that ship with Conjecture, and the project's own (``skills:`` in the
project file, default ``assurance/skills``). Skills are built over time from practice; a new one
arrives as a proposal and a person decides.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Optional

import yaml

__all__ = ["stages", "list_skills", "get_skill", "project_skills_dir", "method", "render"]

_HERE = Path(__file__).resolve().parent
_NAME = re.compile(r"^[a-z][a-z0-9-]*$")


def stages() -> list[dict[str, Any]]:
    doc = yaml.safe_load((_HERE / "knowledge" / "method.yaml").read_text(encoding="utf-8")) or {}
    return list(doc.get("stages") or [])


def _parse(path: Path, provenance: str) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    meta: dict[str, Any] = {}
    body = text
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            meta = yaml.safe_load(text[3:end]) or {}
            body = text[end + 4:].lstrip("\n")
    md = meta.get("metadata") or {}
    problems = []
    name = str(meta.get("name") or path.parent.name)
    if not _NAME.match(name):
        problems.append("name must be lower-case words joined by hyphens")
    if not meta.get("description"):
        problems.append("no description (an agent decides whether to load a skill from it)")
    known = {s["key"] for s in stages()}
    st = [str(s) for s in (md.get("stages") or [])]
    problems += [f"unknown stage {s!r}" for s in st if s not in known]
    if not st:
        problems.append("names no method stage")
    from conjecture_behaviour_runner.registry import CONTEXT_KINDS
    problems += [f"draws_on names an unknown context kind {k!r}" for k in (md.get("draws_on") or [])
                 if str(k) not in CONTEXT_KINDS]
    return {"name": name, "description": str(meta.get("description") or ""), "stages": st,
            "version": str(md.get("version") or ""), "foundation": bool(md.get("foundation")), "draws_on": [str(x) for x in (md.get("draws_on") or [])],
            "provenance": provenance, "path": str(path), "body": body, "problems": problems}


def project_skills_dir(project: Optional[str] = None) -> Optional[Path]:
    try:
        from conjecture_behaviour_runner.registry import load_project
        proj = load_project(Path(project) if project else None)
    except Exception:  # noqa: BLE001 — no project: only the shipped skills
        return None
    if proj.file is None:
        return None
    try:
        raw = yaml.safe_load(proj.file.read_text(encoding="utf-8")) or {}
    except Exception:  # noqa: BLE001
        raw = {}
    return proj.root / str((raw.get("skills") if isinstance(raw, dict) else None) or "assurance/skills")


def render(name: str, description: str, stages_: list[str], body: str, version: str = "1",
           draws_on: Optional[list[str]] = None) -> str:
    """A SKILL.md from its parts (used when an accepted skill proposal is applied)."""
    meta = {"name": name, "description": " ".join(description.split()),
            "metadata": {"stages": list(stages_), "version": str(version), "draws_on": list(draws_on or [])}}
    return "---\n" + yaml.safe_dump(meta, sort_keys=False, width=100) + "---\n\n" + body.strip() + "\n"


def list_skills(project: Optional[str] = None) -> list[dict[str, Any]]:
    out = [_parse(p, "conjecture") for p in sorted((_HERE / "skills").glob("*/SKILL.md"))]
    d = project_skills_dir(project)
    if d and d.is_dir():
        out += [_parse(p, "local") for p in sorted(d.glob("*/SKILL.md"))]
    return out


def get_skill(name: str, project: Optional[str] = None) -> Optional[dict[str, Any]]:
    return next((s for s in list_skills(project) if s["name"] == name), None)


def method(project: Optional[str] = None) -> dict[str, Any]:
    """The method with its skills: each stage, the skills that serve it, and whether it has none of
    its own."""
    sk = list_skills(project)
    rows = []
    for s in stages():
        mine = [{k: x[k] for k in ("name", "description", "version", "provenance", "draws_on", "foundation")}
                for x in sk if s["key"] in x["stages"]]
        rows.append({**s, "skills": mine, "gap": not mine})
    # a foundation skill (reading the project's engineering discipline) is used in every stage but
    # does not by itself teach any stage, so it never closes a stage's gap
    for r in rows:
        r["gap"] = not any(not x["foundation"] for x in r["skills"])
    return {"foundation": [x["name"] for x in sk if x["foundation"]], "stages": rows, "skills": [{k: v for k, v in x.items() if k != "body"} for x in sk],
            "covered": sum(not r["gap"] for r in rows), "total": len(rows),
            "project_skills_dir": _rel(project_skills_dir(project), project)}


def _rel(d: Optional[Path], project: Optional[str]) -> str:
    if d is None:
        return ""
    from conjecture_behaviour_runner.registry import load_project
    root = load_project(Path(project) if project else None).root
    return str(d.relative_to(root)) if d.is_relative_to(root) else str(d)
