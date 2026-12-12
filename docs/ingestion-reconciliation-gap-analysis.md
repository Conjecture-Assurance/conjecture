# Ingestion and reconciliation: gap analysis

**Status:** analysis for decision, 2026-12-10. Nothing here is built. The campaign workspace and the
assessment engine are out of scope: they consume established knowledge and stay as they are.

**The model it measures against.** One ontology and methodology; optional reference knowledge
(failure modes, risks, principles); two discovery paths (host-side, the default; Conjecture-side,
deterministic extraction and optionally its own agent); one claim contract and one reconciliation;
claims, evidence and decisions kept apart; one assessment, indifferent to the path. Provenance and
observer identity distinguish self-reported, corroborated and independently verified.

**The test applied throughout.** Adding a failure mode, a source format or a kind of claim must not
need a new end-to-end mechanism.

**Measure of success.** The human decisions a change needs. The Bot0 change of 2026-12-10 (the
control-plane multi-turn scripts proving 24 failure modes) needed 24 link approvals, a project-file
approval, a baseline acceptance and a plan confirmation: **27**. Every link restated a `failure_class`
the scripts already declare. Under the rules in §2 it needs **5**: 22 links are read from the
scripts' declarations and established; 2 (from a test that declares no class) and the binding of two
catalog checks stay proposals because they are interpretations; then the baseline acceptance and the
plan confirmation.

---

## 1. What enters Conjecture today, mapped to the model

*Host* = the project's agent over the agent API. *Conjecture* = read by Conjecture itself. "Kept" =
the provenance on the established item, not on the proposal record.

| What enters | Model | Host path | Conjecture path | Today's disposition | Where it ends up | Provenance kept | A source change is noticed |
|---|---|---|---|---|---|---|---|
| Failure mode in an adopted pack | reference knowledge | – | pack | established by adopting the pack | pack | pack id | at execution compare only (`knowledge_digest`) |
| Failure mode in the project's registry | claim, authoritative | – | registry read | established | registry file | file | at execution compare only |
| New failure mode | claim, new | `propose failure_mode` | – | proposal → apply | registry file | none after apply | – |
| Rule in a constitution file | claim, authoritative | – | constitution read | established | constitution | file; `source_section` if written | baseline and plans (binding document) |
| Rule read from prose (AGENTS.md) | claim, interpreted | `propose rule` | – | proposal → apply | constitution | `source_section`; no quote, not checked | – |
| Rule guards failure mode | relation claim | `propose guards`, **and** `guards` inside `propose rule` | – | proposal → apply | constitution | none | baseline and plans |
| Test proves a catalog check | relation claim | `propose project_file` | – | proposal → apply → baseline → plan | manifest `checks` | none | baseline and plans |
| Test proves a failure mode | relation claim | `propose verified_by` | `test_regime` lists unmapped modules | proposal → apply | registry `verified_by` / `regressions` | none | at execution compare only |
| Test proves a rule | relation claim | `propose verified_by` | – | proposal → apply | constitution `enforced_by` | none | baseline and plans |
| Test declares what it guards (e.g. Bot0 `failure_class`) | relation claim, authoritative | – | **nothing reads it** | – | – | – | – |
| Capability | claim | `observe_capability` | manifest `profile` | declared: established; observed: proposal, then **reconciled by code** | profile / accepted observations | observer, typed (`project_agent`, `conjecture_agent`, `person`) | baseline and plans |
| Surface | claim | `observe_surface` | manifest `scope` | as capability | scope / accepted observations | observer, typed | baseline and plans |
| What discovery could not settle | gap | `note_gap` | – | **proposal** (a person accepts a gap) | accepted observations | observer | – |
| Technology stack | claim | – | CycloneDX inventory | established | inventory | files | inventory freshness check |
| Risk in an adopted registry | reference knowledge | – | `risk_registries` | established by adoption | risk registry | registry id | baseline and plans |
| Verification asset (journey) | asset | `propose_journey` (validated first) | – | proposal → apply | journeys folder | none after apply | – |
| Methodology (skill) | Conjecture's methodology | `propose skill` | – | proposal | skills | author | – |
| Host block, release criteria | manifest config / decision | `propose host`, `propose release_criteria` | – | proposal, **copied by hand** | manifest | none | not part of the baseline |
| Campaign | decision | `propose campaign` | console | proposal or console | campaign store | author | – |
| Verdict, waiver, risk acceptance, release decision | decision | `propose verdict` | console | recorded | verdict ledger, governance | name typed by the decider (free text) | – |
| The manifest as a whole | authority designation + declarations | `propose project_file` | – | proposal → apply → **baseline acceptance** → plan confirmation | `conjecture.yaml` | Git revision of the baseline | baseline and plans |
| Test result (JUnit) | evidence | – | run catalog | recorded | run record, **module totals only** | commit, time, source | – |
| Scan result (SARIF) | evidence | `file_scan_results` | – | recorded | scans | author (free text) | – |

