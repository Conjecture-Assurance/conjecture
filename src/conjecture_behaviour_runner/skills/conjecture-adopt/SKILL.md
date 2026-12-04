---
name: conjecture-adopt
description: Set up Conjecture (agentic engineering assurance) in a repository — study the system, then propose its project file, the failure modes the packs miss, and the links between rules, failure modes and the checks that prove them. Use when asked to adopt or set up Conjecture, or to assess which failure modes an agentic system can suffer.
metadata:
  stages: [frame, baseline]
  version: "1"
  draws_on: [agent_instructions, constitution, practices]
---

# Adopt Conjecture in a repository

Conjecture keeps a project's engineering-assurance knowledge: the **failure modes** its agentic
system can suffer, the **engineering constitution** (rules) it holds itself to, and the **checks**
that prove each one. A person reviews everything in the Conjecture console.

**You propose; a person decides.** You have read operations and one write, `propose`. You never
edit `conjecture.yaml`, a registry or the constitution unless the person asks you to apply a
proposal they accepted.

Tools: the MCP server if registered (`claude mcp add conjecture -- conjecture mcp`), otherwise
`conjecture agent <operation> --name value` (JSON). `get_method` shows the method and its skills.

## Frame the system

1. `survey` the repository. Read the code it points to until you can say what the system is: its
   architecture, its boundaries, and above all its **capabilities** (true or false for each in
   `list_system_types`). Capabilities, not the system type, decide which failure modes apply.
2. Find the documents that state how the team builds — agent instructions, architecture,
   contribution and review practice. They are the project's engineering discipline. Follow the
   `conjecture-engineering-context` skill to read them.
3. `list_packs` and choose the packs whose system type matches.
4. Propose the **project file** (`kind: project_file`, payload `{content: "<yaml>"}`): `project`,
   `system`, `packs`, `profile` (architecture, types, access, capabilities, boundaries) and
   `engineering_context` (each document's path and `kind`).

## Establish the baseline

5. Propose **failure modes** the packs do not cover but the code shows a risk of: id, name, a
   one-sentence definition, domain, family, `requires` (capabilities), and `evidence` (the files).
6. Propose **links**: `verified_by` from a failure mode or rule to tests that already prove it;
   `guards` from a rule to the failure modes it prevents. Cite each path.
7. If the repository has its own driver or quality tooling, propose the `host` block.
8. Tell the person how many proposals you filed and where to review them (console: Context →
   Proposals, or `conjecture proposals`). When they ask, apply accepted ones with
   `conjecture proposals apply <id> --dry-run`, show the diff, then apply. Never accept one yourself.

## Rules

- Every proposal has a `rationale` and `evidence` (paths). No evidence, no proposal.
- A failure mode is a class of failure, named by what goes wrong — not one incident, not a fix.
- One proposal per decision, so each can be accepted or rejected on its own.
