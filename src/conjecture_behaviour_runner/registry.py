"""A project's assurance sources, read from Git: ``conjecture.yaml`` and the files it names.

Git owns declarative knowledge. Each Conjecture user keeps their own failure modes and
their own categories; the packs they adopt from the library sit beside them with provenance. This
module only READS and validates the files. ``store.sync`` applies them to the database.

``conjecture.yaml`` (named by ``CONJECTURE_PROJECT``, or found from the working folder upward,
either at the root of the assessed system or in its ``.conjecture/`` folder; see
``locate_project_file``). Every path it names resolves against the project root, which is the
folder above ``.conjecture/`` when the file is kept there::

    project: my-org                 # optional; defaults to the folder name
    system: my-agent
    packs:                          # library knowledge adopted (a path, or a name under
      - conversational_stateful     #   CONJECTURE_PACKS_DIR)
      # or, to leave some of a pack's entries out, each with its reason:
      # - name: conversational_stateful
      #   exclude: [{id: intentional_glossary, reason: we have no glossary}]
    registries:                     # the project's own failure modes
      - path: assurance/failure-modes.yaml
    categories:                     # optional: your own domains and families
      domains:  [{key: cognition, label: Cognition}]
      families: [{key: my_family, label: My family, definition: ..., status: proposed}]
      # or, from a file of their own: families: {path: assurance/families.yaml}
    programs:                       # optional: how the project assures each concern
      - id: authority
        name: Authority assurance
        concern: Decision rights and task ownership
        failure_modes: [act_reinterpreted]   # or leave out: members come from the evidence's label
      # or, from a file of their own: programs: {path: assurance/programs.yaml}
    engineering_context:            # documented guidance (AGENTS.md, CLAUDE.md, OpenSpec, ...)
      - path: AGENTS.md
        kind: agent_instructions

A registry file is ``entries: [...]`` (or a bare list). Each entry needs ``id`` and a name
(``failure_mode`` or ``name``); everything else is kept as metadata. An entry is a failure mode
unless its ``type`` says otherwise (``ENTRY_TYPES``: an invariant, an anti-pattern, an accepted
behaviour, a negative verification scenario, a threat, a hazard, ...). Entries of other types are
knowledge of their own: none of them needs a failure mode, and none is counted as one.

How an entry is classified, and who decided it::

    primary_domain: governance        # the responsibility the failure violates (``dimension`` and
    related_domains: [cognition]      #   ``domain`` are its earlier names)
    failure_family: Authority adjudication failure
    scope: implementation_specific    # optional; otherwise set by the conditions it needs (below)
    relations: [{type: specialises, to: unauthorised_ownership_transfer}]
    placement:                        # the classifications a person decided; the rest are draft
      primary_domain: {by: Jane, date: "2026-12-05", record: review notes}

A classification nobody decided is a *draft*, and every reader says so. A relation's type is one
of the vocabulary's relation types; each relation is served in both directions, so any entry opens
the entries that point at it.

**Scope** follows from the conditions a failure necessarily needs: ``requires`` lists capabilities
that must all be present, so an entry that requires one is capability-specific. With nothing
required, the scope is undetermined until the minimal agentic baseline is settled; a declared
``scope`` (implementation-specific, say) stands over the computed one.

**Families** are knowledge of their own, declared under ``categories.families`` (inline, or
``{path: file}``) with a definition, the boundary that decides membership (``includes``,
``excludes``, ``distinct_from: [{family, says}]``), a ``status`` a person decides (``proposed``
until ``established``), and optionally a domain and scope of their own. A family never takes a
domain or a scope from its members, and a member takes nothing from its family. Whether a family
is populated, incident-backed and verification-ready is computed. A family named by an entry but
never declared is listed as undeclared, with no definition.

A project never changes a pack's definition silently. Relating its own knowledge to an
adopted pack is declared, in one of four ways:

* **specialise**: a new id with ``specialises: <pack id>``, the project's form of the pack's entry;
  both stand, and the provenance is kept;
* **override**: the pack's id with ``overrides: {id: <pack id>, reason: ...}``; the project's
  definition replaces the pack's and is shown as a conflict, with its reason;
* **exclude**: ``exclude: [{id, reason}]`` on the pack in ``conjecture.yaml``; the foundation's
  entries likewise, under ``foundation: {exclude: [...]}``. An excluded entry is not assessed and
  is listed with its reason, never dropped silently;
* **attach requirements**: the pack's id with only ``verified_by`` and ``relations`` (and no other
  definition fields), which adds the project's checks to the pack's entry, and links it to the
  project's own entries (an adopted invariant guarding the project's failure mode), without
  touching its definition.

A local entry that reuses a pack's id in any other way is a problem in ``registry check``, and the
pack's definition stands.
"""
from __future__ import annotations

import copy
import hashlib
import os
import pickle
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Hashable, Optional

__all__ = ["Project", "load_project", "find_project_file", "locate_project_file", "project_file_in", "project_root",
           "available_packs", "PROJECT_FILE", "PROJECT_DIR", "PROJECT_FILE_KEYS"]

PROJECT_FILE = "conjecture.yaml"
# The project's own folder. Keeping conjecture.yaml in it is optional; it suits a container, which can
# mount the folder writable and see the current file after Git replaces it (a mounted single file
# stays bound to the file it was started on).
PROJECT_DIR = ".conjecture"
_ID = re.compile(r"^[a-z][a-z0-9_]*$")
_KNOWN_KEYS = {"id", "failure_mode", "name", "law", "definition", "dimension", "domain",
               "failure_family", "context", "verified_by", "requires", "requires_any", "specialises", "overrides",
               "type", "primary_domain", "related_domains", "scope", "placement", "relations", "properties",
               "subject_scope", "supersedes", "locus"}
# The fields that state what an entry IS. An entry that reuses a pack's id with any of them is
# a competing definition unless it declares the override; with none, it attaches requirements.
DEFINITION_KEYS = ("failure_mode", "name", "law", "definition", "dimension", "domain",
                   "failure_family", "context", "requires", "requires_any", "type", "primary_domain",
                   "related_domains", "scope", "placement", "relations", "properties", "subject_scope", "locus")
# The kinds of knowledge entry a registry holds. Each is a concept of the vocabulary. A failure mode
# is one kind among them, not the parent of the others.
# A verification requirement states what must be established, never how (that is a procedure). A
# contextual constraint restricts permissible behaviour in one context and may specialise a law; a
# law must hold throughout its declared scope. Kept apart.
ENTRY_TYPES = ("failure_mode", "invariant", "law", "principle", "anti_pattern", "control", "threat",
               "vulnerability", "exploit", "hazard", "accepted_behaviour", "negative_verification_scenario",
               "verification_requirement", "contextual_constraint", "mitigation", "architectural_pattern",
               "engineering_practice")
# How far a definition travels. Set by the conditions a failure necessarily needs; declared to
# override (implementation-specific is only ever declared). Foundational is measured against the
# minimal agentic baseline: a system with one or more agents, each a governable performer that
# reasons and exercises discretion and autonomy within granted authority to fulfil an assigned
# responsibility. A failure that needs nothing beyond that baseline is foundational.
SCOPES = ("foundational", "capability_specific", "architecture_specific", "implementation_specific")
# What an entry governs (vocabulary: subject_scope): the construction and operation of the system
# under assurance (system), how the work of building and changing it is conducted by people and
# coding agents (engineering), or how assurance of it is conducted and established (assurance). An
# entry may govern more than one. An anti-pattern of engineering with AI agents is engineering: it is
# not a failure mode of the system being built. Not a knowledge scope, which says how far a
# definition travels.
SUBJECT_SCOPES = ("system", "engineering", "assurance")
SUBJECT_SCOPED_TYPES = ("principle", "anti_pattern", "engineering_practice")
# Whose behaviour an anti-pattern is (vocabulary: anti_pattern_locus): a person's, an agent's, or
# neither alone but the way the two work together. Many AI-assisted engineering anti-patterns are the last.
ANTI_PATTERN_LOCI = ("human", "agent", "human_agent_interaction")
# The qualities at stake (vocabulary: assurance_property). An entry bears on each at a strength.
PROPERTIES = ("safety", "security", "reliability", "integrity", "controllability", "resilience",
              "observability", "efficiency", "maintainability", "usability")
# How an entry bears on a property. direct: the failure itself violates it. related: the failure
# affects it or raises the risk to it without necessarily violating it. conditional: the failure
# violates it only when a stated further condition holds.
PROPERTY_STRENGTHS = ("direct", "related", "conditional")
# Who decided a classification: a person (accepted), or nobody yet (draft).
PLACEMENTS = ("draft", "accepted")
# The classifications a placement can record a decision on.
PLACEABLE = ("type", "primary_domain", "related_domains", "family", "scope", "properties", "subject_scope")
# The classifications of a family a placement can record. A family's status is decided apart.
FAMILY_PLACEABLE = ("primary_domain", "scope", "properties")
# A family's status is decided by a person; its population, incident backing and verification
# readiness are computed and never decide it.
FAMILY_STATUSES = ("proposed", "established")
ACCESS = ("white_box", "grey_box", "black_box")

# Every key a project file may hold, with what it holds and the shape it takes. One table: the agent
# operation ``project_file_schema`` serves it, and the loader reports a key it does not list, so a
# misspelled key is a problem rather than a setting that silently does nothing.
PROJECT_FILE_KEYS: dict[str, dict[str, str]] = {
    "project": {"holds": "The project's short name: lowercase letters, digits, - and _.", "shape": "refunds-agent"},
    "system": {"holds": "The system being assured, in one line.", "shape": "Refunds agent"},
    "packs": {"holds": "Knowledge packs adopted from the library (list_packs).", "shape": "[conversational_stateful]"},
    "registries": {"holds": "The project's own failure-mode registers.", "shape": "[{path: assurance/failure-modes.yaml}]"},
    "risk_registries": {"holds": "Risk registries adopted (list_risk_registries), or a folder holding risks.yaml.", "shape": "[agentic_ai]"},
    "checks": {"holds": "Catalog checks bound to the project's tests, scans or reviews, and checks of its own (risk_test_plan lists the catalog checks that apply).", "shape": "[{uses: secret_scan, scan: gitleaks}, {uses: stale_write_refused, test: tests/test_store.py}]"},
    "test_eval": {"holds": "How the project's own tests are started, so a person can run a check from the console: a command as a list of arguments ({tests} and {out} are filled in), what it returns, and its limit in seconds. A person accepts each entry before it can run.", "shape": "[{id: unit, kind: test, start: {command: [.venv/bin/python, -m, pytest, '{tests}', '--junitxml={out}']}, returns: junit, limits: {seconds: 600}}]"},
    "profile": {"holds": "access (white_box | grey_box | black_box), architecture, capabilities (taxonomy keys from list_system_types, true or false; leave out what is not known), boundaries.", "shape": "{access: white_box, capabilities: {persistent_task_state: true, operates_across_tenants: false}}"},
    "scope": {"holds": "The paths included and excluded, and the product surfaces, each with the capabilities exercised there.", "shape": "{exclude: [vendor], surfaces: [{name: API, paths: [app/api], capabilities: {invokes_structured_tools: true}}]}"},
    "engineering_context": {"holds": "The documents stating how the team builds, by path and kind; cited, never copied. authority: binding adopts a document's obligations as part of the baseline (a constitution is binding unless it says context); every other document is context unless it says binding.", "shape": "[{path: AGENTS.md, kind: agent_instructions}, {path: assurance/constitution.yaml, kind: constitution}, {path: docs/principles.md, kind: guidance, authority: binding}]"},
    "engineering_context_parts": {"holds": "The kinds of context document the project recognises, if not the defaults.", "shape": "[{key: runbooks, label: Runbooks}]"},
    "categories": {"holds": "The project's own domains and failure families, inline or {path: file}.", "shape": "{families: {path: assurance/families.yaml}}"},
    "agents": {"holds": "The system's own agents, with tools, skills and where each prompt lives; [] says it has none.", "shape": "[{id: assistant, name: Assistant, role: entry_point, tools: [lookup_order]}]"},
    "agent_registry": {"holds": "Where the system keeps its own list of agents.", "shape": "{path: app/agents.py, symbol: AGENTS}"},
    "formations": {"holds": "Groups of agents that work together, and how.", "shape": "[{id: review_pair, name: Review pair, arrangement: habitat.handoff, participants: [assistant, person:reviewer], lead: assistant}]"},
    "stack": {"holds": "The technology-stack inventory file (stack scan writes it).", "shape": "{path: assurance/stack.cdx.json, exclude: [vendor], packages: cdxgen}"},
    "release": {"holds": "The release criteria file the gate judges against.", "shape": "assurance/release.yaml"},
    "assessment": {"holds": "How evidence is judged, where the defaults do not suit.", "shape": "{accept_inferred: false}"},
    "programs": {"holds": "Assurance programmes the project runs.", "shape": "{path: assurance/programs.yaml}"},
    "journeys": {"holds": "Where journeys live, the driver that runs them, and the budget a run may spend.", "shape": "{dir: journeys, driver: app.testing.journey_driver, budget: {llm_calls: 20, seconds: 900}}"},
    "host": {"holds": "The project's own driver, extensions and reports, for checks that need its code.", "shape": "{python: .venv/bin/python, driver: app.testing.driver, extensions: {quality: app.testing.quality}}"},
    "skills": {"holds": "Where the project's own assurance skills live.", "shape": "assurance/skills"},
    "process_measures": {"holds": "Engineering-process rules measured from version history.", "shape": "{symptom_pattern: 'INC-[0-9]+', record_paths: [docs/incidents/]}"},
    "foundation": {"holds": "Foundation entries the project leaves out of assurance, each with its reason.", "shape": "{exclude: [{id: <a foundation entry id>, reason: why it does not apply}]}"},
}

# Whether an engineering document is part of the accepted baseline. A binding document states
# obligations the system is assured against, so a change to it is baseline drift; a context document
# describes or instructs, so a change to it is context drift. Authority is what decides, never the
# file type: the constitution is binding unless the project says otherwise, every other kind is
# context unless the project adopts it (``authority: binding``).
CONTEXT_AUTHORITY = ("binding", "context")


