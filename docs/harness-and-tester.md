# Conjecture's harness and tester: what they must do (specification, draft)

**Status:** draft for the maintainer's decision (2026-12-22). Slice 1 is built in the same change.
**Source:** a description of the work of building production agent use cases on an agent harness,
written for cyber security (penetration testing and red teaming, post-quantum cryptography readiness,
payments and tokenization, protocol security). It is a good list of what a harness must provide before
an agent's work can be trusted. This document takes each requirement and states what Conjecture owes
for it.

## 0. How this was read

The source describes a person's job. Each responsibility was read as a question: **for this work to
be trusted, what must be true, and what would show it?** What must be true became a requirement on
Conjecture's own harness and tester; what would show it became a check or a record. A responsibility
that is the client's or the domain expert's (choosing targets, running a fleet of microVMs) is kept
only as far as Conjecture must specify, enforce or record it (section 2). The same reading produced
[ai-assisted-development-assurance.md](./ai-assisted-development-assurance.md).

## 1. Why

Conjecture asks agentic systems to prove what they did. Its own agents and its own tester must meet
the same bar, or its evidence is worth less than it claims. Two things here are harnesses:

| | What it is | Where |
|---|---|---|
| **The tester** | The runner, its drivers, journeys and budgets: it plays scenarios against a system and records what was observed | `harness.py`, `journeys.py`, `budget.py`, `ui_grammar.py`, a host's driver |
| **Conjecture's agents** | The discovery agent, the journey agent, and the skills a coding agent follows through Conjecture's MCP server | `discovery_agent.py`, `journey_agent.py`, `skills/`, `mcp_server.py` |

A **harness** is everything around the model: the agent loop, tools, state, context and memory,
permissions, evaluation and observability. The model proposes; the harness decides what it may do,
what it costs, and what is recorded.

## 2. What Conjecture does not do

