# Documentation index

Conjecture is Agentic Engineering Assurance: an open-source engineering assurance platform for AI
agents and agentic systems. Conversational systems (CAQ) are its first and most mature system type;
behavioural verification, through its runner, is its first-party evidence provider.

| Document | What it is | Path |
|----------|------------|------|
| **Project face** | What Conjecture assures, scope and maturity, the argument, the console, the release gate, install | [../README.md](../README.md) |
| **Vocabulary** | Every concept, its relations and its boundary (generated from the ontology registry) | [ontology.md](./ontology.md) |
| **Conversational systems** | The first system type: CAQ kept whole, the golden turn as its stage model, the method as first practised, where the Quality Console's views went, the bar for the next system type | [conversational-systems.md](./conversational-systems.md) |
| **Conversational Authority Quality** | The CAQ thesis and taxonomy | [conversational-authority-quality.md](./conversational-authority-quality.md) |
| **Portable failure modes** | Modes with a runnable seed in this package; the class catalog; the incident → pattern learning loop (being merged into the conversational pack) | [registry.yaml](../incidents/registry.yaml) · [CATALOG](../incidents/CATALOG.md) · [incidents/README.md](../incidents/README.md) |
| **Golden-turn lens** | After-act stage lens (0–6 + 5b) from the sibling Control Plane SDK | [Conversational systems](conversational-systems.md#the-golden-turn-where-to-look-first) · [CCP golden turn](https://github.com/walidnegm/conversation-control-plane/blob/main/docs/conversation-control-plane-sdk.md#the-golden-turn--one-correct-turn-end-to-end) |
| **Behavioural verification specification** (`CBV-SPEC`) | The runner's claim, Script and verifier contracts, scope; normative for the runner only | [SPEC.md](./SPEC.md) |
| **Candidate discovery** (expand + invent) | Templates, environment, the path diagram | [../templates/candidate_author/README.md](../templates/candidate_author/README.md) · SPEC §2.2 · [images/discovery-pipeline.svg](./images/discovery-pipeline.svg) |
| **UI driver and run budget** | Pattern + portable modules | [ui-driver-and-run-budget.md](./ui-driver-and-run-budget.md) · `ui_grammar` · `budget.RunBudget` |
| **Script author prompt seed** | Trajectory + ODD → Conjecture Script | [../prompts/conjecture_script_author.seed.md](../prompts/conjecture_script_author.seed.md) |
| **Maturity** | When a system type is mature, the runnable battery, known gaps | [MATURITY.md](./MATURITY.md) |
| **Pipeline stage tracker** | `pipeline_tracker`: a portable progress-strip contract, to be superseded by the assurance ladder | `src/conjecture_behaviour_runner/pipeline_tracker.py` |
| **Agents** | Working on or adopting Conjecture; host adapter checklist | [../AGENTS.md](../AGENTS.md) |
| **Contributing** | The four levels, first PRs, hygiene | [../CONTRIBUTING.md](../CONTRIBUTING.md) |
| **History** | The 0.1.7 README as published, and where every published path went | [history/runner-era.md](./history/runner-era.md) · [history/lineage.yaml](./history/lineage.yaml) |

**Working on the runner? Start with five concepts:** Script · Turn · Driver · Observation · Invariant.
The runner's claim hierarchy (CBV-SPEC §0) is advanced reading — not required for a first PR.

## The runner's stack (architecture)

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

| Noun | Meaning |
|------|---------|
| **Authored trajectory** | Twists that can break state law |
| **Conjecture Scenario** | Flexible description language for that trajectory |
| **Conjecture Script** | Runnable play-back form (usual CI golden) |
| **Observed trajectory** | Evidence of one run |
| **Runner** | Who executes the Script (`run_script` = control-plane runner today) |
| **Verifier** | Expected envelopes vs observed trajectory |

**Maturity:** control-plane Script + `run_script` + verifier is usable now; full Scenario multi-runner stack is early. Collinear and peers are **seeds**, not rivals we out-feature.

- **CBV-SPEC §0** finalized claim · **§2** architecture · **§2.2** expander + inventor · **§4.1** Script fields  
- **AGENTS.md** host adapter + agent workflow + candidate discovery  
- **Prompt seed** STEP A (trajectory + ODD) → STEP B (Script JSON)  
- **Candidate author:** [templates/candidate_author/](../templates/candidate_author/) — invent first, expand second  
- **Examples:** [Scenario YAML](../examples/scenario_sole_continue.yaml) · [authored Script trajectory](../examples/trajectory_authored_sole_continue.json) · [observed PASS/FAIL](../examples/)  

Legacy URL `conjecture-behaviour-runner.md` → [SPEC.md](./SPEC.md).
