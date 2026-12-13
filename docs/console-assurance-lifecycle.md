# Console redesign: the assurance life cycle

**Status: specification, agreed 2026-12-09. Nothing built.** We launch when it is done.

The console is organised around the concepts of Conjecture's ontology: ten sections, 53 tab pills,
67 views and 19 more pages opened from inside them. That is logical for the architecture and hard
for a person: confirming what is being assured takes four places, reading the result takes four
sections and thirteen tabs, and two steps of the cycle have no home at all. **The ontology informs
the product architecture; it does not decide the console's information architecture.**

## 1. The five questions

A person comes to Conjecture to answer:

1. What am I assuring?
2. What must I establish?
3. How do I establish it?
4. What have I established, and what remains unproven?
5. Can I release this system?

Everything else is reached in the context of one of these.

## 2. Navigation

```
Project  [Bot0 Platform ▾]

Posture

ASSURANCE
  System & Baseline
  Campaigns
  Review

REFERENCE
  Body of Knowledge (Library · Framework · Method)

Settings
Help
```

There is no permanent campaign selector. A campaign is chosen inside Campaigns, or as a filter on
Posture.

## 3. The project's standing posture is not a campaign's result

```
Project:  system baseline · standing requirements · verification regime
  ├─ Security campaign:    plan · executions · evidence
  ├─ Release campaign:     plan · executions · evidence
  └─ Regression campaign:  plan · executions · evidence

Standing posture: relevant, eligible evidence against the current baseline and targets
```

Campaigns produce evidence and results; the project keeps an assurance posture. A person never
creates a campaign to learn where the system stands, and the posture never sums old campaign results
blindly: evidence counts only when it applies to the current baseline, is fresh enough, and bears on
the project's targets.

**One evaluator, two kinds of posture** (decided 2026-12-09). A posture is an evaluation:
requirements judged against the evidence on record for a named software revision. The requirements
are an accepted declaration, narrowed by a scope and judged by a policy. A campaign is a managed
undertaking, an execution is an immutable record of one evaluation, and a decision is a disposition
of that record. These stay distinct: the evaluator is shared, the campaign entity is not reused.