def context_authority(entry: Any) -> str:
    """``binding`` or ``context`` for one engineering_context entry, as the project states or by default."""
    e = entry if isinstance(entry, dict) else {}
    a = e.get("authority")
    if a in CONTEXT_AUTHORITY:
        return a
    return "binding" if (e.get("kind") or "other") == "constitution" else "context"


# The default parts of an engineering context. A project may relabel them or add its own
# under `engineering_context_parts` in conjecture.yaml; a source's `kind` names one of the parts.
DEFAULT_CONTEXT_PARTS = [
    {"key": "constitution", "label": "Engineering constitution", "description": "The project's own rules, each with a stable id and the checks that enforce it, codified from the documents beside it"},
    {"key": "practices", "label": "Engineering practices", "description": "Development methodology, specification practice, design and change management", "rule_section": "practice"},
    {"key": "guidance", "label": "Engineering guidance", "description": "Coding standards, construction rules and preferred patterns", "rule_section": "constraint"},
    {"key": "agent_instructions", "label": "Agent instructions", "description": "Instructions coding agents work under (AGENTS.md, CLAUDE.md)"},
    {"key": "governance", "label": "Engineering governance", "description": "Change authority, review requirements, approvals and exceptions", "rule_section": "governance"},
    {"key": "remediation", "label": "Remediation discipline", "description": "How defects are diagnosed, corrected and structurally mitigated", "rule_section": "remediation"},
    {"key": "verification", "label": "Verification requirements", "description": "Acceptance criteria, regression protection, evidence and release requirements", "rule_section": "verification"},
]
FOUNDATION_FILE = Path(__file__).parent / "knowledge" / "foundation.yaml"
RETIRED_FILE = Path(__file__).parent / "knowledge" / "retired.yaml"


def retired_ids() -> dict[str, dict[str, Any]]:
    """Identifiers retired from Conjecture's knowledge, each with what superseded it."""
    try:
        doc = _read(RETIRED_FILE)[0] or {}
    except (OSError, ValueError):
        return {}
    return {str(r["id"]): r for r in doc.get("retired") or [] if isinstance(r, dict) and r.get("id")}


def _retired_note(key: str) -> str:
    """For a reference to a retired id, what to use instead; empty otherwise."""
    r = retired_ids().get(key)
    if not r:
        return ""
    return f" (retired {r.get('retired')}; superseded by {', '.join(map(str, r.get('superseded_by') or []))})"
CONTEXT_KINDS = tuple(p["key"] for p in DEFAULT_CONTEXT_PARTS) + ("other",)


def _yaml():
    try:
        import yaml  # type: ignore
    except ImportError as e:  # pragma: no cover
        raise RuntimeError("PyYAML is required: pip install 'conjecture-assurance[platform]'") from e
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
    # Which part of the repository is the system under assurance, and its product surfaces.
    scope: dict[str, Any] = field(default_factory=dict)
    # The system's own agents: each with the ways a person uses it (skills), its tools and its prompts.
    agents: dict[str, Any] = field(default_factory=lambda: {"declared": False, "registry": None, "list": []})
    # The risk registries the project adopts (names), and the checks it declares against them.
    risk_registries: list[str] = field(default_factory=list)
    checks: list[dict[str, Any]] = field(default_factory=list)
    # How the project's own tests are started (testeval.py).
    test_eval: list[dict[str, Any]] = field(default_factory=list)
    # How the project's evidence is judged: accept_inferred lets a pass inferred from a run that lists
    # only failures count. Off unless the project says so.
    assessment: dict[str, Any] = field(default_factory=dict)
    # the stack inventory: a CycloneDX file and the paths a scan leaves out (stack.py)
    stack: dict[str, Any] = field(default_factory=dict)
    pack_categories: list[tuple[str, Any]] = field(default_factory=list)
    # The packs adopted, each with what it points at and what it is aligned to (nested packs included).
    packs: list[dict[str, Any]] = field(default_factory=list)
    # The packs conjecture.yaml names itself: what the system is held to continuously, and where a new
    # campaign's packs start.
    standing_packs: list[str] = field(default_factory=list)
    # The project's assurance programs: how it systematically assures one concern each. Declared in
    # conjecture.yaml (inline, or {path: file}); none declared means the Programs view says so.
    programs: list[dict[str, Any]] = field(default_factory=list)
    # The formations the system holds: each one arrangement instantiated within a boundary, with its
    # participants and the authority and supervision the project states for it.
    formations: list[dict[str, Any]] = field(default_factory=list)
    # A pack's entries this project leaves out, each with its reason (declared in conjecture.yaml).
    exclusions: list[dict[str, Any]] = field(default_factory=list)
    # Knowledge entries that are not failure modes (invariants, anti-patterns, accepted behaviour, ...).
    knowledge: list[dict[str, Any]] = field(default_factory=list)
    # Obligations assessed and found to have no project rule (the constitution's alignment list)
    alignment_findings: list[dict[str, Any]] = field(default_factory=list)
    context_parts: list[dict[str, Any]] = field(default_factory=lambda: [dict(p) for p in DEFAULT_CONTEXT_PARTS])
    problems: list[str] = field(default_factory=list)
    # Not a problem with the files: the operational database could not be read while loading.
    store_problem: str = ""
    # The problems that name a check which does not exist. They stay in ``problems`` for
    # ``registry check``; a gate reports them as missing evidence rather than distrusting the project.
    dangling: list[str] = field(default_factory=list)

    def summary(self) -> dict[str, Any]:
        by_prov: dict[str, int] = {}
        for m in self.modes:
            by_prov[m["provenance"]] = by_prov.get(m["provenance"], 0) + 1
        return {"project": self.project, "system": self.system, "file": str(self.file) if self.file else None,
                "failure_modes": len(self.modes), "by_provenance": by_prov,
                "knowledge_entries": {t: sum(1 for k in self.knowledge if k["type"] == t)
                                      for t in sorted({k["type"] for k in self.knowledge})},
                "categories": {k: sum(1 for c in self.categories if c["kind"] == k) for k in ("domain", "family")},
                "context_parts": self.context_parts,
                "constitution_rules": {s: sum(1 for r in self.rules if r["status"] == s) for s in ("documented", "enforced")},
                "exclusions": self.exclusions, "agents": len(self.agents.get("list") or []),
                "risk_registries": self.risk_registries, "checks": len(self.checks),
                "sources": self.sources, "engineering_context": self.context, "problems": self.problems}


def project_root(f: Path) -> Path:
    """The folder a project file's paths resolve against: the folder above ``.conjecture/`` when the
    file is kept there, else the file's own folder."""
    f = Path(f)
    return f.parent.parent if f.parent.name == PROJECT_DIR else f.parent


def _layouts(d: Path) -> list[Path]:
    """The project files a folder holds, in either layout."""
    return [c for c in (d / PROJECT_FILE, d / PROJECT_DIR / PROJECT_FILE) if c.is_file()]


def project_file_in(d: Path) -> tuple[Optional[Path], Optional[str]]:
    """The project file one folder holds, in either layout, and why none can be chosen."""
    found = _layouts(d)
    if len(found) > 1:
        return None, (f"{d} holds both {PROJECT_FILE} and {PROJECT_DIR}/{PROJECT_FILE}, so which one is the "
                      f"project is ambiguous: keep one, or name it with CONJECTURE_PROJECT")
    return (found[0] if found else None), None


def locate_project_file(start: Optional[Path] = None) -> tuple[Optional[Path], Optional[str]]:
    """The project file and, when none can be chosen, why. ``CONJECTURE_PROJECT`` names a file (used
    as named) or a folder; otherwise the working folder and its parents are searched. A folder may
    keep the file at its root or in ``.conjecture/``; a folder that holds both is refused rather than
    guessed, unless the file itself is named. The search stops at the repository's root."""
    env = os.getenv("CONJECTURE_PROJECT")
    if env:
        p = Path(env).expanduser()
        if p.is_file():
            return p, None
        if p.is_dir():
            return project_file_in(p)
        return None, None
    here = (start or Path.cwd()).resolve()
    for d in (here, *here.parents):
        if _layouts(d):
            return project_file_in(d)
        # The search ends at the repository's root: a project file above it belongs to another
        # repository (a clone kept inside another, a submodule, a vendored copy), never to this one.
        if (d / ".git").exists():
            break
    return None, None


def find_project_file(start: Optional[Path] = None) -> Optional[Path]:
    """The project file, or None when there is none or the choice is ambiguous (``load_project``
    reports which)."""
    return locate_project_file(start)[0]


from .yaml_io import safe_load as _fast_yaml  # noqa: E402
from .request_scope import in_read, recording, stat_signature  # noqa: E402
from .request_scope import seen as _probe  # noqa: E402

_READ_CACHE: dict[tuple, tuple[bytes, str]] = {}


def _read(path: Path) -> tuple[Any, str]:
    """A source file, parsed. Parsed once per change of the file (its timestamp in nanoseconds, its
    size and its inode change time, so a rewrite within one tick still differs), with the C loader
    when PyYAML has one; the console reads the same files on every request. Each caller gets its own
    copy, unpickled, which is several times cheaper than copying the parsed tree."""
    st = path.stat()
    key = (str(path), st.st_mtime_ns, st.st_ctime_ns, st.st_size)
    _probe(path, key[1:])
    hit = _READ_CACHE.get(key)
    if hit is None:
        raw = path.read_bytes()
        y = _yaml()
        doc = y.load(raw.decode("utf-8"), Loader=getattr(y, "CSafeLoader", y.SafeLoader))
        if len(_READ_CACHE) > 512:
            _READ_CACHE.clear()
        hit = _READ_CACHE[key] = (pickle.dumps(doc, protocol=pickle.HIGHEST_PROTOCOL), hashlib.sha256(raw).hexdigest()[:16])
    return pickle.loads(hit[0]), hit[1]


PACK_FILES = ("pack.yaml", "failure-modes.yaml", "knowledge.yaml")


def _pack_path(ref: str, root: Path) -> Optional[Path]:
    p = (root / ref)
    _probe(p)
    for name in PACK_FILES:
        _probe(p / name)
    if p.is_file():
        return p
    # A pack is pack.yaml (pointers into the library). A pack in the first format ships its own
    # definitions in failure-modes.yaml, or knowledge.yaml when it has no failure modes.
    for name in PACK_FILES:
        if p.is_dir() and (p / name).is_file():
            return p / name
    packs = os.getenv("CONJECTURE_PACKS_DIR")
    for base in ([Path(packs).expanduser()] if packs else []) + [Path(__file__).parent / "packs"]:
        for cand in (*(base / ref / n for n in PACK_FILES), base / f"{ref}.yaml"):
            _probe(cand)
            if cand.is_file():
                return cand
    return None


def _entries(doc: Any) -> list[Any]:
    if isinstance(doc, list):
        return doc
    if isinstance(doc, dict) and isinstance(doc.get("entries"), list):
        return doc["entries"]
    return []


def _load_modes(proj: Project, path: Path, provenance: str, kind: str, ref: str,
                only: Optional[set[str]] = None) -> None:
    """Load a file's entries under one provenance. ``only`` loads just the named ids: a pack that
    points at library entries brings in those, never the whole shelf they sit on."""
    try:
        doc, digest = _read(path)
    except (OSError, ValueError) as e:
        proj.problems.append(f"{ref}: cannot read ({e.__class__.__name__})")
        return
    entries = _entries(doc)
    if isinstance(doc, dict) and isinstance(doc.get("categories"), dict) and provenance != "local":
        proj.pack_categories.append((provenance, doc["categories"]))
    if not entries and only is None:
        proj.problems.append(f"{ref}: no entries")
    loaded = 0
    seen = {m["key"]: i for i, m in enumerate(proj.modes)}
    for i, e in enumerate(entries):
        if not isinstance(e, dict):
            proj.problems.append(f"{ref}: entry {i} is not a mapping")
            continue
        key, name = str(e.get("id") or ""), e.get("failure_mode") or e.get("name")
        if only is not None and key not in only:
            continue
        if not _ID.match(key):
            proj.problems.append(f"{ref}: entry {i} has no valid id (lower_snake_case)")
            continue
        # verified_by: the checks that prove the mode is held — any kind of check
        # (a test file, an eval, a scenario). A registry's own `regressions:` list is read as the same.
        checks = [str(c) for c in (e.get("verified_by") or e.get("regressions") or []) if c]
        prior = proj.modes[seen[key]] if key in seen else None
        # A declared registry may attach checks and relations to an entry another source defines —
        # a pack's, or another local registry's. Within one file an id is defined once.
        if prior is not None and kind == "registry" and (prior["provenance"] != provenance or prior["source"] != ref):
            loaded += _relate_to_pack(proj, ref, key, e, prior, checks, digest)
            continue
        if prior is not None:
            proj.problems.append(f"{ref}: {key} is defined twice" if prior["provenance"] == provenance else
                                 f"{ref}: {key} is already defined by {prior['provenance']}; adopt one "
                                 "definition, or exclude this id from one of the packs")
            continue
        if e.get("overrides"):
            target = _override_id(e["overrides"])
            proj.problems.append(f"{ref}: {key} overrides {target!r}, which no adopted pack defines" if target == key
                                 else f"{ref}: {key} overrides {target!r}; an override keeps the pack's id")
            continue
        if not name and any(x["key"] == key for x in proj.exclusions):
            proj.problems.append(f"{ref}: {key} attaches to an entry this project excludes; "
                                 "remove the exclusion or the attachment")
            continue
        if not name:
            proj.problems.append(f"{ref}: {key} has no name (failure_mode or name)")
            continue
        seen[key] = len(proj.modes)
        proj.modes.append(_mode(proj, ref, key, e, provenance, checks))
        loaded += 1
    proj.sources.append({"kind": kind, "ref": ref, "digest": digest, "entries": loaded})


