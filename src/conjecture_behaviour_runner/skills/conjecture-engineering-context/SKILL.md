---
name: conjecture-engineering-context
description: Read and apply a project's engineering discipline — its agent instructions, constitution, practices, remediation and verification rules — before framing, diagnosing or sealing anything with Conjecture. Use whenever assurance work must respect how this team builds, or when a proposal needs to cite the rule it rests on.
metadata:
  stages: [frame]
  foundation: true
  version: "1"
  draws_on: [agent_instructions, constitution, practices, guidance, governance, remediation, verification]
---

# Apply the project's engineering discipline

Every project builds under a discipline: what must be true, how defects are fixed, what counts as
proof. It lives in the project's own documents (agent instructions such as AGENTS.md or CLAUDE.md,
architecture laws, review and remediation practice). Conjecture's job is to hold the system to
that discipline, so assurance work starts by reading it.

## Steps

1. `project` — read `engineering_context`: each document's path and its `kind` (constitution,
   practices, guidance, agent instructions, governance, remediation, verification).
2. Read those documents **locally**, in the repository. Read the parts that bear on the work in
   hand, not everything: the rules for the layer you are touching, how a defect must be diagnosed,
   what counts as a fix being proven.
3. `list_rules` — the constitution is the discipline distilled into versioned rules, each with the
   checks that enforce it. Prefer a rule over prose when both say the same thing; where they
   disagree, say so (the constitution may be behind the documents, or the reverse).
4. Work within what you found. When the discipline forbids a shortcut you were about to take, do
   not take it; if it seems wrong, say so to the person rather than working around it.
5. In every proposal, **cite** the rule id or the document path and section your proposal rests on.
6. Where the documents state a rule that has no constitution entry, or a constitution rule names no
   check, that is a finding: propose the `rule` or the `verified_by` link.
   When the project has no constitution yet, open a change set (`open_change_set`): first a revised
   project file declaring it under `engineering_context`, then each rule with `after` naming that
   proposal. Where a part (governance, remediation, …) has no document at all, say so to the person:
   the discipline is the team's to write, not yours to invent.

## Rules

- **Never copy the text** of these documents into a proposal, a pack, an export or anything that
  leaves the repository. They are the team's private engineering knowledge. Cite paths and ids.
- The discipline is the team's, not yours. Do not invent rules it does not state; propose them.