| | Standing posture | Campaign posture |
|---|---|---|
| Purpose | Where the system stands | A specific assurance objective |
| Requirements | The accepted baseline, its whole declared scope | The confirmed plan's scope and knowledge selection |
| Policy | The project's | The plan's (a copy of the project's at creation) |
| Software revision | Named (target commit) | Named (target commit) |
| Executions, decisions | None | Yes |

The standing posture is anchored to the accepted baseline. A baseline records the Git revision its
declaration was committed at (`config_revision`). While the declaration is unchanged it is read from
the files. Once it changes, the accepted declaration is read back from Git at that revision, and
unaccepted changes are not counted. With no baseline, or one accepted from uncommitted files, the
posture is of the current declaration and is labelled provisional. The baseline's configuration
revision (what must be assured) and the target software revision (what is being assured) are named
apart. Module: `evaluation.py`; API: `GET /api/posture/standing`. The Posture page shows the
standing posture and is never filtered by a campaign. A selected campaign's posture is the same page,
Campaigns → Assess → Posture, and exists only once an execution of its plan is recorded (before
that the workspace and the page say there is none yet, and Evidence readiness says what an execution
would count): every card of Posture, lens by lens, counting only what the campaign's plan
includes and the checks it uses, under its policy (`GET /api/assessment?campaign=<id>`,
`campaigns.campaign_posture_assessment`; which checks a campaign uses has one owner,
`campaigns.uses_check`). The campaign's card replaces the standing card, with the standing posture
beside it, and its executions follow, each compared with the one before and naming its commit.

## 4. Identities that stay separate

The YAML remains the authoritative declaration of the baseline. Nothing else is maintained beside it.

| Identity | Establishes | Source |
|----------|-------------|--------|
| Baseline version | The accepted definition of the system under assurance | Numbered when a person accepts a change to the declaration (capabilities, surfaces, architecture, adopted knowledge, verification regime). Points at the project-file digest it accepted; copies nothing |
| Project-file digest | The exact declaration | `conjecture.yaml` |
| Git commit | The exact implementation | the repository |
| Knowledge version | The assurance knowledge applied | packs and registries, by digest |
| Plan version | The obligations a campaign adopted | the campaign, confirmed by a person |
| Execution id | One assessment | the campaign |

**Engineering documents are baseline by authority, not by file type**, and not by whether any
computation reads them today. Each `engineering_context` entry is `binding` or `context`
(`authority:`): the active constitution is binding unless the project says otherwise; any other
document (principles, constraints, an architecture decision) is binding when the project adopts it
so; AGENTS.md, READMEs and descriptive architecture are context by default. A binding document is
bound to the baseline by the digest of its content — never copied — and a substantive change to it
revises the baseline and asks every campaign's plan to be confirmed again. A context document is
recorded beside the baseline; a change to it is context drift and invalidates nothing.

Four drifts are kept apart, never folded into one "system changed":

| Drift | What moved | Identity |
|-------|-----------|----------|
| Baseline | the accepted declaration or a binding obligation | baseline version, declaration digest |
| Implementation | the software | git commit |
| Knowledge | the packs and registries applied | knowledge digest |
| Context | supporting documentation that is not binding | context-document digests |

**The first acceptance establishes the baseline; every later one revises it.** Version 1 is
recorded as "Baseline established — v1" with the accepted declarations as its initial contents;
nothing is listed as changed, because nothing was accepted before. Each later version lists what it
added, changed and removed against the version before it.

A commit does not necessarily change the baseline: a bug fix can leave capabilities, architecture
and obligations as they were. Accepting a new capability, or changing the verification regime, does
make a new baseline version.

## 5. A campaign is a workspace with six stages

Creation asks for the assurance goal, the obligations in scope and the acceptance criteria. The
goal describes the purpose. The plan records what the evaluator measures. A plan may name its
obligations under `scope.obligations`, using ids from the knowledge it adopts. They still go through
applicability and exclusions. A named scope uses the checks bound to its included obligations,
subject to any further check or lens selection in the plan. With no named scope, the plan reads its
existing domain, knowledge and check selection.

The workspace leads with the goal, scope, acceptance criteria, latest recorded assessment and
server-computed next action. A draft shows evidence readiness. If a recorded assessment needs to
be refreshed, the workspace shows current evidence separately. **Campaign details** holds the
stage pipeline, plan, evidence and governance controls, and execution history. Stage pages keep
their navigation back to the workspace. Assess can compare the current results by obligation with
project Posture and show differences in evidence policy.

| Stage | The person's objective | What belongs here |
|-------|------------------------|-------------------|
| **Baseline** | Confirm what I am assuring | the baseline version this campaign is bound to; whether it is current (link to System & Baseline) |
| **Plan** | Decide what must be established | targets, knowledge selected and excluded with reasons, applicability, risk-informed checks, acceptance rule; confirm |
| **Evidence** | Obtain what is needed | import existing results · request verification · run available mechanisms |
| **Execute** | Evaluate the evidence | execute against the confirmed plan and the bound baseline; execution history |
| **Assess** | Understand the results | the campaign's posture (after an execution), findings, investigations, verdicts, coverage, evidence quality, drift since the last execution |
| **Decide** | Determine what to do | remediate, waive, escalate, re-run, record the release decision |

Remediation and re-execution are a loop, not stages: a re-run returns to Evidence, and to Baseline
when a fix adds a test that must be mapped first. The flow is not rigid: earlier stages can be
inspected, an established baseline reused, existing evidence imported, and a partial campaign
executed where its policy allows.

**The stage a campaign is at, its counts and the next action — with who owes it — come from one
server function**, read from the records below. The page never decides state itself.

**A stage rests on the one before it** (decided 2026-12-09). Plan rests on an accepted baseline:
a plan is confirmed only against the accepted baseline, and not while the declaration differs from
it. Evidence and Execute rest on a confirmed plan; Assess on a current execution, done when every
failed obligation has a response; Decide on the assessment, done when a release decision
(authorised, withheld or deferred) stands for the current execution. A stage whose prerequisite
is not satisfied is never shown as done: it is **blocked** and says what it waits for. Records
made before these rules stay as they were; only how they are read changes.

**Release is authorised only when nothing included is open.** An authorisation needs a current
execution and every included obligation established, unless the campaign states an exception
policy (`acceptance.release_exceptions`: `waived`, `risk_accepted`) and an active response of an
allowed kind covers each failed or unproven obligation. The decision records the exceptions it
relied on. Withholding or deferring release is always open to the release authority: insufficient
evidence is a reason a person may refuse, never one Conjecture stops them recording.

## 6. Evidence and assurance are two measures

| Evidence — do we have what we need? | Assurance — what has been established? |
|-------------------------------------|----------------------------------------|
| Required | Established |
| Present | Failed |
| Eligible (present and admissible) | Unproven |
| Outstanding | |

*Present* is not *eligible*: evidence can exist and be stale, insufficient, inadmissible or about
another baseline. The server reports both, and says why each present-but-ineligible item does not
count. Established + failed + unproven = required. Both are read from the campaign's obligations, the
computation an execution uses.

**Precedence and supersession** (decided 2026-12-09). A line of evidence is what a result is
evidence of: a check (its runs and any result returned for it) or an obligation assessed directly.
Within a line the newest eligible result stands; earlier ones are superseded, kept, and shown with
what replaced them. An ineligible result supersedes nothing; a result with no time ranks oldest; on
an exact tie the failure stands. Across lines a standing failure still fails the obligation: when
independent mechanisms disagree, the disagreement is a finding, and time does not settle it.
(`campaigns._supersede`.)

**When an execution goes out of date** (decided 2026-12-09). Only when something relevant to what
it recorded changed: the plan it ran (a new version, or a change to what the plan uses, which
unconfirms it), the obligations in scope (applicability), or an obligation's outcome (newly
established or failed, or no longer). New evidence that changes no outcome, a change to a part of
the declaration the plan does not use, and a new software commit with no new evidence do not: they
would re-record the same evaluation. The campaign says which of these moved and for which
obligations; a newer commit is shown beside the evaluated one, never as the reason.
(`campaign_state.execution_drift`.)

