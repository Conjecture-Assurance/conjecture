"""Tables. Every record is project-scoped; the declarative content they hold is an applied copy
of files in Git, and each row names the source it came from."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

JSONType = JSON().with_variant(JSONB(), "postgresql")


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Project(Base):
    """A unit of assurance. Its records are keyed by ``id``; ``root`` is the repository that governs
    it (where its conjecture.yaml lives, or will, before the project is initialized)."""
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    root: Mapped[str | None] = mapped_column(String(1000))  # unique index ix_projects_root
    # Set when the console registered the project: its conjecture.yaml. The console's project list.
    project_file: Mapped[str | None] = mapped_column(String(1000))


class System(Base):
    __tablename__ = "systems"
    __table_args__ = (UniqueConstraint("project_id", "slug"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    slug: Mapped[str] = mapped_column(String(120))
    name: Mapped[str] = mapped_column(String(200))
    profile: Mapped[dict] = mapped_column(JSONType, default=dict)
    access: Mapped[str | None] = mapped_column(String(20))  # white_box | grey_box | black_box
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Category(Base):
    """A user's own domains and failure families (or ones derived from their registry)."""
    __tablename__ = "categories"
    __table_args__ = (UniqueConstraint("project_id", "kind", "key"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(20))  # domain | family
    key: Mapped[str] = mapped_column(String(120))
    label: Mapped[str] = mapped_column(String(200))
    parent_key: Mapped[str | None] = mapped_column(String(120))
    description: Mapped[str | None] = mapped_column(Text)
    provenance: Mapped[str] = mapped_column(String(80))  # local | derived | pack:<name>
    # A family's own definition, boundary, status and computed measures; empty for a domain.
    detail: Mapped[dict] = mapped_column(JSONType, default=dict)


class FailureMode(Base):
    """A knowledge entry. Most are failure modes; ``entry_type`` names the others (an invariant, an
    anti-pattern, an accepted behaviour, ...), which are never counted as failures."""
    __tablename__ = "failure_modes"
    __table_args__ = (UniqueConstraint("project_id", "key"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    key: Mapped[str] = mapped_column(String(120))
    entry_type: Mapped[str] = mapped_column(String(40), default="failure_mode")
    name: Mapped[str] = mapped_column(String(300))
    definition: Mapped[str | None] = mapped_column(Text)
    domain_key: Mapped[str | None] = mapped_column(String(120))
    family_key: Mapped[str | None] = mapped_column(String(120))
    context: Mapped[str | None] = mapped_column(String(120))
    provenance: Mapped[str] = mapped_column(String(80))
    overrides: Mapped[str | None] = mapped_column(String(80))
    source: Mapped[str] = mapped_column(String(500))
    meta: Mapped[dict] = mapped_column("metadata", JSONType, default=dict)
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class ConstitutionRule(Base):
    """An engineering-constitution rule as applied from Git. Stable key + version."""
    __tablename__ = "constitution_rules"
    __table_args__ = (UniqueConstraint("project_id", "key"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    key: Mapped[str] = mapped_column(String(120))
    version: Mapped[str] = mapped_column(String(40))
    domain_key: Mapped[str | None] = mapped_column(String(120))
    section: Mapped[str] = mapped_column(String(40))
    principle: Mapped[str] = mapped_column(Text)
    enforcement: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20))  # documented | enforced (evidenced: from evidence records)
    detail: Mapped[dict] = mapped_column(JSONType, default=dict)  # applicability, verification, enforced_by
    source: Mapped[str] = mapped_column(String(500))
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Source(Base):
    """A file in Git that was applied: pack, registry or engineering-context document."""
    __tablename__ = "sources"
    __table_args__ = (UniqueConstraint("project_id", "kind", "ref"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(40))  # pack | registry | engineering_context:<kind>
    ref: Mapped[str] = mapped_column(String(500))
    digest: Mapped[str | None] = mapped_column(String(64))
    entries: Mapped[int] = mapped_column(Integer, default=0)
    present: Mapped[bool] = mapped_column(Boolean, default=True)
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class SyncEvent(Base):
    """Append-only: every sync, what it applied and what it found wrong."""
    __tablename__ = "sync_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    summary: Mapped[dict] = mapped_column(JSONType, default=dict)


class VerdictEvent(Base):
    """Append-only: a person's adjudication of a finding, failure mode or rule."""
    __tablename__ = "verdict_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    subject_type: Mapped[str] = mapped_column(String(20))  # finding | failure_mode | rule
    subject_key: Mapped[str] = mapped_column(String(200), index=True)
    disposition: Mapped[str] = mapped_column(String(40))
    note: Mapped[str | None] = mapped_column(Text)
    evidence: Mapped[list] = mapped_column(JSONType, default=list)  # artifact refs, check paths
    decided_by: Mapped[str] = mapped_column(String(120))
    proposed_by: Mapped[str | None] = mapped_column(String(120))  # the agent, when a proposal was accepted
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    actor_id: Mapped[str | None] = mapped_column(ForeignKey("actors.id"))  # who decided (c0007)
    revision: Mapped[dict | None] = mapped_column(JSONType)  # the Git revision it was made at (c0007)


class OperationEvent(Base):
    """Append-only: one agent operation (CLI or MCP). Arguments are kept only as a digest."""
    __tablename__ = "operation_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    operation: Mapped[str] = mapped_column(String(80))
    door: Mapped[str] = mapped_column(String(20))  # cli | mcp
    actor: Mapped[str | None] = mapped_column(String(120))
    ok: Mapped[bool] = mapped_column(Boolean)
    ms: Mapped[int] = mapped_column(Integer)
    args_digest: Mapped[str] = mapped_column(String(32))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    actor_id: Mapped[str | None] = mapped_column(ForeignKey("actors.id"))  # who ran it, when known (c0007)


class Campaign(Base):
    """An assurance campaign: its definition and confirmed plan versions (see campaigns.py)."""
    __tablename__ = "campaigns"
    __table_args__ = (UniqueConstraint("project_id", "campaign_id", name="uq_campaign_id"),)
    seq: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    campaign_id: Mapped[str] = mapped_column(String(64))
    definition: Mapped[dict] = mapped_column(JSONType)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class CampaignExecution(Base):
    """One execution of a campaign's confirmed plan."""
    __tablename__ = "campaign_executions"
    __table_args__ = (UniqueConstraint("project_id", "campaign_id", "execution_id", name="uq_campaign_execution"),)
    seq: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    campaign_id: Mapped[str] = mapped_column(String(64))
    execution_id: Mapped[str] = mapped_column(String(40))
    started_at: Mapped[str | None] = mapped_column(String(40))
    record: Mapped[dict] = mapped_column(JSONType)


class BaselineVersion(Base):
    """A person's acceptance of the project's declaration: the baseline version it becomes, the
    digests it accepted (per baseline key and binding document, and of the whole), the context
    documents' digests beside it, and whether it established the baseline or revised it. It points
    at the declaration; it copies nothing (see campaigns.py)."""
    __tablename__ = "baseline_versions"
    __table_args__ = (UniqueConstraint("project_id", "version", name="uq_baseline_version"),)
    seq: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    declaration_digest: Mapped[str] = mapped_column(String(64))
    project_file_digest: Mapped[str | None] = mapped_column(String(64))
    key_digests: Mapped[dict] = mapped_column(JSONType)
    context_digests: Mapped[dict] = mapped_column(JSONType)
    # {event: established, contents: [...]} for version 1; {event: revised, added, changed, removed} after.
    changed: Mapped[dict] = mapped_column(JSONType)
    # The Git commit the accepted declaration was committed at; None when it was not committed.
    config_revision: Mapped[str | None] = mapped_column(String(64), nullable=True)
    accepted_by: Mapped[str] = mapped_column(String(120))
    accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class VerificationRequest(Base):
    """A campaign's request for evidence it does not produce itself; ``request_id`` is the
    correlation id returned with the evidence (see verification_requests.py)."""
    __tablename__ = "verification_requests"
    seq: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    campaign_id: Mapped[str] = mapped_column(String(64))
    request_id: Mapped[str] = mapped_column(String(40), unique=True)
    status: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    record: Mapped[dict] = mapped_column(JSONType)



class GovernanceDecision(Base):
    """A waiver, risk acceptance or release decision about a campaign, naming who had the authority
    (see governance.py). It never changes an assurance result."""
    __tablename__ = "governance_decisions"
    seq: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    campaign_id: Mapped[str] = mapped_column(String(64))
    decision_id: Mapped[str] = mapped_column(String(40), unique=True)
    kind: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    record: Mapped[dict] = mapped_column(JSONType)

class DiscoveryRun(Base):
    """One run of Conjecture's own discovery agent (discovery_agent.py): its mode, the code-sharing
    policy in force, its limits and usage, why it stopped and the ids of what it filed."""
    __tablename__ = "discovery_runs"
    seq: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    run_id: Mapped[str] = mapped_column(String(40), unique=True)
    status: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    record: Mapped[dict] = mapped_column(JSONType)


class AlignmentAssessment(Base):
    """One consolidated alignment assessment of a project (alignment.py): each applicable obligation's
    outcome with its grounds, who observed it, and the change set holding what needs judgment."""
    __tablename__ = "alignment_assessments"
    seq: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    record: Mapped[dict] = mapped_column(JSONType)


class DiscoveryPolicy(Base):
    """A project's code-sharing policy for agent-assisted discovery: permitted directories,
    exclusions, whether excerpts may leave the machine, the authorised provider and model, who
    authorised it, and whether it was revoked. One per project; the record keeps its history."""
    __tablename__ = "discovery_policies"
    seq: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), unique=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    record: Mapped[dict] = mapped_column(JSONType)


class TestRun(Base):
    """A test run a project handed the console, read from its JUnit (kept in the artifact store)."""
    __tablename__ = "test_runs"
    __table_args__ = (UniqueConstraint("project_id", "name", name="uq_test_run_name"),)
    __test__ = False  # not a pytest class
    seq: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    mode: Mapped[str] = mapped_column(String(20))
    ran_at: Mapped[str | None] = mapped_column(String(40))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    commit: Mapped[str | None] = mapped_column(String(80))
    record: Mapped[dict] = mapped_column(JSONType)
    artifact_path: Mapped[str | None] = mapped_column(String(300))
    artifact_sha256: Mapped[str | None] = mapped_column(String(64))


# ── Operational records (docs/STORAGE.md, slice 1) ─────────────────────────────────────────────

class Actor(Base):
    """Who did something: a person, a coding agent or an automated mechanism. The id is stable
    (``<kind>:<name>``), so attribution survives before and after sign-in exists."""
    __tablename__ = "actors"
    id: Mapped[str] = mapped_column(String(200), primary_key=True)
    kind: Mapped[str] = mapped_column(String(20))  # person | agent | mechanism
    name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class ConsoleUser(Base):
    """A person who may sign in to the console. Stored as a scrypt hash, never the password."""
    __tablename__ = "console_users"
    username: Mapped[str] = mapped_column(String(100), primary_key=True)
    actor_id: Mapped[str] = mapped_column(String(200), ForeignKey("actors.id"))
    password_hash: Mapped[str] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    password_changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    # What this person may decide (console_auth.ROLES). Sign-in says who they are; a role says which
    # decisions are theirs.
    roles: Mapped[list] = mapped_column(JSONType, default=list)


class ConsoleSession(Base):
    """A signed-in browser. Only the token's SHA-256 is kept."""
    __tablename__ = "console_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    username: Mapped[str] = mapped_column(String(100), ForeignKey("console_users.username", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class ChangeSet(Base):
    """Proposals that belong together, reviewed as one change in the order they apply."""
    __tablename__ = "change_sets"
    seq: Mapped[int] = mapped_column(Integer, primary_key=True)
    id: Mapped[str] = mapped_column(String(80), unique=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(300))
    summary: Mapped[str | None] = mapped_column(Text)
    author_id: Mapped[str] = mapped_column(ForeignKey("actors.id"))
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    revision: Mapped[dict] = mapped_column(JSONType, default=dict)


class Proposal(Base):
    """A proposed change to a project's governed knowledge. ``status`` and ``version`` are the
    current state, kept for queries and optimistic concurrency; the history is ProposalEvent."""
    __tablename__ = "proposals"
    seq: Mapped[int] = mapped_column(Integer, primary_key=True)
    id: Mapped[str] = mapped_column(String(80), unique=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(40))
    payload: Mapped[dict] = mapped_column(JSONType, default=dict)
    rationale: Mapped[str | None] = mapped_column(Text)
    evidence: Mapped[list] = mapped_column(JSONType, default=list)
    author_id: Mapped[str] = mapped_column(ForeignKey("actors.id"))
    proposed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    revision: Mapped[dict] = mapped_column(JSONType, default=dict)  # the Git revision and knowledge digests
    change_set_id: Mapped[str | None] = mapped_column(ForeignKey("change_sets.id"))
    after_id: Mapped[str | None] = mapped_column(ForeignKey("proposals.id"))
    supersedes_id: Mapped[str | None] = mapped_column(ForeignKey("proposals.id"))
    status: Mapped[str] = mapped_column(String(20), default="proposed", index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    detail: Mapped[dict] = mapped_column(JSONType, default=dict)  # fields a kind carries beyond these


class ProposalEvent(Base):
    """Append-only: everything that happened to a proposal, who did it, and on what revision."""
    __tablename__ = "proposal_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    proposal_id: Mapped[str] = mapped_column(ForeignKey("proposals.id", ondelete="CASCADE"), index=True)
    event: Mapped[str] = mapped_column(String(20))  # proposed grouped accepted rejected reopened superseded applied
    actor_id: Mapped[str] = mapped_column(ForeignKey("actors.id"))
    authenticated: Mapped[bool] = mapped_column(Boolean, default=False)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    note: Mapped[str | None] = mapped_column(Text)
    detail: Mapped[dict] = mapped_column(JSONType, default=dict)
    revision: Mapped[dict] = mapped_column(JSONType, default=dict)
