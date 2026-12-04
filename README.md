# Conjecture

**An assurance platform.** Conjecture establishes justified confidence that a system satisfies its
requirements and operates within acceptable risk. It is built for agentic systems, where a
probabilistic model proposes and deterministic code executes. Correct answers on a test set are not
enough evidence that such a system is correct.

> **Lineage.** Conjecture began as a multi-turn behaviour runner for conversational agents, which is
> why the package is still named `conjecture-behaviour-runner`. That work is all still here: the
> runner (see [Behavioural proof](#behavioural-proof-the-runner)) and CAQ, the failure-mode practice
> for conversational systems, which is the platform's first and most mature system type (see
> [System types](#system-types-conversational-systems-first)). Around it has grown the platform this
> README describes: registries, a vocabulary, an assurance method, verdicts and release gates. The
> commit history records how it got here.

---

## The argument Conjecture keeps connected

A test runner tells you which tests passed. Conjecture answers four further questions: why a check
is necessary, which risk it addresses, what evidence it produced, and whether that evidence is
sufficient to release. It keeps one chain connected:

| | Concept | The question it answers |
|---|---|---|
| 1 | **principle** | What must remain true? |
| 2 | **risk** | What harm follows if it does not? |
| 3 | **failure mode** | How would the system fail that way? |
| 4 | **verification requirement** | What evidence would show it does not? |
| 5 | **check** | Which test or evaluation produces that evidence? |
| 6 | **evidence** | What was observed, and at which commit? |
| 7 | **gate** | Does the evidence meet the release criteria? |
| 8 | **gate decision** | Met, not met, insufficient, or undecidable? |

Conjecture does not run your builds, deploy anything or replace your test tools. pytest, Playwright,
evaluation frameworks, security scanners and your CI system produce the evidence. Conjecture judges
whether that evidence is enough.

```text
  Conjecture      knowledge · registries · vocabulary · method · verdicts · gates
                  ─────────── verdict · residual risk · release readiness ───────────
  Evidence from   pytest · Playwright · eval frameworks · MLflow · security scanners · CI/CD
```

Its operating rule applies to coding agents as much as to people: **an agent chooses the means, a
person sets the standard, and code gives the verdict.** Release criteria, risks, waivers and verdicts
belong to people. Agents read, and they propose. A person decides what is accepted. The gate's
decision is deterministic code and never a model's opinion.

---

## What is built, and what is not yet

| Capability | Status |
|---|---|
| Project file (`conjecture.yaml`) and your own failure-mode registry | built |
| Packs of reusable failure modes (one ships: `conversational_stateful`, 55 modes) | built |
| System types and capabilities: a capability decides whether a mode applies | built |
| Engineering context and a versioned constitution of rules | built |
| The vocabulary (ontology registry), checked against the code | built |
| The assurance ladder (named → governed → verified → evidenced) | built |
| Verdicts: a person's adjudications, append-only | built |
| Agent doors: one operation catalog over a JSON CLI and an MCP server | built |
| Proposals, and applying an accepted proposal as a reviewable diff | built |
| The assurance method (7 stages) and its skills | built; 3 of 7 stages have a skill so far |
| Release gates for CI/CD (JUnit and run-record evidence) | built (first slice) |
| Behavioural runner: multi-turn scripts, invariants, pinned cognition | built |
| Content evaluation: retrieve · select · answer | built |
| Local console (web UI) | built: local use only, see [Console](#the-console) |
| Optional PostgreSQL store for operational records | built |
| Risks as a registry · waivers · SARIF and eval-result evidence · evidence stamped with its environment (the environments are named; stamping is not built) | proposed |
| Release readiness (gate decision plus residual risk) on one page | proposed |
| Conjecture as an agent other agents can talk to (A2A) | proposed |
| Architecture audit and security scans | need a host extension (`host:` block) |

"Proposed" means designed and named but not built. The vocabulary marks each concept the same way.

---

## System types: conversational systems first

What applies to a system depends on what kind of system it is. Conjecture's taxonomy names six
system types: conversational and stateful systems, coding agents, autonomous task agents, agentic
workflows, multi-agent coordination and computer-use agents. They mature one at a time.

**Conversational systems are the first and the most mature.** Conjecture was born on them, as CAQ
(Conversational Authority Quality): catching multi-turn agents whose reply looks fine while the state
law underneath broke (the wrong owner holds the turn, a locked record changed, finished work
restarted). Everything the platform now does in general, it first did there:

| What CAQ built | What it is in the platform |
|---|---|
| Doctrine (*LLM proposes · code enforces*, the Control Plane SDK's anti-patterns) | principles and anti-patterns |
| The failure-mode registry, and a catalog of incident patterns | the `conversational_stateful` pack (55 modes) and `incidents/` |
| Unit ratchets and contracts | static checks |
| Scripts, freezes and candidate scenarios | behavioural checks: the runner |
| The coverage battery and the surface × failure-mode matrix | evidence on the assurance ladder |
| Author → Runner → Verdict | proposal → run → finding → verdict |
| The Quality Console | the assurance console |
| The golden turn (stages 0–6 + 5b) | where to look first when a conversational mode burns |

The method it practised (start from a failure mode; diagnose by root and stage before patching;
carry a path from open trajectory to sealed pattern; turn every real failure into a pattern) is the
platform's method. The full account, including where each Quality Console view now lives and what
the next system type needs before it is called mature:
[docs/conversational-systems.md](docs/conversational-systems.md).

The other five system types are named, with their capabilities and typical concerns, but none has a
pack yet.

---

## Install

Conjecture is not published to a package index yet. Install it from a clone:

```bash
git clone https://github.com/walidnegm/conjecture-behaviour-runner.git
cd conjecture-behaviour-runner
pip install -e ".[platform]"
```

Python 3.11 or later. The base install (`pydantic` and `PyYAML`) runs everything except the
database: the registries, the gate, the vocabulary, skills, proposals, the agent doors, the console
and the behavioural runner. A release gate in CI needs nothing more. The `[platform]` extra adds the
optional PostgreSQL store (`conjecture db`, `conjecture registry sync`); without it those commands
say how to install it. The other extras are `[scenarios]` (experimental scenario models),
`[deepeval]` (an LLM judge for content evaluation), `[control-plane]` (the conversation-control-plane
adapter) and `[dev]` (pytest).

---

## Adopt it in your repository

```bash
cd /path/to/your/repo
conjecture registry init     # writes conjecture.yaml and assurance/failure-modes.yaml; never overwrites
conjecture registry check    # validates every file the project names; exits 1 on a problem
CONJECTURE_UI_HOST=127.0.0.1 conjecture ui --port 8765
```

`conjecture.yaml` is the project file, and Git owns it. A worked example:

```yaml
project: refunds-agent
system: Refunds agent
packs: [conversational_stateful]          # library knowledge you adopt
registries:
  - path: assurance/failure-modes.yaml     # your own failure modes
profile:
  access: white_box                        # white_box | grey_box | black_box
  capabilities: {persistent_state: true, external_actions: true, multi_agent: false}
engineering_context:
  - {path: AGENTS.md, kind: agent_instructions}         # cited by path, never copied
  - {path: assurance/constitution.yaml, kind: constitution}
release: assurance/release.yaml            # release criteria for the gate
```

```yaml
# assurance/failure-modes.yaml
entries:
  - id: refund_without_approval
    failure_mode: Refund issued without approval
    law: No refund above the limit is issued without a person's recorded approval.
    dimension: governance
    failure_family: Authority bypass
    verified_by: [tests/test_refunds.py]
```

```yaml
# assurance/constitution.yaml
rules:
  - id: code_owns_payments
    principle: The model proposes a refund; code decides and issues it.
    section: principle                      # principle | constraint | remediation | verification | practice | governance
    enforcement: required                   # required | recommended | advisory
    enforced_by: [tests/test_refunds.py]    # a file, a folder, or one test: path::Class::test
    guards: [refund_without_approval]       # the failure modes this rule prevents
```

Every failure mode carries its **provenance**, so you can always tell a pack's entry from your own.
A mode of your own with the same id as a pack's overrides it, and says so. The profile's
capabilities decide which modes apply: a capability you have not declared is *unknown*, never *no*.

Other keys: `categories` (your domains and families), `engineering_context_parts` (the kinds of
context document you recognise), `skills` (where your own skills live, default `assurance/skills`)
and `host` (extensions for checks that need your code; see [Host extensions](#host-extensions)).

---

## The vocabulary

People, coding agents and models all speak through one vocabulary. Conjecture holds it as data:
50 concepts, each with a definition, typed relations and a **boundary** that separates it from the
word it is most often confused with. Some examples: a ratchet is not a regression test, a risk is
not a failure mode, and a verdict is a person's while a gate decision is computed by code. Each
concept is marked *built*, *declared by a project* or *proposed*, and tests check the vocabulary
against the code, so it cannot drift from what the system does.

```bash
conjecture ontology define "failure mode"   # definition, relations both ways, boundaries
conjecture ontology list
conjecture ontology check                   # exit 1 if the vocabulary and the code disagree
```

The full reference is [docs/ontology.md](docs/ontology.md), generated from
`src/conjecture_behaviour_runner/knowledge/ontology.yaml`.

Code never matches a person's words against these definitions. `define` looks a concept up by its
exact key or label. An unknown term returns the whole list, for the asker (person or model) to
choose from by definition.

---

## Evidence, the ladder and verdicts

The **assurance ladder** shows how far each failure mode has been carried:

| Rung | Means |
|---|---|
| named | it is in a registry |
| governed | a constitution rule guards it |
| verified | it names the checks that prove it |
| evidenced | those checks passed in a run that named them |

*Inferred* and *failing* are states of their own. *Inferred* means the check ran in a complete run
that lists only failures, and was not among them. That is never counted as evidence unless your
criteria say so. *Failing* means an observed failure.

A **verdict** is a person's adjudication of a finding, a failure mode or a rule: *confirmed
weakness*, *false positive*, *inconclusive* or *verified mitigation*. Verdicts are append-only.

---

## Release gates (CI/CD)

A gate is a named point in your pipeline (merge, deploy) where Conjecture decides whether the
evidence satisfies your release criteria. It runs nothing and calls no model. Conjecture does ship
one first-party evidence provider, the behavioural runner, held to the same contract as any other
tool: its JUnit names each script's file, states when it ran and the
environment its decisions came from, and binds a requirement that names the script. A worked
example: [examples/gate/](examples/gate/README.md).

```yaml
# assurance/release.yaml
version: 1
defaults:
  scope: [rules, failure_modes]
  evidence: {commit: same, max_age: 1d, accept_inferred: false}
gates:
  merge:  {description: Before a pull request merges}
  deploy: {evidence: {commit: ancestor, max_age: 36h}}
```

```yaml
# a GitHub Actions job
- run: pytest --junitxml=reports/unit.xml
- run: >
    conjecture gate check --gate merge
    --evidence 'reports/**/*.xml'
    --commit ${{ github.event.pull_request.head.sha || github.sha }}
    --summary "$GITHUB_STEP_SUMMARY"
```

`conjecture gate requirements --gate merge --format paths` lists the checks the gate will ask for,
so a pipeline knows what to run.

| Decision | Meaning | Exit |
|---|---|---|
| MET / MET_WITH_WARNINGS | the evidence is sufficient | 0 |
| NOT_MET | **refuted**: a required check failed | 1 |
| usage error | bad arguments | 2 |
| INSUFFICIENT | nothing refuted, but required evidence is missing, stale, for another commit, incomplete or only inferred | 3 |
| UNDECIDABLE | invalid criteria, an untrustworthy project or evidence file, or an internal error. A crash never exits 1 | 4 |

The difference between exit 1 and exit 3 is one a test runner cannot express: *we know it fails*
versus *we do not know*. A gate marked `enforcement: advisory` exits 0 but keeps the honest
decision word. Each subject in the report shows why it is required, the evidence it was bound to,
and what evidence would make it sufficient.

The rules the gate holds itself to:

- A failure observed at the commit being judged stands. No retry, later run or ancestor's pass
  overturns it.
- Absence of failure is not a pass by default. A run that lists only failures supports *inferred*,
  and only when it can attribute every failure it reports to a test module.
- Binding is exact: a dotted module path, a report's `file` attribute, or a whole test id. It is
  never a substring or suffix match.
- A project that does not load cleanly is undecidable. The gate will not judge with a rule
  silently missing.
- Each piece of evidence says how its commit is known: *recorded* (the artifact says), *explicit*
  (`report.xml@<sha>`) or *asserted* (`--commit`). Criteria can refuse asserted evidence.

**Not yet:** risks, waivers and verdicts are not read by the gate (the report says so). Evidence
other than JUnit and run records (SARIF, evaluation results) is proposed. Playwright's JUnit
reporter writes no `file` attribute, so a spec-file check reads *missing* until the report carries
one; the gate never guesses a binding.

---

## Coding agents: the doors, proposals and skills

Conjecture is built to be adopted by a coding agent on a developer's behalf.

```bash
conjecture skill install                     # .claude/skills/conjecture-*/SKILL.md
claude mcp add conjecture -- conjecture mcp  # the tools, over MCP (any MCP client works)
conjecture agent                             # the same operations as a JSON CLI
conjecture agent define --term ratchet
```

There are 17 operations: `project`, `survey`, `search_failure_modes`, `list_system_types`,
`get_failure_mode`, `list_categories`, `list_rules`, `get_rule`, `get_method`, `get_skill`,
`list_packs`, `list_concepts`, `define`, `propose`, `list_proposals`, `coverage` and
`list_verdicts`. Only `propose` writes, and only a proposal file under `.conjecture/proposals/`.
There is deliberately no accept operation. A person decides in the console, or with:

```bash
conjecture proposals list
conjecture proposals accept <id>        # or: reject <id> --note "…"
conjecture proposals apply <id> --dry-run   # an accepted proposal, written as a reviewable diff
```

An agent never copies the text of a repository's agent-instruction files into a proposal; it
cites their paths. Every operation is logged with the door it came through.

**The method.** A skill is the procedure for doing one stage of the assurance method well, in the
SKILL.md format coding agents load. Skills grow from practice: when work follows a procedure that
works, an agent proposes it as a skill and a person decides.

| Stage | Purpose | Skill |
|---|---|---|
| frame | know the system, its capabilities, boundaries and engineering discipline | `conjecture-adopt`, `conjecture-engineering-context` |
| baseline | which failure modes apply, and how far each is carried | `conjecture-adopt`, `conjecture-check-before-change` |
| diagnose | find what actually failed, at the earliest wrong layer, and name its class | none yet |
| seal | make the class unable to return: rule, check, links | `conjecture-check-before-change` |
| evidence | run the checks within a declared budget, keep the record | none yet |
| adjudicate | decide what each finding is, on its evidence | none yet |
| recommend | state residual risk and release readiness | none yet |

---

## Behavioural proof (the runner)

**Catch state-law breaks that still look fine in chat.** For agentic products with durable work
(claims, tickets, cases, multi-step operations), the question after each turn is whether the coded
rules still held: who owns the turn, what is pinned, and when ownership may yield. Getting the
wording right is not the question. Cognition is pinned or frozen so the check is repeatable. Test
the classifier separately; the runner asks whether, *given these labels*, the code kept the law.

Five concepts: **Script · Turn · Driver · Observation · Invariant.**

```bash
conjecture path-faithful --prove-bugs                     # a healthy run passes; three planted bugs fail
PYTHONPATH=src python proofs/run_external_http_proof.py --prove-bugs   # the system under test never imports Conjecture
```

```python
from conjecture_behaviour_runner import (
    ConjectureScript, DialogueTurn, InvariantSpec, CognitionPin, run_script, LlmMode,
)
from conjecture_behaviour_runner.path_faithful import MiniAppAdapter, MiniChatApp

# The mini-app's demo vocabulary: kind "cost_out", pin "workflow_id". Use your own ledger's strings.
script = ConjectureScript(
    script_id="demo", description="continue keeps the owner and the pin", conversation_id="c1",
    turns=[
        DialogueTurn(user_text="cost out the onboarding workflow",
                     pin=CognitionPin(task_intent="new_task", read_kind="cost_out"),
                     invariants=[InvariantSpec(kind="exclusive_owner", expected="cost_out"),
                                 InvariantSpec(kind="pin_present", expected="workflow_id")]),
        DialogueTurn(user_text="make the volume 10k", pin=CognitionPin(task_intent="continue"),
                     invariants=[InvariantSpec(kind="exclusive_owner", expected="cost_out"),
                                 InvariantSpec(kind="pin_equals", expected={"key": "workflow_id", "value": "wf_1"})]),
    ],
)
assert run_script(script, adapter=MiniAppAdapter(MiniChatApp()), llm_mode=LlmMode.STUB).passed
```

Drive your own app over HTTP with `contrib.http_json.HttpJsonAdapter` (dotted JSON paths for owner,
pins and outcome). The ledger can live anywhere (your database, LangGraph, Temporal), as long as
an adapter can project owner, pins and outcome after the turn. Step and trajectory invariant kinds,
cognition modes (`stub`, `freeze`, `record`) and candidate-scenario authoring are specified in
[docs/SPEC.md](docs/SPEC.md).

**What the runner will not do for you.** A turn with no pin gets no decision; the stub does not
invent one (your system, or your adapter, decides what that means). A freeze is replayed only into
the script and turn text it was recorded for. A script file that does not load fails the run and
appears in the JUnit report as an error. `conjecture run` stops a script that overruns its time
budget (`--max-seconds`, default 300). Each result says the environment its decisions came from:
`stub` (the check wrote them), `pinned_cognition` (a recorded model decision), `live_cognition`
(a model decided during the run); a run is only as real as its least real turn.

**Content evaluation** grades retrieval-backed answers stage by stage, so a failure names the stage
that broke. Retrieve (was the right source among the candidates?) and select (did it pick an
acceptable source, and never a forbidden one?) are checked by code. Answer (is it faithful and
relevant?) is checked by an LLM judge you bind, for example `contrib.deepeval_judge.DeepEvalJudge`
with your own model, so the calls go through your gateway and count against the run's budget.

```python
from conjecture_behaviour_runner import GoldenCase, case_script, run_script

case = GoldenCase("refund_window", "how long do I have to ask for a refund?",
                  primary="refund-policy", forbidden=("pricing-faq",),
                  judged={"faithfulness": 0.7, "answer_relevancy": 0.7})
result = run_script(case_script(case), adapter=my_adapter)   # your adapter fills the observation
```

---

## The console

`conjecture ui` serves a local web console in eight sections: Overview, Context (your system, its
engineering context and constitution, and proposals), Knowledge (the library, failure modes by
system type, the method and skills, the vocabulary), Assurance, Findings, Coverage (the ladder and
verdicts), Settings (integrations and agent access, including an MCP inspector) and Help.

**Run it locally.** The server binds `0.0.0.0` by default, and its HTTP API, including deciding
proposals and recording verdicts, is not authenticated. Bind it to loopback
(`CONJECTURE_UI_HOST=127.0.0.1` or `--host 127.0.0.1`) or put it behind your own authentication.
Do not expose it to a network you do not trust.

**Storage.** Without a database, the console reads your Git files, and records (verdicts, the
operation log) go to JSONL files under `.conjecture/`. With PostgreSQL, Git still owns the knowledge
and the database holds the operational records:

```bash
export CONJECTURE_DATABASE_URL=postgresql://conjecture:…@localhost/conjecture   # its own database and role
conjecture db upgrade        # Conjecture's own migration history
conjecture registry sync     # apply the Git files to the database (Git stays the authority)
```

Or, from a clone of this repository, run PostgreSQL and the console together (the console on
`127.0.0.1:8765`, your repository mounted read-only):

```bash
PROJECT_DIR=/path/to/your/repo docker compose -f /path/to/conjecture-behaviour-runner/deploy/docker-compose.yml up -d
```

---

## Host extensions

Some checks need your own code: an architecture audit of your agents, security scans, an inventory
of your tests and fixtures. A project declares them in the `host:` block of `conjecture.yaml`: a
driver, plus extension modules for the slots `quality`, `architecture_audit`, `security_scan`,
`inventory` and `snapshot`, and where their reports land. The package never names a host. Pages
whose extension is not declared say *not configured*.

---

## Where to go

| Need | Path |
|---|---|
| The vocabulary | [docs/ontology.md](docs/ontology.md) |
| Conversational systems: CAQ, the golden turn, the method as first practised | [docs/conversational-systems.md](docs/conversational-systems.md) · [docs/conversational-authority-quality.md](docs/conversational-authority-quality.md) |
| The behavioural runner's specification | [docs/SPEC.md](docs/SPEC.md) |
| Working on Conjecture with a coding agent | [AGENTS.md](AGENTS.md) |
| Contributing | [CONTRIBUTING.md](CONTRIBUTING.md) |
| Failure patterns and how to land one | [incidents/README.md](incidents/README.md) · [incidents/CATALOG.md](incidents/CATALOG.md) |
| Runnable examples | [examples/](examples/) |
| Script and candidate templates | [templates/](templates/) |

The platform's design specification (registries, method, ladder, gates, vocabulary) is maintained
alongside its first adopting project and is not yet published here. The code's docstrings cite its
sections.

## License

MIT. See [LICENSE](LICENSE).