## 7. The verification request

A first-class record: Conjecture does not assume it runs every mechanism itself.

| Field | |
|-------|---|
| Obligations | what must be verified |
| Scope and revision | the commit or baseline it applies to |
| Kind | executable test · scan · architectural review · manual inspection · external penetration test · human assessment |
| Assignee, due date | optional where an automated mechanism needs neither |
| Correlation id | returned with the evidence |

```
Campaign obligations ─► Verification request ─► Conjecture runner | external CI/CD | engineering / QA
                                                        │
Returned evidence (provenance · results · correlation id) ─► assessment
```

## 8. Who decides what

| Decision | Responsibility |
|----------|----------------|
| Evidence admissibility | Conjecture |
| Assurance verdict | Conjecture, adjudicated by a named person |
| Remediation recommendation | Conjecture |
| Verification exception or waiver | Authorised assurance authority |
| Residual business risk acceptance | Risk governance authority — e.g. Bot0's treatment decision |
| Release authorisation | Authorised release authority |

Conjecture establishes what can be demonstrated; it does not decide whether the resulting risk is
acceptable. **A failed obligation never becomes established because a risk was accepted or a waiver
granted**: the assurance result is unchanged, and the governance decision changes how the
organisation responds to it. Conjecture can record an externally authorised release decision without
owning the release process.

