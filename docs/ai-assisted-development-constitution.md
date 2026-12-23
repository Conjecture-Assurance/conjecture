# An engineering constitution that holds: assuring AI-assisted development (specification, draft)

**Status:** draft for the maintainer's decision (2026-12-22). Nothing in it is built yet.
Revised 2026-12-23: C3 gains the enforcement ladder; C10–C12 and slices A7–A8 come from the first
adopter's own SDLC specification, so its requests to Conjecture live in one list.
**Source:** a description of the work of enabling AI-assisted development across an enterprise:
reusable agent skills, repository rules, context templates and prompt libraries; configuring AI
tools in the editor (GitHub Copilot, Cursor, Windsurf, Antigravity, Claude Code); connecting agents to
enterprise APIs, databases and MCP services; automated testing, validation and self-correction of
AI-generated code; quality controls in the pipeline; playbooks; and evaluating new tools.

## 0. How this was read

The source describes a person's job. Each responsibility was read as a question: **for this work to
be trusted, what must be true, and what would show it?**

Read that way, most of the job is one thing: a team writing down **how it builds with agents** (rules,
skills, instruction files, prompts, working rules for several agents) and keeping its agents to it.
That is an engineering constitution for the software development life cycle. The open question is
not whether a team can write one (tools exist for that), but whether it **holds**: whether each rule
is followed, whether anything would notice if it were not, and whether the rules are the right ones.
That is assurance, and it is what Conjecture adds.

The same reading produced [agentic-security-assurance.md](./agentic-security-assurance.md).

## 1. What the authoring tools do

Read from their own documentation on 2026-12-22 (the OpenSpec README; the Spec Kit README and its
`spec-driven.md`).

| | OpenSpec | Spec Kit |
|---|---|---|
| **For** | "Spec-driven development (SDD) for AI coding assistants" | A toolkit for spec-driven development |
| **Writes** | `openspec/specs/` (current specs) and, per change, `openspec/changes/<name>/` with `proposal.md`, `specs/`, `design.md`, `tasks.md`; finished changes are archived and their specs merged | A constitution in `.specify/memory/constitution.md`; per feature `spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/`, `tasks.md` |
| **Flow** | propose → apply → archive (and a `verify-change` skill, not described in the README) | constitution → specify → plan → tasks → implement → converge |
| **Checks** | None described for a user's repository beyond `verify-change` | The plan checks the constitution's articles before implementation; `analyze` lets "project-defined articles participate in compliance checks"; implement and converge repeat until converge reports "Converged". No CI step is described |
| **Agents** | "30+ AI assistants via skills" | Supported coding agents (Copilot in its example) |

Both help a team **write** intent and rules so agents follow them, and check inside the agent's own
loop, before or while the code is written.

## 2. What Conjecture adds

| The authoring tools | Conjecture |
|---|---|
| A rule is written | A rule has a check that can fail, and an enforcement level (required, recommended, advisory → block, warn, inform). A rule with no check is reported as **stated, not enforced** |
| Checked inside the agent's loop, when the agent runs the step | Checked **outside the agent**: in CI and in hooks it cannot skip, on what was actually committed |
| Written up front | **Grown from evidence**: a rule is proposed when the same symptom has been fixed twice or a failure mode recurs, citing the incidents; a rule nothing enforces or nothing has needed is proposed for removal |
| The text is the rule | The constitution's **health** is measured: size against a budget, contradictions between tools' instruction files, incident history inside rules, duplicates |
| Followed or not, unknown | **Violations are found** in history and at the gate, each citing the commit and the rule |

Conjecture reads the authoring tools' files as inputs and does not replace them: Spec Kit's
constitution articles and the instruction files of every coding tool become candidate rules of one
constitution; OpenSpec's specs are declared behaviour that alignment compares with the code.

## 3. What exists

| Piece | What it gives |
|---|---|
| **Constitution** and **constitution rule** (ontology) | The project's versioned rules, each with a section, an enforcement level and the checks that enforce it; a gate holds the system to them |
| **Engineering context** | The documents a team writes (agent instructions, practices, governance), read and cited, never copied |
| Skills | `conjecture-engineering-context` (read and apply the discipline), `conjecture-check-before-change` (the rules and failure modes guarding an area before it is edited), `conjecture-adopt` |
| The **ai_assisted_engineering** pack | Nineteen anti-patterns of building with coding agents: instruction inflation, verification theater, exception accretion, review fatigue, local correctness with global incoherence, … |
| Process measures | Fix loops and repeated symptoms, read from commit history |
| [Agent-aware repository principles](./agent-aware-repositories.md) | What an agent can do with a repository, and what it is permitted to do |

## 4. Lessons this specification rests on

From the first organisation that built a product with several coding agents in one repository; each
is evidence a rule should have come from, or a rule that existed and was not held.

| What happened | Requirement |
|---|---|
| The repository's instruction file grew one rule per incident until agents stopped reading it attentively; one runtime prompt reached about 23,700 tokens | C6 |
| 622 of about 2,800 test files checked only source text: each fix was "proved" by a test that passed whatever the behaviour | C5 |
| A write was proved by a test that mocked the store; the real store refused it on the first live run | C5 |
| Two agents in one working tree: one's uncommitted edit blocked the other's push for an hour; a regression count measured one agent's change plus the other's half-written work | C7 |
| A prompt edited in the repository was not published, so the runtime served an older body, and nothing said so | C4 |
| The same doctrine was fixed four times in one session, each time at one more gate | C1 |
| Of seventeen rules with a check file, three ran on every push; the rest were "enforced" only in the sense that a check existed | C3 |
| A fix verified on a developer's machine and one verified on the shared environment were recorded the same way, so a close could not say which it rested on | C10 |
| A full assurance campaign for each consequential change was too much administration, so routine changes got none | C11 |
| The agent making a change also decided how risky it was, and so how much proof it owed | C12 |

