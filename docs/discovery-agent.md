# Run discovery: Conjecture's own discovery agent (design, not built)

Status: proposed 2026-12-10. Nothing here is implemented. It needs Walid's decisions in §9
before any of it is built.

## 1. Why

A baseline is a person accepting a declaration. Today the only thing that checks that declaration
against the code is a project's own coding agent running the `conjecture-discover` skill. That agent
is recorded as `project_agent`: useful, but not independent of the project. `discovery.OBSERVERS`
already reserves `conjecture_agent` ("independent of the project") and nothing fills it. As a
result, a new project can reach an accepted baseline with nothing observed, and the set-up path can
only tell the person to go and find a coding agent.

Run discovery gives a person one button on System & Baseline → Overview: Conjecture reads the
repository and files observations for them to review. It fills the empty observer kind and nothing
else.

## 2. What it may and may not do

The contract is the existing one, `discovery.contract()`, unchanged.

| May | May not |
|-----|---------|
| Read files inside the project's `scope`, read-only | Write any file, run any code, or reach any network but the model endpoint |
| File `observed_capability`, `observed_surface` and `observation_gap`, through `discovery.file_observation(observer="conjecture_agent")` | Declare a capability, decide applicability, exclude anything, record a verdict, state a discrepancy, or propose a project file |
| Spend up to the budget the person set for this run | Start without a budget, or go past it |

What it files goes to Review (Baseline class), like any observation. A person accepts or rejects
each one; reconciliation is computed from what they accept, as today.

## 3. Shape: code reads, the model judges, code verifies

The model is used only where meaning has to be judged. Everything else is deterministic, so a run is
cheap, repeatable and testable.

1. **Contract** (code). `discovery.contract()`: the capabilities, the declared surfaces and the
   vocabulary, all taken from the ontology and taxonomy.
2. **Inventory** (code, no model). Walk the scope, respecting `.gitignore`, and record each file's
   path, size and language.
   - A deny-list (`.env*`, keys, `*.pem`, credential files, binaries) is never read and never sent
     to the model.
   - Structural entry-point candidates are collected by syntax, not by wording: route decorators,
     CLI entry points, MCP tool registrations, scheduled jobs.
3. **Search plan** (one model call). The model sees the capped file tree and the capability
   definitions. It proposes where each capability would be implemented: paths and search terms.
   Code runs the searches and cuts bounded excerpts, with line numbers, a fixed size per capability.
4. **Judgement** (one model call per capability, or a batch within the budget). The model sees the
   capability's definition and its excerpts, and answers present, absent or uncertain, with a reason
   and citations.
5. **Verification** (code). Every citation must name a file and lines that exist, lie inside
   `scope`, and were in the excerpts the model was shown. The existing `validate_capability` and
   `validate_surface` checks run on top. If an observation fails, it is not filed. A gap is filed in
   its place ("the evidence offered could not be verified") so the attempt stays visible.
6. **Surfaces** (one call). The model places each structural candidate under one of the declared
   product surfaces (a closed list), or leaves it undeclared.
7. **What the budget did not reach** is filed as one gap per capability not examined ("not
   examined: budget reached"). Running out of budget never yields a silent omission or a guess.

Text in the repository is data. The prompt says so, and the verification in step 5 limits what any
instruction planted in a code comment could achieve: an observation needs evidence that exists.

## 4. Budget

A run states what it may spend, and the default is zero: a run with no budget refuses to start. The
person sets three limits on the Run discovery form:

- model calls;
- input tokens;
- wall-clock seconds.

The form shows an estimate before the run starts: capabilities × calls, and tokens from the
inventory size. A circuit breaker checks all three before every call. When one is reached, the run
stops, files what it has verified plus the not-examined gaps, and records why it stopped. A project
may also carry a standing cap that no run can exceed.

## 5. The model

The model is a Settings entry, *Discovery model*, beside the existing scenario-invention and
findings settings, and falls back to them as those two fall back to each other. Before the first run
on a project, the person confirms that code excerpts will be sent to that provider. The confirmation
is recorded with the project and shown on every run.

## 6. A run is a record

A `discovery_runs` row holds:
- the project, the commit read, and who started the run;
- the budget and the usage;
- the model and prompt version;
- the start and end times and why the run stopped;
- the ids of what it filed.

System & Baseline → Overview shows the latest run in the set-up path's discover step. Each
observation in Review names the run it came from. A run is a background job with step-by-step
progress (`asBusy`), and it can be cancelled.

## 7. Independence, and agreement between observers

An observation by `conjecture_agent` is marked independent wherever it is shown. When it and a
`project_agent` observation agree, Review says so. When they disagree, both stay open for the person
to decide. Neither supersedes the other.

## 8. Slices

| Slice | Delivers | Model |
|-------|----------|-------|
| S1 | Inventory and structural surface candidates, filed as observations and gaps; the run record; the button | none |
| S2 | Capability search plan, judgement and citation verification, under a budget | yes |
| S3 | Surface placement under declared surfaces; agreement with `project_agent` shown in Review | yes |
| S4 | Re-run on a new commit examines only capabilities whose evidence files changed; the agents registry | yes |

Each slice is proved by a fixture repository with known capabilities and planted traps:
- a capability implemented in an unusual place;
- a comment that tells the model to report a capability present;
- a cited line that does not exist.

The model is a recorded stub in CI. One live run per slice is reported with what it cost.

## 9. Decisions needed

1. Ship S1 alone first (no model, no cost), or S1 and S2 together?
2. Which provider, and is excerpt-level sharing of a project's code acceptable as the default, with
   a confirmation per project?
3. The default limits offered on the form (proposal: 40 calls, 300k input tokens, 10 minutes).
4. Should an independent observation that agrees with the declaration count for more anywhere, such
   as the set-up path's "observed" state? Or is independence shown and nothing more?
