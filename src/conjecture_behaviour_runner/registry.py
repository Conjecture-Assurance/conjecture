"""A project's assurance sources, read from Git: ``conjecture.yaml`` and the files it names.

Git owns declarative knowledge (spec §31). Each Conjecture user keeps their own failure modes and
their own categories; the packs they adopt from the library sit beside them with provenance. This
module only READS and validates the files. ``store.sync`` applies them to the database.

``conjecture.yaml`` (at the root of the assessed system, or named by ``CONJECTURE_PROJECT``)::

    project: my-org                 # optional; defaults to the folder name
    system: my-agent
    packs:                          # library knowledge adopted (a path, or a name under
      - conversational_stateful     #   CONJECTURE_PACKS_DIR)
    registries:                     # the project's own failure modes
      - path: assurance/failure-modes.yaml
    categories:                     # optional: your own domains and families
      domains:  [{key: cognition, label: Cognition}]
      families: [{key: my_family, label: My family, domain: cognition}]
    engineering_context:            # documented guidance (AGENTS.md, CLAUDE.md, OpenSpec, ...)
      - path: AGENTS.md
        kind: agent_instructions

A registry file is ``entries: [...]`` (or a bare list). Each entry needs ``id`` and a name
(``failure_mode`` or ``name``); everything else is kept as metadata. When categories are not
declared they are taken from the entries' ``dimension`` and ``failure_family`` values.
"""
from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

__all__ = ["Project", "load_project", "find_project_file", "init_project", "available_packs", "PROJECT_FILE"]

PROJECT_FILE = "conjecture.yaml"
_ID = re.compile(r"^[a-z][a-z0-9_]*$")
_KNOWN_KEYS = {"id", "failure_mode", "name", "law", "definition", "dimension", "domain",
               "failure_family", "context", "verified_by", "requires"}
ACCESS = ("white_box", "grey_box", "black_box")
# The default parts of an engineering context (spec §25). A project may relabel them or add its own
# under `engineering_context_parts` in conjecture.yaml; a source's `kind` names one of the parts.
DEFAULT_CONTEXT_PARTS = [
    {"key": "constitution", "label": "Engineering constitution", "description": "Principles, doctrine, architectural laws and non-negotiable constraints", "rule_section": "principle"},
    {"key": "practices", "label": "Engineering practices", "description": "Development methodology, specification practice, design and change management", "rule_section": "practice"},
    {"key": "guidance", "label": "Engineering guidance", "description": "Coding standards, construction rules and preferred patterns", "rule_section": "constraint"},
    {"key": "agent_instructions", "label": "Agent instructions", "description": "Instructions coding agents work under (AGENTS.md, CLAUDE.md)"},
    {"key": "governance", "label": "Engineering governance", "description": "Change authority, review requirements, approvals and exceptions", "rule_section": "governance"},
    {"key": "remediation", "label": "Remediation discipline", "description": "How defects are diagnosed, corrected and structurally mitigated", "rule_section": "remediation"},
    {"key": "verification", "label": "Verification requirements", "description": "Acceptance criteria, regression protection, evidence and release requirements", "rule_section": "verification"},
]
CONTEXT_KINDS = tuple(p["key"] for p in DEFAULT_CONTEXT_PARTS) + ("other",)


def _yaml():
    try:
        import yaml  # type: ignore
    except ImportError as e:  # pragma: no cover
        raise RuntimeError("PyYAML is required: pip install 'conjecture-behaviour-runner[platform]'") from e
    return yaml


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", (text or "").lower()).strip("_")


