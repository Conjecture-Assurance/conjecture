# Assuring AI-assisted development: what Conjecture owes an organisation adopting coding agents (specification, draft)

**Status:** draft for the maintainer's decision (2026-12-22). Nothing in it is built yet.
**Source:** a description of the work of enabling AI-assisted development across an enterprise: reusable
agent skills, repository rules, context templates and prompt libraries; configuring the AI tools in
the editor (GitHub Copilot, Cursor, Windsurf, Antigravity, Claude Code); connecting agents to
enterprise APIs, databases and MCP services; automated testing, validation and self-correction of
AI-generated code; quality controls in the pipeline; playbooks; and evaluating new tools.

## 1. How this was read

The source describes a person's job. Conjecture is not that person and does not replace the tools the
job configures. Each responsibility was read as a question: **for this work to be trusted, what must
be true, and what would show it?** What must be true is a requirement; what would show it is a check
Conjecture can run or a record it can keep. A responsibility Conjecture cannot help prove (choosing an
editor theme, writing a tutorial) is left out. The result is a capability: Conjecture assesses and
verifies an organisation's AI-assisted development the way it assesses an agentic product.

The same reading produced [harness-and-tester.md](./harness-and-tester.md) from a description of
building cyber security use cases on an agent harness.

## 2. What exists

| Piece | What it gives |
|---|---|
| [Agent-aware repository principles](./agent-aware-repositories.md) | A reference model: capability maturity (readable, operable, integrable) and governance posture (read-only to delegated change authority) |
| The **ai_assisted_engineering** pack | Nineteen anti-patterns of building with coding agents: instruction inflation, verification theater, exception accretion, review fatigue, recency obedience, local correctness with global incoherence, … |
| Skills | `conjecture-adopt`, `conjecture-engineering-context` (read and apply a repository's discipline), `conjecture-check-before-change` (the failure modes and rules guarding an area before it is edited) |
| Process measures | Fix loops and repeated symptoms, read from commit history |
| The MCP server | An agent reaches Conjecture's knowledge and files proposals through it |

## 3. Lessons this specification rests on

From the first organisation that built a product with several coding agents in one repository:

| What happened | Requirement |
|---|---|
| The repository's instruction file grew past what an agent reads attentively; one runtime prompt reached about 23,700 tokens, one rule per incident with incident history inside it | E2 |
| 622 of about 2,800 test files pinned source text and never ran product code: each "fix" was proved by a test that passed whatever the behaviour | E4 |
| A write was proved by a unit test that mocked the store; the real store refused it on the first live run | E4 |
| Two agents in one working tree: an uncommitted edit of one blocked the other's push for an hour; a regression count measured one agent's change plus the other's half-written work | E6 |
| A prompt edited in the repository was never published, so the runtime served an older body for days, and nothing said so | E5 |
| Findings older than a session were acted on after they had stopped being true | E2, E4 |

## 4. Requirements

| # | Requirement | Exists | Gap | Slice |
|---|---|---|---|---|
| **E1** | **One library of reusable skills, rules, context templates and prompts**, aligned with the organisation's architecture, each with an owner, a version and the check that shows it works | Skills with versions; packs; the prompt seed | No registry of an organisation's own skills and rules with owners and checks; no rule that a skill ships with an eval | A4 |
| **E2** | **Repository instructions are healthy**: one source of truth across tools (`AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md`, `.cursor/rules`, `.windsurfrules`), no contradictions, a size an agent can read, requirements rather than incident history | The instruction-inflation anti-pattern; engineering-context skill | Nothing reads the instruction files of each tool, compares them or measures them | A1, A2 |
| **E3** | **Agents reach enterprise systems under governed authority**: which APIs, databases and MCP services, read or write, for whom, and where it is recorded | Governance posture in the agent-aware model; the MCP server's read/write classes | No inventory of the tools an organisation's coding agents can reach and with what authority; no check that a write tool names its scope | A5 |
| **E4** | **AI-generated code is verified, not claimed**: a change's test fails without the change and reaches the real boundary or says why it cannot; self-correction loops are bounded | Verification theater as an anti-pattern; evidence-before-completion | No check that a test can fail; no detector for tests that pin their own text or mock the boundary they claim to prove; no limit on a self-correction loop | A3 |
| **E5** | **Quality controls sit in the pipeline**: the checks above run in CI and in hooks an agent cannot skip, and an artifact changed in the repository is proved to have reached what runs | check-before-change (an agent may skip it) | No CI step or hook shipped; no "edited but not deployed" check | A3 |
| **E6** | **Several agents can work in one repository**: who holds which files, order where meaning chains, a clean measurement baseline, no sweeping another agent's work into a commit | Delegation without continuity, supervision inversion as anti-patterns | No assessment of a repository's multi-agent rules; no detection of a commit that mixes two agents' work | A6 |
| **E7** | **Playbooks and templates are kept true**: documentation agents follow is checked against the code it describes | Alignment between declared and observed (discovery) | Playbooks are not in alignment's scope | A2 |
| **E8** | **New tools and models are evaluated on the organisation's own work**, not on vendor benchmarks: a coding agent or model is tried on the repository's past fixes, with cost | Process measures over history | No bench built from a repository's own fixed defects | A7 |
| **E9** | **Productivity claims rest on evidence**: rework, fix loops and repeated symptoms per change, not lines produced | Fix loops and repeated symptoms | Not reported per agent or per tool | A7 |

## 5. Slices

| Slice | What | Closes |
|---|---|---|
| **A1** | Read every coding tool's instruction files in a repository, map them to one source, and report contradictions and duplicates | E2 |
| **A2** | Instruction health: size against a stated budget, rules that carry incident history, rules no check enforces; playbooks checked against the code they describe | E2, E7 |
| **A3** | A verification gate for AI-generated changes, as a CI step and a hook: a changed behaviour has a test that fails without it (run against the parent commit); tests that only pin source text, or mock the boundary they claim, are reported; a self-correction loop has a stated limit | E4, E5 |
| **A4** | A registry of the organisation's own skills, rules, templates and prompts, each with an owner, a version and its check; a skill without an eval is reported | E1 |
| **A5** | An inventory of the tools coding agents can reach (MCP servers, APIs, databases) with read or write, scope and owner; a write without a stated scope is a finding | E3 |
| **A6** | Multi-agent working rules assessed (hot files and holders, ordering, baselines in isolated trees); a commit mixing two agents' work detected from history | E6 |
| **A7** | A bench from the repository's own fixed defects: replay the parent commit, give a coding agent the report, run the fix's test; record outcome, rework and cost per tool and model | E8, E9 |

Conjecture configures no editor and recommends no vendor. It reads what a repository declares,
measures it against the agent-aware model and the ai_assisted_engineering pack, and verifies the
changes agents make.

## 6. Decisions for the maintainer

1. Accept this as a capability of Conjecture (assurance of AI-assisted development), beside the
   assurance of agentic products, or keep it out of scope.
2. Which slice first. Proposed: A3, because a verification gate is where most of the lessons above
   would have been caught, then A1 and A2.
3. Whether A1 to A7 live in the ai_assisted_engineering pack (checks pointing at its anti-patterns)
   or in a new pack.
