"""Assurance campaigns: independent, persistent undertakings against one system under assurance.

A system under assurance is described once (its profile, map and engineering context). A project may
run several campaigns against it, each its own undertaking: release assurance under a strict policy,
continuous assurance on every change, a targeted architecture review. A campaign states its purpose
and objectives, its scope, what it leaves out of the knowledge base and why, its assurance policy,
which checks it uses, what evidence and acceptance it requires, and when it runs.

The plan is the part of the definition that decides what an execution establishes. It is versioned
by its content: editing it makes a new version, and a version is executed only once a named person
has confirmed it. An execution evaluates the confirmed plan against the evidence on record and keeps
the system, plan, policy and knowledge versions it ran against, so two executions can be compared
and a drift between them is never confused with a change of plan.

Campaign execution is not mechanism execution: a mechanism (a test suite, a scanner, an audit)
produces evidence; a campaign execution reads that evidence through its plan and concludes.

The system's declaration (its ``conjecture.yaml``) has baseline versions: a person accepts a change
to it and that acceptance is numbered. A version points at the declaration by digest and copies
nothing. Three rules keep campaigns aligned with it (docs/console-assurance-lifecycle.md §13): a
campaign's references are checked against the current declaration; a confirmed plan records the
baseline it was confirmed against and needs confirming again only when something it uses changed;
and comparing executions keeps baseline, implementation, knowledge and context drift apart. An
engineering document is part of the baseline by its authority: a binding one (an adopted
constitution, principles, constraints) by its digest; a context one is tracked beside it.

Campaigns and their executions are kept in the installation's database (docs/STORAGE.md), under
the project they concern. A project is named by ``where``: the path of its ``conjecture.yaml`` (the
console's own project) or its name (another project the console assures). Campaigns written as
files before the database are imported the first time the project's campaigns are read, from
beside its project file or from the console's records folder for that project; the files are kept:
    campaigns/<id>/campaign.yaml            the definition and its confirmed plan versions
    campaigns/<id>/executions/<stamp>.json  one execution each
"""
from __future__ import annotations

import copy
import hashlib
import json
import platform
import re
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Union

import yaml
from . import yaml_io

Where = Union[Path, str]

FORMAT = "conjecture-campaign/2"
EXECUTION_FORMAT = "conjecture-campaign-execution/1"

STATUSES = ("draft", "active", "retired")
RIGOR = ("strict", "standard", "routine")
TRIGGERS = ("manual", "before_release", "on_change", "nightly", "weekly")
# The fields that make up the plan: a change to any of them is a new plan version.
PLAN_FIELDS = ("scope", "knowledge", "policy", "verification", "evidence_requirements", "acceptance", "packs")
# A plan field an older campaign never had: absent, it is left out of the plan rather than read as
# empty, so a campaign that names no packs keeps the plan (and the digest) it was confirmed with.
OPTIONAL_PLAN_FIELDS = ("packs",)
# The campaign's explicit exception policy for release (``acceptance.release_exceptions``): which
# active governance responses let a release be authorised with an included obligation failed or
# unproven. Stated by nobody, none does.
RELEASE_EXCEPTIONS = ("waived", "risk_accepted")
POLICY_FIELDS = {"accept_inferred": bool, "independent_evidence": bool, "live_model_evaluation": bool,
                 "max_evidence_age_days": int}
_ID = re.compile(r"^[a-z][a-z0-9_]{1,62}$")


def _dir(where: Where) -> Path:
    """The folder campaigns were written to as files, before the database: beside the project file,
    or, for a project named by its slug, the console's records folder for it."""
    if isinstance(where, str):
        from .run_records import records_dir
        return records_dir(where) / "campaigns"
    where = Path(where)
    return (where.parent if where.suffix in (".yaml", ".yml") else where) / "campaigns"


def _pid(s: Any, where: Where, *, create: bool) -> Optional[int]:
    """The project ``where`` names. Reading never registers one."""
    from sqlalchemy import select

    from .store.models import Project
    if isinstance(where, str):
        from .run_records import _SLUG, _project_id
        if not _SLUG.match(where):
            return None
        if create:
            return _project_id(s, where)
        return s.scalar(select(Project.id).where(Project.slug == where))
    from .ledger import _root
    from .proposal_store import _find, _project
    if Path(where).is_file():
        root = _root(str(where))
    else:  # a project file not written yet: the repository it would govern
        parent = Path(where).parent
        root = (parent.parent if parent.name == ".conjecture" else parent).resolve()
    return _project(s, root) if create else _find(s, root)


_imported: set[str] = set()


def _ensure_imported(where: Where) -> None:
    from .installation import database_url
    try:
        d = _dir(where)
    except ValueError:
        return
    key = f"{database_url()}::{d}"
    if key not in _imported:
        _imported.add(key)
        if d.is_dir():
            import_files(where)