## 5. Requirements

| # | Requirement | Exists | Gap |
|---|---|---|---|
| **C1** | **Draft the constitution from the repository's own evidence**: repeated symptoms, fix loops, recurring failure modes and existing instruction files; each proposed rule cites its evidence, and a person accepts it | Process measures; failure modes; proposals | No proposal of rules from evidence |
| **C2** | **One constitution across tools**: the instruction files of every coding tool (`AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md`, `.cursor/rules`, `.windsurfrules`), Spec Kit's constitution and OpenSpec's specs mapped to one set of rules; contradictions and duplicates reported | Engineering context (read and cite) | No reader for these files; no contradiction report |
| **C3** | **Every rule has a check that can fail**, and an enforcement level; its status separates the steps of the ladder: *documented* (written, no check), *measured* (read from history, blocks nothing), *checked* (a check exists), *gated* (the check blocks a merge on every change), *evidenced* (a gated result is recorded against the revision) | Constitution rules carry checks and levels | No report of rules stated but not enforced; no check that a check can fail; "checked" and "gated" are not told apart |
| **C4** | **Enforced outside the agent**: the gate runs in CI and in hooks on what was committed; an artifact changed in the repository is shown to have reached what runs | check-before-change (an agent may skip it); the gate | No CI step or hook shipped; no "edited but not deployed" check |
| **C5** | **AI-generated changes are verified, not claimed**: a changed behaviour has a test that fails without it; a test that only checks source text, or mocks the boundary it claims to prove, is reported; a self-correction loop has a limit | Verification theater (anti-pattern); evidence before completion | No detector for these; no loop limit |
| **C6** | **The constitution stays healthy**: size against a budget, incident history inside rules, duplicates, rules nothing has needed, proposed for change or removal | Instruction inflation (anti-pattern) | Nothing measures it |
| **C7** | **Several agents can work in one repository**: who holds which files, order where meaning chains, a clean baseline, no commit mixing two agents' work | Delegation without continuity, supervision inversion (anti-patterns) | Not assessed; mixed commits not detected |
| **C8** | **Agents reach enterprise systems under stated authority**: which MCP services, APIs and databases, read or write, scope and owner, as rules the gate holds | Governance posture (agent-aware model); MCP read and write classes | No inventory; a write without a stated scope is not a finding |
| **C9** | **The constitution's effect is shown**: whether a rule reduced the symptom it was written for; coding tools and models compared on the repository's own past fixes, with cost | Fix loops and repeated symptoms | Not reported per rule, tool or model; no bench |
| **C10** | **Evidence carries the environment it was produced in** (a developer's machine, a shared test environment, production), and a rule or a release gate can require a particular one | Evidence is bound to the revision (release gate) | The environment is not recorded; "verified locally" and "verified on the shared environment" cannot be told apart |
| **C11** | **Assurance profiles per kind of change**: a reusable set of checks, evidence and rigor that a routine change takes without a campaign; campaigns stay for programmes | Campaign rigor (strict, standard, routine) | Rigor is chosen per campaign, not per kind of change; no profile |
| **C12** | **A change's risk is read from its diff**, not from the agent that made it: changed paths → the surfaces they touch → the rules and failure modes guarding them → the profile the change owes | check-before-change (the guarding rules for an area) | Nothing classifies a diff; the tier floor is the agent's own judgement |

## 6. Slices

| Slice | What | Closes |
|---|---|---|
| **A1** | Read every tool's instruction files, Spec Kit's constitution and OpenSpec's specs into candidate rules of one constitution; report contradictions and duplicates | C2 |
| **A2** | The gate as a CI step and a hook: stated-not-enforced rules, a check that cannot fail, text-only tests, mocked boundaries, edited-not-deployed artifacts, mixed commits | C3, C4, C5, C7 |
| **A3** | Propose rules from evidence, each citing its incidents, for a person to accept | C1 |
| **A4** | Constitution health and pruning proposals | C6 |
| **A5** | Tool access as rules: the inventory of MCP services, APIs and databases agents reach, with scope | C8 |
| **A6** | Effect per rule; a bench of the repository's own fixed defects for tools and models | C9 |
| **A7** | The environment on evidence, required by a rule or a release gate; assurance profiles per kind of change | C10, C11 |
| **A8** | Classify a diff into the rules and failure modes guarding it and the profile it owes | C12 |

Conjecture configures no editor and recommends no vendor.

## 7. Decisions for the maintainer

1. Accept the enforced engineering constitution for AI-assisted development as a capability of
   Conjecture, alongside the authoring tools rather than in place of them.
2. The first slice (proposed: A2, the gate, where most of the lessons above would have been caught,
   including the checked-versus-gated status of C3; then A1). The first adopting organisation keeps
   interim approximations of C3's status, C10, C11 and C12 until these slices land, and retires each
   when its slice ships.
3. Whether the checks live in the ai_assisted_engineering pack or in a new pack.
