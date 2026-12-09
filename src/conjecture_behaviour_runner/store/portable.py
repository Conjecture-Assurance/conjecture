"""A project's operational history, exported to files any tool can read and imported back.

The format (``conjecture-project-export/1``) needs neither a console nor a database to read: a
directory of JSON Lines files, one per record type, and ``manifest.json`` naming the format, the
project, when and from where it was exported, and each file's record count and SHA-256. The same
directory imports into any installation, on SQLite or PostgreSQL (docs/STORAGE.md, Portability).

Import checks every digest before it writes anything, writes in one transaction, keeps every id,
relationship, timestamp and actor, and can be run again: a record already present is left as it is.
A record id that belongs to another project in the target installation is refused, never merged.

Covered: actors, change sets, proposals and their history, verdicts, operations, recorded test
runs, campaigns with their executions, baseline versions and verification requests. A test run's JUnit is carried too, under ``artifacts/``
with its digest in the manifest, and lands in the target installation's artifact store. The
manifest lists the record types a given export carries, and an import refuses a type it does not
know.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import select

from conjecture_behaviour_runner.store.db import operational
from conjecture_behaviour_runner.store.models import (Actor, BaselineVersion, Campaign, CampaignExecution,
                                                      ChangeSet, GovernanceDecision, OperationEvent, Project,
                                                      Proposal, ProposalEvent, TestRun, VerdictEvent,
                                                      VerificationRequest)

FORMAT = "conjecture-project-export/1"

# record type -> (model, columns carried). Database-local keys (seq, project_id, event id) are not
# carried: they mean nothing in another installation.
_TYPES: dict[str, tuple[type, tuple[str, ...]]] = {
    "actors": (Actor, ("id", "kind", "name", "created_at")),
    "change_sets": (ChangeSet, ("id", "title", "summary", "author_id", "opened_at", "revision")),
    "proposals": (Proposal, ("id", "kind", "payload", "rationale", "evidence", "author_id", "proposed_at",
                             "revision", "change_set_id", "after_id", "supersedes_id", "status", "version",
                             "detail")),
    "proposal_events": (ProposalEvent, ("proposal_id", "event", "actor_id", "authenticated", "at", "note",
                                        "detail", "revision")),
    "verdict_events": (VerdictEvent, ("subject_type", "subject_key", "disposition", "note", "evidence", "decided_by",
                                      "proposed_by", "at", "actor_id", "revision")),
    "operation_events": (OperationEvent, ("operation", "door", "actor", "ok", "ms", "args_digest", "at", "actor_id")),
    "test_runs": (TestRun, ("name", "mode", "ran_at", "recorded_at", "commit", "record", "artifact_path",
                            "artifact_sha256")),
    "campaigns": (Campaign, ("campaign_id", "definition", "created_at", "updated_at")),
    "campaign_executions": (CampaignExecution, ("campaign_id", "execution_id", "started_at", "record")),
    "baseline_versions": (BaselineVersion, ("version", "declaration_digest", "project_file_digest", "key_digests",
                                            "context_digests", "changed", "config_revision", "accepted_by",
                                            "accepted_at")),
    "verification_requests": (VerificationRequest, ("campaign_id", "request_id", "status", "created_at",
                                                    "updated_at", "record")),
    "governance_decisions": (GovernanceDecision, ("campaign_id", "decision_id", "kind", "status", "created_at",
                                                  "updated_at", "record")),
}
_TIMES = {"created_at", "opened_at", "proposed_at", "at", "recorded_at", "updated_at", "accepted_at"}


class ImportRefused(ValueError):
    pass


def _out(v: Any) -> Any:
    if isinstance(v, datetime):
        return (v if v.tzinfo else v.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).isoformat()
    return v


def _in(col: str, v: Any) -> Any:
    return datetime.fromisoformat(v) if col in _TIMES and isinstance(v, str) else v


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _project_row(s, root: Path) -> Project:
    from conjecture_behaviour_runner.proposal_store import _ensure_imported, _project
    _ensure_imported(root)
    return s.get(Project, _project(s, root))


def export_project(root: Path, to: Path) -> dict[str, Any]:
    """Write ``root``'s operational history to the directory ``to`` (created; must be empty)."""
    from conjecture_behaviour_runner.installation import describe
    from conjecture_behaviour_runner.proposal_store import _ensure_imported, provenance

    root = root.resolve()
    to.mkdir(parents=True, exist_ok=True)
    if any(to.iterdir()):
        raise FileExistsError(f"{to} is not empty: export into a new directory")
    _ensure_imported(root)
    _ensure_runs_imported(root)
    _ensure_campaigns_imported(root)
    rows: dict[str, list[dict]] = {}
    with operational() as s, s.begin():
        proj = _project_row(s, root)
        props = list(s.scalars(select(Proposal).where(Proposal.project_id == proj.id).order_by(Proposal.seq)))
        ids = [p.id for p in props]
        sets = list(s.scalars(select(ChangeSet).where(ChangeSet.project_id == proj.id).order_by(ChangeSet.seq)))
        events = list(s.scalars(select(ProposalEvent).where(ProposalEvent.proposal_id.in_(ids))
                                .order_by(ProposalEvent.at, ProposalEvent.id))) if ids else []
        verdicts = list(s.scalars(select(VerdictEvent).where(VerdictEvent.project_id == proj.id)
                                  .order_by(VerdictEvent.at, VerdictEvent.id)))
        ops = list(s.scalars(select(OperationEvent).where(OperationEvent.project_id == proj.id)
                             .order_by(OperationEvent.at, OperationEvent.id)))
        test_runs = list(s.scalars(select(TestRun).where(TestRun.project_id == proj.id).order_by(TestRun.seq)))
        camps = list(s.scalars(select(Campaign).where(Campaign.project_id == proj.id).order_by(Campaign.campaign_id)))
        execs = list(s.scalars(select(CampaignExecution).where(CampaignExecution.project_id == proj.id)
                               .order_by(CampaignExecution.campaign_id, CampaignExecution.execution_id)))
        baselines = list(s.scalars(select(BaselineVersion).where(BaselineVersion.project_id == proj.id)
                                   .order_by(BaselineVersion.version)))
        vreqs = list(s.scalars(select(VerificationRequest).where(VerificationRequest.project_id == proj.id)
                               .order_by(VerificationRequest.created_at, VerificationRequest.request_id)))
        gdecs = list(s.scalars(select(GovernanceDecision).where(GovernanceDecision.project_id == proj.id)
                               .order_by(GovernanceDecision.created_at, GovernanceDecision.decision_id)))
        actor_ids = ({p.author_id for p in props} | {c.author_id for c in sets} | {e.actor_id for e in events}
                     | {v.actor_id for v in verdicts if v.actor_id} | {o.actor_id for o in ops if o.actor_id})
        actors = list(s.scalars(select(Actor).where(Actor.id.in_(actor_ids)).order_by(Actor.id))) if actor_ids else []
        for name, objs in (("actors", actors), ("change_sets", sets), ("proposals", props), ("proposal_events", events),
                           ("verdict_events", verdicts), ("operation_events", ops), ("test_runs", test_runs),
                           ("campaigns", camps), ("campaign_executions", execs),
                           ("baseline_versions", baselines), ("verification_requests", vreqs),
                           ("governance_decisions", gdecs)):
            cols = _TYPES[name][1]
            rows[name] = [{c: _out(getattr(o, c)) for c in cols} for o in objs]
        project = {"slug": proj.slug, "name": proj.name}
        refs = {(r.artifact_path, r.artifact_sha256) for r in test_runs if r.artifact_path}
    from conjecture_behaviour_runner import artifacts
    carried = {}
    for rel, digest in sorted(refs):
        data = artifacts.read({"path": rel, "sha256": digest})
        (to / rel).parent.mkdir(parents=True, exist_ok=True)
        (to / rel).write_bytes(data)
        carried[rel] = digest
    files = {}
    for name, recs in rows.items():
        f = to / f"{name}.jsonl"
        f.write_text("".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")
        files[f.name] = {"records": len(recs), "sha256": _sha(f)}
    manifest = {"format": FORMAT, "project": project, "exported_at": _out(datetime.now(timezone.utc)),
                "source": {"engine": describe()["engine"], "repository": provenance(root)},
                "record_types": list(rows), "files": files, "artifacts": carried}
    (to / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def _read(src: Path) -> tuple[dict, dict[str, list[dict]]]:
    mf = src / "manifest.json"
    if not mf.is_file():
        raise ImportRefused(f"{src} has no manifest.json: not a Conjecture export")
    manifest = json.loads(mf.read_text(encoding="utf-8"))
    if manifest.get("format") != FORMAT:
        raise ImportRefused(f"format {manifest.get('format')!r} is not {FORMAT!r}")
    out: dict[str, list[dict]] = {}
    for rel, digest in (manifest.get("artifacts") or {}).items():
        f = src / rel
        if Path(rel).is_absolute() or ".." in Path(rel).parts or Path(rel).parts[:1] != ("artifacts",):
            raise ImportRefused(f"{rel} is not an artifact path")
        if not f.is_file() or _sha(f) != digest:
            raise ImportRefused(f"{rel} is missing or does not match its digest in the manifest")
    for fname, meta in (manifest.get("files") or {}).items():
        name = fname.removesuffix(".jsonl")
        if name not in _TYPES:
            raise ImportRefused(f"{fname}: a record type this version does not know")
        f = src / fname
        if not f.is_file():
            raise ImportRefused(f"{fname} is listed in the manifest and missing")
        if _sha(f) != meta.get("sha256"):
            raise ImportRefused(f"{fname} does not match its digest in the manifest: it changed after export")
        out[name] = [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines() if line.strip()]
        if len(out[name]) != meta.get("records"):
            raise ImportRefused(f"{fname} holds {len(out[name])} records; the manifest says {meta.get('records')}")
    return manifest, out


def import_project(src: Path, root: Path) -> dict[str, Any]:
    """Import the export in ``src`` as the history of the project governed by ``root``."""
    manifest, data = _read(src)
    root = root.resolve()
    counts = {n: {"in_export": len(data.get(n, [])), "imported": 0, "already_present": 0} for n in _TYPES}

    def model_kw(name: str, rec: dict, **extra) -> dict:
        cols = _TYPES[name][1]
        return {**{c: _in(c, rec.get(c)) for c in cols}, **extra}

    from conjecture_behaviour_runner.proposal_store import _ensure_imported, _project

    with operational() as s, s.begin():
        # Not _project_row: it would first import the repository's proposal files, which can be
        # older than the export, and import never replaces a record already present.
        proj = s.get(Project, _project(s, root))
        for rec in data.get("actors", []):
            if s.get(Actor, rec["id"]) is None:
                s.add(Actor(**model_kw("actors", rec)))
                counts["actors"]["imported"] += 1
            else:
                counts["actors"]["already_present"] += 1
        s.flush()
        for rec in data.get("change_sets", []):
            have = s.scalar(select(ChangeSet).where(ChangeSet.id == rec["id"]))
            if have is not None and have.project_id != proj.id:
                raise ImportRefused(f"change set {rec['id']} belongs to another project in this installation")
            if have is None:
                s.add(ChangeSet(**model_kw("change_sets", rec, project_id=proj.id)))
                counts["change_sets"]["imported"] += 1
            else:
                counts["change_sets"]["already_present"] += 1
        s.flush()
        new: set[str] = set()
        links: list[tuple[Proposal, str | None, str | None]] = []
        for rec in data.get("proposals", []):
            have = s.scalar(select(Proposal).where(Proposal.id == rec["id"]))
            if have is not None and have.project_id != proj.id:
                raise ImportRefused(f"proposal {rec['id']} belongs to another project in this installation")
            if have is not None:
                counts["proposals"]["already_present"] += 1
                continue
            # A proposal may follow or supersede one later in the file: link once all exist.
            p = Proposal(**model_kw("proposals", rec, project_id=proj.id, after_id=None, supersedes_id=None))
            s.add(p)
            links.append((p, rec.get("after_id"), rec.get("supersedes_id")))
            new.add(rec["id"])
            counts["proposals"]["imported"] += 1
        s.flush()
        for p, after, sup in links:
            p.after_id, p.supersedes_id = after, sup
        for rec in data.get("proposal_events", []):
            if rec["proposal_id"] in new:
                s.add(ProposalEvent(**model_kw("proposal_events", rec)))
                counts["proposal_events"]["imported"] += 1
            else:
                counts["proposal_events"]["already_present"] += 1
        from conjecture_behaviour_runner.ledger import _operation_key, _verdict_key
        for name, model, key in (("verdict_events", VerdictEvent, _verdict_key),
                                 ("operation_events", OperationEvent, _operation_key)):
            # These carry no id: a record is the same one when its content and its second agree.
            have = {key({**{c: _out(getattr(r, c)) for c in _TYPES[name][1]}})
                    for r in s.scalars(select(model).where(model.project_id == proj.id))}
            for rec in data.get(name, []):
                if key(rec) in have:
                    counts[name]["already_present"] += 1
                    continue
                s.add(model(**model_kw(name, rec, project_id=proj.id)))
                have.add(key(rec))
                counts[name]["imported"] += 1
        held = set(s.scalars(select(TestRun.name).where(TestRun.project_id == proj.id)))
        for rec in data.get("test_runs", []):
            if rec["name"] in held:
                counts["test_runs"]["already_present"] += 1
                continue
            s.add(TestRun(**model_kw("test_runs", rec, project_id=proj.id)))
            held.add(rec["name"])
            counts["test_runs"]["imported"] += 1
        held = set(s.scalars(select(Campaign.campaign_id).where(Campaign.project_id == proj.id)))
        for rec in data.get("campaigns", []):
            if rec["campaign_id"] in held:
                counts["campaigns"]["already_present"] += 1
                continue
            s.add(Campaign(**model_kw("campaigns", rec, project_id=proj.id)))
            held.add(rec["campaign_id"])
            counts["campaigns"]["imported"] += 1
        held = {tuple(k) for k in s.execute(select(CampaignExecution.campaign_id, CampaignExecution.execution_id)
                                            .where(CampaignExecution.project_id == proj.id))}
        for rec in data.get("campaign_executions", []):
            k = (rec["campaign_id"], rec["execution_id"])
            if k in held:
                counts["campaign_executions"]["already_present"] += 1
                continue
            s.add(CampaignExecution(**model_kw("campaign_executions", rec, project_id=proj.id)))
            held.add(k)
            counts["campaign_executions"]["imported"] += 1
        held_v = set(s.scalars(select(BaselineVersion.version).where(BaselineVersion.project_id == proj.id)))
        for rec in data.get("baseline_versions", []):
            if rec["version"] in held_v:
                counts["baseline_versions"]["already_present"] += 1
                continue
            s.add(BaselineVersion(**model_kw("baseline_versions", rec, project_id=proj.id)))
            held_v.add(rec["version"])
            counts["baseline_versions"]["imported"] += 1
        for rec in data.get("verification_requests", []):
            have = s.scalar(select(VerificationRequest).where(VerificationRequest.request_id == rec["request_id"]))
            if have is not None and have.project_id != proj.id:
                raise ImportRefused(f"verification request {rec['request_id']} belongs to another project in this installation")
            if have is not None:
                counts["verification_requests"]["already_present"] += 1
                continue
            s.add(VerificationRequest(**model_kw("verification_requests", rec, project_id=proj.id)))
            counts["verification_requests"]["imported"] += 1
        for rec in data.get("governance_decisions", []):
            have = s.scalar(select(GovernanceDecision).where(GovernanceDecision.decision_id == rec["decision_id"]))
            if have is not None and have.project_id != proj.id:
                raise ImportRefused(f"governance decision {rec['decision_id']} belongs to another project in this installation")
            if have is not None:
                counts["governance_decisions"]["already_present"] += 1
                continue
            s.add(GovernanceDecision(**model_kw("governance_decisions", rec, project_id=proj.id)))
            counts["governance_decisions"]["imported"] += 1
        slug = proj.slug
    from conjecture_behaviour_runner import artifacts
    for rel in (manifest.get("artifacts") or {}):
        artifacts.put(src / rel, rel.split("/")[1])  # content-addressed: lands at the same path
    _ensure_imported(root)  # then only what the files hold and the export does not
    _ensure_runs_imported(root, slug)
    _ensure_campaigns_imported(root, slug)
    return {"ok": True, "project": manifest.get("project"), "format": FORMAT, "counts": counts}


def counts(root: Path) -> dict[str, int]:
    """Records the installation holds for the project governed by ``root``."""
    from sqlalchemy import func
    with operational() as s, s.begin():
        proj = _project_row(s, root.resolve())
        ids = select(Proposal.id).where(Proposal.project_id == proj.id)
        return {
            "proposals": s.scalar(select(func.count()).select_from(Proposal).where(Proposal.project_id == proj.id)),
            "change_sets": s.scalar(select(func.count()).select_from(ChangeSet).where(ChangeSet.project_id == proj.id)),
            "proposal_events": s.scalar(select(func.count()).select_from(ProposalEvent)
                                        .where(ProposalEvent.proposal_id.in_(ids))),
            "verdict_events": s.scalar(select(func.count()).select_from(VerdictEvent)
                                       .where(VerdictEvent.project_id == proj.id)),
            "operation_events": s.scalar(select(func.count()).select_from(OperationEvent)
                                         .where(OperationEvent.project_id == proj.id)),
            "test_runs": s.scalar(select(func.count()).select_from(TestRun).where(TestRun.project_id == proj.id)),
            "campaigns": s.scalar(select(func.count()).select_from(Campaign).where(Campaign.project_id == proj.id)),
            "campaign_executions": s.scalar(select(func.count()).select_from(CampaignExecution)
                                            .where(CampaignExecution.project_id == proj.id)),
            "baseline_versions": s.scalar(select(func.count()).select_from(BaselineVersion)
                                          .where(BaselineVersion.project_id == proj.id)),
            "verification_requests": s.scalar(select(func.count()).select_from(VerificationRequest)
                                              .where(VerificationRequest.project_id == proj.id)),
            "governance_decisions": s.scalar(select(func.count()).select_from(GovernanceDecision)
                                             .where(GovernanceDecision.project_id == proj.id)),
        }


def _ensure_runs_imported(root: Path, slug: str | None = None) -> None:
    """Import the project's test runs still kept as files, once (see run_records)."""
    from conjecture_behaviour_runner import run_records
    from conjecture_behaviour_runner.proposal_store import _slug
    slug = slug or _slug(root)
    if slug and run_records._SLUG.match(slug):
        run_records._ensure_imported(slug)


def _ensure_campaigns_imported(root: Path, slug: str | None = None) -> None:
    """Import the project's campaigns still kept as files, once: beside its project file, and in
    the console's records folder for it (see campaigns)."""
    from conjecture_behaviour_runner import campaigns, run_records
    from conjecture_behaviour_runner.proposal_store import _slug
    for f in (root / "conjecture.yaml", root / ".conjecture" / "conjecture.yaml"):
        if f.is_file():
            campaigns._ensure_imported(f)
    slug = slug or _slug(root)
    if slug and run_records._SLUG.match(slug):
        campaigns._ensure_imported(slug)
