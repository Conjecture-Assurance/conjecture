# Contributing to Conjecture

Thanks for considering a contribution. **You do not need the full architecture
philosophy to land useful work.**

Conjecture is Agentic Engineering Assurance: it keeps the argument from a principle to a release
decision connected (principle → risk → failure mode → verification requirement → check → evidence → gate →
gate decision), and agents propose while decisions follow the governance in force. A contribution lands at one of four
levels:

| Level | What lives there | Good first contributions |
|-------|------------------|--------------------------|
| **Platform core** | The registry, the vocabulary, evidence binding, the release gate, the assurance ladder, proposals and verdicts, the agent doors, the console | An evidence reader for another tool's output; a console view over data the core already holds |
| **Evidence providers** | The runner for behavioural verification (Conjecture's own, held to the same evidence contract as any other tool), its drivers and observers | A Driver or Observer; a new invariant kind; an example with a planted bug |
| **Packs** | One system type's knowledge: failure modes, doctrine, stage model, checks. Conversational systems are the reference ([docs/conversational-systems.md](docs/conversational-systems.md)) | An incident pattern; a first pack for another system type, filling the same table |
| **Docs** | The README, the ontology, the runner's spec, the history | A worked example; a broken link |

One distribution holds all four today.

## Start here (5 minutes)

```bash
pip install -e ".[dev]"
pytest tests/ -q
conjecture ontology check               # the vocabulary matches the code
conjecture path-faithful --prove-bugs   # the runner, in-process: planted bugs go red
PYTHONPATH=src python proofs/run_external_http_proof.py --prove-bugs  # the runner against an external app
# conjecture ui                         # the console
```

### Working on the runner: five stable concepts

| Concept | Meaning |
|---------|---------|
| **Script** | Multi-turn golden with expected rules |
| **Turn** | One step: stimulus + optional pin + invariants |
| **Driver** | How you Act on the real app (`handle`, HTTP, …) |
| **Observation** | Projected state after the turn (`TurnObservation`) |
| **Invariant** | Rule that must hold (owner, pin, …) |

Everything else in the runner (**Scenario**, **ODD**, multi-runner, distributions, shrinking) is
**advanced / experimental** — see the runner's spec, [`docs/SPEC.md`](docs/SPEC.md). Do not block
PRs on those.

### Tiny API shape

```python
from conjecture_behaviour_runner import (
    ConjectureScript, DialogueTurn, InvariantSpec, CognitionPin,
    run_script, LlmMode,
)
from conjecture_behaviour_runner.path_faithful import MiniAppAdapter, MiniChatApp

script = ConjectureScript(
    script_id="demo",
    description="continue keeps owner and pin",
    conversation_id="conv_1",
    turns=[
        DialogueTurn(
            user_text="cost out the onboarding workflow",
            pin=CognitionPin(task_intent="new_task", read_kind="cost_out"),
            invariants=[
                InvariantSpec(kind="exclusive_owner", expected="cost_out"),
                InvariantSpec(kind="pin_present", expected="workflow_id"),
            ],
        ),
        DialogueTurn(
            user_text="make the volume 10k",
            pin=CognitionPin(task_intent="continue"),
            invariants=[
                InvariantSpec(kind="exclusive_owner", expected="cost_out"),
                InvariantSpec(kind="pin_equals", expected={"key": "workflow_id", "value": "wf_1"}),
            ],
        ),
    ],
)
result = run_script(script, adapter=MiniAppAdapter(MiniChatApp()), llm_mode=LlmMode.STUB)
assert result.passed
```

## What attracts early contributors

Prefer PRs that someone needs personally:

- A **Driver** / **Observer** (HTTP JSON is the highest leverage next)
- A new **invariant kind** with a test
- An **example** with planted bug → FAIL → one-line fix → PASS
- An **incident pattern** under `incidents/patterns/<slug>/` (see `incidents/README.md`)
- An **evidence reader**: another tool's results bound to the checks a project names
- Report/CLI polish

### Contribution matrix (help wanted)

| Integration | Driver | Observer | Example | Maintainer |
|-------------|--------|----------|---------|------------|
| Path-faithful mini-app | ✅ | ✅ | ✅ planted bugs | Conjecture maintainers |
| Conversation Control Plane | ✅ optional extra | ✅ | ✅ goldens | Conjecture maintainers |
| **HTTP / JSON** | ✅ `HttpJsonAdapter` | ✅ JSON paths | ✅ `examples/http_*` + e2e | Conjecture maintainers + samples welcome |
| LangGraph | ⬜ Needed | ⬜ Needed | ⬜ Needed | Needed |
| Temporal | ⬜ Needed | ⬜ Needed | ⬜ Needed | Needed |
| OpenAI Agents SDK | ⬜ Needed | ⬜ Needed | ⬜ Needed | Needed |
| Playwright | ⬜ Needed | N/A | ⬜ Needed | Needed |

### Contributor-sized issues (good first PR shapes)

**Do file:**

- Map Temporal workflow status into `TurnObservation`
- Add `no_mutation_after_terminal` invariant kind + test
- Add sample activity-retry script with planted bug
- Export event history as observed turns (JSON)
- HTTP driver: POST turn text, read owner/pins from JSONPath

**Avoid for first PRs (too much context):**

- General scenario generation / ODD tooling
- Statistical hold-rate infrastructure
- Generalized multi-runner platform
- A hosted or multi-tenant surface
- Large ontology refactors (a new concept is one row in the ontology registry; start there)

## Package layout

One repository and one distribution through 0.x. Inside it, the levels above stay apart: the core
judges evidence and runs nothing; the runner is one evidence provider; a pack is data plus its own
checks; an adopter's own code plugs in through the `host:` block of `conjecture.yaml`, and the
package never names a host. Whether the distribution later splits into a core and plugins is decided
when it is first published to a package index.

Drivers for other orchestrators (HTTP is in; Playwright, LangGraph, Temporal, OpenAI Agents SDK are
wanted) start inside this repository too. Do not require multi-repo packaging for a first
contribution.

## Example magnets (planted-bug pattern)

Every excellent example includes: working app · planted bug · failing output ·
one-line fix · passing output.

1. Wrong claim / entity id retained after a detour  
2. Duplicate tool execution after retry  
3. Two agents owning the same workflow  
4. Completed task being restarted  
5. Handoff that loses the pinned customer id  

Our in-repo path-faithful demo is the template (`conjecture path-faithful --prove-bugs`
or `conjecture ui`).

## Docs map

| Audience | Doc |
|----------|-----|
| 30-second start | [README.md](README.md) |
| This file | CONTRIBUTING.md |
| The vocabulary | [docs/ontology.md](docs/ontology.md) (generated; edit `src/conjecture_behaviour_runner/knowledge/ontology.yaml`) |
| Conversational systems, the first system type | [docs/conversational-systems.md](docs/conversational-systems.md) |
| Agents working on or adopting Conjecture; host adapter checklist | [AGENTS.md](AGENTS.md) |
| The runner's spec and claim | [docs/SPEC.md](docs/SPEC.md) (**optional for a first PR**) |
| Who decides; how a change reaches `main` | [docs/GOVERNANCE.md](docs/GOVERNANCE.md) |
| Diagnosing and fixing a defect | [docs/REMEDIATION.md](docs/REMEDIATION.md) |
| Changing the console (front end in `src/conjecture_behaviour_runner/static/console/`; browser tests in `tests/browser`, `pip install -e .[browser]` then `playwright install chromium`; lint and type check with `npm install` then `npm run check`, Node for development only) | [docs/adr/0001-console-frontend-architecture.md](docs/adr/0001-console-frontend-architecture.md) |

## Who adds what

| Knowledge | Who adds it | Where |
|-----------|-------------|-------|
| **Foundation**: the ontology, foundation principles, laws and invariants, the check catalog, the risk registries and the packs Conjecture ships | The Conjecture maintainer only | The package's `knowledge/`, `packs/` and `risks/` |
| **A project's own knowledge**: its failure modes, laws, invariants, constraints, programs, surfaces and the tests that evidence each check | The project | Its `conjecture.yaml` and the registry files it names |

A project never edits foundation. It may leave a foundation entry out, with a reason
(`foundation: exclude:`); the entry stays listed with that reason. A foundation change proposed by
anyone else, a person or an agent, is a proposal: it lands as a draft, and only the maintainer's
acceptance makes it foundation. Accepted entries record that they were accepted.

## Contributing knowledge

Foundation knowledge is the part of Conjecture most worth contributing to, and the part held to
the strictest standard: every project that adopts it inherits it. Open a **Knowledge contribution**
issue first when the entry is new, so overlap with an existing one is settled before you write it.

| You are adding | Where it lives | It must have |
|----------------|----------------|--------------|
| A **failure mode** | `src/conjecture_behaviour_runner/packs/<pack>/failure-modes.yaml` | An id; a name that says what goes wrong (a class of failure, not one incident and not its fix); a one-sentence definition; its domain and family; `requires`, the capabilities a system needs to suffer it |
| A **risk register entry** | `src/conjecture_behaviour_runner/risks/<registry>/risks.yaml`, with its framework references in `crosswalk.yaml` | What the adverse outcome is, in the terms of the people the system serves; the framework clauses it maps to |
| A **check** | `src/conjecture_behaviour_runner/checks/catalog.yaml` | What it establishes; its lens; how it is proven (a test, a scan or a review); the failure modes or risks it bears on |
| An **assurance pack** | `src/conjecture_behaviour_runner/packs/<pack>/` | The system type it applies to, and the failure modes it brings; an entry that belongs to every system goes in foundation instead |

Every entry cites its evidence: where the failure has been seen, or the source it comes from. No
evidence, no entry. Use the terms the ontology defines (`conjecture ontology list`); a new concept is
a row in the ontology first.

Before you open the pull request:

```bash
conjecture ontology check          # the vocabulary stays consistent
pytest tests/test_knowledge_entries.py tests/test_pack_composition.py \
       tests/test_project_risk_registry.py tests/test_ontology.py
```

The maintainer reviews a knowledge pull request against these rules and merges it. An entry
accepted into foundation records that it was accepted.

## How a change lands

1. Branch from `main` (`git switch -c <short-topic>`).
2. Commit with a message that says why, not only what.
3. Push the branch and open a pull request into `main`.
4. CI runs on the pull request: the tests on Python 3.11 and 3.12, the vocabulary check, the
   planted-bug proof and a wheel build. `main` is protected, so a pull request merges only when
   they pass, and a maintainer merges it.

Nobody pushes to `main` directly.

## PR hygiene

- One concept per PR  
- Tests for new invariant kinds / drivers  
- No host-private goldens in this repo  
- Fail closed on unknown kinds  
- A new concept is a row in the ontology registry first; `conjecture ontology check` stays clean  
- Agents propose; a person decides (today's fixed policy, see docs/GOVERNANCE.md). No code path records a verdict or accepts a proposal on its own  

Contributions are made under the Apache License 2.0 (see LICENSE). Welcome.