**Decision authority is governance, and is proposed as a policy.** How an organisation's agents work,
as coders and in execution, and under which supervision, is that organisation's governance; the
project declares it and Conjecture assures it. Who may take each decision on Conjecture's own
records is fixed today: an agent proposes, a signed-in person accepts, and each governance kind
names its authority above. Proposed (not built): a `decision_authority` policy in the project file
mapping each review class (baseline, knowledge, assurance, governance) to who may decide it: a
person, a named role, or an agent under a named supervision mode, with where it escalates. The
policy would itself be part of the baseline, so changing who may decide is a decision a person
accepts; and every decision would record the policy clause it was taken under.

## 9. Review: one experience, one authoritative record per decision

Proposals, verdicts, waivers and release decisions keep their own records — they differ in meaning,
authority and life cycle. Review aggregates them, classified by record type and kind (a closed
mapping, never by wording), and each is also reviewable where it arises: a baseline observation from
System & Baseline, a finding from its campaign.

| Class | Records |
|-------|---------|
| Baseline | proposals of kind `project_file`, `observed_capability`, `observed_surface`, `observation_gap`, `host`, `journey` |
| Knowledge | proposals of kind `failure_mode`, `rule`, `guards`, `verified_by`, `skill` |
| Assurance | proposals of kind `verdict`; verdict events; evidence exceptions; remediation |
| Governance | waivers; release decisions; `release_criteria` and `campaign` proposals; risk acceptances recorded from outside |

## 10. System & Baseline: one workspace

System profile · Capabilities & surfaces · Engineering context · Adopted knowledge · Verification
regime (existing tests, their mappings, mechanisms, programs, test assets, journeys) · Baseline
changes (Review, baseline class) · Project file (`conjecture.yaml`, its schema, its history).

The project file is the authoritative declaration of the system, not a setting. Accepting and applying a revised project file is accepting it as the next baseline version: one decision, recorded as accepted by the person who accepted the proposal. If the project still has a problem the file did not introduce, the file is written and the reason it is not yet the baseline is shown; a hand edit is still accepted from Campaigns. The verification
regime is part of understanding the system. Mechanisms and test assets are project resources;
campaigns reference them and never own copies.

## 11. Body of Knowledge

Three destinations: **Library** (what we know), **Framework** (how we understand it) and
**Method** (how we apply it). The words that organise Conjecture are kept apart from the words of
its ontology: "Knowledge" is everything the Library holds, so the knowledge *domain* is shown as
**Grounding** (its identifier stays `knowledge`; its entries were reviewed on 2026-12-10 and all
concern source authority, context and hydration, reference resolution or memory); "Model" is not
used for the framework, because a model is also an AI model inside the system assured.

| Destination | Contents |
|-------------|----------|
| Library | one search over every entry; the four assurance domains (Cognition, Grounding, Operations, Governance) as the primary way in; doctrine, risks and verification as a collection filter behind Filters (kept in the address, `#/library?c=risks`, so a collection's own pages link back to it), not as a row of pills over the domains |
| Framework | ontology, assurance domains, system archetypes, capabilities, knowledge layers, relationships and readiness |
| Method | method, techniques, packs, programs |

In the Library, knowledge type, system archetype, needed capability, relationship and source are
filters disclosed on request. An archetype or a capability decides relevance, not organisation, so
neither is a navigation element; each has a Framework page that opens the Library filtered.
Relationships show on a row once a relationship filter asks for them. An entry with no primary
domain applies in all four, and a domain lens says how many it leaves out.

## 12. What is preserved, and what may change

| Preserved | May change |
|-----------|-------------|
| Functionality | Navigation hierarchy |
| Existing deep links: every `#/<view>` route still resolves | Page composition |
| View identity and meaning | Tab organisation |
| Access to the underlying records | Number of visible pages |
| Authorisation requirements | Entry points |

A page may become a tab, a drawer, a detail view or a filtered view, as long as its route resolves to
it. Keeping all 86 as pages would only relocate the sprawl.

## 13. Alignment between the YAML and campaigns

Built (all three rules, 2026-12-09; see §14 step 1): a campaign never copies the YAML; each execution re-reads it and stamps the commit, the
project-file digest, the plan and knowledge versions and the capabilities determined that day;
comparing executions names drift. Added:

1. **A campaign's references are checked against the current declaration.** An exclusion or scope id
   that no longer exists is a campaign problem shown beside the campaign.
2. **A confirmed plan records the baseline version it was confirmed against.** When the baseline
   changes in a way that touches what the campaign uses, the plan reads "confirmed against an earlier
   baseline" and needs confirming again; an unrelated change does not. What a plan uses is what it
   computes from: the profile's access, capabilities and boundaries; the adopted knowledge and
   policy; each binding document's content (a YAML document parsed, any other with whitespace
   normalised); and each check the plan uses, named or all, within the lenses its scope keeps. The
   profile's prose, a document's layout and a check outside the campaign's lenses are not, so
   changing them leaves the plan confirmed. A confirmation records the scheme its dependencies were
   recorded under and is compared under that scheme.
