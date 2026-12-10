# Alignment: a project's knowledge against the foundation

Status: built 2026-12-10, as decided by Walid the same day. The contract is in the ontology
(concept `alignment`, relation types `equivalent_to`, `extends`, `conflicts_with`, and the
constitution rows of `knowledge_relations`); the code is `alignment.py`.

## Four responsibilities, kept apart

> Applicability discovers. Alignment reconciles. Review governs. Assurance verifies.

| Mechanism | Question | Where |
|-----------|----------|-------|
| Applicability | Which foundation and pack knowledge applies to this system, given its capabilities? | `registry.applicability` |
| Alignment | How does the project's own knowledge correspond to it, in both directions? | `alignment.summary` |
| Review | Does a person accept each correspondence? | proposal kind `alignment` |
| Assurance | What evidence shows the applicable obligations hold? | campaigns, checks, evidence |

Before this, Conjecture had applicability and assurance; alignment was a set of draft rule relations
written straight into a constitution file, never reviewed and never summarised.

## The constitution is the rules a project states, wherever it states them

A constitution is a body of governing principles and rules, not a file. A team states its rules in
AGENTS.md, CLAUDE.md, OpenSpec specifications, ADRs and engineering standards. Conjecture does not
ask it to restate them in a Conjecture file: the constitution Conjecture keeps is a **structured
representation** of those rules, each citing the document it comes from (`from:`) and the passage.

| | Responsibility |
|-|----------------|
| Source documents | where the team states its rules (declared under `engineering_context`) |
| Constitution | the collective governing rules, structured, each with its source |
| Conjecture | discovers, structures, reconciles and assesses them |
| Evidence | establishes whether the rules are followed |

So an obligation is judged by what the project states and with what authority, never by which file
holds it (`alignment.source_authority`: a document the project declares binding, or one its
constitution already codifies rules from, governs). A requirement the project states in its own
documents with no structured rule yet is not lesser: the assessment may **codify** it, and the rule,
citing its source and quote and carrying its relation to the obligation, goes to Review as an
ordinary rule proposal. Accepted, the rule and its relation are written together. A rule is codified
only from a document the project file declares.

## One more application of claims

Alignment has no workflow of its own. An observer (a coding agent, Conjecture's agent, a person)
reads the project's constitution, agent instructions and other authoritative engineering artifacts
against the foundation, and submits **one consolidated assessment** (`assess_alignment`): a finding
per obligation it assessed. Each correspondence in it is a claim (`claims.py`) and is reconciled
like any other:

| The claim | What happens |
|-----------|--------------|
| the constitution already accepts it | established: nothing to decide |
| it contradicts an accepted relation, or is `conflicting` | a proposal |
| the observer marks it `needs_judgment` (an ambiguous or new relationship) | a proposal |
| stated in a declared document with no structured rule, and codified | a rule proposal citing that document, its relation decided with it |
| otherwise, with a source and a quote found in that source | a grounded observation: recorded and shown, never put to anyone, and not accepted knowledge |
| its quote is not in its source, or its rule or obligation does not exist | undetermined |

All of one assessment's proposals go into **one change set**, which a person decides step by step
or together (Accept all / Reject all with a reason; `agent_api.decide_change_set`). Accepting all
decides each step in order at the version the person read and writes each to the constitution.

`not_addressed` and `undetermined` are observations, never proposals: the foundation is reference
knowledge, not a constitution every project must restate, and an unassessed obligation does not
need a new rule. `not_applicable` is computed from applicability, never asserted. Each assessment is
kept (`alignment_assessments`); the summary reads the latest.

## The outcomes and what they rest on

| Outcome | Means |
|---------|-------|
| aligned | existing authoritative project knowledge addresses the obligation |
| partially aligned | the project addresses only part of it (`extent: partial`) |
| conflicting | project knowledge contradicts it |
| not addressed | no relevant project rule; it applies directly as the foundation states it |
| not applicable | it does not apply to this system (computed) |
| undetermined | not enough information |
| not yet assessed | nobody has assessed it |

Each carries its standing: **established** (accepted in the constitution), **awaiting review**,
**observed** (a grounded finding of an assessment), **draft** (in the constitution file, never
accepted) or **computed**.

## The relations

| Relation | Means | Outcome |
|----------|-------|---------|
| `specialises` | makes the foundation requirement more specific to the project | aligned |
| `equivalent_to` | expresses substantially the same requirement | aligned |
| `extends` | holds the requirement and adds requirements of its own | aligned |
| `conflicts_with` | contradicts the foundation requirement | conflicting |
| `adopts`, `rests_on`, `serves` | earlier relations, still valid correspondences | aligned |

`extent: partial` qualifies any of them (partially aligned). A more specific relation is never forced
just to remove ambiguity. A single correspondence can still be proposed on its own (`propose`,
`kind: alignment`); it is reconciled the same way. No foundation entry is linked to a project's
failure modes here: those links are established during the project's own discovery.

## What it shows

On System & Baseline → Overview, *Foundation alignment* counts every obligation by outcome, lists
each with its standing, rule, relation and quote, names the last assessment and how much of it waits
in Review, and says how many project rules correspond to no foundation obligation: the project's own
doctrine, as legitimate as any rule that does. Each obligation's Library page shows its outcome.

## What it does not claim

Alignment is not compliance. An aligned rule is not proof that the obligation holds, and an
obligation with no project rule is not a missing obligation. Neither adopts an entry or decides
applicability. Campaigns, checks and evidence verify the obligations.