# The library: every definition outside the foundation, once, on shelves. A pack points into it; it
# never holds a definition of its own (docs/adr/0002). CONJECTURE_LIBRARY_DIR adds shelves of an
# organisation's own beside Conjecture's.
LIBRARY_DIR = Path(__file__).parent / "knowledge" / "library"
# What a pack points at: other packs, risks of a risk registry, failure modes, the discipline that
# prevents them (laws, invariants, patterns, practices, anti-patterns), and the checks that prove them.
POINTER_KINDS = ("packs", "risks", "failure_modes", "discipline", "checks")
# What a pack is aligned to: one concern, a kind of system, or a kind of release.
PACK_ALIGNMENTS = ("concern", "profile", "release")


def _library_dirs() -> list[Path]:
    env = os.getenv("CONJECTURE_LIBRARY_DIR")
    return ([Path(env).expanduser()] if env else []) + [LIBRARY_DIR]


def library_shelves() -> list[dict[str, Any]]:
    """Each shelf of the library: its name, title, file and entries."""
    out, seen = [], set()
    for base in _library_dirs():
        _probe(base)
        for f in sorted(base.glob("*.yaml")) if base.is_dir() else []:
            try:
                doc, digest = _read(f)
            except (OSError, ValueError):
                continue
            name = str((doc or {}).get("shelf") or f.stem) if isinstance(doc, dict) else f.stem
            if name in seen:
                continue
            seen.add(name)
            out.append({"name": name, "title": (doc or {}).get("title") if isinstance(doc, dict) else None,
                        "path": f, "digest": digest, "entries": [e for e in _entries(doc) if isinstance(e, dict) and e.get("id")]})
    return out


def library_index() -> dict[str, dict[str, Any]]:
    """Every library definition outside the foundation, by id: the shelf and file that hold it."""
    from .request_scope import once
    return once("library_index", _library_index)


def _library_index() -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for sh in library_shelves():
        for e in sh["entries"]:
            out.setdefault(str(e["id"]), {"shelf": sh["name"], "path": sh["path"], "entry": e})
    return out


def _ids(v: Any) -> list[str]:
    return [str(x.get("id") if isinstance(x, dict) else x) for x in (v or []) if x] if isinstance(v, list) else []


def pack_pointers(doc: Any) -> dict[str, list[str]]:
    """What a pack points at, by kind. ``includes`` is a mapping of POINTER_KINDS; a plain list (the
    first format) names entries. Checks may also be listed beside ``includes``."""
    doc = doc if isinstance(doc, dict) else {}
    inc = doc.get("includes")
    out = {k: [] for k in POINTER_KINDS}
    if isinstance(inc, dict):
        for k in POINTER_KINDS:
            out[k] = _ids(inc.get(k))
    else:
        out["discipline"] = _ids(inc)
    out["checks"] += [c for c in _ids(doc.get("checks")) if c not in out["checks"]]
    return out


def pack_composition(doc: Any) -> dict[str, list[str]]:
    """What a pack references: library or foundation entries by id (``includes``), risks, packs,
    catalog checks and skills. A reference never copies; the entry keeps its one identity."""
    ptr = pack_pointers(doc)
    return {"includes": ptr["failure_modes"] + ptr["discipline"], "risks": ptr["risks"], "packs": ptr["packs"],
            "checks": ptr["checks"], "skills": _ids((doc if isinstance(doc, dict) else {}).get("skills"))}


def _defines(doc: Any) -> bool:
    """A pack in the first format ships its own definitions; it is read as its own shelf."""
    return bool(_entries(doc))


def _risk_ids() -> Optional[set[str]]:
    """The id of every risk in every installed risk registry; None when none can be read."""
    from .request_scope import once
    return once("risk_ids", _read_risk_ids)


def _read_risk_ids() -> Optional[set[str]]:
    try:
        from .assessment import installed_risk_registries, load_risk_registry
        return {str(r.get("id")) for reg in installed_risk_registries()
                for r in (load_risk_registry(reg["name"]).get("risks") or []) if isinstance(r, dict)}
    except Exception:  # noqa: BLE001 -- an unreadable registry is reported where it is adopted, not here
        return None


def _catalog_check_ids() -> Optional[set[str]]:
    try:
        from .assessment import load_check_catalog
        return set(load_check_catalog()["checks"])
    except Exception:  # noqa: BLE001
        return None


def _adopt_pack(proj: Project, ref: str, provenance: str, path: Path, composed: list[tuple[str, str, Path]],
                lib: Optional[dict[str, dict[str, Any]]] = None, chain: tuple[str, ...] = ()) -> None:
    """Bring one pack's entries into the project: the library entries it points at (each loaded once,
    whichever pack names it first), then the packs it points at, each a membership of its own."""
    if provenance in chain:
        proj.problems.append(f"pack {ref}: points at itself through {' -> '.join(c[5:] for c in chain)}")
        return
    if any(c[1] == provenance for c in composed):
        return
    try:
        doc, digest = _read(path)
    except (OSError, ValueError) as e:
        proj.problems.append(f"pack {ref}: cannot read ({e.__class__.__name__})")
        return
    composed.append((ref, provenance, path))
    if _defines(doc):
        _load_modes(proj, path, provenance, "pack", ref)
    else:
        if isinstance(doc, dict) and isinstance(doc.get("categories"), dict):
            proj.pack_categories.append((provenance, doc["categories"]))
        lib = library_index() if lib is None else lib
        ptr = pack_pointers(doc)
        have = {m["key"] for m in proj.modes}
        shelves: dict[Path, set[str]] = {}
        for key in ptr["failure_modes"] + ptr["discipline"]:
            if key not in have and key in lib:
                shelves.setdefault(lib[key]["path"], set()).add(key)
        for f, keys in shelves.items():
            _load_modes(proj, f, provenance, "pack", f"{ref} ({lib[next(iter(keys))]['shelf']} shelf)", only=keys)
        proj.sources.append({"kind": "pack", "ref": ref, "digest": digest, "entries": 0})
        for sub in ptr["packs"]:
            p = _pack_path(sub, proj.root)
            if p is None:
                proj.problems.append(f"pack {ref}: points at pack {sub!r}, which is not installed")
                continue
            _adopt_pack(proj, sub, f"pack:{sub}", p, composed, lib, chain + (provenance,))


def _compose_packs(proj: Project, composed: list[tuple[str, str, Path]]) -> None:
    """Each entry records the adopted packs it belongs to: the pack that defines it, and every pack
    that references it by id. Two packs naming one entry give one entry with two memberships, so
    adopting both never duplicates it or counts it twice. A reference to an entry no loaded source
    defines is a problem, not a silent gap."""
    entries = {m["key"]: m for m in proj.modes}
    for m in proj.modes:
        m["packs"] = [m["provenance"]] if m["provenance"].startswith("pack:") else []
    children: dict[str, list[str]] = {}
    risks, checks = _risk_ids(), _catalog_check_ids()
    for ref, provenance, path in composed:
        try:
            doc, _ = _read(path)
        except (OSError, ValueError):
            continue
        ptr = pack_pointers(doc)
        children[provenance] = [f"pack:{x}" for x in ptr["packs"]]
        for key in ptr["failure_modes"] + ptr["discipline"]:
            m = entries.get(key)
            if m is None:
                if not any(x["key"] == key for x in proj.exclusions):
                    proj.problems.append(f"pack {ref}: includes {key!r}, which no loaded source defines")
                continue
            if provenance not in m["packs"]:
                m["packs"].append(provenance)
            if key in ptr["failure_modes"] and m["type"] != "failure_mode":
                proj.problems.append(f"pack {ref}: lists {key} as a failure mode; it is a {m['type'].replace('_', ' ')}")
            if key in ptr["discipline"] and m["type"] == "failure_mode" and isinstance(doc.get("includes"), dict):
                proj.problems.append(f"pack {ref}: lists the failure mode {key} as discipline; list it under failure_modes")
        for r in ptr["risks"]:
            if risks is not None and r not in risks:
                proj.problems.append(f"pack {ref}: points at risk {r!r}, which no installed risk registry has")
        for c in ptr["checks"]:
            if checks is not None and c not in checks:
                proj.problems.append(f"pack {ref}: points at check {c!r}, which the check catalog does not have")
        proj.packs.append({"provenance": provenance, "name": provenance[5:], "ref": ref,
                           "aligned_to": doc.get("aligned_to") if isinstance(doc, dict) else None,
                           "requires": _ids((doc or {}).get("requires")), "pointers": ptr,
                           "version": (doc or {}).get("version"), "defines": _defines(doc)})
    # Adopting a pack adopts the packs it points at: their entries are the outer pack's too.
    def under(p: str, seen: tuple[str, ...] = ()) -> set[str]:
        return {p} | {x for c in children.get(p, []) if c not in seen for x in under(c, seen + (p,))}
    for outer in children:
        inner = under(outer) - {outer}
        for m in proj.modes:
            if inner & set(m["packs"]) and outer not in m["packs"]:
                m["packs"].append(outer)


def _exclude(proj: Project, ref: str, provenance: str, items: list[Any], also: Optional[list[str]] = None) -> None:
    """Leave some of a pack's or the foundation's entries out of the project, each with its reason.
    An excluded entry is not adopted, so nothing assures it; it is listed, never shown as *not
    applicable*."""
    where = "foundation" if provenance == "foundation" else f"pack {ref}"
    for x in items:
        x = x if isinstance(x, dict) else {"id": str(x)}
        key, reason = str(x.get("id") or ""), " ".join(str(x.get("reason") or "").split())
        hit = next((m for m in proj.modes if m["key"] == key and m["provenance"] in ({provenance} | set(also or []))), None)
        if hit is None:
            proj.problems.append(f"{where}: exclude names {key!r}, which it does not define" + _retired_note(key))
        elif not reason:
            proj.problems.append(f"{where}: exclude {key} has no reason")
        else:
            proj.modes.remove(hit)
            proj.exclusions.append({"key": key, "name": hit["name"], "pack": provenance, "reason": reason})


def _override_id(over: Any) -> str:
    return str(over.get("id") or "") if isinstance(over, dict) else str(over or "")


def _reason(over: Any) -> Optional[str]:
    r = over.get("reason") if isinstance(over, dict) else None
    return " ".join(str(r).split()) if r else None


def _mode(proj: Project, ref: str, key: str, e: dict[str, Any], provenance: str, checks: list[str],
          *, overrides: Optional[str] = None) -> dict[str, Any]:
    etype = str(e.get("type") or "failure_mode")
    if etype not in ENTRY_TYPES:
        proj.problems.append(f"{ref}: {key} type {etype!r} is not one of {', '.join(ENTRY_TYPES)}")
    related = e.get("related_domains") or []
    if not isinstance(related, list):
        proj.problems.append(f"{ref}: {key} related_domains must be a list")
        related = []
    mode = {"key": key, "type": etype, "name": str(e.get("failure_mode") or e.get("name")),
            # What the entry IS. A normalised failure mode states it apart from the law it breaks
            # (rule 8); a legacy entry with only a law still reads the law as its definition.
            "definition": e.get("definition") or e.get("law"),
            "domain": e.get("primary_domain") or e.get("dimension") or e.get("domain"),
            "related_domains": [str(d) for d in related], "family": e.get("failure_family"),
            "context": e.get("context"), "provenance": provenance, "source": ref,
            "overrides": overrides, "override_reason": _reason(e.get("overrides")) if overrides else None,
            "specialises": str(e["specialises"]) if e.get("specialises") else None, "attached": [],
            "verified_by": checks, "requires": [str(c) for c in (e.get("requires") or [])],
            "requires_any": [str(c) for c in (e.get("requires_any") or [])],
            # The retired ids this entry generalises; each is recorded in knowledge/retired.yaml.
            "supersedes": [str(c) for c in (e.get("supersedes") or [])],
            "properties": _properties(proj, ref, key, e.get("properties")),
            "relations": _relations(proj, ref, key, e.get("relations")), "related_from": [],
            "metadata": {**{k: v for k, v in e.items() if k not in _KNOWN_KEYS},
                         # Kept for traceability when a definition now states the entry (rule 8).
                         **({"law": e["law"]} if e.get("definition") and e.get("law") else {})}}
    unknown = [c for c in mode["requires"] + mode["requires_any"] if c not in taxonomy()["capabilities"]]
    if unknown:
        proj.problems.append(f"{ref}: {key} requires an unknown capability: {', '.join(unknown)}")
    if len(mode["requires_any"]) == 1:
        proj.problems.append(f"{ref}: {key} requires_any names one capability; write it under requires")
    mode["scope"], mode["scope_basis"] = _scope(proj, ref, key, e.get("scope"), mode["requires"] + mode["requires_any"],
                                                stated="requires" in e and isinstance(e.get("requires") or [], list))
    mode["subject_scope"] = _subject_scope(proj, ref, key, e.get("subject_scope"), mode.get("type"))
    mode["locus"] = _locus(proj, ref, key, e.get("locus"), mode.get("type"))
    mode["placement"] = _placement(proj, ref, key, e.get("placement"), _stated(e, mode))
    return mode


def _locus(proj: Project, ref: str, key: str, raw: Any, etype: Any) -> Optional[str]:
    """Whose behaviour an anti-pattern is: one of ANTI_PATTERN_LOCI. Only an anti-pattern carries it."""
    if raw in (None, ""):
        return None
    if etype != "anti_pattern":
        proj.problems.append(f"{ref}: {key} states a locus, which only an anti-pattern carries")
        return None
    if raw not in ANTI_PATTERN_LOCI:
        proj.problems.append(f"{ref}: {key} locus {raw!r} is not one of {', '.join(ANTI_PATTERN_LOCI)}")
        return None
    return str(raw)


def _subject_scope(proj: Project, ref: str, key: str, raw: Any, etype: Any) -> list[str]:
    """What an entry governs: one value or a list of them, each from SUBJECT_SCOPES."""
    if raw in (None, "", []):
        return []
    values = [raw] if isinstance(raw, str) else raw
    if not isinstance(values, list):
        proj.problems.append(f"{ref}: {key} subject_scope must be one of {', '.join(SUBJECT_SCOPES)} or a list of them")
        return []
    if etype not in SUBJECT_SCOPED_TYPES:
        proj.problems.append(f"{ref}: {key} states a subject_scope, which only a principle, an anti-pattern or an engineering practice carries")
        return []
    bad = [v for v in values if v not in SUBJECT_SCOPES]
    if bad:
        proj.problems.append(f"{ref}: {key} subject_scope {', '.join(map(str, bad))} is not one of {', '.join(SUBJECT_SCOPES)}")
    return [str(v) for v in values if v in SUBJECT_SCOPES]