@dataclass
class Project:
    root: Path
    file: Optional[Path]
    project: str
    system: str
    modes: list[dict[str, Any]] = field(default_factory=list)
    categories: list[dict[str, Any]] = field(default_factory=list)
    sources: list[dict[str, Any]] = field(default_factory=list)
    context: list[dict[str, Any]] = field(default_factory=list)
    rules: list[dict[str, Any]] = field(default_factory=list)
    profile: dict[str, Any] = field(default_factory=dict)
    pack_categories: list[tuple[str, Any]] = field(default_factory=list)
    context_parts: list[dict[str, Any]] = field(default_factory=lambda: [dict(p) for p in DEFAULT_CONTEXT_PARTS])
    problems: list[str] = field(default_factory=list)
    # The problems that name a check which does not exist. They stay in ``problems`` for
    # ``registry check``; a gate reports them as missing evidence rather than distrusting the project.
    dangling: list[str] = field(default_factory=list)

    def summary(self) -> dict[str, Any]:
        by_prov: dict[str, int] = {}
        for m in self.modes:
            by_prov[m["provenance"]] = by_prov.get(m["provenance"], 0) + 1
        return {"project": self.project, "system": self.system, "file": str(self.file) if self.file else None,
                "failure_modes": len(self.modes), "by_provenance": by_prov,
                "categories": {k: sum(1 for c in self.categories if c["kind"] == k) for k in ("domain", "family")},
                "context_parts": self.context_parts,
                "constitution_rules": {s: sum(1 for r in self.rules if r["status"] == s) for s in ("documented", "enforced")},
                "sources": self.sources, "engineering_context": self.context, "problems": self.problems}


def find_project_file(start: Optional[Path] = None) -> Optional[Path]:
    env = os.getenv("CONJECTURE_PROJECT")
    if env:
        p = Path(env).expanduser()
        return p if p.is_file() else (p / PROJECT_FILE if (p / PROJECT_FILE).is_file() else None)
    here = (start or Path.cwd()).resolve()
    for d in (here, *here.parents):
        if (d / PROJECT_FILE).is_file():
            return d / PROJECT_FILE
    return None


def _read(path: Path) -> tuple[Any, str]:
    raw = path.read_bytes()
    return _yaml().safe_load(raw.decode("utf-8")), hashlib.sha256(raw).hexdigest()[:16]


def _pack_path(ref: str, root: Path) -> Optional[Path]:
    p = (root / ref)
    if p.is_file():
        return p
    if p.is_dir() and (p / "failure-modes.yaml").is_file():
        return p / "failure-modes.yaml"
    packs = os.getenv("CONJECTURE_PACKS_DIR")
    for base in ([Path(packs).expanduser()] if packs else []) + [Path(__file__).parent / "packs"]:
        for cand in (base / ref / "failure-modes.yaml", base / f"{ref}.yaml"):
            if cand.is_file():
                return cand
    return None


def _entries(doc: Any) -> list[Any]:
    if isinstance(doc, list):
        return doc
    if isinstance(doc, dict) and isinstance(doc.get("entries"), list):
        return doc["entries"]
    return []


def _load_modes(proj: Project, path: Path, provenance: str, kind: str, ref: str) -> None:
    try:
        doc, digest = _read(path)
    except (OSError, ValueError) as e:
        proj.problems.append(f"{ref}: cannot read ({e.__class__.__name__})")
        return
    entries = _entries(doc)
    if isinstance(doc, dict) and isinstance(doc.get("categories"), dict) and provenance != "local":
        proj.pack_categories.append((provenance, doc["categories"]))
    if not entries:
        proj.problems.append(f"{ref}: no entries")
    loaded = 0
    seen = {m["key"]: i for i, m in enumerate(proj.modes)}
    for i, e in enumerate(entries):
        if not isinstance(e, dict):
            proj.problems.append(f"{ref}: entry {i} is not a mapping")
            continue
        key, name = str(e.get("id") or ""), e.get("failure_mode") or e.get("name")
        if not _ID.match(key):
            proj.problems.append(f"{ref}: entry {i} has no valid id (lower_snake_case)")
            continue
        if not name:
            proj.problems.append(f"{ref}: {key} has no name (failure_mode or name)")
            continue
        # verified_by (spec §32 O4): the checks that prove the mode is held — any kind of check
        # (a test file, an eval, a scenario). A registry's own `regressions:` list is read as the same.
        checks = [str(c) for c in (e.get("verified_by") or e.get("regressions") or []) if c]
        mode = {"key": key, "name": str(name), "definition": e.get("law") or e.get("definition"),
                "domain": e.get("dimension") or e.get("domain"), "family": e.get("failure_family"),
                "context": e.get("context"), "provenance": provenance, "source": ref, "overrides": None,
                "verified_by": checks,
                "requires": [str(c) for c in (e.get("requires") or [])],
                "metadata": {k: v for k, v in e.items() if k not in _KNOWN_KEYS}}
        unknown = [c for c in mode["requires"] if c not in taxonomy()["capabilities"]]
        if unknown:
            proj.problems.append(f"{ref}: {key} requires an unknown capability: {', '.join(unknown)}")
        if key in seen:
            prior = proj.modes[seen[key]]
            if prior["provenance"] == provenance:
                proj.problems.append(f"{ref}: {key} is defined twice")
                continue
            mode["overrides"] = prior["provenance"]  # a local entry overrides a pack's definition
            proj.modes[seen[key]] = mode
        else:
            seen[key] = len(proj.modes)
            proj.modes.append(mode)
        loaded += 1
    proj.sources.append({"kind": kind, "ref": ref, "digest": digest, "entries": loaded})


