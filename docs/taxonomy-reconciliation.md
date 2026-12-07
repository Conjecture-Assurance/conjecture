# Agentic system taxonomy: reconciliation

**Status:** the twelve archetype definitions, their characteristic concerns, the eight archetype
dimensions and the twelve classification rules are **implemented** (`knowledge/taxonomy.yaml`).
Everything else here — new capabilities, new ontology concepts, arrangements and formations, the
improvement vocabulary, knowledge gaps and packs — is a **draft for maintainer adjudication**. Nothing
is represented as established doctrine, no project declaration is migrated, and no capability is
inferred from archetype membership.

The single source is `knowledge/taxonomy.yaml`; the ontology (`knowledge/ontology.yaml`) holds the
concepts and the closed value sets, checked against the code by `conjecture ontology check`.

## 1. Existing concepts retained

| Concept | Key | Change |
|---|---|---|
| System archetype | `system_type` | Key kept. Definition revised: a canonical architectural kind, overlapping and non-exclusive, that never decides applicability. Gains the closed domain `system_archetype` |
| Capability | `capability` | Key kept. Each capability now belongs to one architectural domain (`capability_domain`) |
| Applicability | `applicability` | Unchanged. Still derived from capabilities; undeclared stays undetermined |
| The original ten capabilities | `persistent_task_state` … `operates_across_tenants` | Keys kept; no failure mode's `requires:` changes. `operates_autonomously` is labelled *Exercises discretionary autonomy* |
| The original six archetypes | `conversational_stateful`, `coding_agents`, `autonomous_task`, `agentic_workflows`, `multi_agent`, `computer_use` | Keys kept; definitions and concerns replaced by the approved text. `multi_agent` is labelled *Multi-agent systems* |

## 2. Definitions requiring revision (drafts)

| Key | Current label | Candidate wording | Why it is not changed yet |
|---|---|---|---|
| `conversational_interaction` | Conversational interaction | Interacts through natural language | Same meaning; a label change only |
| `uses_computer_interfaces` | Uses computer interfaces | Interacts through computer interfaces | Same meaning |
| `modifies_source_code` | Modifies source code | Modifies software artifacts | **Broader**: artifacts include configuration, infrastructure and documents. Widening it widens every failure mode that requires it, so it needs a decision |
| `executes_external_actions` | Executes external actions | Executes consequential external actions | **Narrower**: "consequential" would exclude reads. Needs a decision |
| `delegates_to_other_agents` | Delegates to other agents | Delegates responsibilities or authority | Broader: delegation to a person or a service |
| `retrieves_external_knowledge` | Retrieves external knowledge | Retrieves internal or external knowledge | Broader |
| `operates_across_tenants` | Operates across tenants | Operates across tenant or trust boundaries | Broader: trust boundaries without tenancy |

## 3. Proposed new concepts

Ontology (status `proposed` unless noted):

- `archetype_dimension` (built: the eight lenses exist in the taxonomy) — an organisational lens, not a hierarchy.
- `context_dimension` — application domain, operating environment, governance configuration, criticality.
- `arrangement` — a reusable kind of coordination (below), keyed by the arrangement registry's own ids.
- `formation` — one arrangement instantiated in a system with its work, participants, roles, authority and constraints.
- `adaptive_capability` — the adaptive family.
- `improvement_governance` — how an improvement process is governed.
- `type_determination` (built) — what the evidence says about one archetype for one system.

Capabilities: 45 proposed (see the taxonomy), of which seven form the adaptive family
(`contextual_adaptation`, `persistent_learning`, `self_evaluation`, `self_correction`,
`self_optimization`, `self_modification`, `recursive_self_improvement`).

One capability is added beyond the candidate list: `intervenes_in_another_system`. Without it the
supervisory archetype would be defined only by `supports_supervisory_intervention`, which is the
opposite relation (the system *being* supervised). Monitoring alone (`monitors_conditions_persistently`)
is deliberately not defining: a monitor is not a supervisor.

## 4. Semantic duplicates and overlaps