3. **Comparison separates "baseline changed" (baseline version) from "code changed" (commit).**

## 14. Build order

1. Baseline versions and the three alignment rules (§4, §13). **Built.** `campaigns.BASELINE_KEYS`
   names the declaration keys that define the baseline (profile, scope, agents, agent registry,
   formations, packs, registries, risk registries, categories, foundation, checks, assessment),
   plus each binding engineering document (`binding:<path>`); the system's name and where journeys
   and reports live are not. `accept_baseline` records "established" for v1 (initial contents) and
   "revised" (added, changed, removed) after (table `baseline_versions`, migration c0011), storing
   digests only; context documents' digests are kept beside each version for context drift. Rule 1 is `reference_problems`; rule 2 records, on each confirmed plan
   version, the digests of what the plan uses (every campaign: capabilities, surfaces, adopted
   knowledge, assessment; plus each check it names, or all checks), and a confirmation is
   re-asked only when one of those moved (a binding document counts for every campaign; from scheme 3, so does the content of each declared registry and constitution, `knowledge:<path>`, so a source that changes what it declares reaches the plans that adopt it, and its layout does not); rule 3 is
   `compare`'s `baseline_changed`, `code_changed`, `knowledge_changed` and `context_drift`. API: `GET /api/campaigns/baseline`, `POST /api/campaigns/baseline/accept`.
2. The verification request record and the correlation of returned evidence (§7). **Built.**
   `verification_requests.py` (table `verification_requests`, migration c0012). A request needs
   a confirmed plan. By default it names the campaign's outstanding obligations (included, not
   established) and the checks that bind them, and lists the obligations no check binds. Its
   scope is the commit, baseline version and declaration digest, plus the plan version. Kind is
   one of six. Assignee and due date are optional. Its id (`vr-…`) is the correlation id.
   Evidence returns under it in two ways. A test run is recorded with
   `conjecture evidence record --correlation <id>`. An external result is returned with its
   provenance and an outcome per requested check or obligation, via
   `POST /api/campaigns/verification-request/return`. Whether the evidence was made at the
   requested commit is recorded, never assumed. A request answers only within its own project.
   It is open, then returned; a person closes it, or cancels it with a reason. Returned results
   are kept, not judged: admissibility is step 3. Project export and import carry requests and
   baseline versions.
3. Evidence eligibility beside presence (§6). **Built.** `campaigns.obligations` reports
   `evidence` (required · present · eligible · outstanding, with each present-but-ineligible item
   and why) and `assurance` (established · failed · unproven, summing to required). A check's
   evidence is eligible when it passed every evidence test: passing or failing is eligible,
   stale or insufficient is present but not, not run is absent. A verification-request result is
   eligible unless it is inconclusive or was made at a different commit from the one requested.
   An obligation is failed when eligible evidence fails it, even if another check passes it.
   That narrows "established" from "a passing check binds it". A request asks by default for the
   outstanding obligations, not the failed ones. The campaign page shows the two measures as
   cards.