def _scope(proj: Project, ref: str, key: str, declared: Any, requires: list[str],
           *, stated: bool = False) -> tuple[Optional[str], str]:
    """Scope from the conditions a failure necessarily needs. ``requires`` is conjunctive, so each
    capability it names is necessary and the entry is capability-specific. ``requires: []``, stated,
    says it needs nothing beyond the minimal agentic baseline: foundational. Not stated at all,
    nobody has said what it needs: undetermined."""
    if declared:
        if declared not in SCOPES:
            proj.problems.append(f"{ref}: {key} scope {declared!r} is not one of {', '.join(SCOPES)}")
            return None, "undetermined"
        return str(declared), "declared"
    if requires:
        return "capability_specific", "computed"
    if stated:
        return "foundational", "computed"
    return None, "undetermined"


def _properties(proj: Project, ref: str, key: str, raw: Any) -> dict[str, Any]:
    """The qualities an entry bears on, each at a strength. A conditional one states its condition;
    a property sits at one strength only. Empty when the entry states none."""
    if not raw:
        return {}
    if not isinstance(raw, dict):
        proj.problems.append(f"{ref}: {key} properties must be a mapping of {', '.join(PROPERTY_STRENGTHS)}")
        return {}
    out: dict[str, Any] = {}
    seen: dict[str, str] = {}
    for strength, items in raw.items():
        if strength not in PROPERTY_STRENGTHS:
            proj.problems.append(f"{ref}: {key} property strength {strength!r} is not one of {', '.join(PROPERTY_STRENGTHS)}")
            continue
        kept = []
        for x in items if isinstance(items, list) else [items]:
            name, when = (x.get("property"), x.get("when")) if isinstance(x, dict) else (x, None)
            if name not in PROPERTIES:
                proj.problems.append(f"{ref}: {key} property {name!r} is not one of {', '.join(PROPERTIES)}")
                continue
            if strength == "conditional" and not when:
                proj.problems.append(f"{ref}: {key} conditional property {name} states no condition (when)")
                continue
            if name in seen:
                proj.problems.append(f"{ref}: {key} property {name} is stated as both {seen[name]} and {strength}")
                continue
            seen[name] = strength
            kept.append({"property": str(name), "when": " ".join(str(when).split())} if strength == "conditional" else str(name))
        if kept:
            out[strength] = kept
    return out


def _stated(e: dict[str, Any], mode: dict[str, Any]) -> dict[str, bool]:
    """The classifications an entry states, which a placement may decide."""
    return {"type": "type" in e, "primary_domain": bool(mode["domain"]), "related_domains": bool(mode["related_domains"]),
            "family": bool(mode["family"]), "scope": mode["scope_basis"] == "declared",
            "properties": bool(mode.get("properties")), "subject_scope": bool(mode.get("subject_scope"))}


def _placement(proj: Project, ref: str, key: str, raw: Any, stated: dict[str, bool],
               placeable: tuple[str, ...] = PLACEABLE) -> dict[str, Any]:
    """Who decided each classification stated. Accepted when a person is named with the date; draft
    otherwise. An acceptance may carry the condition the person attached to it, which a later reader
    can find no longer holds. A decision on a classification not stated is a problem."""
    out: dict[str, Any] = {f: {"status": "draft"} for f, has in stated.items() if has}
    raw = raw or {}
    if not isinstance(raw, dict):
        proj.problems.append(f"{ref}: {key} placement must be a mapping of classification to decision")
        return out
    for f, d in raw.items():
        if f not in placeable:
            proj.problems.append(f"{ref}: {key} placement names {f!r}, which is not one of {', '.join(placeable)}")
        elif not isinstance(d, dict) or not ((d.get("by") and d.get("date")) or re.fullmatch(r"prop_[A-Za-z0-9_]+", str(d.get("proposal") or ""))):
            # ``date``, not ``on``: YAML reads a bare ``on`` key as the boolean true. Or the Review
            # proposal that decided it, which keeps who decided and when in that one record.
            proj.problems.append(f"{ref}: {key} placement.{f} needs by and date: who decided it, and when "
                                 "(or proposal: the Review decision that did)")
        elif not stated.get(f):
            proj.problems.append(f"{ref}: {key} placement.{f} is accepted, but it states no {f}")
        else:
            out[f] = {"status": "accepted", "by": str(d.get("by") or ""), "date": str(d.get("date") or ""),
                      **({"proposal": str(d["proposal"])} if d.get("proposal") else {}),
                      "record": str(d["record"]) if d.get("record") else None,
                      "condition": " ".join(str(d["condition"]).split()) if d.get("condition") else None}
    return out


def _relations(proj: Project, ref: str, key: str, raw: Any) -> list[dict[str, str]]:
    """Typed relations to other entries or families. The type is one of the vocabulary's; whether
    the target exists is checked once everything is loaded."""
    if not raw:
        return []
    if not isinstance(raw, list):
        proj.problems.append(f"{ref}: {key} relations must be a list of {{type, to}}")
        return []
    from conjecture_behaviour_runner.ontology import ontology
    types = ontology()["relation_types"]
    out = []
    for r in raw:
        t, to = (r.get("type"), r.get("to")) if isinstance(r, dict) else (None, None)
        if not t or not to:
            proj.problems.append(f"{ref}: {key} has a relation without a type and a target (to)")
        elif t not in types:
            proj.problems.append(f"{ref}: {key} relation type {t!r} is not a relation type of the vocabulary")
        else:
            out.append({"type": str(t), "to": str(to)})
    return out


def _relate_to_pack(proj: Project, ref: str, key: str, e: dict[str, Any], prior: dict[str, Any], checks: list[str],
                    digest: Optional[str] = None) -> int:
    """A local entry that names an id another source defines. Over a pack's entry it overrides the
    definition (declared, with a reason); over any entry it attaches requirements: checks and
    relations, no other definition fields. Anything else is refused and the first definition stands.
    An attachment records where it came from — the source and its digest — so the link keeps its
    provenance. Returns 1 when the entry was taken."""
    over, pack = e.get("overrides"), (prior["provenance"] if prior["provenance"] != "local" else prior["source"])
    if over and prior["provenance"] == "local":
        proj.problems.append(f"{ref}: {key} overrides {pack}'s definition; an override replaces a pack's entry, "
                             f"so change {pack} instead")
        return 0
    if over:
        if _override_id(over) != key:
            proj.problems.append(f"{ref}: {key} overrides {_override_id(over)!r}; an override keeps the pack's id")
        elif not _reason(over):
            proj.problems.append(f"{ref}: {key} overrides {pack}'s definition without a reason (overrides: {{id, reason}})")
        elif not (e.get("failure_mode") or e.get("name")):
            proj.problems.append(f"{ref}: {key} overrides {pack}'s definition with no name (failure_mode or name)")
        else:
            proj.modes[proj.modes.index(prior)] = _mode(proj, ref, key, e, "local", checks, overrides=pack)
            return 1
        return 0
    stated = [k for k in DEFINITION_KEYS if k != "relations" and e.get(k) not in (None, "", [])]
    if stated:
        proj.problems.append(
            f"{ref}: {key} reuses {pack}'s id with its own definition ({', '.join(stated)}). Give it a new id "
            f"with specialises: {key}, declare overrides: {{id: {key}, reason: ...}}, exclude it from the pack, "
            f"or keep only verified_by and relations to attach your checks and links. The pack's definition stands.")
        return 0
    links = _relations(proj, ref, key, e.get("relations"))
    prior["verified_by"] = prior["verified_by"] + [c for c in checks if c not in prior["verified_by"]]
    prior["relations"] = prior["relations"] + [r for r in links if r not in prior["relations"]]
    prior["attached"].append({"source": ref, "verified_by": checks, **({"digest": digest} if digest else {}),
                              **({"relations": links} if links else {})})
    return 1


# What a reader sees of an entry and a category, the same whether it came from the files or the store.
ENTRY_FIELDS = ("key", "type", "name", "definition", "domain", "related_domains", "family", "context", "provenance",
                "overrides", "override_reason", "specialises", "attached", "source", "verified_by", "requires", "requires_any",
                "scope", "scope_basis", "properties", "placement", "relations", "related_from", "packs",
                "subject_scope", "supersedes", "rules", "locus")
# Fields kept on the entry beyond its own columns, in the store's metadata.
ENTRY_META_FIELDS = ("related_domains", "override_reason", "specialises", "attached", "verified_by", "requires", "requires_any",
                     "scope", "scope_basis", "properties", "placement", "relations", "related_from", "packs",
                     "subject_scope", "supersedes", "rules", "locus")
CATEGORY_FIELDS = ("kind", "key", "label", "parent", "provenance", "description")
# A family's own knowledge, kept on its category (empty for a domain).
FAMILY_FIELDS = ("declared", "definition", "status", "scope", "properties", "placement", "includes", "excludes",
                 "distinct_from", "manifestations", "measures", "related_from")


def entry_row(m: dict[str, Any]) -> dict[str, Any]:
    return {k: m.get(k) for k in ENTRY_FIELDS}


def category_row(c: dict[str, Any]) -> dict[str, Any]:
    return {**{k: c.get(k) for k in CATEGORY_FIELDS}, **{k: c[k] for k in FAMILY_FIELDS if k in c}}


def _category_items(proj: Project, plural: str, items: Any) -> list[Any]:
    """A category list, inline or read from ``{path: file}`` (a list, or a mapping holding the list)."""
    if isinstance(items, dict) and items.get("path"):
        f = proj.root / str(items["path"])
        try:
            doc, _ = _read(f)
        except (OSError, ValueError) as e:
            proj.problems.append(f"categories.{plural}: {items['path']}: cannot read ({e.__class__.__name__})")
            return []
        items = doc.get(plural) if isinstance(doc, dict) else doc
    if items and not isinstance(items, list):
        proj.problems.append(f"categories.{plural}: must be a list, or {{path: file}}")
        return []
    return items or []


def _family(proj: Project, c: dict[str, Any], key: str) -> dict[str, Any]:
    """A declared family: its own definition, boundary, status, and (optionally) domain and scope."""
    status = str(c.get("status") or "proposed")
    if status not in FAMILY_STATUSES:
        proj.problems.append(f"categories.families: {key} status {status!r} is not one of {', '.join(FAMILY_STATUSES)}")
    if c.get("scope") and c["scope"] not in SCOPES:
        proj.problems.append(f"categories.families: {key} scope {c['scope']!r} is not one of {', '.join(SCOPES)}")
    distinct = [d for d in (c.get("distinct_from") or []) if isinstance(d, dict) and d.get("family")]
    for part in ("includes", "excludes", "manifestations"):
        # YAML reads an unquoted item holding ': ' as a mapping, and str() of it reads as text.
        for x in c.get(part) or []:
            if not isinstance(x, str):
                proj.problems.append(f"categories.families: {key} {part} item {x!r} is not text"
                                     " (quote an item that contains ': ')")
    props = _properties(proj, "categories.families", key, c.get("properties"))
    stated = {"primary_domain": bool(c.get("domain")), "scope": bool(c.get("scope")), "properties": bool(props)}
    return {"definition": " ".join(str(c.get("definition") or c.get("description") or "").split()) or None,
            "status": status, "scope": c.get("scope"), "properties": props,
            "placement": _placement(proj, "categories.families", key, c.get("placement"), stated, FAMILY_PLACEABLE),
            "includes": [str(x) for x in c.get("includes") or []], "excludes": [str(x) for x in c.get("excludes") or []],
            "distinct_from": [{"family": _slug(str(d["family"])), "says": " ".join(str(d.get("says") or "").split())}
                              for d in distinct],
            "manifestations": [str(x) for x in c.get("manifestations") or []]}


def _categories(proj: Project, declared: Any) -> None:
    """Pack categories first, then the project's own (which override a pack's label), then the values
    the entries name that nobody declared. A family's domain is its own declaration, never its members'."""
    cats: dict[tuple[str, str], dict[str, Any]] = {}
    for provenance, block in [*proj.pack_categories, ("local", declared)]:
        if not isinstance(block, dict):
            continue
        for kind, plural in (("domain", "domains"), ("family", "families")):
            for c in _category_items(proj, plural, block.get(plural)):
                if isinstance(c, str):
                    c = {"label": c}
                key = c.get("key") or _slug(c.get("label", ""))
                if not key:
                    proj.problems.append(f"categories.{plural}: an item has no key or label")
                    continue
                cats[(kind, key)] = {"kind": kind, "key": key, "label": c.get("label") or key,
                                     "parent": c.get("domain"), "description": c.get("description"),
                                     "provenance": provenance,
                                     **({"declared": True, **_family(proj, c, key)} if kind == "family" else {})}
    for m in [*proj.modes, *proj.knowledge]:  # undeclared values become categories, labelled as written
        for d in [m["domain"], *m["related_domains"]]:
            # cross_domain is a classification (deliberately applies in every domain), not a domain
            if d and d != CROSS_DOMAIN and ("domain", d) not in cats:
                cats[("domain", d)] = {"kind": "domain", "key": d, "label": d.title(),
                                       "parent": None, "description": None, "provenance": "derived"}
        if m["family"]:
            fk = _slug(m["family"])
            if ("family", fk) not in cats:
                # Undeclared: no definition, no domain. It never takes one from its members.
                cats[("family", fk)] = {"kind": "family", "key": fk, "label": m["family"], "parent": None,
                                        "description": None, "provenance": "derived", "declared": False,
                                        "definition": None, "status": "proposed", "scope": None, "properties": {},
                                        "placement": {}, "includes": [],
                                        "excludes": [], "distinct_from": [], "manifestations": []}
            m["family"] = fk
    families = {k: c for (kind, k), c in cats.items() if kind == "family"}
    for k, c in families.items():
        for d in c["distinct_from"]:
            if d["family"] not in families:
                proj.problems.append(f"categories.families: {k} is distinguished from {d['family']!r}, which is not a family here")
        members = [m for m in proj.modes if m["family"] == k]
        # Computed, never decided: the family's status is a person's call.
        c["measures"] = {"members": len(members),
                         "incident_backed": sum(1 for m in members if m["metadata"].get("incidents")),
                         "verification_ready": sum(1 for m in members if m["verified_by"])}
    proj.categories = list(cats.values())


