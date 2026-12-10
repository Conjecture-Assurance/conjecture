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

## The relations

A correspondence is a typed relation from a project rule to an obligation (a principle, law,
invariant or contextual constraint of the foundation or an adopted pack). There is no generic
"maps to".

| Relation | Means | Outcome |
|----------|-------|---------|
| `specialises` | makes the foundation requirement more specific to the project | aligned |
| `equivalent_to` | expresses substantially the same requirement | aligned |
| `extends` | holds the requirement and adds requirements of its own | aligned |
| `conflicts_with` | contradicts the foundation requirement | conflicting |
| `no_counterpart` (no rule) | assessed: no project rule restates it, so it applies directly | no counterpart |

`extent: partial` may qualify any of the first four. Relations from before (`adopts`, `rests_on`,
`serves`) still count as a correspondence, read as *related*, until one of the four is decided.

## How a correspondence is established

1. An agent reads `alignment` (MCP or `conjecture agent alignment`): every applicable obligation's
   outcome, and every project rule's correspondences.
2. It proposes one correspondence per proposal (`kind: alignment`, payload `rule`, `relation`,
   `target`), with a rationale. A proposal without a rationale, to an obligation the project does
   not hold, from a rule it does not have, restating an accepted answer, or duplicating one already
   waiting is refused when filed.
3. A person accepts or rejects it in Review. Accepting writes it to the constitution, citing the
   decision: `relations: [{type: specialises, to: <id>, status: accepted, proposal: <prop id>}]`
   (a draft of the same relation is replaced), or, for no counterpart, an item in the constitution's
   `alignment` list. Who decided and when stay in the proposal's record.

## What it shows

On System & Baseline → Overview, *Foundation alignment* counts the applicable obligations by
outcome (aligned, conflicting, related, no project rule, proposed, not yet assessed), lists each,
and says how many project rules correspond to no foundation obligation: the project's own
doctrine, as legitimate as any rule that does. Each obligation's Library page shows its outcome.
Obligations whose applicability is undetermined are counted apart, not as not assessed.

## What it does not claim

An aligned rule is not proof that the obligation holds. An obligation with no project rule is not
a missing obligation. Neither adopts an entry or decides applicability.

## Not built

- No agent proposes correspondences on its own yet; a coding agent does, from the operation.
- Bot0's draft rule relations (8 obligations) predate this and were never reviewed; they read as *proposed*
  until an alignment proposal for each is accepted.