4. The campaign-state function: stage, counts, next action and who owes it (§5). **Built.**
   `campaign_state.state` reads every record: baseline, plan, definition and reference problems,
   evidence measures, open requests, executions. Each stage is done, current, attention or
   upcoming, with a one-line summary. The one next action names its owner (assurance owner,
   verifier with the assignee, or release authority) and why. An execution is current only
   when it ran the current plan version against the current declaration and the evidence
   still reads as it did. Otherwise Execute comes back: this is the loop. The campaign detail
   carries it as `state`. The page renders the strip, the identities (Plan v · Baseline v ·
   Execution #) and the next action, and decides nothing itself.
5. Navigation and the campaign workspace (§2, §5), with every route resolving (§12). **Built.**
   The sidebar follows the cycle: Posture; Assurance (System & Baseline, Campaigns, Review);
   Reference (Body of Knowledge); Settings and Help. `AS_SECTIONS` places every existing view as
   §15 lists, and one view may sit in several sections (release readiness in Posture and in a
   campaign's Decide stage); a view keeps the section it was opened from when that section holds
   it. The campaign picker left the sidebar: it sits in the section bar of Posture and Campaigns,
   the only places that read a campaign. Campaigns lists the campaigns; opening one gives its
   workspace (stage strip, identities, next action), and each stage box links to that stage's
   first view. The accepted baseline has its own view (`baseline`, System & Baseline › Baseline)
   with the change since the previous version and the accept action. Copy that named old menu
   places (readiness routes, agent answers, skills, Help) names the new ones. Incidents sit under
   Posture › Evidence as observed evidence, pending the §15 question. A browser test checks the
   sidebar order and that every view resolves to a section.
6. System & Baseline (§10) and Review classes (§9). **Built.** `agent_api.REVIEW_CLASS_BY_KIND`
   is the closed table of §9: every proposal kind has one class, and the proposal listing carries
   it as `review_class`. Review filters by class, with the count waiting in each. Assurance points to
   Verdicts. Waivers and release decisions join Governance when they exist (step 8). The same cards
   render where a decision arises: System & Baseline › Baseline lists the baseline-class proposals
   under the baseline, decided in place. The rest of §10 is the navigation of step 5. A project
   file history beyond the accepted baseline versions is not built.
7. Body of Knowledge (§11). **Built; reorganised 2026-12-10 into Library, Framework and Method.** The five categories are the library's tabs (step 5). The
   Explorer filters by category through a closed table on knowledge type: Engineering doctrine,
   Risk knowledge and Verification knowledge hold entries, while Model and Method are pages it
   links to. It also filters by the capability an entry needs (`requires`, `requires_any`), by
   relationship (rests on, undermines, guarded by a rule, verified by a check, read from either
   end), and by knowledge type, domain, source and system type as before. Each row names its
   neighbours and links them.
8. Waivers, recorded release decisions and risk acceptances from outside (§8). **Built.**
   `governance.py` (table `governance_decisions`, migration c0013) keeps three kinds. Each names
   who had the authority (name, role, organisation), who recorded it, a reason, an optional
   external reference and an optional expiry:
   - **Waiver:** only for failed or unproven obligations.
   - **Risk acceptance:** for any included obligation.
   - **Release decision:** authorised, withheld or deferred (authorised only as §5 allows). It rests on the latest execution and keeps
     what was failed and unproven then, and whether that execution was current.

   `campaigns.obligations` never reads these records, so a waived failure stays failed. The
   campaign state reads them only for the response: Assess is answered when every failed
   obligation has an active waiver or acceptance, and Decide is done when a release decision
   stands for the current execution. A decision stays in force until a person revokes it, with
   a reason, or it expires; the record stays either way. API: `POST /api/campaigns/governance`,
   `POST /api/campaigns/governance/revoke`, `GET /api/governance`. The campaign workspace
   records and revokes decisions, and Review's Governance class lists them. Export and import
   carry them.

## 15. Where every page goes

Generated from the console's own menu definition (`AS_SECTIONS` in `static/console/js/assurance.js`),
so no page is missing. One open question is marked.

| Today: section › tab | View id | View | Destination |
|---|---|---|---|
| Posture › Posture | `posture` | Posture | Posture |
| Posture › Release readiness | `release-readiness` | Release readiness | Posture › Release readiness; Campaign › Decide |
| System Under Assurance › Overview | `system-under-assurance` | System under assurance | System & Baseline › Overview |
| System Under Assurance › System profile | `system-context` | Profile and capabilities | System & Baseline › System profile |
| System Under Assurance › System map | `system-map` | System map | System & Baseline › Capabilities & surfaces |
| System Under Assurance › Engineering context | `engineering-context` | Active constitution | System & Baseline › Engineering context |
| System Under Assurance › Engineering context | `constitution-principles` | Principles | System & Baseline › Engineering context |
| System Under Assurance › Engineering context | `constitution-constraints` | Constraints | System & Baseline › Engineering context |
| System Under Assurance › Engineering context | `constitution-remediation` | Remediation protocol | System & Baseline › Engineering context |
| System Under Assurance › Engineering context | `constitution-verification` | Verification | System & Baseline › Engineering context |
| System Under Assurance › Engineering context | `constitution-history` | Version history | System & Baseline › Engineering context |
| Knowledge › Ontology | `vocabulary` | Ontology | Body of Knowledge › Framework |
| Knowledge › Layers | `knowledge-layers` | Knowledge layers | Body of Knowledge › Framework |
| Knowledge › Relationships & readiness | `knowledge-readiness` | Relationships and readiness | Body of Knowledge › Framework |
| Knowledge › Knowledge explorer | `library` | Knowledge explorer | Body of Knowledge › Library (search, its home) |
| Knowledge › Principles, laws, invariants & constraints | `bok-laws` | Principles, laws, invariants and constraints | Body of Knowledge › Library › Doctrine |
| Knowledge › Risks & failure modes | `risks` | Risks | Body of Knowledge › Library › Risks |
| Knowledge › Risks & failure modes | `families` | Families | Body of Knowledge › Library › Risks |
| Knowledge › Risks & failure modes | `failure-modes` | Failure modes | Body of Knowledge › Library › Risks |
| Knowledge › Risks & failure modes | `modes-by-type` | By system type | Body of Knowledge › Library › Risks |
| Knowledge › Risks & failure modes | `laws` | Failure mode table | Body of Knowledge › Library › Risks |
| Knowledge › Risks & failure modes | `programs` | By program | Body of Knowledge › Library › Risks |
| Knowledge › Anti-patterns | `anti-patterns` | Construction anti-patterns | Body of Knowledge › Library › Risks |
| Knowledge › Controls & mitigations | `controls` | Controls | Body of Knowledge › Library › Verification |
| Knowledge › Controls & mitigations | `mitigations` | Checks per failure mode | Body of Knowledge › Library › Verification |
| Knowledge › Verification & checks | `verification` | Verification and checks | Body of Knowledge › Library › Verification |
| Knowledge › Method & techniques | `method` | Method | Body of Knowledge › Method |
| Knowledge › Method & techniques | `techniques` | Techniques | Body of Knowledge › Method |
| Knowledge › Packs | `packs` | Assurance packs | Body of Knowledge › Method |
| Assurance Plan › Overview | `plan` | Assurance plan | Campaign › Plan |
| Assurance Plan › Campaigns | `campaigns` | Campaigns | Campaigns (list); each opens its workspace |
| Assurance Plan › Knowledge selection | `adopted-knowledge` | Adopted knowledge | System & Baseline › Adopted knowledge; Campaign › Plan shows its exclusions |
| Assurance Plan › Applicability (derived) | `applicability` | Applicability | Campaign › Plan; System & Baseline › Capabilities & surfaces (drill-down) |
| Assurance Plan › Risk-informed checks | `risk-assessment` | Checks and risks | Campaign › Plan |
| Assurance Mechanisms › Mechanisms | `mechanisms` | Mechanisms | System & Baseline › Verification regime; launched from Campaign › Evidence |
| Assurance Mechanisms › Programs | `programs` | Assurance programs | System & Baseline › Verification regime |
| Assurance Mechanisms › Your regime | `regime` | Your regime | System & Baseline › Verification regime |
| Assurance Mechanisms › Test assets | `test-assets` | Test assets | System & Baseline › Verification regime; referenced from Campaign › Evidence |
| Assurance Mechanisms › Providers | `providers` | Providers | Settings › Integrations |
| Evidence › Execution records | `evidence-records` | Execution records | Campaign › Execute (history); Posture drill-down |
| Evidence › Artifacts | `evidence-artifacts` | Artifacts | Campaign › Evidence; Posture drill-down |
| Evidence › Artifacts | `run-records` | Regression run records | Campaign › Evidence; Posture drill-down |
| Evidence › Incidents | `incidents` | Incidents | TO CONFIRM: Knowledge Library › Risk knowledge (reference incidents) or Posture drill-down (real ones) |
| Evidence › Evidence quality | `evidence-quality` | Evidence quality | Campaign › Assess; Posture drill-down |
| Evidence › Seal integrity | `program-purity` | Seal integrity | Campaign › Assess; Posture drill-down |
| Findings › Overview | `findings-stages` | Overview | Campaign › Assess |
| Findings › Review inbox | `proposals` | Review inbox | Review |
| Findings › Investigations | `investigations` | Investigations | Campaign › Assess |
| Findings › Verdicts | `verdicts` | Verdicts | Campaign › Assess; Review › Assurance |
| Findings › Assurance ladder | `ladder` | Assurance ladder | Posture drill-down |
| Findings › Assurance gaps | `assurance-gaps` | Assurance gaps | Posture drill-down; Campaign › Assess |
| Findings › Remediation | `remediation` | Remediation | Campaign › Decide |
| Findings › Residual exposure | `residual-risk` | Residual exposure | Posture; Campaign › Decide |
| Coverage › Measures | `coverage-measures` | Coverage measures | Posture drill-down; Campaign › Assess |
| Coverage › Verification coverage | `verification-coverage` | Verification coverage | Posture drill-down; Campaign › Assess |
| Coverage › Product surface coverage | `surface-coverage` | Product surface coverage | Posture drill-down; Campaign › Assess |
| Settings › Projects | `projects` | Projects | Project switcher; Settings › Projects |
| Settings › Project file | `project-file` | Project file | System & Baseline › Project file |
| Settings › Project file schema | `project-schema` | Project file schema | System & Baseline › Project file |
| Settings › Journeys | `journey-setup` | Journeys | System & Baseline › Verification regime |
| Settings › Registry sources | `registry-sources` | Registry sources | Settings |
| Settings › Integrations | `integrations` | Integrations | Settings › Integrations |
| Settings › Agent access | `agent-access` | Tools (MCP) | Settings › Agent access |
| Settings › Agent access | `skills` | Skills | Settings › Agent access |
| Settings › Configuration | `admin` | Configuration | Settings |
| Help › Help | `help` | Help | Help |
| Help › About | `about` | About Conjecture | Help |

Pages opened from inside a view (19):

| Reached from | View ids | Pages | Destination |
|---|---|---|---|
| Posture › domain cards | `domain-cognition, domain-knowledge, domain-operations, domain-governance` | Domain pages | Posture, filtered by domain |
| Knowledge › Risks & failure modes › By program | `program-authority, program-memory, program-voice, program-laundry, program-antipattern` | Program pages | Knowledge Library › Method › Programs |
| Assurance Mechanisms › Mechanisms | `architecture-audit, security, seek, run, content` | Mechanism workspaces | System & Baseline › Verification regime › Mechanisms; launched from Campaign › Evidence |
| Assurance Mechanisms › Test assets | `candidates, journeys, regressions, fixtures` | Test-asset pages | System & Baseline › Verification regime › Test assets |
| anywhere | `mode` | One failure mode, opened in place | Knowledge Library entry detail, as a drawer wherever it is opened |