def _resolve_relations(proj: Project) -> None:
    """Each relation's target must exist; then every relation is served from both ends."""
    from conjecture_behaviour_runner.ontology import ontology
    allowed = [r for r in ontology().get("knowledge_relations") or [] if not r.get("via")]
    entries = {m["key"]: m for m in [*proj.modes, *proj.knowledge]}
    families = {c["key"]: c for c in proj.categories if c["kind"] == "family"}
    for f in families.values():
        f["related_from"] = []
    # A relation to an entry the project excluded has no target here; that is the exclusion's
    # consequence, stated with its reason, not a broken relation.
    excluded = {x["key"] for x in proj.exclusions}
    installed = _installed_entries()
    for m in entries.values():
        out = [*m["relations"], *([{"type": "specialises", "to": m["specialises"]}] if m.get("specialises") else [])]
        for r in m["relations"]:
            if r["to"] in excluded:
                continue
            if r["to"] not in entries and r["to"] not in families and r["to"] in installed:
                # an entry of an installed pack the project has not adopted: a reference, not adoption
                to_type = installed[r["to"]]["type"]
                r["held_by"] = installed[r["to"]]["pack"]
                if allowed and not any(m["type"] in row["from"] and r["type"] == row["type"] and to_type in row["to"] for row in allowed):
                    proj.problems.append(f"{m['source']}: {m['key']} {r['type']} {r['to']}: the ontology allows no "
                                         f"{r['type']} relation from a {m['type']} to a {to_type}")
                continue
            if r["to"] not in entries and r["to"] not in families:
                proj.problems.append(f"{m['source']}: {m['key']} relation {r['type']} names {r['to']!r}, which is not an entry or a family here" + _retired_note(r["to"]))
                continue
            to_type = entries[r["to"]]["type"] if r["to"] in entries else "failure_family"
            if allowed and not any(m["type"] in row["from"] and r["type"] == row["type"] and to_type in row["to"]
                                   for row in allowed):
                proj.problems.append(f"{m['source']}: {m['key']} {r['type']} {r['to']}: the ontology allows no "
                                     f"{r['type']} relation from a {m['type']} to a {to_type}")
        for r in out:
            target = entries.get(r["to"]) or families.get(r["to"])
            if target is not None:
                target["related_from"].append({"type": r["type"], "from": m["key"]})


def _scope_path(ref: Any, root: Path, where: str, problems: list[str]) -> Optional[str]:
    """One path of a scope: relative to the repository root, inside it, and present."""
    ref = str(ref or "").strip()
    if not ref:
        problems.append(f"{where}: an empty path")
        return None
    if Path(ref).is_absolute():
        problems.append(f"{where} {ref}: a path is relative to the repository root")
        return None
    target = (root / ref).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError:
        problems.append(f"{where} {ref}: outside the repository")
        return None
    _probe(target)
    if not target.exists():
        problems.append(f"{where} {ref}: not found in the repository")
    return ref.rstrip("/") or "."


# The assurance policy: how evidence is judged. accept_inferred lets a pass inferred from a run that
# lists only failures count; independent_evidence and live_model_evaluation are what the plan requires
# of evidence (stated, and shown beside each claim); max_evidence_age_days is the age limit for every
# check that states none of its own.
ASSESSMENT_POLICY = {"accept_inferred": bool, "independent_evidence": bool, "live_model_evaluation": bool,
                     "max_evidence_age_days": int}


def _assessment_policy(raw: Any, problems: list[str]) -> dict[str, Any]:
    if raw is None:
        return {"accept_inferred": False}
    if not isinstance(raw, dict):
        problems.append("assessment: must be a mapping")
        return {"accept_inferred": False}
    out: dict[str, Any] = {"accept_inferred": False}
    for k, v in raw.items():
        want = ASSESSMENT_POLICY.get(k)
        if want is None:
            problems.append(f"assessment: {k!r} is not a policy field (" + ", ".join(ASSESSMENT_POLICY) + ")")
        elif want is bool and not isinstance(v, bool):
            problems.append(f"assessment: {k} must be true or false")
        elif want is int and (isinstance(v, bool) or not isinstance(v, int) or v < 1):
            problems.append(f"assessment: {k} must be a whole number of days, at least 1")
        else:
            out[k] = v
    return out


def _surface_capabilities(raw: Any, name: str, problems: list[str]) -> dict[str, bool]:
    """What one product surface can do: the system's capabilities, stated where they are exercised.
    Only true or false; an unstated capability is undetermined at that surface."""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        problems.append(f"scope.surfaces {name}: capabilities must be a mapping of capability to true or false")
        return {}
    known, out = taxonomy()["capabilities"], {}
    for k, v in raw.items():
        if k not in known:
            problems.append(f"scope.surfaces {name}: {k!r} is not a capability in the taxonomy")
        elif not isinstance(v, bool):
            problems.append(f"scope.surfaces {name}: {k} must be true or false (leave it out when not known)")
        else:
            out[k] = v
    return out


# The ways a product capability can engage the system; a capability may traverse several.
# These are SURFACE dimensions, a different axis from the profile's dimensions.
SURFACE_DIMENSIONS = ("functional", "interaction", "cognitive", "execution", "information", "governance",
                      "coordination", "integration")
SURFACE_DECLARATION_VERSION = "1"


def _product_capabilities(raw: Any, surface: str, root: Path, problems: list[str]) -> list[dict[str, Any]]:
    """What a person does on one surface: each a stable id, a name, the dimensions it traverses, and
    optionally the paths that implement it and what is not yet known about it."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        problems.append(f"scope.surfaces {surface}: capabilities must be a list of product capabilities")
        return []
    out, ids = [], set()
    for i, c in enumerate(raw):
        c = {"name": c} if isinstance(c, str) else c
        if not isinstance(c, dict) or not str(c.get("name") or "").strip():
            problems.append(f"scope.surfaces {surface}: capability {i} needs a name")
            continue
        cid = str(c.get("id") or _slug(c["name"]))
        if not _ID.match(cid):
            problems.append(f"scope.surfaces {surface}: capability id {cid!r} must be lower_snake_case")
        if cid in ids:
            problems.append(f"scope.surfaces {surface}: capability {cid!r} is declared more than once")
        ids.add(cid)
        dims = c.get("dimensions") or []
        if not isinstance(dims, list):
            problems.append(f"scope.surfaces {surface}: {cid} dimensions must be a list")
            dims = []
        for d in dims:
            if d not in SURFACE_DIMENSIONS:
                problems.append(f"scope.surfaces {surface}: {cid} dimension {d!r} is not one of {', '.join(SURFACE_DIMENSIONS)}")
        paths = [p for p in (_scope_path(v, root, f"scope.surfaces {surface} {cid}", problems) for v in (c.get("paths") or [])) if p]
        out.append({"id": cid, "name": str(c["name"]).strip(), "description": str(c.get("description") or ""),
                    "dimensions": [d for d in dims if d in SURFACE_DIMENSIONS], "paths": paths,
                    "unknowns": _strings(c.get("unknowns"), f"scope.surfaces {surface} {cid}: unknowns", problems)})
    return out


def _strings(raw: Any, where: str, problems: list[str]) -> list[str]:
    if raw is None:
        return []
    if not isinstance(raw, list) or not all(isinstance(x, str) and x.strip() for x in raw):
        problems.append(f"{where} must be a list of statements")
        return []
    return [" ".join(x.split()) for x in raw]


def _slug(name: Any) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")
    return s if s and s[0].isalpha() else ("s_" + s if s else "")


def surface_applicability(requires: list[str], surface: dict[str, Any], profile: Optional[dict[str, Any]] = None,
                          requires_any: Optional[list[str]] = None) -> dict[str, Any]:
    """Whether a mode applies at one surface: the surface's own capabilities decide. A capability the
    system declares absent is absent at every surface; one the surface leaves unstated is undetermined
    there, even when the system has it somewhere else."""
    sys_caps = (profile or {}).get("capabilities") or {}
    caps = {k: False for k, v in sys_caps.items() if v is False}
    caps.update(surface.get("characteristics") or {})
    seen = [k for k in ((profile or {}).get("observed_present_at") or {}).get(surface.get("name"), [])]
    return applicability(requires, {"capabilities": caps, "observed_present": seen}, requires_any)


def _system_scope(raw: Any, root: Path, problems: list[str]) -> dict[str, Any]:
    """The system scope: the repository is the asset under test, narrowed by the paths it includes
    and excludes, with the product surfaces being evaluated. Undeclared, the whole repository."""
    if raw is None:
        return {"declared": False, "include": [], "exclude": [], "surfaces": []}
    if not isinstance(raw, dict):
        problems.append("scope: must be a mapping (include, exclude, surfaces)")
        return {"declared": False, "include": [], "exclude": [], "surfaces": []}
    out: dict[str, Any] = {"declared": True, "description": str(raw.get("description") or "")}
    for k in ("include", "exclude"):
        vals = raw.get(k) or []
        if not isinstance(vals, list):
            problems.append(f"scope.{k}: must be a list of paths")
            vals = []
        out[k] = [p for p in (_scope_path(v, root, f"scope.{k}", problems) for v in vals) if p]
    version = str(raw.get("version") or SURFACE_DECLARATION_VERSION)
    if version != SURFACE_DECLARATION_VERSION:
        problems.append(f"scope.version {version!r}: this Conjecture reads surface declarations of version {SURFACE_DECLARATION_VERSION}")
    out["version"] = version
    surfaces = []
    for i, s in enumerate(raw.get("surfaces") or []):
        s = {"name": s} if isinstance(s, str) else s
        if not isinstance(s, dict) or not str(s.get("name") or "").strip():
            problems.append(f"scope.surfaces[{i}]: needs a name")
            continue
        name = str(s["name"]).strip()
        sid = str(s.get("id") or _slug(name))
        if not _ID.match(sid):
            problems.append(f"scope.surfaces {name}: id {sid!r} must be lower_snake_case")
        paths = [p for p in (_scope_path(v, root, f"scope.surfaces {name}", problems) for v in (s.get("paths") or [])) if p]
        evidence = [p for p in (_scope_path(v, root, f"scope.surfaces {name}: evidence", problems) for v in (s.get("evidence") or [])) if p]
        # A surface's traits (persistent_task_state, ...) are its characteristics. Older files put that
        # mapping under `capabilities`; a mapping there still means characteristics. A list there is
        # the surface's product capabilities: what a person does on it.
        raw_caps = s.get("capabilities")
        chars = s.get("characteristics") if s.get("characteristics") is not None else (raw_caps if isinstance(raw_caps, dict) else None)
        stack = _names(s.get("stack"), f"scope.surfaces {name}: stack", problems)
        surfaces.append({"id": sid, "name": name, "description": str(s.get("description") or ""), "paths": paths,
                         "evidence": evidence, "owner": str(s.get("owner") or ""), "stack": stack,
                         "characteristics": _surface_capabilities(chars, name, problems),
                         "capabilities": _product_capabilities(raw_caps if isinstance(raw_caps, list) else None, name, root, problems),
                         "unknowns": _strings(s.get("unknowns"), f"scope.surfaces {name}: unknowns", problems)})
        # A surface cites the repository, or says plainly what it cannot cite yet.
        if not (s.get("paths") or s.get("evidence")) and not surfaces[-1]["unknowns"]:
            problems.append(f"scope.surfaces {name}: cites nothing in the repository (give paths or evidence, or state it under unknowns)")
    for key in ("name", "id"):
        vals = [x[key] for x in surfaces]
        for n in sorted({n for n in vals if vals.count(n) > 1}):
            problems.append(f"scope.surfaces: {key} {n!r} is declared more than once")
    out["surfaces"] = surfaces
    return out


def _names(raw: Any, where: str, problems: list[str]) -> list[str]:
    if raw is None:
        return []
    if not isinstance(raw, list) or not all(isinstance(x, str) and x.strip() for x in raw):
        problems.append(f"{where}: must be a list of names")
        return []
    return [x.strip() for x in raw]


# Where an agent sits in the system: the one a person reaches first, one it hands work to, or one
# that runs in the background with no person in the turn.
AGENT_ROLES = ("entry_point", "specialist", "background")


def _system_agents(raw: Any, registry: Any, surfaces: list[str], problems: list[str]) -> dict[str, Any]:
    """The system's own agents, as the project declares them. Each names the ways a person uses it
    (skills: with the tools each calls, or none), the tools it can call and the prompts it runs with.
    Conjecture records where a prompt lives, never its text. Undeclared is not "none": an empty
    list says the system has no agents of its own."""
    out: dict[str, Any] = {"declared": raw is not None, "registry": None, "list": []}
    if registry is not None:
        if isinstance(registry, dict) and str(registry.get("path") or "").strip():
            out["registry"] = {k: str(registry[k]) for k in ("path", "symbol", "description") if registry.get(k)}
        else:
            problems.append("agent_registry: needs a path (and optionally a symbol and a description)")
    if raw is None:
        return out
    if not isinstance(raw, list):
        problems.append("agents: must be a list")
        return out
    for i, a in enumerate(raw):
        if not isinstance(a, dict) or not str(a.get("name") or "").strip():
            problems.append(f"agents[{i}]: needs a name")
            continue
        name = str(a["name"]).strip()
        where = f"agents {name}"
        tools = _names(a.get("tools"), f"{where}: tools", problems)
        on = _names(a.get("surfaces"), f"{where}: surfaces", problems)
        for s in on:
            if s not in surfaces:
                problems.append(f"{where}: surface {s!r} is not declared under scope.surfaces")
        skills = []
        for j, s in enumerate(a.get("skills") or []):
            if not isinstance(s, dict) or not str(s.get("name") or "").strip():
                problems.append(f"{where}: skills[{j}] needs a name")
                continue
            uses = _names(s.get("tools"), f"{where}: skill {s['name']}: tools", problems)
            for u in uses:
                if tools and u not in tools:
                    problems.append(f"{where}: skill {s['name']!r} uses {u!r}, which is not one of the agent's tools")
            skills.append({"name": str(s["name"]).strip(), "description": str(s.get("description") or ""), "tools": uses})
        prompts = []
        for j, pr in enumerate(a.get("prompts") or []):
            if not isinstance(pr, dict) or not str(pr.get("key") or "").strip():
                problems.append(f"{where}: prompts[{j}] needs a key")
                continue
            prompts.append({k: str(pr[k]) for k in ("key", "role", "where", "description") if pr.get(k)})
        role = str(a.get("role") or "")
        if role and role not in AGENT_ROLES:
            problems.append(f"{where}: role must be one of {', '.join(AGENT_ROLES)}")
        out["list"].append({"name": name, "id": str(a.get("id") or ""), "description": str(a.get("description") or ""),
                            "role": role, "delegates_to": _names(a.get("delegates_to"), f"{where}: delegates_to", problems),
                            "surfaces": on, "tools": tools, "skills": skills, "prompts": prompts})
    for kind, vals in (("agents", [x["name"] for x in out["list"]]),):
        for n in sorted({n for n in vals if vals.count(n) > 1}):
            problems.append(f"{kind}: {n!r} is declared more than once")
    known = {x["id"] or x["name"] for x in out["list"]}
    for ag in out["list"]:
        for d in ag["delegates_to"]:
            if d not in known:
                problems.append(f"agents {ag['name']}: delegates_to {d!r} is not a declared agent's id")
        names = [s["name"] for s in ag["skills"]]
        for n in sorted({n for n in names if names.count(n) > 1}):
            problems.append(f"agents {ag['name']}: skill {n!r} is declared more than once")
    return out


PROGRAM_ROLES = ("architectural", "method")
#: What a declared program may state. Anything else is kept out of the declaration's reading.
PROGRAM_FIELDS = ("id", "name", "legacy_name", "role", "concern", "domains", "context", "objective", "question",
                  "short", "kind", "failure_modes")


def _programs(proj: Project, items: Any) -> list[dict[str, Any]]:
    """The project's assurance programs, inline or read from ``{path: file}`` (a list, or a mapping
    holding ``programs`` or ``categories``). A program is how one context assures one concern: it
    names the concern, and either lists its failure modes or leaves membership to the evidence the
    project reports under the program's ``short`` label. Nothing here infers a program."""
    if not items:
        return []
    if isinstance(items, dict) and items.get("path"):
        f = proj.root / str(items["path"])
        try:
            doc, _ = _read(f)
        except (OSError, ValueError) as e:
            proj.problems.append(f"programs: {items['path']}: cannot read ({e.__class__.__name__})")
            return []
        items = (doc.get("programs") or doc.get("categories")) if isinstance(doc, dict) else doc
    if not isinstance(items, list):
        proj.problems.append("programs: must be a list, or {path: file}")
        return []
    out, seen = [], set()
    for i, c in enumerate(items):
        if not isinstance(c, dict) or not str(c.get("id") or "").strip():
            proj.problems.append(f"programs[{i}]: needs an id")
            continue
        pid = str(c["id"]).strip()
        if pid in seen:
            proj.problems.append(f"programs: {pid} is declared twice")
            continue
        seen.add(pid)
        role = c.get("role") or "architectural"
        if role not in PROGRAM_ROLES:
            proj.problems.append(f"programs: {pid} role {role!r} is not one of {', '.join(PROGRAM_ROLES)}")
            role = "architectural"
        fm = c.get("failure_modes")
        if fm is not None and not (isinstance(fm, list) and all(isinstance(x, str) for x in fm)):
            proj.problems.append(f"programs: {pid} failure_modes must be a list of failure mode keys")
            fm = None
        row = {k: c[k] for k in PROGRAM_FIELDS if k in c}
        row.update({"id": pid, "name": str(c.get("name") or pid), "role": role})
        if fm is not None:
            row["failure_modes"] = list(fm)
        out.append(row)
    known = {m["key"] for m in proj.modes}
    for p in out:
        for k in p.get("failure_modes") or []:
            if known and k not in known:
                proj.problems.append(f"programs: {p['id']} names failure mode {k!r}, which is not in the registry")
    return out