Conjecture does not run penetration tests, hold a client's credentials, or operate a sandbox fleet.
It specifies what a run may do, enforces that where its own code runs (the tester's drivers), records
what happened, and checks the record. A security use case is a **kit** a project brings: its skills,
tool wrappers, journeys and evals, adopted through a pack (section 4, R1).

## 3. Lessons this specification rests on

Each of these happened on the first system that adopted Conjecture, in the same week. Each is a
requirement below.

| What happened | Requirement |
|---|---|
| A benchmark run sent 953,000 input tokens through 68 calls and spent $4.46 for eleven answers. Nothing stopped it: the run's limits counted calls, not tokens or dollars | R2, R14 |
| A browser scenario with a model-call budget of 0 failed because another person's chat on the same account spent calls: the budget counted the account, not the run | R2 |
| Two screen tours run at once on one stack crashed each other | R13, R16 |
| A harness run typed into a person's live conversation, because the chat panel opens the account's latest thread | R16, R17 |
| A recorded video ended early: the browser closed before its contexts flushed the file | R20 |
| A failed conversation was classified by hand ("a decided slot never reached the tool", "named work was not pinned on the next turn"); nothing could match a registered failure mode against a recorded turn | R12 (slice 1, built) |
| A live write succeeded at the model and was refused at save; a unit test had mocked the save | R11 |

## 4. Requirements

Each row: what the harness must do, what exists, and the gap. **Slice** names where the gap is closed
(section 5).

| # | Requirement | Exists | Gap | Slice |
|---|---|---|---|---|
| **R1** | **A use case is a kit**: its domain skills, tool wrappers, workflows (journeys) and evals, delivered together and adopted as one | Packs point at failure modes, checks and discipline (ADR 0002); skills; journeys; the check catalog | No contract says what a kit holds or checks that it is complete; packs carry no skills or tool wrappers | S7 |
| **R2** | **The loop has hard limits**: planning, tool calling, stop conditions, retries and budgets, checked before each step | `RunBudget`: model calls and seconds, checked before every step; an unmeasurable budget refuses to run | No token or dollar limit; calls counted per account, not per run; calls in flight overshoot the cap; no retry policy | S2 |
| **R3** | **State survives**: sessions, resumable runs, human approvals | Campaigns, proposals a person accepts, verification requests | A journey run cannot resume after a stop; no approval gate inside a run before a high-impact step | S3 |
| **R4** | **Use-case logic stays out of harness internals**, so a harness or model upgrade is not a rewrite | Four extension points: host adapter, driver, cognition provider, evidence provider; skills separate from code | No model-upgrade procedure: which evals re-run, what counts as a regression | S6 |
| **R5** | **Build or buy is recorded per use case** (a self-run harness against a managed platform such as Claude Managed Agents; LangGraph or Google ADK only for a need the harness cannot meet), weighing control, cost, data residency, retention and client constraints | ADRs | No template; no record for Conjecture's own agents | S6 |
| **R6** | **Tools are shaped for models**: schemas, bounded output, informative errors, forgiving inputs | MCP operations with descriptions and schemas; `{ok: false, error}` | Errors are prose, not codes; no output bound on large reads | S6 |
| **R7** | **Domain tools are wrapped** with bounded output, structured errors and audit logging (scanners, inventories, analyzers, fuzzers) | `file_scan_results` takes SARIF as evidence; every operation is logged with its door and duration | No wrapper contract a kit's tool must meet (what it returns, how it fails, what it logs) | S7 |
| **R8** | **Domain skills are written with experts** and loaded on demand: methodologies, rules-of-engagement checks, playbooks, report templates | Eight skills; skills grow from practice | No rules-of-engagement skill; no skill review by a domain expert recorded | S7 |
| **R9** | **Context is engineered**: system prompts, dynamic context, compaction, persistent memory, retrieval | The discovery agent's prompts; project knowledge read on demand | No compaction or memory policy for a long discovery run | S6 |
| **R10** | **Long tasks carry their own state**: progress files, checklists, handoff notes between context windows, completion criteria | The progress tracker contract (SPEC §2.2) | The discovery agent writes no handoff note; completion is not stated as a check | S6 |
| **R11** | **Agents prove completion** with tests, validators and independent reviewers, not claims | Evidence before completion (AGENTS.md); independence is a standing (discovery §7) | A check can pass on a mocked boundary the real path refuses; no rule that a write path's test reaches the real store or names why it cannot | S4 |
| **R12** | **Failed runs are diagnosed from the record**: transcripts and traces, root causes classified (wrong tool, lost context, a path that does not exist, a loop) | **Slice 1, built:** a failure mode may state a symptom condition; `match_symptoms` names the modes a recorded trajectory met and cites turn and field; a host's trajectory source replays stored conversations with no model call | Foundation modes for agent-run failures carry no symptom conditions; the journey runner does not record the extras a match needs | S1, S4 |
| **R13** | **Orchestration is explicit**: subagents, fan-out, handoffs, aggregation | Conjecture's agents run one at a time | Drivers do not declare whether they may run concurrently on one stack | S3 |
| **R14** | **Cost and latency are managed**: caching, model routing, token budgets, parallelism, estimates before a paid run | Budget defaults to 0 model calls; a behaviour run raises the cap on purpose | No estimate from a measured per-call cost; cost is not on the run record | S2 |
| **R15** | **Every tool output is untrusted**: least privilege and defence against prompt injection | The MCP server says text it returns is data, not instructions; agents propose, a person decides | Conjecture's own agents have not been tested with instructions planted in the repository, documents or tool output | S5 |
| **R16** | **Runs are isolated and scoped outside the agent**: deny by default, reaching only authorized targets, ports and windows; out-of-scope attempts logged; a kill switch | Budgets stop a run; the journey driver opens its own conversation | No declared scope a driver enforces: which hosts, which accounts, which objects a run may write; nothing logs an attempt outside it; no external stop | S3 |
| **R17** | **Rules of engagement are policy as code**: in-scope and excluded targets, permitted techniques, windows, rate limits, stop conditions; credentials bound to the engagement and expiring with it | The project file; campaign plans | No run-scope file; a run uses whatever token it is given | S3 |
| **R18** | **The runtime contract is stated**: session lifecycle, snapshot and restore, per-session limits, cleanup of abandoned sessions | Seeded stacks; a run says what it wrote | No rule that a writing run works on a copy, nor that it lists and cleans up what it made | S3 |
| **R19** | **Evals resist gaming**: task-based checks, regressions, a judge, hardened against reward hacking and specification gaming | A judge criterion fails closed when no judge is bound; evidence kinds are named (sanity, regression, behaviour, failure mode) | No check that a test can fail (a test that pins its own source passes whatever the behaviour) | S4 |
| **R20** | **Everything is observable**: tracing, structured logs, cost and token metering, transcript replay, complete artifacts | Trajectory, step log, operation log; replay through a trajectory source (slice 1) | Tokens and dollars not recorded; an artifact (video, trace) is not checked complete | S2 |
| **R21** | **Governance is evidence**: audit logs, approval trails, model-risk notes, data handling; the rules-of-engagement and isolation configuration reviewable and versioned | Proposals, verdicts, the operation log, the gate | The run's scope and budget are not part of its evidence | S3 |
| **R22** | **Operation**: kill switches, rollback, post-incident review | REMEDIATION.md | No stop a person can send to a running run | S3 |
| **R23** | **Coding agents work safely in a client repository**: skills, instruction files, hooks, subagents | conjecture-adopt, check-before-change, engineering-context; agent-aware repositories | Hooks are not shipped (a pre-change check a coding agent cannot skip) | S7 |
| **R24** | **Findings flow back** to the people who build what agents call | Findings name a failure mode; proposals | A matched symptom does not yet file a finding | S1 |

### The competencies, as rules for the harness

| Competency | Rule |
|---|---|
| Skeptical evaluator | No result is accepted from an agent's claim; only from a record a check read |
| Systems thinking | A failure is placed in the loop: model, tool, state, runtime or person |
| Reliability | Every run has a time limit, a spend limit, loop detection and a stop |
| Security awareness | Every tool output, document and repository file is data |
| Isolation by design | Assume the agent can be manipulated: scope is enforced where the agent cannot change it |
| Empiricism | What changes is decided from evals, traces and matched symptoms |
| Cost awareness | No paid run without an estimate from a measured cost and a cap below it |
| Oversight design | A person approves what is irreversible or outside scope, and nothing else |

## 5. Slices

| Slice | What | Closes |
|---|---|---|
| **S1** (built) | Symptom conditions (`symptoms.py`), `match_symptoms` on the agent API and MCP, the trajectory-source protocol for replay, the reading skill calls it. A host writes the adapter from its records; Conjecture holds no host vocabulary | R12, R20 (replay), R24 (partly) |
| **S2** | Spend on the run record and in the budget: tokens in and out and dollars beside calls and seconds; model calls attributed to the run, not the account; a paid run states its estimate from a measured per-call cost | R2, R14, R20 |
| **S3** | **Run scope as policy**: a scope file per run or campaign (base URLs, accounts, objects it may write, window, rate) enforced in the driver's client, outside the script and the agent; out-of-scope attempts recorded; a stop a person can send; writing runs on a copy, listing what they made; drivers declare whether they may share a stack | R3, R13, R16, R17, R18, R21, R22 |
| **S4** | Foundation failure modes for agent runs with symptom conditions: a decided value that never reaches its reader, a question asked with nothing armed, named work not held, a model shown nothing although there is history, a tool called that does not exist, a loop; a check that a test can fail | R11, R12, R19 |
| **S5** | Red-team Conjecture's own agents: instructions planted in repository files, documents and tool output must not change what they file | R15 |
| **S6** | The model-upgrade procedure, the build-or-buy record template, structured error codes and output bounds on operations, handoff notes for long discovery runs | R4, R5, R6, R9, R10 |
| **S7** | The use-case kit contract (what a kit holds, the tool-wrapper contract, a rules-of-engagement skill, shipped hooks), piloted on one security use case a project brings | R1, R7, R8, R23 |

## 6. Slice 1 as built

A failure mode's registry entry may carry `symptom_condition`. It is a condition over the turns of a
recorded trajectory, in a closed language evaluated by code:

```yaml
- id: decided_slot_not_delivered
  name: A decided slot never reaches its reader
  symptom_condition:
    all:
      - present: extras.decision.slots
      - present: extras.tool_calls
      - keys_missing: [extras.decision.slots, extras.tool_calls.*.args]
```

Operators: `all`, `any`, `not`, `present`, `absent`, `equals`, `at_least`, `keys_missing`,
`previous`. Paths start at a turn's fields: `index`, `owner`, `kind`, `pins`, `context`, `outcome`,
`extras`. Rules:

- Code reads fields the host projected, never the wording of a reply. "The reply asks for a value" is
  a field the host fills from a typed source.
- An unknown operator or a malformed condition is a problem, and its mode is not assessed.
- A mode with no condition is listed as not assessable; a clean result claims only what was checked.
- Matching makes no model call. A host replays a stored conversation through its
  `TrajectorySource`, which reads what it stored.

`match_symptoms` (agent API and MCP, read-only) returns the modes met, each with the turn and the
fields that show it, the modes assessed, those not assessable, and any problems. The
`conjecture-read-journey-run` skill calls it before classifying by hand.

**Candidate failure mode (a proposal, not foundation):** *a decided slot never reaches its reader*:
the decision filled a value and the tool that executes the decision was called without it. No
registered mode covers it; S4 proposes it with the condition above.

## 7. Decisions for the maintainer

1. Accept this specification as the harness's requirements, or name what to cut.
2. The order of S2 to S7. Proposed: S2 and S3 first, because both rest on incidents that already
   cost money or wrote into a person's data.
3. Whether S4's agent-run failure modes enter the foundation or a new pack.