def _categories(proj: Project, declared: Any) -> None:
    """Pack categories first, then the project's own (which override a pack's label), then derived."""
    cats: dict[tuple[str, str], dict[str, Any]] = {}
    for provenance, block in [*proj.pack_categories, ("local", declared)]:
        if not isinstance(block, dict):
            continue
        for kind, plural in (("domain", "domains"), ("family", "families")):
            for c in block.get(plural) or []:
                if isinstance(c, str):
                    c = {"label": c}
                key = c.get("key") or _slug(c.get("label", ""))
                if not key:
                    proj.problems.append(f"categories.{plural}: an item has no key or label")
                    continue
                cats[(kind, key)] = {"kind": kind, "key": key, "label": c.get("label") or key,
                                     "parent": c.get("domain"), "description": c.get("description"),
                                     "provenance": provenance}
    for m in proj.modes:  # undeclared values become categories, labelled as written
        if m["domain"] and ("domain", m["domain"]) not in cats:
            cats[("domain", m["domain"])] = {"kind": "domain", "key": m["domain"], "label": m["domain"].title(),
                                            "parent": None, "description": None, "provenance": "derived"}
        if m["family"]:
            fk = _slug(m["family"])
            if ("family", fk) not in cats:
                cats[("family", fk)] = {"kind": "family", "key": fk, "label": m["family"], "parent": m["domain"],
                                        "description": None, "provenance": "derived"}
            m["family"] = fk
    proj.categories = list(cats.values())


def load_project(path: Optional[Path] = None) -> Project:
    """Read ``conjecture.yaml`` and every source it names. Never raises on bad content: each
    problem is listed in ``Project.problems`` so ``registry check`` can show all of them."""
    f = Path(path) if path else find_project_file()
    if f is None:
        root = Path.cwd()
        return Project(root=root, file=None, project=root.name, system=root.name,
                       problems=[f"no {PROJECT_FILE} found (run: conjecture registry init)"])
    root = f.parent
    try:
        cfg, _ = _read(f)
    except (OSError, ValueError) as e:
        return Project(root=root, file=f, project=root.name, system=root.name,
                       problems=[f"{f.name}: cannot read ({e.__class__.__name__})"])
    cfg = cfg or {}
    proj = Project(root=root, file=f, project=str(cfg.get("project") or root.name),
                   system=str(cfg.get("system") or cfg.get("project") or root.name))
    prof = cfg.get("profile") or {}
    if not isinstance(prof, dict):
        proj.problems.append("profile: must be a mapping")
        prof = {}
    if prof.get("access") and prof["access"] not in ACCESS:
        proj.problems.append(f"profile.access {prof['access']!r} is not one of {', '.join(ACCESS)}")
    proj.profile = prof
    for ref in cfg.get("packs") or []:
        ref = ref.get("path") if isinstance(ref, dict) else str(ref)
        p = _pack_path(ref, root)
        if p is None:
            proj.problems.append(f"pack {ref}: not found (a path, or a name under CONJECTURE_PACKS_DIR)")
            continue
        _load_modes(proj, p, f"pack:{Path(ref).stem if '/' in ref else ref}", "pack", ref)
    for r in cfg.get("registries") or []:
        ref = r.get("path") if isinstance(r, dict) else str(r)
        p = root / ref
        if not p.is_file():
            proj.problems.append(f"registry {ref}: file not found")
            continue
        _load_modes(proj, p, "local", "registry", ref)
    _categories(proj, cfg.get("categories"))
    parts = {p["key"]: p for p in proj.context_parts}
    for i, part in enumerate(cfg.get("engineering_context_parts") or []):
        if not isinstance(part, dict) or not _ID.match(str(part.get("key") or "")):
            proj.problems.append(f"engineering_context_parts: item {i} needs a key (lower_snake_case)")
            continue
        parts[part["key"]] = {**parts.get(part["key"], {}), **{k: v for k, v in part.items() if v is not None}}
    proj.context_parts = list(parts.values())
    kinds = set(parts) | {"other"}
    for c in cfg.get("engineering_context") or []:
        c = c if isinstance(c, dict) else {"path": str(c)}
        ref, kind = str(c.get("path") or ""), c.get("kind") or "other"
        if kind not in kinds:
            proj.problems.append(f"engineering_context {ref}: kind {kind!r} is not a declared part ({', '.join(sorted(kinds))})")
        p = root / ref
        entry = {"kind": kind, "ref": ref, "exists": p.is_file(), "status": "documented"}
        if p.is_file():
            raw = p.read_bytes()
            entry.update(digest=hashlib.sha256(raw).hexdigest()[:16], bytes=len(raw))
            if kind == "constitution" and p.suffix in (".yaml", ".yml"):
                entry["rules"] = _load_rules(proj, p, ref)
        else:
            proj.problems.append(f"engineering_context {ref}: file not found")
        proj.context.append(entry)
    return proj