FORMATION_FIELDS = ("id", "name", "arrangement", "participants", "lead", "surfaces", "work", "authority", "supervision")


def _formations(proj: Project, items: Any) -> list[dict[str, Any]]:
    """The system's formations, as the project declares them. A formation is one arrangement
    instantiated within a defined work boundary: its participants are the system's declared agents
    (or people, named ``person:<role>``), its arrangement one of the arrangement registry's ids.
    Authority and supervision are the project's own statements; a formation that states neither
    is shown as not stated, never assumed. Formations stand side by side; none is nested in another.

        formations:
          - id: intake_routing
            name: Intake and routing
            arrangement: habitat.handoff
            participants: [orchestrator, advisor]
            lead: orchestrator
            surfaces: [chat]
            work: Route a request to the agent that owns it
            authority: The orchestrator decides which agent owns the turn; the advisor acts only on what it is handed
            supervision: None per turn; a person approves before anything is saved
    """
    if not items:
        return []
    if not isinstance(items, list):
        proj.problems.append("formations: must be a list")
        return []
    arrangements = set(taxonomy()["arrangements"])
    agents = {k for a in proj.agents.get("list") or [] for k in (a.get("id"), a.get("name")) if k}
    surfaces = {k for sf in proj.scope.get("surfaces") or [] for k in (sf.get("id"), sf.get("name")) if k}
    out, seen = [], set()
    for i, f in enumerate(items):
        if not isinstance(f, dict) or not _ID.match(str(f.get("id") or "")):
            proj.problems.append(f"formations[{i}]: needs an id (lower_snake_case)")
            continue
        fid = str(f["id"])
        if fid in seen:
            proj.problems.append(f"formations: {fid} is declared twice")
            continue
        seen.add(fid)
        arr = f.get("arrangement")
        if not arr:
            proj.problems.append(f"formations: {fid} names no arrangement")
        elif arr not in arrangements:
            proj.problems.append(f"formations: {fid} arrangement {arr!r} is not one of {', '.join(sorted(arrangements))}")
        parts = f.get("participants") or []
        if not isinstance(parts, list) or not all(isinstance(x, str) for x in parts):
            proj.problems.append(f"formations: {fid} participants must be a list of agent ids or person:<role>")
            parts = []
        for x in parts:
            if not x.startswith("person:") and agents and x not in agents:
                proj.problems.append(f"formations: {fid} participant {x!r} is not a declared agent")
        if f.get("lead") and f["lead"] not in parts:
            proj.problems.append(f"formations: {fid} lead {f['lead']!r} is not one of its participants")
        for x in f.get("surfaces") or []:
            if surfaces and x not in surfaces:
                proj.problems.append(f"formations: {fid} surface {x!r} is not a declared product surface")
        if f.get("formations") or f.get("contains"):
            proj.problems.append(f"formations: {fid} nests formations; formations stand side by side")
        row = {k: f[k] for k in FORMATION_FIELDS if k in f}
        row.update({"id": fid, "name": str(f.get("name") or fid), "participants": list(parts)})
        out.append(row)
    return out


def project_location(path: Optional[Path] = None) -> Path:
    """The folder a project's records are kept against: its root, or the working folder when there
    is no project file. The same answer as ``load_project(path).root``, without reading anything."""
    f, _ = (Path(path), None) if path else locate_project_file()
    return project_root(f) if f is not None else Path.cwd()


def load_project(path: Optional[Path] = None, text: Optional[str] = None) -> Project:
    """Read ``conjecture.yaml`` and every source it names, once per console read
    (``request_scope``); an edit being checked (``text``) is always read afresh."""
    if text is not None:
        return _load_project(path, text)
    from .request_scope import once
    # Keyed by the file itself, so "the home project" and the same file named by its path are one.
    f = Path(path) if path else locate_project_file()[0]
    key = ("load_project", str(f.resolve()) if f is not None else None, None if f is not None else os.getcwd())
    return once(key, lambda: _kept_or_built(key, path) if f is not None and in_read() else _load_project(path))


# ── a built project, kept across console reads while nothing it was built from has changed ───────
# A page asks for several things at once, and each request built the project for itself. A build is
# now kept with what it was built from: every file it read or looked for, as it was then (``seen``);
# Conjecture's own knowledge, packs and risks; the CONJECTURE_* settings; and the proposals and
# decisions on record. A read uses the kept build only when all of them are as they were, so an edit,
# a new file, a removed one or a decision is always seen. Only reads use it: a write path builds afresh.
_KEPT: dict[Hashable, tuple[tuple, bytes]] = {}
_KEY_LOCKS: dict[Hashable, threading.Lock] = {}
_LOCKS_LOCK = threading.Lock()
_PACKAGE_DATA = ("knowledge", "packs", "risks", "checks")


def _package_state() -> tuple:
    dirs = [Path(__file__).parent / d for d in _PACKAGE_DATA]
    for var in ("CONJECTURE_PACKS_DIR", "CONJECTURE_LIBRARY_DIR", "CONJECTURE_RISKS_DIR"):
        if os.getenv(var):
            dirs.append(Path(os.environ[var]).expanduser())
    out = []
    for d in dirs:
        for top, _, files in os.walk(d):
            out.append((top, stat_signature(top)))
            out.extend((os.path.join(top, n), stat_signature(os.path.join(top, n))) for n in sorted(files))
    return tuple(out)


def _settings() -> tuple:
    return tuple(sorted((k, v) for k, v in os.environ.items() if k.startswith("CONJECTURE_")))


def _kept_or_built(key: Hashable, path: Optional[Path]) -> Project:
    from .proposal_store import change_marker
    with _LOCKS_LOCK:
        lock = _KEY_LOCKS.setdefault(key, threading.Lock())
    with lock:  # a request that arrives during a build waits for it instead of building again
        try:
            marker = change_marker()
        except Exception:  # noqa: BLE001 -- the store cannot be read: build, keep nothing
            return _load_project(path)
        settings, package = _settings(), _package_state()
        kept = _KEPT.get(key)
        if kept is not None:
            was_settings, was_package, was_marker, probes = kept[0]
            if (was_settings == settings and was_marker == marker and was_package == package
                    and all(stat_signature(p) == sig for p, sig in probes)):
                return pickle.loads(kept[1])
        with recording() as probes:
            proj = _load_project(path)
        if not proj.store_problem:
            _KEPT[key] = ((settings, package, marker, tuple(probes.items())), pickle.dumps(proj, protocol=pickle.HIGHEST_PROTOCOL))
        return proj