def import_files(where: Where) -> dict[str, Any]:
    """Import the campaigns and executions written as files (see the module docstring) in one
    transaction. Repeatable: a campaign or execution already held under its id is left as it is.
    The files are not touched."""
    from sqlalchemy import select

    from .store.db import operational
    from .store.models import Campaign, CampaignExecution
    d = _dir(where)
    out: dict[str, Any] = {"found": {"campaigns": 0, "executions": 0}, "imported": {"campaigns": 0, "executions": 0},
                           "unreadable": [], "files_kept": True}
    defs = sorted(d.glob("*/campaign.yaml")) if d.is_dir() else []
    if not defs:
        return out
    with operational() as s, s.begin():
        pid = _pid(s, where, create=True)
        for f in defs:
            try:
                c = yaml_io.safe_load(f.read_text(encoding="utf-8")) or {}
            except (OSError, ValueError, yaml.YAMLError):
                out["unreadable"].append(str(f))
                continue
            if not (isinstance(c, dict) and c.get("format") == FORMAT and _ID.match(str(c.get("id") or ""))):
                continue
            cid = c["id"]
            out["found"]["campaigns"] += 1
            if s.scalar(select(Campaign.seq).where(Campaign.project_id == pid, Campaign.campaign_id == cid)) is None:
                s.add(Campaign(project_id=pid, campaign_id=cid, definition=c, created_at=_now(None),
                               updated_at=_now(None)))
                out["imported"]["campaigns"] += 1
            held = set(s.scalars(select(CampaignExecution.execution_id).where(
                CampaignExecution.project_id == pid, CampaignExecution.campaign_id == cid)))
            for ef in sorted((f.parent / "executions").glob("*.json")):
                try:
                    e = json.loads(ef.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    out["unreadable"].append(str(ef))
                    continue
                if not (isinstance(e, dict) and e.get("format") == EXECUTION_FORMAT):
                    continue
                eid = str(e.get("id") or ef.stem)[:40]
                out["found"]["executions"] += 1
                if eid in held:
                    continue
                s.add(CampaignExecution(project_id=pid, campaign_id=cid, execution_id=eid,
                                        started_at=str(e.get("started_at") or ""), record=e))
                held.add(eid)
                out["imported"]["executions"] += 1
    return out


def _now(now: Optional[datetime]) -> datetime:
    return now or datetime.now(timezone.utc)


def plan_of(c: dict[str, Any]) -> dict[str, Any]:
    return {k: copy.deepcopy(c.get(k)) for k in PLAN_FIELDS if k not in OPTIONAL_PLAN_FIELDS or k in c}


def plan_digest(c: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(plan_of(c), sort_keys=True, default=str).encode()).hexdigest()[:12]


def check_definition(c: dict[str, Any]) -> list[str]:
    """What is wrong with a campaign definition, in the reader's terms."""
    out = []
    if not _ID.match(str(c.get("id") or "")):
        out.append("a campaign needs an id in lower_snake_case")
    if not str(c.get("name") or "").strip():
        out.append("a campaign needs a name")
    scope = c.get("scope") or {}
    if not isinstance(scope, dict):
        out.append("scope must be a mapping")
    elif "obligations" in scope:
        ids = scope["obligations"]
        if not (isinstance(ids, list) and ids and all(isinstance(x, str) and x.strip() for x in ids)):
            out.append("scope obligations must be a nonempty list of obligation ids")
    if c.get("status", "draft") not in STATUSES:
        out.append(f"status must be one of {', '.join(STATUSES)}")
    pol = c.get("policy") or {}
    if not isinstance(pol, dict):
        out.append("policy must be a mapping")
        pol = {}
    if pol.get("rigor") not in (None, *RIGOR):
        out.append(f"policy rigor must be one of {', '.join(RIGOR)}")
    for k, t in POLICY_FIELDS.items():
        if k in pol and not (isinstance(pol[k], t) and not (t is int and isinstance(pol[k], bool))):
            out.append(f"policy {k} must be {'yes or no' if t is bool else 'a whole number'}")
    if pol.get("max_evidence_age_days") is not None and isinstance(pol.get("max_evidence_age_days"), int) and pol["max_evidence_age_days"] < 1:
        out.append("policy max_evidence_age_days must be at least 1")
    sch = c.get("schedule") or {}
    if sch.get("trigger") not in (None, *TRIGGERS):
        out.append(f"schedule trigger must be one of {', '.join(TRIGGERS)}")
    for x in (c.get("knowledge") or {}).get("exclude") or []:
        if not (isinstance(x, dict) and x.get("id") and str(x.get("reason") or "").strip()):
            out.append("every knowledge exclusion names an id and its reason")
            break
    if "packs" in c and not (isinstance(c["packs"], list) and all(isinstance(x, str) and _ID.match(x) for x in c["packs"])):
        out.append("packs is a list of pack names")
    acc = c.get("acceptance") or {}
    if "established_min_pct" in acc and not (isinstance(acc["established_min_pct"], int) and 0 <= acc["established_min_pct"] <= 100):
        out.append("acceptance established_min_pct is a whole number from 0 to 100")
    if "release_exceptions" in acc:
        rx = acc["release_exceptions"]
        if not (isinstance(rx, list) and set(rx) <= set(RELEASE_EXCEPTIONS)):
            out.append("acceptance release_exceptions lists any of " + ", ".join(RELEASE_EXCEPTIONS))
    return out


# ── the baseline: what the declaration is, and which version of it a person accepted ─────────────

# The project-file keys that define the system under assurance: its capabilities, surfaces and
# architecture, the knowledge it adopts and its verification regime. A change to any of them is
# baseline drift; a change to the others (its name, where journeys and reports live) is not.
BASELINE_KEYS = ("profile", "scope", "agents", "agent_registry", "formations", "packs", "registries",
                 "risk_registries", "categories", "foundation", "checks", "assessment")
# Engineering documents are part of the baseline by their authority, not their file type: a binding
# one (an adopted constitution, principles or constraints) as ``binding:<path>``, by the digest of its
# content; a context one (AGENTS.md, a README, an architecture description, unless adopted) is
# recorded beside the baseline, and a change to it is context drift (registry.context_authority).
BINDING = "binding:"
# a declared registry or constitution, by content: the knowledge a plan adopts (scheme 3)
KNOWLEDGE = "knowledge:"
# Of those, what every campaign's obligations are read through: what applies (capabilities,
# surfaces, adopted knowledge), how evidence is judged, and the binding obligations. The checks a
# campaign uses are added per check (``check:<id>``) when it names them, or as the whole key when it
# uses them all.
_USED_BY_EVERY_CAMPAIGN = ("profile", "scope", "packs", "registries", "risk_registries", "categories",
                           "foundation", "assessment")


def _h(v: Any) -> str:
    return hashlib.sha256(json.dumps(v, sort_keys=True, default=str).encode()).hexdigest()[:12]


def _check_ref(x: Any) -> Optional[str]:
    return str(x.get("id") or x.get("uses") or "") or None if isinstance(x, dict) else (str(x) if x else None)


def declaration(proj: Any) -> Optional[dict[str, Any]]:
    """The declaration as the project file states it now. ``keys``: a digest per baseline key and per
    binding engineering document (None when it is not declared, or the document is missing);
    ``checks``: one per declared check; ``context``: one per context document; ``digest``: of the
    baseline (keys) as a whole. None when the project file cannot be read."""
    from .registry import context_authority, project_root
    f = getattr(proj, "file", None)
    from .registry import _read
    try:
        doc = _read(Path(f))[0] if f else None
    except (OSError, UnicodeDecodeError, ValueError, yaml.YAMLError):
        return None
    if not isinstance(doc, dict):
        return None
    keys: dict[str, Optional[str]] = {k: None if doc.get(k) is None else _h(doc.get(k)) for k in BASELINE_KEYS}
    context: dict[str, Optional[str]] = {}
    material: dict[str, Optional[str]] = {}
    root = project_root(Path(f))
    for e in doc.get("engineering_context") or []:
        e = e if isinstance(e, dict) else {"path": str(e)}
        ref = str(e.get("path") or "")
        if not ref:
            continue
        d = _digest(root / ref)
        if context_authority(e) == "binding":
            keys[BINDING + ref] = d
            material[BINDING + ref] = _content_digest(root / ref)
        else:
            context[ref] = d
            if (e.get("kind") or "other") == "constitution":
                # the rules a constitution states decide what applies and what proves it, binding or not
                material[KNOWLEDGE + ref] = _content_digest(root / ref)
    for r in doc.get("registries") or []:
        ref = str((r.get("path") if isinstance(r, dict) else r) or "")
        if ref:
            # a registry's entries and the checks it attaches are adopted knowledge, read by content
            material[KNOWLEDGE + ref] = _content_digest(root / ref)
    rows = [x for x in doc.get("checks") or [] if _check_ref(x)]
    checks = {_check_ref(x): _h(x) for x in rows}
    prof = doc.get("profile") if isinstance(doc.get("profile"), dict) else {}
    material["profile"] = None if doc.get("profile") is None else _h({k: prof.get(k) for k in _PROFILE_MATERIAL})
    return {"digest": _h(keys), "keys": keys, "checks": checks, "context": context,
            "check_bindings": {x["id"]: x for x in getattr(proj, "checks", None) or []},
            "material": material, "check_lens": _check_lenses(rows),
            "project_file_digest": _digest(Path(f))}


def declared_paths(doc: Any) -> list[str]:
    """Every file the project file names (each ``path:`` value, at any depth), relative to the
    project root: what the declaration is made of besides the project file itself."""
    out: set[str] = set()

    def walk(x: Any) -> None:
        if isinstance(x, dict):
            for k, v in x.items():
                if k == "path" and isinstance(v, str) and v and not v.startswith(("/", "~")) and "://" not in v:
                    out.add(v)
                else:
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(doc)
    return sorted(out)


def _git(root: Path, *args: str) -> Optional[str]:
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                              timeout=10, check=True).stdout
    except (OSError, subprocess.SubprocessError):
        return None