**What the table shows.**

1. **Reconciliation exists once.** Capabilities and surfaces have it: a declaration and observations
   with a typed observer, compared by code (`discovery.py`). This is the model's reference
   implementation, and it is not used for anything else.
2. **`propose` never matches.** Apart from a campaign id, every claim is filed as a proposal whether or
   not it is already established. Only `apply` later refuses a duplicate failure mode. That is why
   claims that restate an authoritative source reach the inbox.
3. **One relation, four homes.** "This test proves X" is stored in the manifest (`checks`), the
   registry (`verified_by` / `regressions`), the constitution (`enforced_by`), and, unread, in the
   host's own tests. A change is noticed differently in each: a manifest change asks plans to be
   confirmed again, and a registry change is seen only when two executions are compared.
4. **Conjecture-side discovery is deterministic only.** Registries, constitution, manifest,
   inventory, run catalog. No Conjecture-side agent exists. `conjecture_agent` is reserved as an
   observer kind.
5. **Provenance is kept where it was needed once** (`source_section` on rules, the observer on
   observations, the commit on evidence) and is lost elsewhere when a proposal is applied.
6. **Decisions are mixed into the claim inbox** (verdict, campaign, release criteria), and their
   authority is a typed name.
7. **Evidence granularity is lost in the record, not in binding.** The binder accepts a single case
   (`tests/x.py::test_y`). The run record keeps only module totals. So 74 scripts in one module prove
   or fail together, and adding a module to a binding uncounts the evidence until a full run has it
   (the eight "present but not counted" on Bot0's Release Assurance).

---

## 2. Authority and reconciliation rules

**Authority is granted once, by the accepted baseline.** The manifest names each source and its
authority, and a person accepting the baseline grants it. This already exists for engineering
documents (`engineering_context[].authority`: `binding` or `context`, `registry.context_authority`).
The rule extends the same field to every declared source: registries, the constitution, declared test
sources and evidence reports.

**One reconciliation, six outcomes.** Every claim, from either path, is matched by id against
established knowledge. This generalises what `discovery.py` does for capabilities, not a new engine.

| Outcome | When | What happens | Human |
|---|---|---|---|
| Corroborated | the claim matches what is established | its observer is recorded beside it | none |
| Established | from a source the baseline made authoritative, and every id it names resolves | registered, with its provenance | none (the baseline was the decision) |
| Proposed | an interpretation (prose), or new knowledge (an unknown id) | a proposal | accept or reject |
| Conflict | contradicts what is established, or two authoritative sources disagree | a proposal marked as a conflict, naming both sides | resolve |
| Gap | a declared source yields nothing resolvable, or a test proves nothing named | recorded, listed with the coverage it costs | none until someone acts |
| Evidence | an execution result | recorded against the established checks it binds at its granularity | none |

**Decisions are not claims.** Verdicts, waivers, risk acceptances, release decisions, campaigns,
baseline acceptance and plan confirmation are recorded with who decided. They are never reconciled,
and an agent never files one as established.

**Standing of a claim**, from what is recorded, never declared by the claimant:

- **self-reported:** one observer, and it is the project (its agent or its own source);
- **corroborated:** two observers agree, at least one of them independent of the project;
- **independently verified:** evidence for it was produced or checked outside the project's own agent.

**A claim is a declared intent; evidence fulfils it.** A test registered as proving a failure mode
counts only when a run passes it. The risk that remains is a test that claims more than it proves.
The answer is the existing audit after the fact (seal over-claims, the evidence-quality view), not a
gate in front of every link.

---

## 3. Minimum changes

Ordered by what they remove. Each reuses an existing mechanism; none adds a store or a service.

1. **Match at submission.** `propose` reconciles the claim before filing it (the six outcomes): a
   corroboration or an authoritative registration never reaches the inbox. *Reuses* the proposal
   store and change sets, and `discovery.py`'s comparison. *Removes* most inbox items.
2. **Declared sources carry authority.** `authority: binding | context` on any declared source, not
   only engineering documents. *Reuses* `context_authority` and the baseline.
3. **A source format is one extractor that emits claims.** A test source declaring what it guards
   (Bot0's `failure_class`) is the first new format. It is a file reader that feeds rule 1, not a
   multi-turn check kind. *Reuses* `test_regime`'s inventory as the listing of gaps.
4. **Provenance on the established item.** Source (path, section, quote), method (extracted or
   asserted) and observer (typed: host agent, Conjecture agent, extractor, person), written by `apply`
   as `source_section` already is. A quoted source is checked by code to exist at that place.
   *Reuses* discovery's `observed_by`.
5. **Case-level run records.** Keep each case's outcome in the run record beside the module totals,
   so a binding to `module::case` is judged on its own case. *Reuses* the binder, which already
   accepts cases.
6. **One rule for noticing a change.** A change to an authoritative source's content is noticed as
   the manifest's is: in the baseline, and in a plan only when material (the material-dependency
   rule now applies to the manifest, and extends to registry and constitution content).

**Consolidate or eliminate.**

- The separate `guards` kind duplicates `guards` inside `rule`: keep one.
- `host` and `release_criteria` proposals are "copied by hand": `host` is part of the manifest
  (`project_file`), and `release_criteria` is a decision (governance).
- `observation_gap` stops being a proposal: a gap is recorded, not accepted.
- Decisions leave the claim inbox's Knowledge and Baseline sections. They are already their own
  Governance and Assurance classes.

**Not changing.** The ontology, the agent API's operations (they gain matching, not new verbs),
the proposal store, change sets, registries, the constitution, the campaign workspace, the
assessment engine and its lenses.

**Open decisions (the maintainer's).**

- **Where "test proves X" lives.** Either one home per subject (manifest for catalog checks, registry
  for failure modes, constitution for rules) with host-declared relations read as a declared source,
  or a single home. The first is the smaller change.
- **One act or two for a manifest change.** Accepting a `project_file` proposal and accepting the
  baseline are two human acts about the same change. They could be one.
- **When a Conjecture-side agent is worth building.** The model needs it only for independent
  assessment. Until then the Conjecture side is deterministic.

---

## 4. Decisions taken and the corrected scope (2026-12-10)

**Decided.**

- **Verification relationships keep their homes** (manifest, registry, constitution). Their
  semantics and reconciliation are unified; no store is added.
- **Applying a project-file change accepts the baseline.** One human act.
- **Conjecture-side agents are deferred.** They participate through the same claim contract when
  built; host agents and deterministic extraction are the default.

**Corrections to §2 and §3.**

- **A claim is typed:** `subject` (an ontology concept and an id), `relation` (an ontology relation
  type), `object` (concept and id), and `provenance` (source path, section, quote, revision, method
  `extracted | asserted`, observer). The claim kinds of the proposal store become storage for a
  proposed claim, not the contract.
- **Five dispositions, for claims only:** established, corroborated, proposed, conflicting,
  unresolved. Evidence is recorded and evaluated; decisions are authorised and recorded; neither
  passes through reconciliation.
- **An unresolved claim is a gap in understanding, not in assurance.** A test that proves nothing
  named may be a sound functional test; it lowers no coverage figure.
- **Authority is standing, not proof.** A declaration from an authoritative source establishes what
  it declares (this test claims to verify that failure mode); a passing run is evidence for it, and
  evidence quality judges that evidence. A source's authority covers the kinds of declaration it is
  declared for, not any claim.

**How reconciliation and extraction divide the work.** Authoritative declared sources are read by
the loader, as registries already are; what they declare is established knowledge, carrying its
source as provenance, and never becomes a proposal. A submitted claim is matched against that
knowledge: restating a source is *established* (nothing recorded), agreeing from another observer is
*corroborated* (recorded, not in the inbox), new knowledge or an interpretation is *proposed*,
contradicting established content is *conflicting*, and naming what cannot be resolved is
*unresolved* (returned, and listed as a gap). Repeating a submission changes nothing.

## 5. Implemented and demonstrated on Bot0 (2026-12-10)

**What was built** (branch `agent-proposes-campaign`), one commit each:

| Slice | Commit | What it does |
|-------|--------|--------------|
| A | `247d262` | `claims.py`: the typed claim (subject, relation, object, provenance), validated against the ontology's `knowledge_relations`, reconciled against what the loader established into the five dispositions. `submit_claims`; `propose` routes its link and entry kinds through the same reconciliation. |
| B | `e7cb9c2` | Any declared registry attaches `verified_by` and relations to an entry another source defines, local included, recording the source and its digest. A registry's and a constitution's content is a material plan dependency (`knowledge:<path>`, scheme 3). |
| C | `7ebb398` | Applying an accepted project-file proposal accepts it as the next baseline version, by the person who accepted the proposal. |
| D | `de8ebcf` | Run records keep each case's outcome; a check bound to a case is judged on that case, never inferred from module totals. |
| E (Bot0) | `f349f708f` | Bot0 renders its multi-turn scripts' `failure_class` declarations into `assurance/script-verification.yaml`, attachment entries only, with a test that it is current. |

**The four properties, measured on a scratch copy of Bot0** (its own installation, the real project
file, the real registry, the real 148-case JUnit run; nothing written to Bot0's console):

| Property | Result |
|----------|--------|
| Repeated discovery is idempotent | Submitting the 68 links again files nothing new: proposals waiting stay at 68 on the old path, 0 on the new; corroborations recorded on first agreement only (68, then 0). |
| Authoritative declarations need no redundant approval | With the source declared, the 68 links reconcile as *established* when extracted from it and *corroborated* when an agent asserts them from the scripts: 0 proposals. |
| A source change invalidates what depends on it | Removing one case from the source moves a confirmed plan (`knowledge:assurance/script-verification.yaml`); reformatting it moves nothing; restoring it confirms the plan again. |
| Case-level evidence is assessed correctly | With one other failure mode's case failed, a failure mode bound to its own two cases stays *passing* while a whole-module binding goes *failing*; a run with module totals only leaves a case binding *insufficient*. |

**Human decisions, recalculated.** The measured case has 22 failure modes and 68 case links (not 24
and 24: three declared classes name no failure mode, and each link is a case per driver).

| | Old path | New path |
|--|---------|----------|
| Link approvals | 68 (one per link; 22 if grouped per failure mode) | 0 |
| Declaring the source / project file | 1 | 1 |
| Baseline acceptance | 1 | 0 (the same act as the project file) |
| Plan confirmation | 1 | 1 (asked again only for a material change) |
| Unresolved classes a person decides | not surfaced | 3 (listed, not proposed) |
| **Total decisions** | **71** (25 grouped) | **2**, plus the 3 gaps when someone chooses to settle them |

The opening estimate of 5 assumed two interpretive links and two catalog-check bindings stayed proposals;
in the measured case no link was interpretive, and the catalog bindings were already the maintainer's applied
edit.

**Specialised mechanisms this removes.**

- One proposal per verification link from a host that already declares the link: replaced by a
  declared source and the loader.
- Baseline acceptance as a second act after approving a project file.
- Re-confirming a plan on any byte change to a registry or constitution: now content, not layout.
- Module-level inference for case-bound checks, which passed or failed a case on its neighbours.
- The local-registry restriction that only a pack's entry could receive attached checks.

Not removed, and not in scope: the separate `guards` and `verified_by` proposal kinds remain as
storage for a *proposed* claim; `observation_gap` stays a proposal kind until discovery files gaps as
unresolved claims.

**Found on the way.** Bot0's nightly gate loads tests with unittest and never collects a pytest-style
module: 42 such modules, none in the 12-08 nightly, including the multi-turn module. Until that
changes, the 68 established links have standing and no nightly evidence (recorded in the host's own register). The
links' standing is unaffected; their evidence status reads *insufficient*, as it should.

**Remaining human acts.** Declaring the source in Bot0's `.conjecture/conjecture.yaml` (one
project-file proposal, which now also accepts the baseline); deciding the three unresolved classes;
deciding how the host's nightly runs those tests.

## 6. Why a generated file, and what changed after review (2026-12-10)

**The generated file is the host's adapter to the standard contract, not a second ingestion path.**
Conjecture cannot read a host's test declarations directly without learning that host's conventions:
in the measured case, a `failure_class` field on a Python dataclass in one module. Reading that would
make Conjecture depend on one project. So the host renders its own declarations into the one format
Conjecture already reads, a registry of attachment entries, and Conjecture reads it like any other
declared registry. The rules that keep it an adapter:

- **The scripts stay the source of truth.** The file is rendered from them and says so in its header;
  a host test fails when the committed file differs from what the scripts render, so it cannot be
  edited by hand and survive.
- **Conjecture has no host-specific code.** It reads registries, claims and run records. The
  attachment rule, the reconciliation and the execution comparison take no host name.
- **Other projects need no file.** An agent submits the same links as claims (`submit_claims`,
  method `extracted` or `asserted`); a project that wants them to stand without a decision per link
  declares a source, in this format, rendered by whatever it uses.

A file is committed rather than generated at load time because Conjecture never runs a project's
code to read its knowledge: the declaration it reads is the one in the repository, reviewed as a
diff.

**Changes after review.**

- **Execution coverage, for any host.** The regime now compares declared verification with
  executed verification: each test the project names as proof, and whether the latest run executed
  it, judged from the run record alone (`regime.execution`; shown in the console's regime view). On
  the measured project against its last nightly: 128 declared, 124 executed, 3 not executed, 1 only
  skipped. The gap that motivated this (a host runner that never collected one style of test
  module) shows up here without Conjecture knowing how the host runs its tests.
- **Re-reconciliation and withdrawal.** Waiting proposals are reconciled again against the
  declared sources (`reconcile_proposals`): one whose claims are all established is superseded by
  them. An author can withdraw its own waiting proposal, with a reason.
- **A coarse claim agrees with a precise one.** A link from a whole test file to a failure mode
  whose cases are established one by one is corroborated, not filed as a second link.
- **A counterexample entry is verifiable.** The ontology's `verified_by` row admits a negative
  verification scenario, so a script that runs one is reconciled against that entry instead of
  being re-filed as a failure mode.
- **One decision per subject, relation and source.** Claims a source makes about one subject are
  one proposal; the old path's 68 link decisions are 22 under this rule.

**The unresolved classes, reconciled.** Of the three declared classes no failure mode defined: one
names an existing counterexample entry and is now attached; two match existing failure modes and
are proposed as interpretations (no new failure mode was warranted). A rule-to-anti-pattern relation
(`addresses`) has no project-knowledge home yet; a claim of it is returned as a gap.