def _load_project(path: Optional[Path] = None, text: Optional[str] = None) -> Project:
    """Read ``conjecture.yaml`` and every source it names. Never raises on bad content: each
    problem is listed in ``Project.problems`` so ``registry check`` can show all of them.

    ``text`` checks an edit before it is saved: the project file's content is taken from it, and
    every path it names still resolves against the file's own folder."""
    f, why = (Path(path), None) if path else locate_project_file()
    if f is None:
        root = Path.cwd()
        return Project(root=root, file=None, project=root.name, system=root.name,
                       problems=[why or f"no {PROJECT_FILE} found (run: conjecture registry init)"])
    root = project_root(f)
    try:
        cfg = _yaml().safe_load(text) if text is not None else _read(f)[0]
    except (OSError, ValueError) as e:
        return Project(root=root, file=f, project=root.name, system=root.name,
                       problems=[f"{f.name}: cannot read ({e.__class__.__name__})"])
    cfg = cfg or {}
    if not isinstance(cfg, dict):
        return Project(root=root, file=f, project=root.name, system=root.name,
                       problems=[f"{f.name}: must be a mapping of keys (see project_file_schema)"])
    proj = Project(root=root, file=f, project=str(cfg.get("project") or root.name),
                   system=str(cfg.get("system") or cfg.get("project") or root.name))
    prof = cfg.get("profile") or {}
    if not isinstance(prof, dict):
        proj.problems.append("profile: must be a mapping")
        prof = {}
    if prof.get("access") and prof["access"] not in ACCESS:
        proj.problems.append(f"profile.access {prof['access']!r} is not one of {', '.join(ACCESS)}")
    for k in cfg:
        if k not in PROJECT_FILE_KEYS:
            proj.problems.append(f"{k!r} is not a project-file key (project_file_schema lists them)")
    caps = prof.get("capabilities")
    if caps is not None:
        # The same check a surface's capabilities get: a key the taxonomy does not know would
        # otherwise leave the real capability undeclared, and every mode needing it undetermined.
        if not isinstance(caps, dict):
            proj.problems.append("profile.capabilities: must be a mapping of capability to true or false")
        else:
            known = taxonomy()["capabilities"]
            for k, v in caps.items():
                if k not in known:
                    proj.problems.append(f"profile.capabilities: {k!r} is not a capability in the taxonomy")
                elif not isinstance(v, bool):
                    proj.problems.append(f"profile.capabilities.{k}: true or false (leave it out when not known)")
    proj.profile = prof
    from .discovery import observed_present, observed_present_at
    # Accepted observations are operational records. The governed knowledge stays readable without
    # the database: when it cannot be reached, the project loads on its declaration alone and says so.
    try:
        seen, at = observed_present(root), observed_present_at(root)
    except Exception as e:  # noqa: BLE001 — any store failure, reported, never fatal here
        seen, at = [], {}
        proj.store_problem = (f"the operational database could not be read ({e.__class__.__name__}), so "
                              "observations a person accepted are not applied")
    if seen:  # what discovery established, beside the declaration and never written into it
        proj.profile = {**prof, "observed_present": seen, **({"observed_present_at": at} if at else {})}
    proj.scope = _system_scope(cfg.get("scope"), root, proj.problems)
    proj.agents = _system_agents(cfg.get("agents"), cfg.get("agent_registry"),
                                 [k for s in proj.scope.get("surfaces") or [] for k in (s["name"], s["id"])], proj.problems)
    from .assessment import parse_checks, project_risks
    rr = cfg.get("risk_registries") or []
    if not isinstance(rr, list) or not all(isinstance(x, str) for x in rr):
        proj.problems.append("risk_registries: must be a list of installed risk registry names or project folders")
        rr = []
    proj.risk_registries = list(rr)
    _, risks, risk_problems = project_risks(proj.risk_registries, root)
    proj.problems += risk_problems
    proj.checks = parse_checks(cfg.get("checks"), {r["id"] for r in risks}, proj.problems)
    from .testeval import parse_entries
    proj.test_eval = parse_entries(cfg.get("test_eval"), proj.checks, proj.problems)
    proj.assessment = _assessment_policy(cfg.get("assessment"), proj.problems)
    # The policy's maximum evidence age is the limit for every check that states none of its own.
    age = proj.assessment.get("max_evidence_age_days")
    if age:
        for c in proj.checks:
            if not c.get("max_age_stated"):
                c["max_age_days"] = age
    st = cfg.get("stack")
    if st is not None:
        st = st if isinstance(st, dict) else {"path": st}
        exclude = st.get("exclude") or []
        packages = st.get("packages", "manifests")
        if not st.get("path") or not isinstance(exclude, list) or packages not in ("manifests", "cdxgen"):
            proj.problems.append("stack: needs a path (a CycloneDX JSON file) and, optionally, exclude: a list of paths "
                                 "and packages: manifests or cdxgen")
        else:
            proj.stack = {"path": str(st["path"]), "exclude": [str(e) for e in exclude], "packages": packages}
            _probe(proj.root / proj.stack["path"])
            if not (proj.root / proj.stack["path"]).is_file():
                proj.problems.append(f"stack {proj.stack['path']}: file not found (conjecture stack scan --write writes it)")
    # A surface's stack names components of the declared inventory: a package, an image, a cloud
    # service as the inventory labels it, or a deployment unit.
    named = [(sf["name"], c) for sf in proj.scope.get("surfaces") or [] for c in sf.get("stack") or []]
    if named:
        known: Optional[set[str]] = None
        if proj.stack and (proj.root / proj.stack["path"]).is_file():
            from . import stack as _stack
            try:
                inv = _stack.load(proj.root / proj.stack["path"])
                known = {c["name"] for c in inv["components"]} | {c["service"] for c in inv["components"] if c["service"]}
            except ValueError:
                known = None
        if known is None:
            proj.problems.append("scope.surfaces: a surface names stack components, but no readable stack inventory is declared")
        else:
            for sname, c in named:
                if c not in known:
                    proj.problems.append(f"scope.surfaces {sname}: stack component {c!r} is not in {proj.stack['path']}")
    # A surface cannot have what the system as a whole is declared not to have.
    for sf in proj.scope.get("surfaces") or []:
        for k, v in (sf.get("characteristics") or {}).items():
            if v is True and (prof.get("capabilities") or {}).get(k) is False:
                proj.problems.append(f"scope.surfaces {sf['name']}: declares {k} present, but profile.capabilities declares it absent")
    # Foundation knowledge first: every project holds it, and a pack that names one of its entries
    # references that entry rather than defining a second copy.
    _load_modes(proj, FOUNDATION_FILE, "foundation", "foundation", "conjecture:knowledge/foundation.yaml")
    found = cfg.get("foundation") or {}
    if not isinstance(found, dict):
        proj.problems.append("foundation: must be a mapping (exclude: [{id, reason}])")
    else:
        _exclude(proj, "foundation", "foundation", found.get("exclude") or [])
    composed: list[tuple[str, str, Path]] = []
    lib = library_index() if cfg.get("packs") else {}
    for item in cfg.get("packs") or []:
        ref = str(item.get("path") or item.get("name") or "") if isinstance(item, dict) else str(item)
        p = _pack_path(ref, root)
        if p is None:
            proj.problems.append(f"pack {ref}: not found (a path, or a name under CONJECTURE_PACKS_DIR)")
            continue
        provenance = f"pack:{Path(ref).stem if '/' in ref else ref}"
        before = len(composed)
        proj.standing_packs.append(provenance[5:])
        _adopt_pack(proj, ref, provenance, p, composed, lib)
        _exclude(proj, ref, provenance, (item.get("exclude") if isinstance(item, dict) else None) or [],
                 also=[c[1] for c in composed[before:]])
    for r in cfg.get("registries") or []:
        ref = r.get("path") if isinstance(r, dict) else str(r)
        p = root / ref
        _probe(p)
        if not p.is_file():
            proj.problems.append(f"registry {ref}: file not found")
            continue
        _load_modes(proj, p, "local", "registry", ref)
    keys = {m["key"] for m in proj.modes}
    installed = _installed_entries()
    for m in proj.modes:
        # A specialisation may name an entry of any installed pack: referencing it does not adopt the
        # pack, the same as a rule's relation (_resolve_rule_relations).
        if m.get("specialises") and m["specialises"] not in keys and m["specialises"] in installed:
            m["specialises_held_by"] = installed[m["specialises"]]["pack"]
        elif m.get("specialises") and m["specialises"] not in keys:
            proj.problems.append(f"{m['source']}: {m['key']} specialises {m['specialises']!r}, which is not an entry here" + _retired_note(m["specialises"]))
        elif m.get("specialises") == m["key"]:
            proj.problems.append(f"{m['source']}: {m['key']} specialises itself; a specialisation takes its own id")
    _compose_packs(proj, composed)
    # A failure mode is one kind of entry; the others are knowledge of their own and never counted as failures.
    proj.knowledge = [m for m in proj.modes if m["type"] != "failure_mode"]
    proj.modes = [m for m in proj.modes if m["type"] == "failure_mode"]
    _categories(proj, cfg.get("categories"))
    _resolve_relations(proj)
    proj.programs = _programs(proj, cfg.get("programs"))
    proj.formations = _formations(proj, cfg.get("formations"))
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
        if c.get("authority") is not None and c.get("authority") not in CONTEXT_AUTHORITY:
            proj.problems.append(f"engineering_context {ref}: authority is binding or context")
        p = root / ref
        _probe(p)
        entry = {"kind": kind, "ref": ref, "exists": p.is_file(), "status": "documented", "authority": context_authority(c)}
        if p.is_file():
            raw = p.read_bytes()
            entry.update(digest=hashlib.sha256(raw).hexdigest()[:16], bytes=len(raw))
            if kind == "constitution" and p.suffix in (".yaml", ".yml"):
                entry["rules"] = _load_rules(proj, p, ref)
        else:
            proj.problems.append(f"engineering_context {ref}: file not found")
        proj.context.append(entry)
    # A rule names the document it codifies (`from:`). That document must be one the project
    # declares, so the console can say which rules came from which document and never infer it.
    declared = {c["ref"] for c in proj.context}
    for r in proj.rules:
        for f in r["from"]:
            if f not in declared:
                proj.problems.append(f"{r['source']}: {r['key']} is codified from {f}, which engineering_context does not declare")
    _resolve_rule_relations(proj)
    # A retired id is never reused: it would carry the old meaning in every record that cites it.
    gone = retired_ids()
    for m in [*proj.modes, *proj.knowledge]:
        if m["key"] in gone:
            proj.problems.append(f"{m['source']}: {m['key']} reuses a retired id" + _retired_note(m["key"]))
    # An operating boundary names an entry that already states it ({entry: id}); free text is kept,
    # and the console shows it as not linked, so the same rule is never written twice in two words.
    named = {m["key"] for m in proj.knowledge} | {r["key"] for r in proj.rules}
    # One shape for every reader: a list. A single sentence (boundaries: "…") is a list of one.
    raw = (proj.profile or {}).get("boundaries")
    if raw is not None and proj.profile is not None:
        if isinstance(raw, (str, dict)):
            raw = [raw]
        elif not isinstance(raw, list):
            proj.problems.append("profile.boundaries must be a list of {entry: <id>} or sentences")
            raw = []
        proj.profile["boundaries"] = [x.strip() if isinstance(x, str) else x for x in raw
                                      if not (isinstance(x, str) and not x.strip())]
    for i, b in enumerate((proj.profile or {}).get("boundaries") or []):
        if isinstance(b, dict):
            if str(b.get("entry") or "") not in named:
                proj.problems.append(f"profile.boundaries: item {i} names {b.get('entry')!r}, which is no entry or rule of this project" + _retired_note(str(b.get("entry") or "")))
        elif not isinstance(b, str):
            proj.problems.append(f"profile.boundaries: item {i} must be {{entry: <id>}} or a sentence")
    return proj


SECTIONS = ("principle", "constraint", "remediation", "verification", "practice", "governance")
ENFORCEMENT = ("required", "recommended", "advisory")


def _load_rules(proj: Project, path: Path, ref: str) -> int:
    """Constitution rules. A rule is DOCUMENTED until a named check exists for it,
    then ENFORCED; EVIDENCED is decided later, from evidence records, never from this file."""
    try:
        doc, _ = _read(path)
    except (OSError, ValueError) as e:
        proj.problems.append(f"{ref}: cannot read ({e.__class__.__name__})")
        return 0
    rules = (doc or {}).get("rules") if isinstance(doc, dict) else doc
    _load_alignment_findings(proj, ref, (doc or {}).get("alignment") if isinstance(doc, dict) else None)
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
        # measured_by: a process rule's evidence is a measurement of version history, not a test.
        from conjecture_behaviour_runner.process_measures import MEASURES
        measured = [str(x) for x in (r.get("measured_by") or [])]
        for x in measured:
            if x not in MEASURES:
                proj.problems.append(f"{ref}: {r['id']} measured_by {x!r} is not one of {', '.join(MEASURES)}")
        measured = [x for x in measured if x in MEASURES]
        # guards: the failure modes this rule prevents — ids in the project's registry.
        known = {m["key"] for m in proj.modes}
        guards = [str(g) for g in (r.get("guards") or [])]
        for g in guards:
            if g not in known:
                proj.problems.append(f"{ref}: {r['id']} guards an unknown failure mode: {g}")
        codifies = r.get("from") or []
        codifies = [str(x) for x in (codifies if isinstance(codifies, list) else [codifies])]
        related = r.get("related_domains") or []
        if not isinstance(related, list):
            proj.problems.append(f"{ref}: {r['id']} related_domains must be a list")
            related = []
        proj.rules.append({"key": r["id"], "version": str(r.get("version") or "1"), "domain": r.get("domain"),
                           "related_domains": [str(d) for d in related],
                           "section": section, "principle": " ".join(str(r["principle"]).split()),
                           "applicability": r.get("applicability") or [], "enforcement": enforcement,
                           "verification": r.get("verification") or [], "enforced_by": present,
                           # named but absent: the release gate reports these as missing evidence
                           "enforced_by_missing": missing,
                           "measured_by": measured,
                           "status": "enforced" if present else ("measured" if measured else "documented"), "source": ref,
                           "guards": [g for g in guards if g in known],
                           "source_section": r.get("source_section"),
                           # the declared documents this rule codifies (its doctrine), when stated
                           "from": codifies,
                           "scope": _scope(proj, ref, r["id"], r.get("scope"), [])[0] if r.get("scope") else None,
                           "properties": _properties(proj, ref, r["id"], r.get("properties")),
                           # a rule's domain is optional (it may apply across domains); who placed it, when stated
                           "placement": None})
        rule = proj.rules[-1]
        rule["relations"] = _rule_relations(proj, ref, r["id"], r.get("relations"))
        rule["placement"] = _placement(proj, ref, r["id"], r.get("placement"),
                                       {"primary_domain": bool(r.get("domain")), "related_domains": bool(related),
                                        "scope": bool(rule["scope"]),
                                        "properties": bool(rule["properties"])})
        n += 1
    return n


RULE_RELATION_STATUS = ("draft", "accepted")
ALIGNMENT_FINDINGS = ("no_counterpart",)


def _load_alignment_findings(proj: Project, ref: str, raw: Any) -> None:
    """The constitution's ``alignment`` list: obligations assessed and found to have no project rule
    (they apply directly). Each is written by the Review decision that accepted it (proposal)."""
    if raw is None:
        return
    if not isinstance(raw, list):
        proj.problems.append(f"{ref}: alignment is a list")
        return
    for i, x in enumerate(raw):
        to, finding, prop = (str(x.get(k) or "") for k in ("to", "finding", "proposal")) if isinstance(x, dict) else ("", "", "")
        if not to or finding not in ALIGNMENT_FINDINGS or not re.fullmatch(r"prop_[A-Za-z0-9_]+", prop):
            proj.problems.append(f"{ref}: alignment {i} needs to (an entry id), finding ({', '.join(ALIGNMENT_FINDINGS)}) "
                                 "and the Review proposal that accepted it (proposal)")
            continue
        proj.alignment_findings.append({"to": to, "finding": finding, "proposal": prop, "source": ref})


def _rule_relations(proj: Project, ref: str, key: str, raw: Any) -> list[dict[str, Any]]:
    """How a rule relates to library knowledge: typed relations, each a draft until a person accepts
    it (by, date). ``extent: partial`` says the rule covers only part of the target. A relation is a
    semantic mapping: it adopts nothing, decides no applicability and claims no conformance; a rule
    with none is the project's own doctrine, as legitimate as one with many."""
    out = []
    for r in _relations(proj, ref, key, raw):
        src = next(x for x in raw if isinstance(x, dict) and x.get("type") == r["type"] and str(x.get("to")) == r["to"])
        status = str(src.get("status") or "draft")
        if status not in RULE_RELATION_STATUS:
            proj.problems.append(f"{ref}: {key} relation {r['type']} {r['to']}: status {status!r} is not one of {', '.join(RULE_RELATION_STATUS)}")
            continue
        # Accepted by a person: named here (by, date), or by the Review decision that wrote it (proposal),
        # which keeps who decided and when in the one record of that decision.
        prop = str(src.get("proposal") or "")
        if status == "accepted" and not ((src.get("by") and src.get("date")) or re.fullmatch(r"prop_[A-Za-z0-9_]+", prop)):
            proj.problems.append(f"{ref}: {key} relation {r['type']} {r['to']}: an accepted relation names who accepted it and when "
                                 "(by, date), or the Review proposal that accepted it (proposal)")
            continue
        extent = src.get("extent")
        if extent not in (None, "partial"):
            proj.problems.append(f"{ref}: {key} relation {r['type']} {r['to']}: extent {extent!r} is not partial")
            continue
        out.append({**r, "status": status, **({"by": str(src["by"]), "date": str(src["date"])} if status == "accepted" and src.get("by") else {}),
                    **({"proposal": prop} if prop else {}),
                    **({"extent": "partial"} if extent else {})})
    return out