SECTIONS = ("principle", "constraint", "remediation", "verification", "practice", "governance")
ENFORCEMENT = ("required", "recommended", "advisory")


def _load_rules(proj: Project, path: Path, ref: str) -> int:
    """Constitution rules (spec §26). A rule is DOCUMENTED until a named check exists for it,
    then ENFORCED; EVIDENCED is decided later, from evidence records, never from this file."""
    try:
        doc, _ = _read(path)
    except (OSError, ValueError) as e:
        proj.problems.append(f"{ref}: cannot read ({e.__class__.__name__})")
        return 0
    rules = (doc or {}).get("rules") if isinstance(doc, dict) else doc
    n = 0
    for i, r in enumerate(rules or []):
        if not isinstance(r, dict) or not _ID.match(str(r.get("id") or "")) or not r.get("principle"):
            proj.problems.append(f"{ref}: rule {i} needs an id (lower_snake_case) and a principle")
            continue
        enforcement = r.get("enforcement") or "advisory"
        if enforcement not in ENFORCEMENT:
            proj.problems.append(f"{ref}: {r['id']} enforcement {enforcement!r} is not one of {', '.join(ENFORCEMENT)}")
        section = r.get("section") or "principle"
        if section not in SECTIONS:
            proj.problems.append(f"{ref}: {r['id']} section {section!r} is not one of {', '.join(SECTIONS)}")
        checks = [str(c) for c in (r.get("enforced_by") or [])]
        from conjecture_behaviour_runner.evidence import check_exists
        missing = [c for c in checks if not check_exists(proj.root, c)]
        for c in missing:
            proj.problems.append(f"{ref}: {r['id']} names a check that does not exist: {c}")
            proj.dangling.append(proj.problems[-1])
        present = [c for c in checks if c not in missing]
        # guards (spec §32 O3): the failure modes this rule prevents — ids in the project's registry.
        known = {m["key"] for m in proj.modes}
        guards = [str(g) for g in (r.get("guards") or [])]
        for g in guards:
            if g not in known:
                proj.problems.append(f"{ref}: {r['id']} guards an unknown failure mode: {g}")
        proj.rules.append({"key": r["id"], "version": str(r.get("version") or "1"), "domain": r.get("domain"),
                           "section": section, "principle": " ".join(str(r["principle"]).split()),
                           "applicability": r.get("applicability") or [], "enforcement": enforcement,
                           "verification": r.get("verification") or [], "enforced_by": present,
                           # named but absent: the release gate reports these as missing evidence
                           "enforced_by_missing": missing,
                           "status": "enforced" if present else "documented", "source": ref,
                           "guards": [g for g in guards if g in known],
                           "source_section": r.get("source_section")})
        n += 1
    return n


