# Documentation index

Conjecture is Agentic Engineering Assurance: an open-source engineering assurance platform for AI
agents and agentic systems. The documentation follows its structure. The foundations come first,
then the methodology and the knowledge, then verification, of which the behavioural harness is one
subsystem. Packs are contextual compositions of knowledge. Conversational systems are the first and
most mature system type.

Each part says where it is written today. A part marked *not yet written as its own document* is
covered by the sections named; a concept marked *proposed* in the ontology is not a shipped feature.

| Part | What it covers | Where it is written today |
|------|----------------|---------------------------|
| **01 Foundations** | Purpose and doctrine; the ontology; the architectural reference model; assurance properties and scope | [../README.md](../README.md) (opening, *What Conjecture assures*, *Scope and maturity*) · [ontology.md](./ontology.md) |
| **02 Engineering assurance methodology** | Assurance directions (*proposed*), discovery lenses, method stages (frame, baseline, diagnose, seal, evidence, adjudicate, recommend), assessment, adjudication and remediation | Not yet written as its own document: [../README.md](../README.md) *Knowledge-directed engineering assurance* and *Evidence, the ladder and verdicts* · the method in `knowledge/method.yaml` and the skills |
| **03 Knowledge architecture** | Principles, laws and invariants; risks and failure mechanisms; patterns, anti-patterns and controls; how kinds of knowledge relate; packs and applicability | [../README.md](../README.md) *The ontology* · [ontology.md](./ontology.md) *Relationships between kinds of knowledge* |
| **04 Verification framework** | Verification requirements; the check catalog; techniques and evidence providers; evidence sufficiency and environments | [../README.md](../README.md) *Risk-informed assessment*, *What Conjecture reads*, *Evidence, the ladder and verdicts* · [running a project's own tests](./test-and-eval.md) |
| **05 Behavioural verification** | Scenario language and authoring; scripts and trajectories; runner, drivers and SPI; cognition pinning and live evaluation; sensitivity and regression protection | [SPEC.md](./SPEC.md) (`CBV-SPEC`) · [ui-driver-and-run-budget.md](./ui-driver-and-run-budget.md) · [agentic-security-assurance.md](./agentic-security-assurance.md) (draft) · [ai-assisted-development-constitution.md](./ai-assisted-development-constitution.md) (draft) · [candidate discovery](../templates/candidate_author/README.md) · [script author prompt seed](../prompts/conjecture_script_author.seed.md) · *The runner's stack* below |
| **06 Continuous assurance** | Coverage and conformance (*proposed*); findings and verdicts; structural remediation; posture and release gates | [../README.md](../README.md) *Continuous architectural and behavioural assurance*, *Release gates* · [MATURITY.md](./MATURITY.md) |
| **07 Implementation and integration** | CLI and MCP; configuration; external evidence providers; host integration; contributor examples | [../README.md](../README.md) *Install*, *Adopt it in your repository*, *Coding agents* · [../AGENTS.md](../AGENTS.md) · [../CONTRIBUTING.md](../CONTRIBUTING.md) · [examples](../examples/) |
| **08 Assurance packs** | Conversational and stateful systems; autonomous task execution, agentic software engineering, enterprise workflows, multi-agent coordination, computer-use systems and agent governance have no content yet | [conversational-systems.md](./conversational-systems.md) · [conversational-authority-quality.md](./conversational-authority-quality.md) · [portable failure modes](../incidents/README.md) |

What belongs to one pack stays in that pack's documents and is not part of the general methodology:
the conversational pack's discovery geometry (surface × act × stealer), its causal roots (M/E/S/D),
its construction anti-pattern catalog (A1–A22), the golden-turn lens and its purity programs are in
[conversational-systems.md](./conversational-systems.md). A project's own construction rules belong
in that project's engineering context, not here.

## 05 Behavioural verification: the runner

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