def config_revision(proj: Any) -> tuple[Optional[str], str]:
    """The Git commit at which the declaration (the project file and every file it names) stands
    exactly as it is now, or None and why. Git holds the history; a baseline records the revision."""
    from .registry import project_root
    f = getattr(proj, "file", None)
    if not f:
        return None, "the project file cannot be read"
    root = project_root(Path(f))
    top = (_git(root, "rev-parse", "--show-toplevel") or "").strip()
    head = (_git(root, "rev-parse", "HEAD") or "").strip()
    if not top or not head:
        return None, "the project is not in a Git repository with a commit"
    try:
        doc = yaml_io.safe_load(Path(f).read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return None, "the project file cannot be read"
    files = [str(Path(f).resolve())] + [str((root / p).resolve()) for p in declared_paths(doc)]
    dirty = _git(Path(top), "status", "--porcelain", "--", *files)
    if dirty is None:
        return None, "Git could not report the declaration's state"
    if dirty.strip():
        return None, "the declaration has uncommitted changes"
    return head, ""


def _diff(before: dict[str, Any], after: dict[str, Any]) -> dict[str, list[str]]:
    """What was added, changed and removed between two sets of digests (None: not declared)."""
    ks = sorted(set(before) | set(after))
    return {"added": [k for k in ks if before.get(k) is None and after.get(k) is not None],
            "changed": [k for k in ks if before.get(k) is not None and after.get(k) is not None and before[k] != after[k]],
            "removed": [k for k in ks if before.get(k) is not None and after.get(k) is None]}


def _change(prev: Optional[dict[str, Any]], keys: dict[str, Any]) -> dict[str, Any]:
    """An acceptance as an event: the first establishes the baseline, with its initial contents;
    every later one revises it, against the version before."""
    if prev is None:
        return {"event": "established", "contents": sorted(k for k, v in keys.items() if v is not None)}
    return {"event": "revised", **_diff(prev, keys)}


def _baseline_rows(s: Any, pid: Optional[int]) -> list[Any]:
    from sqlalchemy import select

    from .store.models import BaselineVersion
    return [] if pid is None else list(s.scalars(select(BaselineVersion).where(
        BaselineVersion.project_id == pid).order_by(BaselineVersion.version)))


def _row(r: Any) -> dict[str, Any]:
    return {"version": r.version, "digest": r.declaration_digest, "project_file_digest": r.project_file_digest,
            "keys": dict(r.key_digests or {}), "context": dict(r.context_digests or {}), "change": dict(r.changed or {}),
            "config_revision": r.config_revision,
            "accepted": {"by": r.accepted_by, "at": r.accepted_at.isoformat() if r.accepted_at else None}}


def baseline_versions(where: Optional[Where]) -> list[dict[str, Any]]:
    """Every accepted baseline version of the project, newest first: v1 established, later ones revised."""
    from .store.db import operational
    if not where:
        return []
    with operational() as s:
        out = [_row(r) for r in _baseline_rows(s, _pid(s, where, create=False))]
    return [{k: v for k, v in r.items() if k not in ("keys", "context")} for r in out[::-1]]


def _accepted(where: Optional[Where]) -> Optional[dict[str, Any]]:
    from .store.db import operational
    if not where:
        return None
    with operational() as s:
        rows = _baseline_rows(s, _pid(s, where, create=False))
        return _row(rows[-1]) if rows else None


def baseline_state(where: Optional[Where], proj: Any) -> dict[str, Any]:
    """The accepted baseline version and how the project stands against it. ``pending``: the
    declaration differs from it (``change`` says how: the baseline not yet established, or what a
    revision would add, change and remove). ``context_drift``: context documents changed since; they
    are not the baseline and do not make it pending."""
    cur, acc = declaration(proj), _accepted(where)
    base = {"version": acc and acc["version"], "accepted": acc and acc["accepted"],
            "config_revision": acc and acc.get("config_revision")}
    if cur is None:
        return {"available": False, **base, "pending": False, "change": None, "context_drift": None,
                "declaration_digest": None}
    pending = acc is None or acc["digest"] != cur["digest"]
    return {"available": True, **base, "pending": pending,
            "change": _change(acc and acc["keys"], cur["keys"]) if pending else None,
            "context_drift": _diff(acc["context"], cur["context"]) if acc else None,
            "declaration_digest": cur["digest"], "project_file_digest": cur["project_file_digest"]}


def accept_baseline(where: Where, proj: Any, by: str, *, now: Optional[datetime] = None) -> dict[str, Any]:
    """A named person accepts the declaration as it stands: the first acceptance establishes the
    baseline (v1, with its initial contents), each later one revises it. Refused when the baseline
    is unchanged — a context document changing is not a revision — or while the project file has
    problems."""
    from .store.db import operational
    from .store.models import BaselineVersion
    by = by.strip()
    if not by:
        return {"ok": False, "error": "Say who accepts the baseline."}
    cur = declaration(proj)
    if cur is None:
        return {"ok": False, "error": "The project file cannot be read."}
    probs = [p for p in getattr(proj, "problems", None) or []]
    if probs:
        return {"ok": False, "error": "The declaration has problems to resolve first: " + "; ".join(probs[:5]) + "."}
    with operational() as s, s.begin():
        pid = _pid(s, where, create=True)
        rows = _baseline_rows(s, pid)
        last = rows[-1] if rows else None
        if last is not None and last.declaration_digest == cur["digest"]:
            return {"ok": False, "error": f"Baseline version {last.version} already accepts this declaration."}
        change = _change(None if last is None else dict(last.key_digests or {}), cur["keys"])
        v = (last.version if last else 0) + 1
        rev, why = config_revision(proj)
        s.add(BaselineVersion(project_id=pid, version=v, declaration_digest=cur["digest"],
                              project_file_digest=cur["project_file_digest"], key_digests=cur["keys"],
                              context_digests=cur["context"], changed=change, config_revision=rev,
                              accepted_by=by[:120], accepted_at=_now(now)))
    # Without a committed revision the accepted declaration cannot be read back once the file
    # changes: the standing posture is then provisional until it is accepted again. Said, not hidden.
    return {"ok": True, "baseline": {"version": v, "change": change, "config_revision": rev,
                                     **({"revision_note": f"No Git revision recorded: {why}. Once the declaration "
                                         "changes, this baseline cannot be read back to evaluate against."} if not rev else {}),
                                     "accepted": {"by": by[:120], "at": _now(now).isoformat()}}}


# What of the profile decides what applies: who may see the code, the capabilities and the boundaries.
# Its prose (architecture, descriptions) is read by people and computes nothing, so rewording it is not
# a change to any plan.
_PROFILE_MATERIAL = ("access", "capabilities", "boundaries")
# The scheme a confirmation's dependencies were recorded under. A confirmation from before it is
# compared under the scheme it was recorded with, so moving the rule neither drops nor restores one.
_USES_SCHEME = "3"


def _content_digest(path: Path) -> Optional[str]:
    """A document's content as it is read: a YAML document parsed, any other with its whitespace
    normalised, so a reformatting is not a change of content."""
    if path.suffix in (".yaml", ".yml"):
        from .registry import _read
        try:
            return _h(_read(path)[0])  # parsed once per change of the file
        except (OSError, UnicodeDecodeError):
            return None
        except (yaml.YAMLError, ValueError):
            pass
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    return _h(" ".join(text.split()))


def _check_lenses(rows: list[Any]) -> dict[str, Optional[str]]:
    """Each declared check's lens, from the check catalog (or the row itself when it names one)."""
    try:
        from .assessment import load_check_catalog
        cat = load_check_catalog()["checks"]
    except Exception:  # noqa: BLE001 — no catalog: no lens is known, and every check counts as used
        cat = {}
    out = {}
    for x in rows:
        ref, row = _check_ref(x), x if isinstance(x, dict) else {}
        out[ref] = (cat.get(row.get("uses") or ref) or {}).get("lens") or row.get("lens")
    return out


def _uses(c: dict[str, Any], decl: dict[str, Any], scheme: str = "") -> dict[str, Optional[str]]:
    """The digests of what this campaign's plan materially depends on (rule 2): the profile as far as
    it decides what applies, the adopted knowledge and policy, each binding engineering document by
    its content, and each check the plan uses (named, or all, within the lenses its scope keeps) by its
    binding. A check outside its scope, the profile's prose or a document's layout is not something
    the plan reads, so changing it leaves the plan confirmed. From scheme 3 the content of each
    declared registry and constitution is read too, so a source that changes what it declares
    reaches the plans that adopt it. ``scheme`` recomputes an older confirmation's dependencies."""
    scheme = scheme or _USES_SCHEME
    mat = decl.get("material") or {}
    out: dict[str, Optional[str]] = {"_scheme": scheme}
    out.update({k: mat.get(k) if k == "profile" else decl["keys"].get(k) for k in _USED_BY_EVERY_CAMPAIGN})
    out.update({k: mat.get(k) for k in decl["keys"] if k.startswith(BINDING)})
    if scheme >= "3":
        out.update({k: v for k, v in mat.items() if k.startswith(KNOWLEDGE)})
    for n in c.get("packs") or []:
        out[f"pack:{n}"] = pack_digest(str(n))
    lens = decl.get("check_lens") or {}
    bindings = decl.get("check_bindings") or {}
    named = set((c.get("scope") or {}).get("obligations") or [])
    out.update({f"check:{r}": d for r, d in decl["checks"].items()
                if uses_check(c, bindings.get(r, {"id": r}), lens.get(r), included=named)})
    ver = (c.get("verification") or {}).get("checks", "all")
    if ver != "all":
        # a check the plan names that the declaration no longer has is a change too
        out.update({f"check:{x}": decl["checks"].get(str(x), "") for x in ver or []
                    if uses_check(c, bindings.get(str(x), {"id": str(x)}), lens.get(str(x)), included=named)})
    return out


def pack_digest(name: str) -> Optional[str]:
    """A pack by the content of what it points at: its pointers and every definition they resolve to,
    so a change to the pack or to a library entry it names reaches the plans that adopt it."""
    from .registry import pack_entries
    r = pack_entries([name])
    if r["missing"]:
        return None
    body = {"packs": r["packs"], "risks": r["risks"], "checks": r["checks"],
            "entries": sorted((json.dumps({k: v for k, v in e.items() if k != "packs"}, sort_keys=True, default=str) for e in r["entries"]))}
    return hashlib.sha256(json.dumps(body, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _uses_v1(c: dict[str, Any], decl: dict[str, Any]) -> dict[str, Optional[str]]:
    """The dependencies as confirmations recorded them before ``_USES_SCHEME`` 2: every key whole,
    binding documents by their bytes, all checks as one digest. Read only to compare against them."""
    out = {k: decl["keys"].get(k) for k in _USED_BY_EVERY_CAMPAIGN}
    out.update({k: v for k, v in decl["keys"].items() if k.startswith(BINDING)})
    ver = (c.get("verification") or {}).get("checks", "all")
    if ver == "all":
        out["checks"] = decl["keys"]["checks"]
    else:
        out.update({f"check:{x}": decl["checks"].get(str(x), "") for x in ver or []})
    return out


def reference_problems(c: dict[str, Any], reg: dict[str, Any], proj: Any = None) -> list[str]:
    """Rule 1: what the campaign names that the current declaration no longer has. An exclusion of
    an entry, a scope domain or lens, or a check, that does not exist is shown beside the campaign."""
    from .assessment import LENSES
    entries = [*(reg.get("failure_modes") or []), *(reg.get("knowledge") or [])]
    keys = {str(m.get("key")) for m in entries}
    domains = {str(m.get("domain")) for m in entries if m.get("domain")} | {
        str(x.get("key")) for x in getattr(proj, "categories", None) or [] if x.get("kind") == "domain"}
    out = []
    if c.get("packs"):
        from .registry import pack_entries
        keys |= {str(m["key"]) for m in pack_entries(list(c["packs"]))["entries"]}
    gone = [str(x.get("id")) for x in (c.get("knowledge") or {}).get("exclude") or [] if str(x.get("id")) not in keys]
    if gone:
        out.append(f"it leaves out {', '.join(gone)}, which the knowledge it adopts does not hold")
    if c.get("packs"):
        from .registry import available_packs
        installed = {p["name"] for p in available_packs()}
        if bad := [str(x) for x in c["packs"] if str(x) not in installed]:
            out.append(f"it adopts the pack{'s' if len(bad) > 1 else ''} {', '.join(bad)}, which {'are' if len(bad) > 1 else 'is'} not installed")
    sc = c.get("scope") or {}
    if scoped := sc.get("obligations"):
        held, _ = _campaign_entries(reg, c)
        available = {m["key"] for m in held}
        if bad := [x for x in scoped if x not in available]:
            out.append(f"its scope names obligations the knowledge it adopts does not hold: {', '.join(bad)}")
    if bad := [str(d) for d in sc.get("domains") or [] if str(d) not in domains]:
        out.append(f"its scope names the domain{'s' if len(bad) > 1 else ''} {', '.join(bad)}, which no adopted entry has")
    if bad := [str(x) for x in sc.get("lenses") or [] if str(x) not in LENSES]:
        out.append(f"its scope names the lens{'es' if len(bad) > 1 else ''} {', '.join(bad)}; the lenses are {', '.join(LENSES)}")
    ver = (c.get("verification") or {}).get("checks", "all")
    if proj is not None and ver != "all":
        declared = {str(x.get("id")) for x in getattr(proj, "checks", None) or []}
        if bad := [str(x) for x in ver or [] if str(x) not in declared]:
            out.append(f"it uses the check{'s' if len(bad) > 1 else ''} {', '.join(bad)}, which the project does not declare")
    return out


# ── reading and writing definitions ──────────────────────────────────────────────────────────

def load(where: Optional[Where], cid: str) -> Optional[dict[str, Any]]:
    from sqlalchemy import select

    from .store.db import operational
    from .store.models import Campaign
    if not where or not _ID.match(cid or ""):
        return None
    _ensure_imported(where)
    with operational() as s:
        pid = _pid(s, where, create=False)
        c = None if pid is None else s.scalar(select(Campaign.definition).where(
            Campaign.project_id == pid, Campaign.campaign_id == cid))
    return copy.deepcopy(c) if isinstance(c, dict) and c.get("format") == FORMAT else None


def list_campaigns(where: Optional[Where], proj: Any = None, reg: Optional[dict[str, Any]] = None) -> list[dict[str, Any]]:
    """Every campaign defined for the project, each with its plan state and its executions' summary.
    With the project, its plan state reads against the current declaration (rule 2); with the
    registry too, what it names that the declaration no longer has (rule 1). A definition that does
    not read is skipped, not fatal."""
    from sqlalchemy import select

    from .store.db import operational
    from .store.models import Campaign
    if not where:
        return []
    _ensure_imported(where)
    with operational() as s:
        pid = _pid(s, where, create=False)
        defs = [] if pid is None else [copy.deepcopy(d) for d in s.scalars(
            select(Campaign.definition).where(Campaign.project_id == pid).order_by(Campaign.campaign_id))]
    out = []
    decl = declaration(proj) if proj is not None else None
    for c in defs:
        if not (isinstance(c, dict) and c.get("format") == FORMAT):
            continue
        ex = executions(where, c["id"])
        out.append({**c, **plan_state(c, decl), "problems": check_definition(c),
                    "reference_problems": reference_problems(c, reg, proj) if reg is not None else [],
                    "executions": len(ex),
                    "latest_execution": ex[0] if ex else None})
    return out


def plan_state(c: dict[str, Any], decl: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """The current plan's version: confirmed when a person confirmed exactly this content. With the
    current declaration, whether that confirmation still holds (rule 2): when something the plan
    uses changed since, it was confirmed against an earlier baseline and needs confirming again.
    A change the plan does not use leaves it confirmed."""
    d, versions = plan_digest(c), c.get("plan_versions") or []
    hit = next((v for v in reversed(versions) if v.get("digest") == d), None)
    moved: list[str] = []
    if hit and decl is not None and (hit.get("baseline") or {}).get("uses"):
        then = hit["baseline"]["uses"]
        now = _uses(c, decl, then["_scheme"]) if then.get("_scheme") in ("2", "3") else _uses_v1(c, decl)
        moved = sorted(k for k in set(then) | set(now) if then.get(k) != now.get(k))
    return {"plan_digest": d,
            "plan_version": hit["version"] if hit and not moved else (max([v.get("version", 0) for v in versions] or [0]) + 1),
            "plan_confirmed": hit.get("confirmed") if hit and not moved else None,
            "plan_baseline": (hit or {}).get("baseline") and {k: v for k, v in hit["baseline"].items() if k != "uses"},
            "plan_changed_since_confirmed": bool(versions) and hit is None,
            # Confirmed against an earlier baseline: what it uses changed since (keys, or check:<id>).
            "plan_baseline_changed": moved}


def save(where: Where, c: dict[str, Any]) -> dict[str, Any]:
    from sqlalchemy import select

    from .store.db import operational
    from .store.models import Campaign
    probs = check_definition(c)
    if probs:
        return {"ok": False, "error": "; ".join(probs).capitalize() + "."}
    c = {"format": FORMAT, **{k: v for k, v in c.items() if k != "format"}}
    c = json.loads(json.dumps(c, default=str))  # what the database keeps is plain JSON
    _ensure_imported(where)
    with operational() as s, s.begin():
        pid = _pid(s, where, create=True)
        row = s.scalar(select(Campaign).where(Campaign.project_id == pid, Campaign.campaign_id == c["id"]))
        if row is None:
            s.add(Campaign(project_id=pid, campaign_id=c["id"], definition=c, created_at=_now(None),
                           updated_at=_now(None)))
        else:
            row.definition, row.updated_at = c, _now(None)
    return {"ok": True, "campaign": c}


def retire(where: Where, cid: str, *, by: str, reason: str, proposal: str = "",
           now: Optional[datetime] = None) -> dict[str, Any]:
    """Retire a campaign: it stops governing anything and keeps its whole history. Its definition,
    plan versions and executions are kept as they are; nothing is deleted. Retiring records who,
    when and why. A retired campaign is not retired again."""
    c = load(where, cid)
    if c is None:
        return {"ok": False, "error": f"no campaign {cid!r}"}
    if c.get("status") == "retired":
        return {"ok": False, "error": f"campaign {cid!r} is retired already"}
    if not str(reason or "").strip():
        return {"ok": False, "error": "say why the campaign is retired"}
    c["retirement"] = {"from_status": c.get("status", "draft"), "at": _now(now).isoformat(),
                       "by": str(by or "person"), "reason": str(reason).strip(),
                       **({"proposal": proposal} if proposal else {})}
    c["status"] = "retired"
    return save(where, c)


def create(where: Where, raw: dict[str, Any], *, now: Optional[datetime] = None,
           standing: Optional[dict[str, Any]] = None, standing_packs: Optional[list[str]] = None) -> dict[str, Any]:
    """A draft campaign. It starts from the standing posture's requirements: every applicable
    obligation, all checks, and a copy of the project's policy (``standing``: the project's
    ``assessment``). A copy, not a link: narrowing the campaign never changes the standing posture,
    and a later change to the project's policy reaches a campaign only when its plan is edited."""
    cid = str(raw.get("id") or re.sub(r"[^a-z0-9]+", "_", str(raw.get("name") or "").lower()).strip("_"))[:62]
    if load(where, cid) is not None:
        return {"ok": False, "error": "A campaign with that id exists."}
    c = {"id": cid, "name": str(raw.get("name") or "").strip(), "status": "draft",
         "purpose": str(raw.get("purpose") or "").strip(), "objectives": [str(x) for x in raw.get("objectives") or []],
         "scope": raw.get("scope") or {"description": "Every applicable obligation"},
         "knowledge": raw.get("knowledge") or {"exclude": []},
         # A campaign adopts packs (docs/adr/0002). It starts from the project's standing packs, a
         # copy like the policy: adding a release pack here never changes what the project holds.
         "packs": [str(x) for x in (raw.get("packs") if raw.get("packs") is not None else (standing_packs or []))],
         "policy": raw.get("policy") or {"rigor": "standard", **{k: v for k, v in (standing or {}).items()
                                                                 if k in POLICY_FIELDS and v is not None}},
         "verification": raw.get("verification") or {"checks": "all"},
         "evidence_requirements": [str(x) for x in raw.get("evidence_requirements") or []],
         "acceptance": raw.get("acceptance") or {},
         "schedule": raw.get("schedule") or {"trigger": "manual"},
         "created_at": _now(now).isoformat(), "plan_versions": []}
    return save(where, c)


def confirm_plan(where: Where, cid: str, by: str, *, proj: Any = None, reg: Optional[dict[str, Any]] = None,
                 now: Optional[datetime] = None) -> dict[str, Any]:
    """A named person confirms the campaign's current plan. It becomes a numbered version, kept with
    its content, so every execution can name the plan it ran. With the project, the version records
    the baseline it was confirmed against: the accepted version when the declaration is the accepted
    one, and the digests of what the plan uses, so a later change to those asks for it again."""
    by = by.strip()
    if not by:
        return {"ok": False, "error": "Say who confirms the plan."}
    c = load(where, cid)
    if c is None:
        return {"ok": False, "error": "No campaign has that id."}
    decl = declaration(proj) if proj is not None else None
    st = plan_state(c, decl)
    if st["plan_confirmed"]:
        return {"ok": False, "error": f"Plan version {st['plan_version']} is already confirmed."}
    probs = check_definition(c)
    if reg is not None and not probs:
        probs = reference_problems(c, reg, proj)
    if probs:
        return {"ok": False, "error": "The plan cannot be confirmed: " + "; ".join(probs) + "."}
    # Stage dependency: a plan is confirmed against an accepted baseline, and against the declaration
    # as accepted, so what it was confirmed against is never a set of unaccepted edits.
    acc = _accepted(where)
    if acc is None:
        return {"ok": False, "error": "Accept the baseline first: a plan is confirmed against an accepted baseline."}
    if decl is not None and acc["digest"] != decl["digest"]:
        return {"ok": False, "error": f"The declaration changed since Baseline v{acc['version']}. Accept the change as a new "
                                      "baseline version, or revert it, before confirming the plan."}
    v = {"version": st["plan_version"], "digest": st["plan_digest"],
         "confirmed": {"by": by[:120], "at": _now(now).isoformat()}, "plan": plan_of(c)}
    if decl is not None:
        v["baseline"] = {"version": acc["version"], "declaration_digest": decl["digest"], "uses": _uses(c, decl)}
    else:
        v["baseline"] = {"version": acc["version"]}
    c.setdefault("plan_versions", []).append(v)
    if c.get("status", "draft") == "draft":
        c["status"] = "active"
    return save(where, c)


# ── obligations: one computation for the plan page and for every execution ─────────────────────

def _bound_keys(check: dict[str, Any]) -> set[str]:
    out = set()
    for k in [*(check.get("exercises") or []), *(check.get("detects") or [])]:
        k = k if isinstance(k, str) else (k or {}).get("id") or (k or {}).get("key")
        if k:
            out.add(str(k))
    return out


# Evidence and assurance are two measures (docs/console-assurance-lifecycle.md §6). A check's state
# says whether it has evidence on record and whether that evidence passed the evidence tests
# (assessment.EVIDENCE_TESTS): passing and failing evidence is eligible, stale and insufficient is
# present but not eligible, a check not run or awaiting review has none.
_ELIGIBLE_STATES = ("passing", "failing")
_PRESENT_STATES = ("passing", "failing", "stale", "insufficient")


# Evidence precedence and supersession (docs/console-assurance-lifecycle.md §6).
#
#   line        what a result is evidence of: a check ("check:<id>", its own runs and any result
#               returned for it) or an obligation directly ("direct:<key>", a returned result naming
#               the obligation rather than a check).
#   within a    the newest eligible result stands; the earlier ones are superseded, kept and reported
#   line        with what superseded them. An ineligible result (inconclusive, stale, made at another
#               revision) supersedes nothing. A result with no time ranks oldest; on an exact tie the
#               failure stands.
#   across      a standing failure on any line fails the obligation: independent mechanisms that
#   lines       disagree are a finding, and time does not settle it.
def _supersede(items: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The items that stand, and the eligible ones superseded within their line (with ``by``)."""
    rank = lambda x: (str(x.get("at") or ""), x.get("outcome") == "failing")  # noqa: E731
    best: dict[tuple[str, str], dict[str, Any]] = {}
    for x in items:
        if x["eligible"]:
            k = (x["key"], x["line"])
            if k not in best or rank(x) > rank(best[k]):
                best[k] = x
    standing = [x for x in items if not x["eligible"] or best[(x["key"], x["line"])] is x]
    superseded = [{"key": x["key"], "source": x["source"], "at": x.get("at"), "outcome": x["outcome"],
                   "by": best[(x["key"], x["line"])]["source"]}
                  for x in items if x["eligible"] and best[(x["key"], x["line"])] is not x]
    return standing, superseded


def _returned_evidence(requests: list[dict[str, Any]], bound: dict[str, set[str]]) -> list[dict[str, Any]]:
    """Evidence returned to verification requests, one item per obligation it bears on, judged for
    admissibility: an inconclusive result, or one made at another commit than requested, is present
    but not eligible."""
    out = []
    for q in requests or []:
        if q.get("status") == "cancelled":
            continue
        asked = set(q.get("obligations") or [])
        for ret in q.get("returned") or []:
            src = f"request:{q.get('id')} ({(ret.get('provenance') or {}).get('source')})"
            for r in ret.get("results") or []:
                keys = ({str(r["obligation"])} if r.get("obligation") else bound.get(str(r.get("check")), set())) & asked
                cause = ("inconclusive" if r.get("outcome") == "inconclusive"
                         else "other_commit" if ret.get("about_requested_revision") is False else "")
                reason = {"inconclusive": "the result is inconclusive",
                          "other_commit": "made at another commit than the request asked for"}.get(cause)
                for k in keys:
                    line = f"check:{r['check']}" if r.get("check") else f"direct:{k}"
                    out.append({"key": k, "source": src, "at": ret.get("at"), "line": line, "eligible": reason is None, "reason": reason, "cause": cause,
                                "outcome": {"passed": "passing", "failed": "failing"}.get(r.get("outcome"))})
    return out


def _campaign_entries(reg: dict[str, Any], campaign: Optional[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, list[str]]]:
    entries = [*(reg.get("failure_modes") or []), *(reg.get("knowledge") or [])]
    via: dict[str, list[str]] = {}
    packs = (campaign or {}).get("packs")
    if packs is not None:
        # A campaign that adopts packs assures the foundation, the project's own knowledge and what its
        # packs point at -- whether or not the project holds those packs itself (docs/adr/0002).
        from .registry import applicability, pack_entries
        chosen = pack_entries([str(x) for x in packs])
        via = {m["key"]: [p[5:] for p in m.get("packs") or []] for m in chosen["entries"]}
        held = {m["key"] for m in entries}
        extra = [{**m, **applicability(m.get("requires") or [], reg.get("profile"), m.get("requires_any"))}
                 for m in chosen["entries"] if m["key"] not in held]
        entries = [m for m in [*entries, *extra]
                   if (m.get("provenance") or "local") in ("foundation", "local") or m["key"] in via]
    return entries, via


def obligations(reg: dict[str, Any], assessment: dict[str, Any], campaign: Optional[dict[str, Any]] = None,
                requests: Optional[list[dict[str, Any]]] = None, *,
                scope_options: bool = False) -> dict[str, Any]:
    """The campaign's obligations and how far its evidence establishes them. Applicable knowledge
    entries, less what the project leaves out and what the campaign leaves out (each with its reason),
    within the campaign's scope; covered when a check the campaign uses binds it. Without a campaign,
    the project's own plan.

    Two measures (§6). Evidence: required (the included obligations), present (some evidence on
    record bears on it: a bound check's run, or a result returned to a verification request),
    eligible (present and admissible: it passed every evidence test), outstanding (required, not
    eligible); each present-but-ineligible item says why it does not count. Assurance: failed when
    standing eligible evidence fails it, established when standing eligible evidence passes it and
    none fails it, unproven otherwise; established + failed + unproven = required. What stands is
    decided by ``_supersede``: the newest eligible result per line."""
    entries, via = _campaign_entries(reg, campaign)
    packs = (campaign or {}).get("packs")
    state = lambda m: m.get("applicability_state") or "undetermined"  # noqa: E731
    applicable = [m for m in entries if state(m) in ("applicable", "conditionally_applicable")]
    project_out = {x.get("key") for x in reg.get("exclusions") or []}
    camp_out = {str(x.get("id")): str(x.get("reason") or "") for x in ((campaign or {}).get("knowledge") or {}).get("exclude") or []}
    scope = (campaign or {}).get("scope") or {}
    domains, named = set(scope.get("domains") or []), set(scope.get("obligations") or [])
    in_scope = [m for m in applicable if (not domains or m.get("domain") in domains)
                and (not named or m["key"] in named)]
    included = [m for m in in_scope if m["key"] not in project_out and m["key"] not in camp_out]
    inc = {m["key"] for m in included}
    checks = [c for c in assessment.get("checks") or [] if uses_check(campaign, c, included=inc)]
    bound: set[str] = set()
    items: list[dict[str, Any]] = []
    binds: dict[str, set[str]] = {}
    for c in checks:
        keys = _bound_keys(c)
        bound |= keys
        binds[str(c.get("id"))] = keys
        st = c.get("state")
        if st in _PRESENT_STATES:
            ok = st in _ELIGIBLE_STATES
            items += [{"key": k, "source": f"check:{c.get('id')}", "line": f"check:{c.get('id')}", "at": c.get("observed_at"),
                       "eligible": ok, "outcome": st if ok else None,
                       "reason": None if ok else str(c.get("basis") or st), "cause": None if ok else c.get("cause") or ""} for k in keys]
    items = [x for x in [*items, *_returned_evidence(requests or [], binds)] if x["key"] in inc]
    present = {x["key"] for x in items}
    items, superseded = _supersede(items)
    eligible = {x["key"] for x in items if x["eligible"]}
    failed = {x["key"] for x in items if x["eligible"] and x["outcome"] == "failing"}
    passing = {x["key"] for x in items if x["eligible"] and x["outcome"] == "passing"} - failed
    states = Counter(str(c.get("state")) for c in checks)
    failing_checks = sorted(c["id"] for c in checks if c.get("state") == "failing")
    established_pct = _pct(len(passing), len(inc))
    return {"applicable": len(applicable), "undetermined": sum(1 for m in entries if state(m) == "undetermined"),
            "not_applicable": sum(1 for m in entries if state(m) == "not_applicable"),
            **({"scope_options": [{"key": m["key"], "name": m.get("name") or m["key"]} for m in applicable
                                  if (not domains or m.get("domain") in domains)
                                  and m["key"] not in project_out and m["key"] not in camp_out]} if scope_options else {}),
            "in_scope": len(in_scope), "included": len(inc),
            "left_out_by_project": sorted(project_out & {m["key"] for m in in_scope}),
            "left_out_by_campaign": [{"id": k, "reason": v} for k, v in sorted(camp_out.items())],
            "covered": len(inc & bound), "established": len(passing),
            "established_keys": sorted(passing), "covered_keys": sorted(inc & bound),
            # Do we have what we need?
            "evidence": {"required": len(inc), "present": len(present), "eligible": len(eligible),
                         "outstanding": len(inc - eligible), "outstanding_keys": sorted(inc - eligible),
                         # Present but not counted, and why.
                         "ineligible": sorted(({**{k: x[k] for k in ("key", "source", "reason")}, "cause": x.get("cause") or ""}
                                               for x in items if not x["eligible"]),
                                              key=lambda x: (x["key"], x["source"])),
                         # Eligible results a newer one on the same line replaced: kept, not counted.
                         "superseded": sorted(superseded, key=lambda x: (x["key"], x["source"]))},
            # What has been established?
            "assurance": {"established": len(passing), "failed": len(failed), "unproven": len(inc - passing - failed),
                          "failed_keys": sorted(failed), "unproven_keys": sorted(inc - passing - failed)},
            # What the campaign includes and which declared checks it uses: Posture reads its sections
            # through these, so a campaign's posture is its own and never the whole system's.
            "included_keys": sorted(inc),
            # Each included obligation and why it is in: the foundation, the project's own knowledge, or
            # the packs that bring it; and why it applies (what it needs and what the system declares).
            "included_items": [{"key": m["key"], "name": m.get("name") or m["key"], "type": m.get("type") or "failure_mode",
                                "provenance": m.get("provenance") or "local", "via": via.get(m["key"]) or [],
                                "domain": m.get("domain"), "applicability_state": state(m),
                                "applicability_basis": m.get("applicability_basis") or {}}
                               for m in sorted(included, key=lambda x: x["key"])],
            "packs": None if packs is None else [str(x) for x in packs],
            "checks_used": sorted(c["id"] for c in checks if not c.get("own_verification")),
            "checks": sum(1 for c in checks if not c.get("own_verification")),
            "own_verification": sum(1 for c in checks if c.get("own_verification")),
            "check_states": dict(states),
            "failing_checks": failing_checks,
            "acceptance": {"established_pct": established_pct,
                           "verdict": acceptance_verdict((campaign or {}).get("acceptance") or {}, established_pct, failing_checks)},
            "stale_checks": sorted(c["id"] for c in checks if c.get("state") == "stale")}


def _pct(n: int, d: int) -> Optional[int]:
    return round(100 * n / d) if d else None


def acceptance_verdict(criteria: dict[str, Any], established_pct: Optional[int], failing_checks: list[str]) -> Optional[str]:
    """The acceptance rule for both a live assessment and a recorded execution."""
    if not criteria:
        return None
    met = established_pct is not None and established_pct >= criteria.get("established_min_pct", 0)
    return "met" if met and not (criteria.get("no_failing_checks") and failing_checks) else "not_met"


# ── executions ────────────────────────────────────────────────────────────────────────────────

def _git_commit(root: Path) -> Optional[str]:
    try:
        return subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True,
                              timeout=5, check=True).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def _digest(path: Optional[Path]) -> Optional[str]:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()[:12] if path else None
    except OSError:
        return None


OWN = "own_verification"


def own_verification_checks(proj: Any) -> list[dict[str, Any]]:
    """An entry that names its own verification tests (``verified_by``) is bound by them: each becomes
    a test check on that entry alone, judged by the same evidence rules as a declared check. Its lens
    is its own, so it never enters the security, safety and reliability counts."""
    out = []
    for m in [*(getattr(proj, "modes", None) or []), *(getattr(proj, "knowledge", None) or [])]:
        tests = [str(t) for t in m.get("verified_by") or [] if str(t).split("::")[0].endswith(".py")]
        if tests:
            out.append({"id": f"{OWN}:{m['key']}", "name": f"Own verification of {m['key']}", "lens": OWN, "kind": "test",
                        "test": tests, "exercises": [m["key"]], "detects": [], "risks": [], "own_verification": True})
    return out


def uses_check(campaign: Optional[dict[str, Any]], check: dict[str, Any], lens: Optional[str] = None, *,
               included: Optional[set[str]] = None) -> bool:
    """Whether the campaign's plan uses a check: one it names (or all), in a lens its scope keeps.
    An entry's own verification test is always the campaign's. ``lens``: the check's lens when the
    check does not carry it yet (a declared check before it is assessed). The one owner of this
    rule: the obligations and the campaign's posture both read it. A plan with named obligations
    uses the checks that bind those obligations. If applicability is known, use the included set."""
    scope = (campaign or {}).get("scope") or {}
    named = scope.get("obligations") or []
    if named and _bound_keys(check).isdisjoint(named if included is None else included):
        return False
    if check.get("own_verification"):
        return True
    ver = ((campaign or {}).get("verification") or {}).get("checks", "all")
    lenses = set(scope.get("lenses") or [])
    return (ver == "all" or check.get("id") in (ver or [])) and (not lenses or (lens or check.get("lens")) in lenses)


def campaign_posture_assessment(proj: Any, campaign: dict[str, Any], assess_fn: Any, *,
                                included: Optional[set[str]] = None) -> dict[str, Any]:
    """The assessment a campaign's posture reads: under the campaign's policy (``campaign_assessment``)
    and over the checks its plan uses only, so every lens counts what this campaign verifies with.
    A recommended check the campaign does not use stays in a lens's total, uncovered: a gap in this
    campaign's verification, never hidden."""
    from .assessment import load_check_catalog
    cat = load_check_catalog()["checks"]
    if included is None:
        included = set((campaign.get("scope") or {}).get("obligations") or [])

    def scoped(p: Any) -> dict[str, Any]:
        q = copy.copy(p)
        q.checks = [c for c in p.checks
                    if uses_check(campaign, c, (cat.get(c.get("uses")) or {}).get("lens") or c.get("lens"), included=included)]
        return assess_fn(q)
    return campaign_assessment(proj, campaign, scoped)


def campaign_assessment(proj: Any, campaign: Optional[dict[str, Any]], assess_fn: Any) -> dict[str, Any]:
    """Assess the project under the campaign's policy: the campaign's maximum evidence age applies
    to every check that states none of its own, and its stance on inferred passes is the one used.
    Entries' own verification tests are judged alongside the declared checks, unless the campaign
    leaves them out (``verification: {own_verification: false}``)."""
    campaign = campaign or {}
    p = copy.copy(proj)
    pol = {k: v for k, v in (campaign.get("policy") or {}).items() if k in POLICY_FIELDS}
    p.assessment = {**(getattr(proj, "assessment", None) or {}), **pol}
    age = p.assessment.get("max_evidence_age_days")
    own = own_verification_checks(proj) if (campaign.get("verification") or {}).get(OWN, True) else []
    p.checks = [{**c, **({"max_age_days": age} if age and not c.get("max_age_stated") else {})} for c in [*proj.checks, *own]]
    return assess_fn(p)


def execute(where: Where, cid: str, proj: Any, reg: dict[str, Any], assess_fn: Any, *,
            environment: str = "console", now: Optional[datetime] = None) -> dict[str, Any]:
    """One execution of the campaign's confirmed plan against the evidence on record. Refused while
    the current plan is unconfirmed: an execution always names the plan a person confirmed."""
    c = load(where, cid)
    if c is None:
        return {"ok": False, "error": "No campaign has that id."}
    decl = declaration(proj)
    st = plan_state(c, decl)
    if not st["plan_confirmed"]:
        if st["plan_baseline_changed"]:
            return {"ok": False, "error": "The plan was confirmed against an earlier baseline and what it uses has "
                                          f"changed ({', '.join(st['plan_baseline_changed'])}). Confirm it again before executing the campaign."}
        return {"ok": False, "error": "The current plan is not confirmed. Confirm it before executing the campaign."}
    accepted = _accepted(where) if decl is not None else None
    started = _now(now)
    a = campaign_assessment(proj, c, assess_fn)
    from . import verification_requests as vr
    ob = obligations(reg, a, c, vr.requests(where, cid))
    root = getattr(proj, "root", None) or (Path(where).parent if not isinstance(where, str) else Path.cwd())
    rec = {"format": EXECUTION_FORMAT, "campaign": cid, "campaign_name": c.get("name"),
           "id": f"{started.strftime('%Y%m%dT%H%M%SZ')}",
           "started_at": started.isoformat(), "finished_at": _now(None if now is None else now).isoformat(),
           "plan_version": st["plan_version"], "plan_digest": st["plan_digest"],
           "policy": dict(a.get("policy") or {}),
           "system": {"project": reg.get("project"), "commit": _git_commit(Path(root)),
                      "project_file_digest": _digest(getattr(proj, "file", None) or (None if isinstance(where, str) else where)), **_characterisation(proj)},
           # The declaration read, and the accepted baseline version it is (None when not yet accepted).
           "baseline": None if decl is None else {
               "declaration_digest": decl["digest"],
               "version": accepted["version"] if accepted and accepted["digest"] == decl["digest"] else None,
               "accepted_version": accepted and accepted["version"]},
           "knowledge": {"sources": [{"ref": x.get("ref"), "digest": x.get("digest")} for x in reg.get("context") or []
                                     if x.get("digest")],
                         "entries": len([*(reg.get("failure_modes") or []), *(reg.get("knowledge") or [])]),
                         # The assurance knowledge applied, by its content: packs and registries.
                         "digest": knowledge_digest(reg)},
           # The context documents as they stood: a change to one is context drift, never baseline drift.
           "context": None if decl is None else dict(decl["context"]),
           "environment": {"runner": environment, "python": platform.python_version(), "host": platform.node()},
           "scope": c.get("scope"),
           "evidence": {"checks": [{"id": x.get("id"), "state": x.get("state"), "basis": x.get("basis")}
                                   for x in a.get("checks") or []],
                        # The regression run the test evidence was read from, with the commit it ran on.
                        "run": a.get("run"),
                        # The checks judged on a run of their own tests instead, each with its commit.
                        "check_runs": a.get("check_runs") or {},
                        "scan": (a.get("scan") or {}).get("latest") if isinstance(a.get("scan"), dict) else None},
           "obligations": ob,
           "posture": {"established_pct": ob["acceptance"]["established_pct"], "coverage_pct": _pct(ob["covered"], ob["included"]),
                       "acceptance": ob["acceptance"]["verdict"]}}
    from sqlalchemy import select

    from .store.db import operational
    from .store.models import CampaignExecution
    rec = json.loads(json.dumps(rec, default=str))  # what the database keeps is plain JSON
    with operational() as s, s.begin():
        pid = _pid(s, where, create=True)
        taken = set(s.scalars(select(CampaignExecution.execution_id).where(
            CampaignExecution.project_id == pid, CampaignExecution.campaign_id == cid)))
        n = 1
        while rec["id"] in taken:
            n += 1
            rec["id"] = f"{started.strftime('%Y%m%dT%H%M%SZ')}-{n}"
        s.add(CampaignExecution(project_id=pid, campaign_id=cid, execution_id=rec["id"],
                                started_at=rec["started_at"], record=rec))
    prior = executions(where, cid)
    return {"ok": True, "execution": {**rec, "compared": compare(prior[1], rec) if len(prior) > 1 else None}}


def executions(where: Optional[Where], cid: str) -> list[dict[str, Any]]:
    """A campaign's executions, newest first."""
    from sqlalchemy import select

    from .store.db import operational
    from .store.models import CampaignExecution
    if not where or not _ID.match(cid or ""):
        return []
    _ensure_imported(where)
    with operational() as s:
        pid = _pid(s, where, create=False)
        out = [] if pid is None else [copy.deepcopy(r) for r in s.scalars(select(CampaignExecution.record).where(
            CampaignExecution.project_id == pid, CampaignExecution.campaign_id == cid))]
    out = [e for e in out if isinstance(e, dict) and e.get("format") == EXECUTION_FORMAT]
    return sorted(out, key=lambda e: (str(e.get("started_at")), str(e.get("id"))), reverse=True)


def _characterisation(proj: Any) -> dict[str, Any]:
    """What the system declared and what it was determined to be at this execution, so a later one
    can name capability, archetype and applicability drift. An evolving system inherits nothing: the
    next execution reads its own characterisation, never this one."""
    prof = getattr(proj, "profile", None)
    if not isinstance(prof, dict):
        return {}
    out: dict[str, Any] = {"capabilities": dict(prof.get("capabilities") or {})}
    from conjecture_behaviour_runner import discovery
    try:
        types = discovery.reconcile(proj)["system_types"]
    except Exception:  # noqa: BLE001 -- no observations can be read: determine from the declaration alone
        rows = [{"capability": k, "label": k, "declared": v, "observed": None, "observed_by": None}
                for k, v in out["capabilities"].items()]
        types = discovery.system_types(proj, rows)
    out["archetypes"] = {t["type"]: t["determination"] for t in types}
    return out


def _changed(b: dict[str, Any], a: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"key": k, "before": b.get(k), "after": a.get(k)} for k in sorted(set(b) | set(a)) if b.get(k) != a.get(k)]


# The parts of an entry that are the knowledge itself. Applicability is left out: it follows the
# system's declared capabilities, which are baseline, not knowledge.
_KNOWLEDGE_FIELDS = ("key", "name", "failure_mode", "definition", "domain", "family", "type", "entry_kind", "requires")


def knowledge_digest(reg: dict[str, Any]) -> Optional[str]:
    """The assurance knowledge applied (packs and registries), by the content of its entries."""
    entries = [*(reg.get("failure_modes") or []), *(reg.get("knowledge") or [])]
    if not entries:
        return None
    return _h(sorted(({k: m.get(k) for k in _KNOWLEDGE_FIELDS if m.get(k) is not None} for m in entries),
                     key=lambda m: str(m.get("key"))))


def _baseline_moved(before: dict[str, Any], after: dict[str, Any]) -> Optional[bool]:
    """Whether the declaration differs between two executions; None when either did not record it
    (an execution from before baselines were kept)."""
    return _moved((before.get("baseline") or {}).get("declaration_digest"), (after.get("baseline") or {}).get("declaration_digest"))


def _moved(b: Any, a: Any) -> Optional[bool]:
    """Whether a recorded identity moved; None when either execution did not record it."""
    return None if not (a and b) else a != b


def compare(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    """What changed between two executions: obligations newly established or no longer established,
    checks newly failing, evidence gone stale; whether the plan moved, and the four drifts kept apart —
baseline (the accepted declaration), implementation (the commit), knowledge (packs and registries)
and context (engineering documents that are not binding); and
    the system's drift — capabilities declared, archetypes determined, how much applies."""
    bo, ao = before.get("obligations") or {}, after.get("obligations") or {}
    b_est, a_est = set(bo.get("established_keys") or []), set(ao.get("established_keys") or [])
    b_cov, a_cov = set(bo.get("covered_keys") or []), set(ao.get("covered_keys") or [])
    bp, ap = before.get("posture") or {}, after.get("posture") or {}
    return {"against": before.get("id"),
            "plan_changed": before.get("plan_digest") != after.get("plan_digest"),
            # Rule 3: the declaration (baseline) and the implementation (commit) move independently.
            "baseline_changed": _baseline_moved(before, after),
            "baseline_version": {"before": (before.get("baseline") or {}).get("version"),
                                 "after": (after.get("baseline") or {}).get("version")},
            "code_changed": (before.get("system") or {}).get("commit") != (after.get("system") or {}).get("commit"),
            # The code the test evidence was produced on, which the checkout's commit does not tell.
            "evidence_commit": {"before": ((before.get("evidence") or {}).get("run") or {}).get("commit"),
                                "after": ((after.get("evidence") or {}).get("run") or {}).get("commit")},
            "knowledge_changed": _moved((before.get("knowledge") or {}).get("digest"), (after.get("knowledge") or {}).get("digest")),
            "context_drift": None if before.get("context") is None or after.get("context") is None
            else _diff(before["context"], after["context"]),
            "newly_established": sorted(a_est - b_est), "no_longer_established": sorted(b_est - a_est),
            "newly_failing_checks": sorted(set(ao.get("failing_checks") or []) - set(bo.get("failing_checks") or [])),
            "newly_stale_checks": sorted(set(ao.get("stale_checks") or []) - set(bo.get("stale_checks") or [])),
            "coverage_gained": sorted(a_cov - b_cov), "coverage_lost": sorted(b_cov - a_cov),
            # Drift between generations of the system: what it can do, what it is, what applies.
            "capability_drift": _changed((before.get("system") or {}).get("capabilities") or {}, (after.get("system") or {}).get("capabilities") or {}),
            "archetype_drift": _changed((before.get("system") or {}).get("archetypes") or {}, (after.get("system") or {}).get("archetypes") or {}),
            "applicability_drift": {"before": bo.get("applicable"), "after": ao.get("applicable")},
            "established_pct": {"before": bp.get("established_pct"), "after": ap.get("established_pct")},
            "coverage_pct": {"before": bp.get("coverage_pct"), "after": ap.get("coverage_pct")}}