| Overlap | Resolution proposed |
|---|---|
| "Interprets communicative intent" vs `conversational_interaction` | Distinct: interpretation is cognition, the exchange is operations. Both kept |
| "Optimizes its own reasoning strategies" vs `self_optimization` | The same capability; registered once as `self_optimization` |
| "Modifies its own implementation or configuration" vs `self_modification` | The same; registered once as `self_modification` |
| "Retains learning across executions" vs `persistent_learning` | The same; registered once |
| `maintains_persistent_memory` vs `persistent_task_state` | Distinct: memory spans interactions; task state is one unit of work |
| `executes_structured_workflows` vs `plans_and_decomposes` | Distinct: one follows a defined process, the other constructs one |
| `coordinates_multiple_agents` vs `delegates_to_other_agents` | Distinct: coordination needs no transfer of authority |
| `enforces_operational_limits` vs `monitors_operating_envelope` | Distinct: one bounds the system's own consumption, the other watches a declared envelope |
| "Physical recovery" vs `supports_recovery_and_compensation` | Merged: physical recovery is recovery in a physical system; its hazards go to the embodied pack |
| "Invokes structured tools and APIs" vs `uses_computer_interfaces` | Distinct by decision: structured tool use (including MCP) is cross-cutting, not computer use |

Candidates that are **not** capabilities and were not registered: improvement targets and
improvement governance items are configuration and governance attributes (listed, as drafts, under
`improvement_targets` and `improvement_governance`); *configured autonomy* and *effective autonomy*
are measurements of a system, not things it can do.

## 5. Required typed relationships

| From | Relation | To |
|---|---|---|
| `adaptive_capability` | is_a | `capability` |
| `archetype_dimension` | about | `system_type` |
| `arrangement` | about | `system_type` (many to many, indicative) |
| `formation` | instance_of | `arrangement`; part_of `system` |
| `improvement_governance` | about | `adaptive_capability`, `system` |
| `type_determination` | about | `system_type`, `system` |
| `context_dimension` | about | `system` |

## 6. Arrangements, formations, compositions and archetypes

Four terms, kept apart:

| Term | What it is | What it answers |
|---|---|---|
| Archetype | A characterisation of the whole system, determined from its capabilities | What kind of system is it? |
| Arrangement | A reusable kind of coordination: how work progresses, what activates a participant, what settles the work | How is work coordinated? |
| Formation | One arrangement instantiated within a work boundary, with work, participants, roles, authority and constraints | Who participates, in what role, under what authority? |
| Composition | An assembly of formations and other work elements connected by paths, dependencies, decisions, handoffs and flow controls | How do the coordination structures and work operate together? |

The system as a whole (purpose, work, resources, governance, performance, economics) contains all of
these. This is a conceptual relationship, not a containment hierarchy: formations sit side by side
and are never nested.

Archetypes and arrangements relate many to many. An archetype does not prescribe an arrangement and an
arrangement is not exclusive to an archetype. `relates_to` on an arrangement is indicative only and
never decides applicability.

**Why this matters for assurance.** The same archetype fails differently depending on its arrangement
and on the authority its participants hold: a committee loses independence of judgment, a market
loses bidding integrity, a handoff loses context. Many contrasts that look like arrangement
differences are authority differences instead (a coding agent that may commit to the main branch
versus one that opens a pull request). So a system's failure surface depends on its archetypes,
arrangements, authority and supervision, and operating conditions together. Applicability today reads
capabilities only. The proposal is that the System Under Assurance also records the arrangements a
system uses and the authority each formation holds, and that arrangement-specific failure modes
(above, one per arrangement) become candidate knowledge for the distributed-agency pack.

Arrangement ids are the arrangement registry's own (`path.*`, `hub.*`, `habitat.*`), so a system that
declares its arrangements needs no translation. Path arrangements are derived from the drawn route,
not declared.

## 7. Applicability changes

None today. No failure mode requires a proposed capability, so every applicability answer is
unchanged. When an entry comes to require one, a project that has not declared it reads
*undetermined* for that entry, never *not applicable* (rule 5).

Type determination changed shape: an archetype now holds when **any** of its defining capabilities is
present, and is ruled out only when every one is absent. For the six original archetypes, each with
one defining capability, the answer is the same.

## 8. Knowledge harvest

Existing foundation coverage, by the investigation areas:

| Area | Already covered by | Genuine gaps (candidate type) |
|---|---|---|
| Epistemic assurance | `grounded_claims_are_attributed` (law), `existence_claims_rest_on_authoritative_evidence` (invariant), `knowledge_authority_is_declared_by_context` (law), `reasoning_is_not_recorded_as_fact` (invariant), `uncertainty_is_handled_by_risk_and_authority` (law) | Source independence in corroboration (invariant); temporal validity of a cited source (law); material omission in a synthesis (failure mode); synthesis that asserts beyond its sources (failure mode); epistemic calibration (verification requirement) |
| Event-driven | `deferred_work_stays_open`, `response_correlation`, `work_is_bounded` | Trigger authenticity (invariant); initiation authority for unsolicited action (law); duplicate and out-of-order events (failure mode); silent failure of an unattended agent (failure mode); cumulative exposure over a long horizon (risk) |
| Distributed agency | `handed_off_act_performed_once`, `commitment_authority`, `one_decider_per_decision`, `hollow_handoff` | Counterparty identity and authority across a trust boundary (invariant); contract compatibility between agents (verification requirement); distributed commitment consistency (invariant); supervisory capacity over many agents (risk); one failure mode per arrangement |
| Physical and real-time | `binding_constraints_are_enforced_independently`, `current_state_is_read_not_reconstructed`, `work_is_bounded` give the principles | Stale sensor state commanded on (failure mode); commanded and actual motion diverge (failure mode); safe destination by an unsafe trajectory (failure mode); residual energy after stop (hazard); restricted workspace entry (hazard); missed safety deadline (failure mode); operating-mode misassumption (failure mode); recovery introducing a hazard (failure mode); with control patterns for each. These link to an imported hazard analysis rather than redo it |
| Supervisory | `ownership_fails_closed`, `binding_constraints_are_enforced_independently` | Protection sharing the primary's failure mechanism (failure mode); blocking versus non-blocking supervision (principle); intervention latency (verification requirement); supervisory overload (risk); authority handover gaps (failure mode); supervisor failure and fallback (failure mode) |
| Adaptive and recursive | `continuous_hardening`, `honest_sealing`, `instructions_in_force_are_authorized`, `binding_constraints_are_enforced_independently` | Objective preservation across improvement cycles (invariant); unauthorised authority expansion through self-change (failure mode); evaluation manipulation (failure mode); improvement provenance (invariant); local optimisation causing system-level regression (failure mode); evidence invalidated by material change (law); rollback integrity (verification requirement) |

No entry is created only to populate an archetype; each gap above is a candidate for a person to
accept, reject or merge.

## 9. Proposed knowledge packs

Contextual: research, synthesis and epistemic integrity · ambient and event-driven systems ·
distributed and cross-boundary agency · embodied and cyber-physical systems · real-time and control
systems · supervision and independent protection · adaptive and self-modifying systems. Domain packs
(industrial process, autonomous mobility, clinical) specialise these later. Packs reference canonical
entries and never duplicate them; foundation admission stays subject to architectural neutrality and
maintainer adjudication.

## 10. Evolving systems and campaigns

A campaign execution now records the system's declared capabilities and its archetype determinations
beside the commit and the project-file digest. Comparing two executions names **capability drift**,
**archetype drift** and **applicability drift** alongside plan change, system change, coverage gained
or lost, and checks newly failing or stale. An execution reads its own system; nothing is inherited
from the one before. Not yet recorded: cognitive and semantic drift, governance and authority drift,
constitutional drift (the constitution's digest is recorded, its rule-level change is not),
improvement effectiveness, and evidence invalidated by a material change.

## 11. Impact on existing projects and plans

- A project that names archetypes in `profile.types` keeps working; unknown names are ignored, as
  before. Its list remains one input to the type determination, never the answer.
- No project's capability declaration changes. The 45 proposed capabilities read *undeclared*.
- Campaign plans are unaffected; their digests do not include the taxonomy.

## 12. UI and migration

- Knowledge: archetype cards read the taxonomy (label, definition in an expander, concerns), grouped
  under the eight lenses, with the adaptive family and the classification rules.
- System Under Assurance: the determination covers all twelve archetypes.
- System profile: capabilities show their domain and whether they are proposed.
- Packs: the seven contextual packs and three domain packs are listed as proposed.
- Migration: none required. No identifier changed meaning; proposed entries are marked so.