_STARTER_PROJECT = """\
# Conjecture project file. Git owns this; `conjecture registry sync` applies it to the database.
system: {system}
packs: []                     # e.g. [conversational_stateful] once a pack is installed
registries:
  - path: assurance/failure-modes.yaml
categories:                   # your own domains and families (optional)
  domains:
    - {{key: cognition, label: Cognition}}
    - {{key: knowledge, label: Knowledge}}
    - {{key: operations, label: Operations}}
    - {{key: governance, label: Governance}}
  families: []
engineering_context: []       # e.g. [{{path: AGENTS.md, kind: agent_instructions}}]
"""

_STARTER_REGISTRY = """\
# Your failure modes. One entry per named way your system fails.
entries:
  - id: example_failure_mode
    failure_mode: Example failure mode
    law: What must stay true, stated so a test can fail it.
    dimension: cognition
    failure_family: Example family
"""


def init_project(directory: Path, system: Optional[str] = None) -> list[Path]:
    """Write a starter ``conjecture.yaml`` and own registry; never overwrites."""
    directory = Path(directory)
    written = []
    pf = directory / PROJECT_FILE
    if not pf.exists():
        pf.write_text(_STARTER_PROJECT.format(system=system or directory.resolve().name), encoding="utf-8")
        written.append(pf)
    rf = directory / "assurance" / "failure-modes.yaml"
    if not rf.exists():
        rf.parent.mkdir(parents=True, exist_ok=True)
        rf.write_text(_STARTER_REGISTRY, encoding="utf-8")
        written.append(rf)
    return written


def available_packs() -> list[dict[str, Any]]:
    """Packs installed with Conjecture and under CONJECTURE_PACKS_DIR: name, title, size, context."""
    packs_env = os.getenv("CONJECTURE_PACKS_DIR")
    bases = ([Path(packs_env).expanduser()] if packs_env else []) + [Path(__file__).parent / "packs"]
    out, seen = [], set()
    for base in bases:
        for f in sorted(base.glob("*/failure-modes.yaml")) if base.is_dir() else []:
            name = f.parent.name
            if name in seen:
                continue
            seen.add(name)
            try:
                doc, digest = _read(f)
            except (OSError, ValueError):
                continue
            doc = doc if isinstance(doc, dict) else {}
            out.append({"name": name, "title": doc.get("title") or name.replace("_", " "),
                        "version": doc.get("version"), "context": doc.get("context"),
                        "failure_modes": len(_entries(doc)), "digest": digest,
                        "installed_with": "conjecture" if base == bases[-1] else "CONJECTURE_PACKS_DIR"})
    return out


_TAXONOMY: dict[str, Any] = {}


def taxonomy() -> dict[str, Any]:
    """The library taxonomy (knowledge/taxonomy.yaml): capabilities and the common system types."""
    if not _TAXONOMY:
        doc = _yaml().safe_load((Path(__file__).parent / "knowledge" / "taxonomy.yaml").read_text(encoding="utf-8"))
        _TAXONOMY.update(capabilities=doc.get("capabilities") or {}, system_types=doc.get("system_types") or {})
    return _TAXONOMY


def applicability(requires: list[str], profile: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """Which system types a mode applies to (a type has every required capability), and whether it
    applies to this system (its profile declares every required capability true). Undeclared
    capabilities leave ``applies_to_system`` as None: unknown, not no. (Not the registry's own
    ``applies_to``, which names surface families.)"""
    tx, req = taxonomy(), set(requires or [])
    types = [k for k, t in tx["system_types"].items() if req <= set(t.get("capabilities") or [])]
    caps = (profile or {}).get("capabilities") or {}
    if any(caps.get(c) is False for c in req):
        here: Optional[bool] = False
    elif all(caps.get(c) is True for c in req):
        here = True
    else:
        here = None
    return {"system_types": types, "applies_to_system": here}
