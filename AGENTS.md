# AGENTS.md — working on Conjecture

**Audience:** coding agents (and humans) working on Conjecture, adopting it in a repository, or
authoring behavioural checks with its runner.

**What Conjecture is:** Agentic Engineering Assurance, an open-source engineering assurance
platform for AI agents and agentic systems. It establishes justified confidence in their
architecture, behaviour and operation across Cognition, Knowledge, Operations and Governance, by
keeping one argument connected: principle → risk → failure mode → verification requirement → check →
evidence → release gate → gate decision. Agents propose; decisions follow the governance in force,
which in this repository, and in Conjecture's records today, means a person decides.

| Where meaning lives | |
|---|---|
| The platform's vocabulary | [docs/ontology.md](docs/ontology.md), generated from the ontology registry (`conjecture ontology check`) |
| The first and most mature system type: conversational systems (CAQ) | [docs/conversational-systems.md](docs/conversational-systems.md) |
| Behavioural verification: a technique, not a lens. Its **runner** is code, the platform's first-party evidence provider: it plays multi-turn scripts against a system and writes the evidence the gate reads | Its specification: [docs/SPEC.md](docs/SPEC.md) (**CBV-SPEC**), normative for the runner's contracts only. Agents author scripts with the [script-author prompt seed](prompts/conjecture_script_author.seed.md), which is not yet a skill |
| Who decides, and how a change reaches `main` | [docs/GOVERNANCE.md](docs/GOVERNANCE.md) |
| How a defect is diagnosed, fixed and kept fixed | [docs/REMEDIATION.md](docs/REMEDIATION.md) |
| How the console's front end is built: static HTML, CSS and native JavaScript in `static/console/`, no framework, no build step, everything from the server through the API | [docs/adr/0001-console-frontend-architecture.md](docs/adr/0001-console-frontend-architecture.md) |

No document outranks another. A conflict between them is a defect, fixed where it is wrong.

**Working on the runner:** five concepts — **Script · Turn · Driver · Observation · Invariant**.
Face demo: [examples/e2e_multi_turn.py](examples/e2e_multi_turn.py) (path-faithful `handle()` +
planted bugs). Prompt seed: [prompts/conjecture_script_author.seed.md](prompts/conjecture_script_author.seed.md).
See [CONTRIBUTING.md](CONTRIBUTING.md).

**What the runner checks (plain):** agent bugs that **still look fine in chat**. It was built
on systems where a model proposes and code commits (**LLM proposes · code enforces**), one
arrangement among several; a script asserts whatever laws its system declares. CI fails when the
coded **ledger + handoff** rule-set breaks (wrong exclusive owner, dropped pin, illegal restart / steal),
not when wording changes. Pin/freeze the classification so checks are repeatable;
pair with separate classifier tests for cognition drift. Ledger store is
interchangeable (DB, LangGraph, Temporal, …) if Observation projects the rule-set.
**Owner/kind/pin strings are host vocabulary** — demos use `cost_out` /
`workflow_id` as stand-ins; assert whatever types your ledger defines.