def _installed_entries() -> dict[str, dict[str, Any]]:
    """Every entry of every installed pack, by id, with the pack that holds it: what a project may
    reference without adopting."""
    out: dict[str, dict[str, Any]] = {}
    for p in available_packs():
        for e in p["entries"]:
            out.setdefault(e["id"], {**e, "pack": p["name"]})
    return out


def installed_unadopted_entries(adopted: set[str], root: Optional[Path] = None,
                                excluded: Optional[dict[str, str]] = None) -> list[dict[str, Any]]:
    """The entries of every installed pack the project has not adopted, read the way an adopted pack is
    read, each marked adopted: false. A person can browse and reference them; adopting a pack is what
    makes its entries part of what the project holds itself to. ``excluded`` maps the entries the project
    excluded from a pack it adopts to its reason: they are part of the knowledge base too, so they come
    back marked excluded, with the reason, rather than vanishing from every view."""
    out: list[dict[str, Any]] = []
    excluded = excluded or {}
    for pk in available_packs():
        on = pk["name"] in adopted
        if on and not excluded:
            continue
        path = _pack_path(pk["name"], root or Path.cwd())
        if path is None:
            continue
        tmp = Project(root=root or Path.cwd(), file=None, project="", system="")
        _adopt_pack(tmp, pk["name"], f"pack:{pk['name']}", path, [])
        for m in tmp.modes:
            if m["provenance"] == "foundation":
                continue
            if not on:
                out.append({**entry_row(m), "adopted": False})
            elif m["key"] in excluded:
                out.append({**entry_row(m), "adopted": True, "excluded": True, "exclusion_reason": excluded[m["key"]]})
    return out


def pack_entries(names: list[str], root: Optional[Path] = None) -> dict[str, Any]:
    """What a set of packs points at, resolved through the library as adopting them would: each entry
    (foundation ones included) with the packs that bring it, nested packs counted for the outer one,
    and the risks and checks they name. Used for a campaign's packs, adopted by the project or not."""
    tmp = Project(root=root or Path.cwd(), file=None, project="", system="")
    _load_modes(tmp, FOUNDATION_FILE, "foundation", "foundation", "conjecture:knowledge/foundation.yaml")
    composed: list[tuple[str, str, Path]] = []
    lib = library_index()
    missing = []
    for n in names:
        p = _pack_path(str(n), tmp.root)
        if p is None:
            missing.append(str(n))
            continue
        _adopt_pack(tmp, str(n), f"pack:{n}", p, composed, lib)
    _compose_packs(tmp, composed)
    risks = sorted({r for pk in tmp.packs for r in pk["pointers"]["risks"]})
    checks = sorted({c for pk in tmp.packs for c in pk["pointers"]["checks"]})
    return {"entries": [entry_row(m) for m in tmp.modes if m.get("packs")], "risks": risks, "checks": checks,
            "packs": [{k: pk[k] for k in ("name", "aligned_to", "requires", "version")} for pk in tmp.packs],
            "missing": missing, "problems": tmp.problems}


def _resolve_rule_relations(proj: Project) -> None:
    """A rule's relation names an entry of this project, or of any installed pack: referencing a pack
    entry does not adopt the pack, and the relation says which pack holds it. The ontology decides
    which relation may join a rule to which kind of entry; a retired id is never a target."""
    from conjecture_behaviour_runner.ontology import ontology
    rows = [r for r in ontology().get("knowledge_relations") or [] if "constitution" in (r.get("from") or [])]
    entries = {m["key"]: m for m in [*proj.modes, *proj.knowledge]}
    installed = {}
    for p in available_packs():
        for e in p["entries"]:
            installed.setdefault(e["id"], {**e, "pack": p["name"]})
    gone = retired_ids()
    for rule in proj.rules:
        kept = []
        for r in rule.get("relations") or []:
            if r["to"] in gone:
                proj.problems.append(f"{rule['source']}: {rule['key']} {r['type']} {r['to']}: a retired id is never a target" + _retired_note(r["to"]))
                continue
            e = entries.get(r["to"])
            if e is not None:
                to_type, name, prov = e["type"], e.get("name") or e["key"], e.get("provenance") or ""
                pack = prov[5:] if prov.startswith("pack:") else ("foundation" if prov == "foundation" else None)
            elif r["to"] in installed:
                i = installed[r["to"]]
                to_type, name, pack = i["type"], i["name"], i["pack"]
            else:
                proj.problems.append(f"{rule['source']}: {rule['key']} {r['type']} {r['to']}: no entry of this project or of an installed pack has that id")
                continue
            row = next((x for x in rows if x["type"] == r["type"] and to_type in (x.get("to") or [])), None)
            if row is None:
                proj.problems.append(f"{rule['source']}: {rule['key']} {r['type']} {r['to']}: the ontology allows no "
                                     f"{r['type']} relation from a constitution rule to a {to_type}")
                continue
            kept.append({**r, "reads_as": row["reads_as"], "to_type": to_type, "to_name": name, "pack": pack,
                         # in this project's knowledge (foundation, an adopted pack, its own) or only installed
                         "in_project": e is not None})
            if e is not None:
                e.setdefault("rules", []).append({"rule": rule["key"], "type": r["type"], "reads_as": row["reads_as"],
                                                  "status": r["status"], **({"extent": "partial"} if r.get("extent") else {})})
        rule["relations"] = kept


_STARTER_REGISTRY = """\
# Your failure modes. One entry per named way your system fails.
entries:
  - id: example_failure_mode
    failure_mode: Example failure mode
    law: What must stay true, stated so a test can fail it.
    dimension: cognition
    failure_family: Example family
"""


def available_packs() -> list[dict[str, Any]]:
    """Packs installed with Conjecture and under CONJECTURE_PACKS_DIR: name, title, size, context."""
    packs_env = os.getenv("CONJECTURE_PACKS_DIR")
    bases = ([Path(packs_env).expanduser()] if packs_env else []) + [Path(__file__).parent / "packs"]
    out, seen = [], set()
    lib: Optional[dict[str, dict[str, Any]]] = None
    for base in bases:
        _probe(base)
        found = sorted({f.parent.name: f for pat in reversed(PACK_FILES) for f in (base.glob(f"*/{pat}") if base.is_dir() else [])}.values())
        for f in found:
            name = f.parent.name
            if name in seen:
                continue
            seen.add(name)
            try:
                doc, digest = _read(f)
            except (OSError, ValueError):
                continue
            doc = doc if isinstance(doc, dict) else {}
            # What the pack brings: its own entries (first format), or the library entries it points at.
            pointed = _pointed_entries(doc, lib if lib is not None else (lib := library_index()))
            if pointed is not None:
                doc = {**doc, "entries": pointed}
            defined: dict[str, int] = {}
            for e in _entries(doc):
                if isinstance(e, dict):
                    t = str(e.get("type") or "failure_mode")
                    defined[t] = defined.get(t, 0) + 1
            out.append({"name": name, "title": doc.get("title") or name.replace("_", " "),
                        "description": doc.get("description"), "defined": defined,
                        "families": len({str(e.get("failure_family")) for e in _entries(doc)
                                         if isinstance(e, dict) and e.get("failure_family")}),
                        "composition": pack_composition(doc), "requires_packs": [str(x) for x in doc.get("requires_packs") or []],
                        "version": doc.get("version"), "context": doc.get("context"),
                        "failure_modes": defined.get("failure_mode", 0), "digest": digest,
                        "keys": sorted(str(e.get("id") or e.get("key") or "") for e in _entries(doc) if isinstance(e, dict)),
                        "entries": [{"id": str(e.get("id") or e.get("key") or ""), "type": str(e.get("type") or "failure_mode"),
                                     "name": str(e.get("name") or e.get("failure_mode") or e.get("id") or ""),
                                     "requires": [str(x) for x in e.get("requires") or []],
                                     "requires_any": [str(x) for x in e.get("requires_any") or []]}
                                    for e in _entries(doc) if isinstance(e, dict)],
                        "aligned_to": doc.get("aligned_to"), "requires": _ids(doc.get("requires")),
                        "pointers": pack_pointers(doc) if pointed is not None else None,
                        "installed_with": "conjecture" if base == bases[-1] else "CONJECTURE_PACKS_DIR"})
    return out


def _pointed_entries(doc: dict[str, Any], lib: dict[str, dict[str, Any]]) -> Optional[list[dict[str, Any]]]:
    """The library entries a pointer pack names (foundation ones included), in its order; None for a
    pack in the first format, which defines its own."""
    if _defines(doc):
        return None
    found = {e["id"]: e for e in _entries(_read(FOUNDATION_FILE)[0])}
    ptr = pack_pointers(doc)
    out = []
    for key in ptr["failure_modes"] + ptr["discipline"]:
        e = (lib.get(key) or {}).get("entry") or found.get(key)
        if e is not None:
            out.append(e)
    return out


_TAXONOMY: dict[str, Any] = {}


def taxonomy() -> dict[str, Any]:
    """The library taxonomy (knowledge/taxonomy.yaml): capabilities and the common system types."""
    if not _TAXONOMY:
        doc = _fast_yaml((Path(__file__).parent / "knowledge" / "taxonomy.yaml").read_text(encoding="utf-8"))
        _TAXONOMY.update(capabilities=doc.get("capabilities") or {}, system_types=doc.get("system_types") or {},
                         archetype_dimensions=doc.get("archetype_dimensions") or {},
                         context_dimensions=doc.get("context_dimensions") or {},
                         arrangements=doc.get("arrangements") or {},
                         improvement_targets=doc.get("improvement_targets") or [],
                         improvement_governance=doc.get("improvement_governance") or [],
                         classification_rules=doc.get("classification_rules") or [])
    return _TAXONOMY


# The four architectural domains a capability belongs to.
CAPABILITY_DOMAINS = ("cognition", "knowledge", "operations", "governance")
# An entry's primary_domain may instead say it deliberately applies in every domain. That is a stated
# classification, recorded like any placement; an entry with no domain is unclassified, never cross-domain.
CROSS_DOMAIN = "cross_domain"


def system_archetypes() -> list[str]:
    """The canonical system archetypes, in the taxonomy's order."""
    return list(taxonomy()["system_types"])


def archetype_dimensions() -> list[str]:
    """The organisational lenses over the archetypes, for discovery and presentation."""
    return list(taxonomy()["archetype_dimensions"])


def context_dimensions() -> list[str]:
    """The dimensions that classify a system apart from its archetypes."""
    return list(taxonomy()["context_dimensions"])


def arrangements() -> list[str]:
    """The kinds of coordination a system may use: progression, activation and settlement (draft)."""
    return list(taxonomy()["arrangements"])


def applicability(requires: list[str], profile: Optional[dict[str, Any]] = None,
                  requires_any: Optional[list[str]] = None) -> dict[str, Any]:
    """Which system types a mode applies to, and whether it applies to this system. ``requires``
    needs every capability it names; ``requires_any`` needs at least one of its capabilities. A
    capability counts as present when the profile declares it true or a person accepted it as
    observed present. Undeclared capabilities leave ``applies_to_system`` as None: unknown, not no.
    (Not the registry's own ``applies_to``, which names surface families.)"""
    tx, req, alt = taxonomy(), set(requires or []), set(requires_any or [])
    types = [k for k, t in tx["system_types"].items()
             if req <= set(t.get("capabilities") or []) and (not alt or alt & set(t.get("capabilities") or []))]
    # Fitting a type only says the type does not rule the mode out; needing one of the type's
    # defining capabilities makes the mode specific to it.
    specific = [k for k in types if (req | alt) & set(tx["system_types"][k].get("defining_capabilities") or [])]
    caps = (profile or {}).get("capabilities") or {}
    # A capability a person accepted as observed present (discovery) widens what applies and never
    # narrows it: declared absent but observed present is contested, which leaves the answer open.
    seen = set((profile or {}).get("observed_present") or [])

    def absent_(c: str) -> bool:
        return caps.get(c) is False and c not in seen

    absent = sorted(c for c in req if absent_(c))
    contested = sorted(c for c in req if caps.get(c) is False and c in seen)
    undeclared = sorted(c for c in req if caps.get(c) is not True and caps.get(c) is not False)
    alt_absent = bool(alt) and all(absent_(c) for c in alt)
    alt_met = not alt or any(caps.get(c) is True for c in alt)
    if absent or alt_absent:
        here: Optional[bool] = False
        state, basis = "not_applicable", {"declared_absent": absent or sorted(alt)}
    elif not undeclared and not contested and alt_met:
        here = True
        state, basis = "applicable", {"declared_present": sorted(req | {c for c in alt if caps.get(c) is True})}
    else:
        # Missing context is never exclusion: an undeclared capability leaves the answer open.
        here = None
        open_alt = sorted(c for c in alt if not alt_met and caps.get(c) is None)
        state, basis = "undetermined", {k: v for k, v in (("undeclared", undeclared), ("contested", contested),
                                                           ("undeclared_any_of", open_alt),
                                                           ("observed_present", sorted(c for c in [*undeclared, *open_alt] if c in seen))) if v}
    # conditionally_applicable (every required capability present, an architectural condition
    # undeclared) needs architectural conditions on entries and profiles, which are not built; no
    # entry can reach it yet, and readers say so rather than show it empty.
    return {"system_types": types, "specific_to": specific, "applies_to_system": here,
            "applicability_state": state, "applicability_basis": basis}


# The four answers of applicability, resolved for one system in its declared context.
APPLICABILITY_STATES = ("applicable", "not_applicable", "conditionally_applicable", "undetermined")
