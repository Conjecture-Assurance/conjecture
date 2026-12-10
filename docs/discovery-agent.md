# Run discovery: Conjecture's own discovery agent (design, not built)

Status: design agreed 2026-12-10 (Walid's decisions are in §9). S1–S4 built 2026-12-10, proved with a
recorded model stub; no live model run has been made yet (§11).

## 1. Why

A baseline is a person accepting a declaration. Today the only thing that checks the declaration
against the code is the project's own coding agent running the `conjecture-discover` skill. It is
recorded as `project_agent`: useful, but not independent of the project. `discovery.OBSERVERS`
already reserves `conjecture_agent` ("independent of the project"), and nothing fills it. So a new
project can reach an accepted baseline with nothing observed.

Run discovery gives a person one action on System & Baseline → Overview: Conjecture examines the
repository and files observations for them to review.

**The boundary.** Conjecture uses an agent to do assurance work; it does not become an agent
orchestration platform. Discovery reuses the existing claim and reconciliation contract
(`discovery.contract()`, `file_observation`, `reconcile`, Review). It adds no separate knowledge
lifecycle, no measurement mechanism, and no general-purpose agent runtime.

## 2. Two modes, each usable on its own

| Mode | Responsibility | Needs a model |
|------|----------------|---------------|
| **Deterministic** | Extraction, structural validation, matching against declared identifiers, discrepancy detection | No: it works with no key and no provider |
| **Agent-assisted** | Interpretation, semantic matching, discovery beyond structure, independent challenge of the host agent's conclusions | Yes, the project's own provider |

Both ship in the first release. Agent-assisted is optional and is off until a project authorises it
(§5).

## 3. What it may and may not do

| May | May not |
|-----|---------|
| Read files inside the project's permitted directories, read-only | Write any file, run any code, or reach any network but the authorised model endpoint |
| File `observed_capability`, `observed_surface` and `observation_gap` through `discovery.file_observation(observer="conjecture_agent")` | Declare a capability, decide applicability, exclude anything, record a verdict, state a discrepancy, or propose a project file |
| Spend up to the run's hard limits | Start agent-assisted work without authorisation, or exceed a limit |

What it files goes to Review (Baseline class) like any observation. A person accepts or rejects it,
and reconciliation is computed from what they accept, as today.

## 4. Shape: code reads, the model judges, code verifies

1. **Contract** (code). `discovery.contract()` gives the capabilities, the declared surfaces and the
   vocabulary, all taken from the ontology and taxonomy.
2. **Inventory** (deterministic). Walk the permitted directories, respecting `.gitignore` and the
   exclusions. Collect entry-point candidates by syntax, not wording: route decorators, CLI entry
   points, MCP tool registrations, scheduled jobs. Match them against declared surfaces and
   identifiers.
   - A declared element with no structural trace becomes a gap.
   - An entry point that matches nothing declared becomes an undeclared surface.
3. **Search plan** (agent-assisted, one call). The model sees the capped file tree and the
   capability definitions, and proposes where each capability would be implemented. Code runs the
   searches and cuts bounded excerpts with line numbers. Only the context needed for one judgement is
   sent, never the repository.
4. **Judgement** (agent-assisted). For each capability, the model answers present, absent or
   uncertain from its excerpts, giving a reason and citations. It may also challenge an existing
   `project_agent` observation on the same capability.
5. **Verification** (code). Every citation must:
   - name a file and lines that exist;
   - lie inside the permitted directories;
   - come from the excerpts the model was shown.

   `validate_capability` and `validate_surface` then run as today. An observation that fails is not
   filed; a gap is filed in its place, so the attempt stays visible.
6. **Stop when settled.** The run stops once every capability is settled or gapped, whatever budget
   remains. The limits are ceilings, not targets.

Text in the repository is data. Step 5 limits what an instruction planted in a comment can achieve,
because an observation must rest on evidence that exists.

## 5. Provider and code sharing

- **Bring your own provider.** The model interface is provider-neutral and the credentials are the
  project's. The first release supports one provider through the existing OpenAI-compatible client
  (`candidate_author.invent_config.env_llm_complete`, already shared by scenario invention and
  findings). There is no second abstraction.
- **Code-sharing policy, authorised once per project and revocable.** It records:

  | Field | Default |
  |-------|---------|
  | Permitted source directories | the project's `scope` |
  | Excluded files and sensitive information | `.env*`, keys, `*.pem`, credential and secret files, binaries, always; plus the project's own exclusions |
  | May source excerpts leave the local environment | no, until authorised |
  | Authorised provider and model | none, until authorised |
  | Authorised by, and when | recorded |

  Revoking the policy stops agent-assisted runs immediately; deterministic runs continue. Every run
  records the policy it ran under.

## 6. Limits

The limits are hard, configurable on each run, and the defaults are a starting point to refine after
representative projects:

| Limit | Default |
|-------|---------|
| Model calls | 20 |
| Input tokens | 150,000 |
| Wall-clock time | 10 minutes |

A circuit breaker checks all three before every call. When one is reached, the run returns what it
has verified and files one gap per capability not assessed ("not assessed: limit reached"). It never
omits anything silently and never guesses. The deterministic mode is bounded by time only.

## 7. Independence is a standing, not a weight

Independence is an assurance property. It is recorded as provenance and never becomes a score
multiplier. An independent observation is not presumed more correct than a host observation.

| Standing | Meaning | Computed from |
|----------|---------|---------------|
| Self-reported | The host describes its own system | the declaration, or an accepted `project_agent` observation |
| Independently observed | An independent party examined the system | an accepted `conjecture_agent` (or named `person`) observation |
| Corroborated | Independent observations agree | accepted observations from independent observers that agree |
| Disputed | Observations conflict | accepted observations that disagree; both stay open for a person |
| Independently verified | Independent verification established evidence | evidence from a check that meets the policy's independence requirement, not an observation |

Corroboration is not verification: two agents reading the same AGENTS.md can agree on what it says
without establishing that the system complies with it. Code computes the standing in `reconcile`
from the observers on record. Independence matters only where a policy asks for it: the campaign
policy's existing `independent_evidence` requirement makes self-reported evidence ineligible for the
obligations it covers. That is an eligibility condition, not a bonus.

## 8. A run is a record

A `discovery_runs` row holds:

- the project, the commit read and who started the run;
- the mode;
- the code-sharing policy in force;
- the limits and the usage;
- the model and the prompt version;
- start and end times, and why the run stopped (settled, a limit, cancelled, an error);
- the ids of what it filed.

The set-up path's discover step shows the latest run. Each observation in Review names its run. A
run is a background job with step-by-step progress, and it can be cancelled.

## 9. Decisions (Walid, 2026-12-10)

1. Release deterministic discovery and optional model-backed judgement together; the deterministic
   mode must stay usable without a model.
2. The model interface is provider-neutral, with bring-your-own credentials, and one provider first.
   Code sharing is authorised explicitly per project, with source boundaries, exclusions and
   revocable permission, and only the necessary context is sent.
3. The defaults are 20 model calls, 150k input tokens and 10 minutes. These are hard limits, not
   targets. A run returns partial findings and names what it did not assess.
4. Independence is an assurance property, not a weighting. The record distinguishes self-reported,
   independently observed, corroborated, independently verified and disputed. Independence decides
   eligibility only where a policy requires it.

## 10. Build order

| Slice | Delivers |
|-------|----------|
| S1 | Deterministic mode end to end: inventory, structural matching, observations and gaps filed as `conjecture_agent`, the run record, Run discovery on the set-up path |
| S2 | Code-sharing policy (Settings, per project, revocable), the hard limits and the circuit breaker |
| S3 | Agent-assisted judgement: search plan, excerpts, verification, gaps for what is not assessed |
| S4 | Standings in `reconcile` and Review (self-reported … disputed) |

All four ship as one release (decision 1); the slices are the order of work and of commits. Each
is proved with a fixture repository that has known capabilities and planted traps:
- a capability in an unusual place;
- a comment instructing the model;
- a citation of a line that does not exist;
- a secret file that must never be read.

In CI the model is a recorded stub. One live run is reported with what it cost.

## 11. As built (2026-12-10)

| Piece | Where |
|-------|-------|
| The agent: modes, policy, inventory, entry points, limits, runs | `discovery_agent.py` |
| Model endpoint per agent (Settings, then environment variables; the key is never stored) | `model_endpoints.py` |
| Conjecture's own agents and the skills, as Settings lists them | `conjecture_agents.py` |
| Standings in reconciliation | `discovery.standing`, `reconcile` |
| Run records and policies | tables `discovery_runs`, `discovery_policies` (migration `c0015`) |
| API | `GET /api/discovery/agent`, `GET /api/conjecture-agents`, `POST /api/discovery/run`, `/cancel`, `/policy`, `POST /api/model-endpoints` |
| Console | Settings → Agent access → Conjecture agents (agents, endpoint, policy, run, skills); the set-up path's discover step; standing chips on Capabilities; observer badge in Review |
| Proof | `tests/test_discovery_agent.py` (fixture repository with the four planted traps, stub model); browser test `test_conjecture_agents_are_listed_and_discovery_runs_from_the_console` |

Choices made while building, open to review:
- A capability with nothing in the permitted code to read is not sent to the model; it is filed as a
  gap ("could not be judged"). A citation needs an excerpt, so a judgement without one cannot be verified.
- Judgements are batched four capabilities a call; a batch grows only when the calls left could not
  otherwise cover them. One call is kept for placing entry points.
- A run still marked running long after its time limit (the console restarted mid-run) reads as
  abandoned, so it never blocks a new run.
- Deterministic mode does not judge capabilities; its summary says so.

Not done:
- The console has no roles: any signed-in user can authorise or revoke a policy and set the endpoint.
  Restricting that to the owner needs a role, which the console does not have yet.
- The findings author and the scenario inventor still read their own environment variables; Settings
  shows them read-only. Moving them onto `model_endpoints` is the next step.
- `independently_verified` is defined but not computed: an evidence record does not say who produced it.
- No live run against a real model has been made, so no cost figure exists yet.