**Inspiration / apt hosts:** [Conversation Control Plane](https://github.com/walidnegm/conversation-control-plane)
and apps with single-writer ownership + entity pins. Not pure creative chat.

---

## Working on Conjecture: what every coding agent must do

Conjecture assures agentic engineering, so its own development holds to the discipline it asks of
others. This section binds any agent working on this repository, whoever runs it. Who decides is in
[docs/GOVERNANCE.md](docs/GOVERNANCE.md); how a defect is fixed is in
[docs/REMEDIATION.md](docs/REMEDIATION.md).

**Design integrity.**
- A new concept is a row in the ontology registry before it is code or prose; `conjecture ontology
  check` stays clean. Use the registry's words; do not coin a parallel term.
- A decision has one owner. Change the owner; never add a second place that overrules it.
- Foundation (the package's `knowledge/`, `packs/` and `risks/`, the check catalog) changes only by a proposal the
  maintainer accepts. A project's knowledge is the project's.

**Laws and invariants.** Respect the non-negotiables below (fail closed, cognition is not
execution, no phrase lists for meaning). When a law blocks what you were about to do, do not route
around it: say so, and propose changing the law if it is wrong.

**No silent workarounds.**
- Do not soften a check, widen an allow-list, skip a test or catch an error to make CI green.
- A fallback keeps the meaning of the path it stands in for, or it is not allowed.
- Not knowing is reported as not knowing; it is never left out or filled with a default.

**Evidence before claiming completion.**
- Run the tests (`pytest`) and, for a change you can see, the command or console view it affects.
- Report what you verified and how. "Done" means the case that was reported now behaves, not that
  the function you changed did.
- A fix lands with a test that calls the code and fails without the fix. Pinning your own source
  text is not such a test.

**Cost at real size.** Matching one collection against another (modules against declared tests,
cases against selectors, ids against links) builds an index on one side and looks up from the
other; a nested scan is allowed only when both sides are provably small, and the code says why.
A console read builds each project once (`request_scope`), and an unchanged file is parsed once per
change of its stat. Before calling a console or API path done, time it against a real project, not
only a fixture: on 2026-12-11 one page compared 3,177 modules with 234 tests pair by pair (1.5
million comparisons) and re-loaded the project 17 times. Replacing a scan with a lookup comes with a
test that both give the same answer (`tests/test_console_read_cost.py`).

**What you may change.**
- Change code, tests and documentation in this repository, one concept per change, with a commit
  that says why.
- Do not hand-edit generated files (`docs/ontology.md`); edit their source and regenerate.
- Do not accept, reject or edit a proposal or verdict: those are a person's decisions.
- Do not commit host-private material (another system's goldens, transcripts or internal names).
- Do not push, merge or publish; the maintainer does.

---

## Adopting Conjecture in someone's repository (start here if that is your task)

Conjecture is built to be adopted **by a coding agent on a developer's behalf**, and it applies its
own law to you: **you propose, a person approves.**

```bash
pip install -e <your clone of Conjecture>   # not on a package index yet; + [platform] for PostgreSQL
conjecture skill install                    # .claude/skills/conjecture-*/SKILL.md — the method's skills (conjecture skill list)
claude mcp add conjecture -- conjecture mcp # the tools (any MCP client works)
conjecture agent                            # the same operations as a JSON CLI
```

The operations (`agent_api.py`; `conjecture agent` lists them) cover the project and survey, packs,
failure modes and system types, rules, the method and skills, the vocabulary (`list_concepts`,
`define` — speak it, and use concept keys when you propose), proposals, coverage and verdicts. Only
`propose` writes, and it writes only a proposal file under `.conjecture/proposals/`. There is
deliberately no accept tool: a person accepts or rejects in the console (Findings → Review inbox) or
with `conjecture proposals accept|reject <id>`.

Never copy the text of the adopter's agent-instruction files (their AGENTS.md, CLAUDE.md, …) into
a proposal: cite the path. This file is the AGENTS.md for working **on** Conjecture; Conjecture never
writes one into the repository it assesses. The adopter may add a line to their own pointing at
`conjecture.yaml`.

The project's own code plugs in through the `host:` block of `conjecture.yaml` (`host_adapter.py`):
the package never names a host.

## 0. What you are integrating

Day-to-day surface: **golden (Script) · run · verifier**. Richer names are architecture.

| Piece | Package surface | Your job |
|-------|-----------------|----------|
| **Conjecture Script** (usual golden) | `ConjectureScript`, `DialogueTurn`, `InvariantSpec` | Turns + **expected state** — this *is* the test case |
| **Runner** | `run_script(...)`, CLI `conjecture run` | Supply Driver + cognition (stub/freeze) |
| **Verifier** | standard + temporal kinds | `kind` + `expected`; never free-form prose rules |
| **Host binding** | `ControlPlaneAdapter` / `BaseControlPlaneAdapter` | Map **your** ledger/graph → `TurnObservation` (Act path preferred) |
| **Conjecture Scenario** (optional) | `experimental.Scenario` | Rich description; compile → Script. Example: `examples/scenario_sole_continue.yaml` |
| **Observed trajectory** | `RunResult` | Evidence of one run — **output** |

**Green bar:** owner, pins, legal landings, mid-flight law under pin/freeze — **not** reply wording.  
**Trap:** do not author goldens that assert adjectives / style.

```text
  seeds (specs · Collinear/other multi-turn tools · agent · human)
              │  curate + attach expected envelopes
              ▼
  authored TRAJECTORY of twists  (load-bearing path story)
              │
              ▼  described as
  Conjecture Scenario  and/or  Conjecture Script
              │  who runs it? (explicit — file does not run itself)
     ┌────────┴────────┐
     ▼                 ▼
  control-plane    other runners
  runner           (roadmap)
  (run_script)
     └────────┬────────┘
              │ Driver plugin (HTTP · Playwright · LangGraph ·
              │               Temporal · Crew · in-process · …)
              ▼
       Real application
              │
     OBSERVED TRAJECTORY → VERIFIER → pass/fail
              │
       pytest / CI only *hosts* the run
```

**Trajectory is not optional vocabulary.** Scenario/Script *carry* an authored trajectory of
twists; the runner produces an **observed** trajectory; the verifier compares them to
expected envelopes.

**Maturity:** control-plane Script + `run_script` is what works end-to-end today. Full
Scenario multi-runner stack is earlier. Prefer honest scope over platform theater.

**Seeds:** Collinear-class and other multi-turn tools are **welcome path inputs** — attach
expected state, then run our verifier. Do not reimplement their sim inside this package.

Without a **runner + verifier**, Scenario/Script files are inert.

---

## 1. Non-negotiables (do not violate)

1. **Cognition ≠ execution.** Pins/labels come from stub/freeze (or host provider). Code owns state transitions and pass/fail.  
2. **Expected required for CI goldens.** Each gating script needs invariants and/or `allowed_outcomes` (and/or trajectory invariants). Path-only scripts are exploratory, not merge gates.  
3. **Arrange ≠ Act.** `LedgerEffect` seeds environment. Path-faithful Act goes through the real host surface (`handle` / graph invoke / Temporal signal).  
4. **Fail closed.** Unknown invariant kinds fail. `allowed_outcomes` set ⇒ `observed_outcome` must be set.  
5. **No phrase laundry lists** to decide what the user meant — pins carry structured labels.  
6. **Do not reimplement** Playwright, sim worlds, or eval scoreboards inside this package. Drivers are plugins.  
7. **Naming:** the pass/fail engine is the **Verifier** (not Oracle Corp). A **verdict** is a person's decision on a finding; a model's output is a *proposed classification*.  
8. **Not a chat validator.** Expected contracts are state law only — never prose quality as the green bar.

---

## 2. Integrate a host (adapter checklist)

```python
from conjecture_behaviour_runner import (
    BaseControlPlaneAdapter,  # or ControlPlaneAdapter protocol
    TurnObservation,
    run_script,
    LlmMode,
    load_script_json,
)

class MyHostAdapter(BaseControlPlaneAdapter):
    def apply_effect(self, context, effect):
        # ARRANGE only — seed pins/tasks for the test, not fake Act
        ...
        return context

    def observe_turn(self, *, context, user_text, pin):
        # ACT: call YOUR app / LangGraph / Temporal / Crew, then project state
        # result = my_app.handle(user_text, pin=pin)  # or graph.invoke(...)
        return TurnObservation(
            exclusive_owner=...,   # who owns mid-flight
            active_kind=...,
            pins={...},            # entity ids
            context=...,           # None = no update; {} = clear; dict = replace
            observed_outcome=...,  # required if script has allowed_outcomes
            extras={               # host flags, e.g. blocks_resolve
                "blocks_resolve": ...,
            },
        )
    # check_invariant inherited from BaseControlPlaneAdapter
```

| Host | Act surface | Project into observation |
|------|-------------|---------------------------|
| Plain Python / chat | `handle(message)` | ledger / session |
| **LangGraph** | `graph.invoke` / stream | checkpoint, thread state |
| **CrewAI** | kickoff / step | active agent, task status |
| **Temporal** | start / signal / query | workflow status, search attrs |
| **HTTP / SSE** | POST chat / stream events | response + server state read |

Reference path-faithful demo: `path_faithful.MiniAppAdapter` + `examples/e2e_multi_turn.py`.

---

## 3. Author a golden (human or agent)

**Load-bearing trajectory script:** describe the **twists and turns** that can stress the
control plane, then bind **invariants / allowed outcomes** at those landings.

1. Name the **scenario class** (sole-continue, detour, handoff, terminal) — not a full 30-turn transcript.  
2. List load-bearing **twists** (continue, detour, ambient, complete…) — that *is* the path story.  
3. Seed mid-flight if needed (`effects` / `initial_context`).  
4. For each critical twist, declare **expected**: `invariants`, optional `allowed_outcomes`, optional trajectory rules.  
5. Prefer **freeze** pins for CI (`CognitionPin` / freeze store).  
6. Prove the golden fails if law breaks (plant opposite bug once).  

Path without invariants = a tour. Twists **with** invariants = a test.

### Live bugs → incident library (learn + regress)

When a host agent **writes the wrong kind into the ledger** or **fails to perform
according to the ledger contract** (and the SDK already defines the law), treat it as
**Conjecture-class** if the failure is state law under pinned cognition — not prose
quality. Full playbook:

| Step | Action |
|------|--------|
| 1 Classify | [`incidents/README.md`](incidents/README.md) checklist |
| 2 Capture | `INCIDENT.md` + optional `scenario.yaml` |
| 3 Executable | `script.json` (or compile Scenario → Script) |
| 4 Red/green | FAIL on bug path; PASS after host fix |
| 5 Catalog | `incidents/CATALOG.md` + `incidents/patterns/<slug>/` |

If the **ledger SDK** is incomplete, fix the SDK first. If the SDK is complete,
implementation bugs accumulate as patterns so future runs of Conjecture teach the
failure class.

### Minimal Conjecture Script shape

```json
{
  "script_id": "my_sole_continue",
  "description": "continue keeps owner and pin",
  "conversation_id": "conv_x",
  "scope": {
    "in_scope": ["mid-flight sole-continue"],
    "out_of_scope": ["model quality scoring"],
    "expected_refusal": ["illegal restart mid-flight"]
  },
  "turns": [
    {
      "actor": "user",
      "user_text": "…",
      "pin": { "task_intent": "continue" },
      "invariants": [
        { "kind": "exclusive_owner", "expected": "my_kind" },
        { "kind": "pin_present", "expected": "workflow_id" }
      ],
      "allowed_outcomes": ["continue_owned"]
    }
  ]
}
```

Load: `load_script_json(path)` → `run_script(script, adapter=..., llm_mode=LlmMode.STUB)`.

### Standard verifier kinds (portable)

`exclusive_owner` · `owner_not` · `active_kind` · `kind_equals` ·  
`pin_present` · `pin_absent` · `pin_equals` · `pin_key_missing` ·  
`extra_true` · `extra_false` · `extra_equals` · `extra_missing` ·  
`observed_outcome` · `always_true`  

Trajectory: `eventually_exclusive_owner` · `never_exclusive_owner` · `pin_stable` ·  
`owner_changes_at_most` · … — see `temporal.py` / CBV-SPEC §4.1.

---

## 4. Agent-written artifacts *are* the test case

**Design fact:** what an agent (or human following the same schema) **writes into
`ConjectureScript` / Scenario description is more likely to *be* the golden** than
any free-form chat about “we should test sole-continue.”

| Agent writes… | Role |
|---------------|------|
| Valid Script + **expected** kinds/outcomes | **The test case** (merge-gate input) |
| Long NL “test plan” prose | Not executable — not the test |
| Path-only JSON, empty invariants | Sketch only — not a CI gate |

So agent-coding integration is not “help write docs about tests.” It is **emit the
artifact the runner already knows how to run.** The prompt seed exists so the agent
defaults to that artifact shape.

**Still human/product-owned:** *which* laws (owners, pins, refusals). Agents must not
invent product rules; they **encode** stated rules into a Script. If the law is unknown, ask.

## 5. Agent coder workflow (recommended)

```text
1. Read CBV-SPEC §0 (claim) + this AGENTS.md
2. Read host control-plane / ledger / graph state (what is authoritative)
3. Pick scenario class + expected laws (product rules, not model vibes)
4. Use prompts/conjecture_script_author.seed.md:
   STEP A — trajectory of twists + ODD/scope (ours or mapped from Collinear/others)
   STEP B — emit Conjecture Script JSON → that Script *is* the test case once validated
5. Validate: load_script_json / script_from_dict (fail closed on bad shape)
6. Implement or extend host adapter observe_turn (Act → TurnObservation)
7. run_script STUB or FREEZE; assert RunResult.passed
8. Plant one opposite bug; prove FAIL
9. Wire pytest / conjecture run + freeze dir in CI
```

**Do not:** generate long NL transcripts with empty invariants.  
**Do:** short probe + expected state at critical moments — **that file is the test.**

---

## 6. CLI cheatsheet

```bash
pip install -e ".[dev,scenarios]"
python examples/e2e_multi_turn.py          # in-repo multi-turn demo
conjecture path-faithful --prove-bugs     # same story via CLI
conjecture run path/to/goldens/ --adapter path-faithful --json-report out.json

# Candidate discovery (Scenario precursor — not live chat routing)
conjecture candidates author --example --out /tmp/cbr_candidates
# Optional LLM propose of new surfaces/stealers (code law+physics backcheck):
#   CONJECTURE_INVENT_LLM_BASE_URL / _MODEL / _API_KEY
conjecture candidates author --example --invent-llm --out /tmp/cbr_candidates
CONJECTURE_CANDIDATES_DIR=/tmp/cbr_candidates conjecture ui
```

Modes: `stub` (default) · `freeze` / `record` need `--freeze-dir`.

---

## 6.1 Candidate discovery: expander + inventor

**Normative:** [docs/SPEC.md §2.2](docs/SPEC.md) · face:
[templates/candidate_author/README.md](templates/candidate_author/README.md) ·
diagram: [docs/images/discovery-pipeline.svg](docs/images/discovery-pipeline.svg).

**Progress tracker (standard):** ordered stages with `complete | current | upcoming`
— same shape as product IR authoring (Prose → Draft IR → Staffed IR → Save).
Module: `pipeline_tracker` (`discovery_lifecycle_payload`, `render_discovery_lifecycle_diagram`).
Use this contract for any multi-step dialogue / IR pipeline strip in host UIs.

```text
📍 Discovery path: Host vocab → Invent → Expand → Scenario → Script → Sealed
```

| Engine | Role | Host inputs |
|--------|------|-------------|
| **Inventor** (prefer first) | Geometry: exclusive surface × typed act × pre-decide stealer | `exclusive_owner_surfaces`, `pre_decide_stealing_leaves`, `typed_reply_acts`, `sealed_exclusive_pairs` |
| **Expander** | Cross-product: sole-continue kind × foreign leaf; matrix/residuals | `sole_continue_kinds`, `foreign_*`, matrix YAML, residuals |
| **Propose** (opt-in LLM) | Suggests new surfaces/stealers; **code** `check_laws` + `check_physics` | `CONJECTURE_INVENT_LLM_*` or inject `llm_complete` |

```text
HostVocabulary → author_candidates() → CandidatePath[] → Scenario YAML
                     │ invent_all (capped, default 4)
                     │ paths_from_sole_continue_x_foreign
                     │ matrix / residual / incident seeds
```

**Do:** encode host-declared geometry into candidates; promote open paths to Scripts.  
**Do not:** treat invent output as product routing vocabulary; do not invent product owners/kinds
without product confirmation (same rule as Script authoring).

Default caps: `CONJECTURE_INVENT_MAX_PROPOSALS=4`, `CONJECTURE_INVENT_MAX_SCENARIOS=4`.  
Prompt file: `candidate_author/prompts/geometry_propose.md` (override via env).

---

## 7. Files to open first

### Package architecture (how Conjecture works)

| Path | Why |
|------|-----|
| [docs/SPEC.md](docs/SPEC.md) | Normative CBV-SPEC (incl. §2.2 candidate discovery) |
| [prompts/conjecture_script_author.seed.md](prompts/conjecture_script_author.seed.md) | Seed prompt for script authoring agents |
| [examples/e2e_multi_turn.py](examples/e2e_multi_turn.py) | Full E2E multi-turn conversation |
| [src/conjecture_behaviour_runner/protocol.py](src/conjecture_behaviour_runner/protocol.py) | Adapter + observation contract |
| [src/conjecture_behaviour_runner/path_faithful.py](src/conjecture_behaviour_runner/path_faithful.py) | Mini-app Act + planted bugs |
| [src/conjecture_behaviour_runner/invariants.py](src/conjecture_behaviour_runner/invariants.py) | Portable verifier kinds |
| [src/conjecture_behaviour_runner/candidate_author/](src/conjecture_behaviour_runner/candidate_author/) | Expand + invent + propose |
| [templates/candidate_author/](templates/candidate_author/) | Host vocabulary / matrix templates + invent env |

### Patterns inventory (what failure classes we track)

| Path | Why |
|------|-----|
| [incidents/CATALOG.md](incidents/CATALOG.md) | **Listed + described** failure-class slugs |
| [incidents/README.md](incidents/README.md) | Classify → capture → land a pattern |
| [incidents/patterns/](incidents/patterns/) | One folder per slug (`INCIDENT.md` + `script.json`) |

**Not the inventory:** `tests/` (package unit tests only).  
**Not free discovery:** invent/expand author **candidates** for known geometry/axes — not a claim
that CI finds every unknown chat bug without host vocabulary.

---

## 8. Out of scope for agent patches

- Vendor sim/eval platforms as core  
- Keyword routing on free-text user meaning  
- Softening fail-closed kinds “to make CI green”  
- Host-private product goldens committed to this public tree  
- Auto-merging LLM invent proposals into product routing without human/code law review  
