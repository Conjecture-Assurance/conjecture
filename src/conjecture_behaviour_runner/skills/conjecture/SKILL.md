---
name: conjecture
description: Adopt and use Conjecture (agentic engineering assurance) in this repository — study the system, propose its project file, failure modes, constitution rules and the checks that prove them, and look up which failure modes apply to a change. Use when asked to set up Conjecture, to assess an agentic system's failure modes, or before changing code that a failure mode or rule guards.
---

# Conjecture

Conjecture keeps a project's engineering-assurance knowledge: the **failure modes** its agentic
system can suffer, the **engineering constitution** (rules) it holds itself to, and the **checks**
(tests, evals, scenarios) that prove each one. A person reviews everything in the Conjecture console.

**The law you work under: you propose, a person approves.** You have read operations and one write,
`propose`. You never edit `conjecture.yaml`, a registry or the constitution directly unless the
person asks you to apply a proposal they accepted.

## Tools

Use the MCP server if it is registered (`claude mcp add conjecture -- conjecture mcp`); otherwise the
CLI, which prints JSON: `conjecture agent <operation> --name value …` (`conjecture agent` lists them).

| Operation | Use it to |
|---|---|
| `survey` | learn the repository: languages, test locations, agent-instruction files, whether Conjecture is set up |
| `project` | read the project file and every source it names, with problems |
| `list_packs` | see the knowledge packs that ship with Conjecture |
| `list_system_types` | the capabilities and the common system types (they overlap; capabilities decide) |
| `search_failure_modes` / `get_failure_mode` | find what applies (`system_type`, `applies_to_system`); read one in full, with the checks that guard it |
| `list_categories` | the project's domains and failure families |
| `list_rules` / `get_rule` | the engineering constitution |
| `propose` | file a proposal (kinds: `project_file`, `failure_mode`, `rule`, `guards`, `verified_by`, `host`) |
| `list_proposals` | see what is already proposed, accepted or rejected — do not propose twice |

## Adopting Conjecture in a repository

1. `survey` the repository. Read the code paths it points to until you can say what the system is:
   its architecture, which agentic system types it resembles (`list_system_types`), and above all
   the **capabilities** it has (true / false for each) — capabilities, not the type, decide which
   failure modes apply — and its boundaries.
2. `list_packs`. Choose the packs whose system type matches what you found.
3. Propose the **project file** (`kind: project_file`, payload `{content: "<yaml>"}`): `project`,
   `system`, `packs`, `profile` (architecture, types, access, capabilities, boundaries), and
   `engineering_context` — the paths of the documents that state how the team builds (agent
   instructions, architecture docs, contribution guides), each with a `kind`.
4. Propose **failure modes** the packs do not cover but the code shows a risk of — each with an id,
   name, a one-sentence definition, domain, family, `requires` (the capabilities it needs), and the
   files it rests on as `evidence`.
5. Propose **links**: `verified_by` from a failure mode or rule to the existing tests that already
   prove it; `guards` from a rule to the failure modes it prevents. Cite each test path.
6. If the repository has its own driver or quality tooling, propose the `host` block (driver,
   extensions, reports). Otherwise leave it out.
7. Tell the person how many proposals you filed and where to review them: the console
   (Context → Proposals) or `conjecture proposals`.
8. Once the person has accepted proposals and asks you to apply them, run
   `conjecture proposals apply <id> --dry-run`, show the diff, then apply without `--dry-run` and
   leave the change for them to review and commit. Never accept a proposal yourself.

## Before you change code

`search_failure_modes` for the area you are about to touch and read the matching modes and rules.
If a change weakens a check that `verified_by` names, say so before making it.

## Rules

- **Never copy the text of a repository's agent-instruction files** (AGENTS.md, CLAUDE.md and the
  like) into a proposal or anywhere outside the repository. Cite their paths; the console reads them
  locally.
- Every proposal carries a `rationale` (why) and `evidence` (the paths it rests on). A proposal with
  no evidence is a guess; do not file it.
- A failure mode is a class of failure, named by what goes wrong — not a single incident and not a
  fix. Incidents and fixes are evidence.
- One proposal per decision, so a person can accept one and reject another.
