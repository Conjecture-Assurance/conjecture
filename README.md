# Conjecture

**Agentic Engineering Assurance**

**Correct answers are not sufficient evidence of a correct system.**

An agentic system can produce correct answers while violating its architectural boundaries,
exceeding its delegated authority, corrupting its state or failing to execute its commitments.

Conjecture is an open-source engineering assurance platform for AI agents and agentic systems.

Agentic systems bring together probabilistic cognition, knowledge, deterministic execution and
governed autonomy. Traditional software testing and model evaluation are necessary but insufficient
to establish confidence in how these components operate together.

Conjecture is grounded in an ontology of agentic system assurance. The ontology connects
architectural principles, laws, risks, failure modes, construction anti-patterns, controls,
verification requirements and evidence into one assurance model. A reusable body of engineering
knowledge is expressed through it, across four architectural domains: Cognition, Knowledge,
Operations and Governance.

Conjecture distinguishes what constitutes correct system behaviour from how a system is constructed
to achieve it. It provides reusable engineering knowledge without mandating a particular
architecture, framework or implementation pattern.

Rather than applying a universal checklist, Conjecture builds a contextual assurance model for each
system. It derives the engineering knowledge that applies from the system's architecture,
capabilities and operating boundaries. It then evaluates the available evidence, making explicit
what has been established, what has failed and what remains unknown. The evidence available never
narrows what applies.

**Conjecture determines what must be established, where it applies, what evidence is sufficient, and
whether that evidence supports the assurance claim.**

It runs its own behavioural verification through drivers your project supplies. It also brings in
evidence from your existing testing, evaluation, observability and security tools. Conjecture
assesses the engineering stack; it does not replace it.

![Conjecture reference model: what it assures, how it establishes confidence, how it sustains it, on the ontology and the body of knowledge](src/conjecture_behaviour_runner/static/reference-model.svg)

**Six questions**

| | Question | |
|---|---|---|
| 1 | **Correctness** | What must hold? |
| 2 | **Failure** | How could it break? |
| 3 | **Applicability** | Where does it matter? |
| 4 | **Verification** | How can we establish it? |
| 5 | **Assurance** | What does the evidence establish? |
| 6 | **Hardening** | How do we prevent recurrence? |

From knowledge to assurance, in five steps:
1. **Knowledge:** what is known about engineering correctness and failure.
2. **Applicability:** which of it is relevant to this system.
3. **Obligations:** what this system must establish. *(Proposed: today the applicable knowledge
   and its checks stand in for named obligations.)*
4. **Verification:** how those obligations are evaluated.
5. **Assurance:** what the available evidence actually establishes.

**What it does**

- **Knowledge it ships:** the ontology; foundation principles; a conversational pack (53 failure
  modes, plus an anti-pattern and a negative verification scenario); a risk registry for agentic AI
  (146 risks, cross-referenced to 31 public frameworks: OWASP LLM and Agentic, NIST AI RMF, 800-53
  and CSF, ISO 42001 and 23894, the EU AI Act, MITRE ATLAS, CSA MAESTRO, MAST and others); a catalog
  of 33 checks; and engineering risks, failure modes and construction anti-patterns.
- **Baseline, campaigns and posture:** a person accepts what is being assured as a numbered
  baseline; a campaign plans what must be established, gathers evidence, executes, assesses and
  records a decision; posture is where the system stands now. See
  [Baseline, campaigns and posture](#baseline-campaigns-and-posture).
- **Your system assurance model:** agents, capabilities, product surfaces, operating boundaries,
  and a stack inventory derived from the repository, with computed freshness.
- **What applies, and why:** each failure mode, risk and check is applicable, not applicable,
  undetermined or disputed, from what is declared, discovered and inferred. Missing context never
  improves a score.
- **Behavioural verification:** multi-turn scenarios run against the system through a driver your
  project supplies. Invariants are checked after every turn, model calls are budgeted, and each run
  is marked stub, pinned or live. Answers can be graded with DeepEval.
- **Evidence assessment:** JUnit test results, run records, SARIF scan results and CycloneDX
  inventories, judged on provenance, freshness, scope, completeness and sufficiency. Conjecture
  ingests and assesses security scan results; it does not run the scanners. Being covered is never
  the same as being established.
- **Governed adjudication and release gates:** findings adjudicated under the project's governance,
  and a CI gate that answers met, not met, insufficient evidence or undecidable.
- **Agent and developer interfaces:** CLI and MCP operations. Agents propose; decisions are taken
  under the organisation's governance, and nothing is applied without one. Today Conjecture reserves
  every decision on its own records for a signed-in person.

**How it differs from neighbouring tools**

| Category | The question it answers |
|---|---|
| Agent engineering | How do we build the system? |
| Agent orchestration | How do we execute and coordinate work? |
| Observability | What happened during execution? |
| Evaluation | How well does the AI perform? |
| Security | Where is the system vulnerable or exposed? |
| Testing | Does the implementation satisfy tested expectations? |
| **Engineering assurance** | **What justified confidence do we have in the system's integrity, and what remains unestablished?** |

Conjecture is not a superset of these tools. It consumes their evidence and connects it to
engineering obligations.

---

## What Conjecture assures

![Conjecture: the four domains it assures, and the six types of agentic system in its scope, with the maturity of each](docs/images/what-conjecture-assures.svg)

| Domain | What it covers |
|---|---|
| **Cognition** | Interpretation, reasoning, planning and decision integrity |
| **Knowledge** | Grounding, memory, context and information integrity |
| **Operations** | Execution, orchestration, continuity and resilience |
| **Governance** | Authority, autonomy, supervision, access and behavioural boundaries |

Agentic systems differ in how they orchestrate work, how much autonomy they grant and where
authority sits. Keeping a model's proposal apart from the code that commits a consequential act is
one example. It is a strong principle where a probabilistic decision leads to an irreversible
action, but it is one construction among several. Conjecture recognises the failure it guards
against without requiring every adopter to prevent it the same way. It assures the arrangement a
system declares: its orchestration, its autonomy levels and who holds authority over what.

---

## Scope and maturity

Scope is what Conjecture is designed to assure. Maturity is what it can assure today. They are
stated separately, so the scope is never read as a claim of coverage.

| System type | Typical concerns (scope) | Maturity today |
|---|---|---|
| **Conversational systems** | Turn ownership · intent continuity · memory hydration · conversation state integrity | **Most mature.** A pack of 53 failure modes, an anti-pattern and a negative verification scenario (`conversational_stateful`), behavioural verification, and the method as first practised (CAQ, see [docs/conversational-systems.md](docs/conversational-systems.md)) |
| Coding agents | Unintended code mutation · architectural degradation · test manipulation · unauthorised scope expansion | Identified: capabilities and concerns named; no pack yet |
| Autonomous task agents | Goal drift · runaway execution · false completion · unbounded resource consumption | Identified; no pack yet |
| Agentic workflows | Invalid state transitions · duplicate side effects · approval bypass · partial transaction failure | Identified; no pack yet |
| Multi-agent coordination | Delegation escalation · conflicting commitments · coordination deadlocks · uncontrolled agent proliferation | Identified; no pack yet |
| Computer-use agents | Incorrect interface interpretation · unintended actions · session loss · sensitive information exposure | Identified; no pack yet |

Types overlap, and a type is a way to browse. What decides whether a piece of knowledge applies to
a system is the system's declared capabilities, never its type. When a type counts as mature, the
runnable battery and the known gaps: [docs/MATURITY.md](docs/MATURITY.md).

### What is built, what is experimental, what is proposed

| Capability | Status |
|---|---|
| Project file (`conjecture.yaml`) and your own failure-mode registry | built |
| Packs of reusable failure modes (one ships: `conversational_stateful`, 53 modes and 2 related entries) | built |
| System types and capabilities: a capability decides whether a mode applies | built |
| Engineering context and a versioned constitution of rules | built |
| The ontology (156 concepts, typed relations, value domains, relation rules), checked against the code | built |
| The assurance ladder (named → governed → verified → evidenced) | built |
| Verdicts: a person's adjudications, append-only | built |
| Agent doors: one operation catalog over a JSON CLI and an MCP server | built |
| Proposals, and applying an accepted proposal as a reviewable diff | built |
| The assurance method (7 stages) and its skills | built; 5 of 7 stages have a skill so far (diagnose and adjudicate have none) |
| Release gates for CI/CD (JUnit and run-record evidence) | built (first slice) |
| Behavioural verification: multi-turn scripts, invariant checks, pinned cognition | built |
| Content evaluation: retrieve · select · answer | built |
| Local console (web UI) | built: local use only, see [Console](#the-console) |
| Optional PostgreSQL store for operational records | built |
| The scenario language (described paths compiled into scripts) and candidate discovery | experimental |
| Baseline versions, assurance campaigns (plan, evidence, execute, assess, decide) and the standing posture | built |
| A risk registry (146 risks, 31 frameworks); waivers, risk acceptances and release decisions | built |
| A decision-authority policy: who may take each class of decision (a person, a named role, or an agent under a named supervision mode), set by the organisation; until then every decision on Conjecture's records is a signed-in person's | proposed |
| SARIF and eval-result evidence · evidence stamped with its environment (the environments are named; stamping is not built) | proposed |
| Release readiness (gate decision plus residual risk) on one page | proposed |
| Packs for the other five system types | proposed |
| Conjecture as an agent other agents can talk to (A2A) | proposed |
| Architecture audit and security scans | need a host extension (`host:` block) |

"Experimental" means built and usable, but its shape may still change. "Proposed" means designed and
named but not built. The vocabulary marks each concept the same way.

---

## Knowledge-directed engineering assurance

Conjecture's knowledge comes in many kinds: principles, architectural invariants, laws, failure
modes, anti-patterns, threats, hazards, risks, controls and mitigation patterns. Assurance can start
from any of them: an invariant that must hold, a threat to resist, a hazard to contain, a failure
mode to prevent. No single kind is the centre. Each is connected to the checks and evidence that show
it is handled.

Whatever the starting point, one argument stays connected, from what must remain true to a release
decision:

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

Its operating rule applies to coding agents as much as to people: **an agent chooses the means,
the organisation's governance sets the standard, and code gives the verdict.** How the
organisation's agents work, as coders and in execution, and under which supervision, is the
organisation's governance: the project declares it (its engineering context, constitution, agents
and formations) and Conjecture assures it against evidence. Release criteria, risks, waivers and
verdicts are decided under that governance; agents read, and they propose. The gate's decision is
deterministic code and never a model's opinion.

---

## Continuous architectural and behavioural assurance

Assurance is not a single test pass. Conjecture assesses a system's architecture: its declared
capabilities, boundaries, engineering context and constitution of rules. It verifies the system's
behaviour with multi-turn checks, evaluations and scans. And it keeps both current as the system
changes: each finding gets a person's verdict, each verdict rests on evidence, and a release gate
binds that evidence to the commit being shipped. A gate is where continuous assurance meets your
pipeline. It is one point in that assurance, not the whole of it.

---

## How it is put together

One installation serves an organization: many projects, one operational database, shared identity.
Each project's assurance knowledge lives in its own Git repository, as YAML that is reviewed and
versioned with the code. The database records what happened when that knowledge was applied.

```mermaid
flowchart TB
    clients["Console · CLI · Agents and CI/CD"]
    svc["Application services<br/>authorization · project registry · storage"]
    db[("Operational records — one SQLite or PostgreSQL database<br/>projects · actors · proposals and decisions · change sets<br/>campaigns and test runs · verdicts · operations")]
    git["Governed knowledge — in each project's Git repository<br/>conjecture.yaml · constitution · failure modes · checks · journeys"]
    clients --> svc
    svc --> db
    svc --> git
```

Git governs; the database records; the platform connects the two. A repository is a unit of
engineering governance, a project a unit of assurance, an installation a unit of operational
persistence. Today the operational records are still files; [docs/STORAGE.md](docs/STORAGE.md) is
the design moving them into the database, and its status.

## Install

Conjecture is not published to a package index yet. Install it from a clone:

```bash
git clone https://github.com/Conjecture-Assurance/conjecture.git
cd conjecture
pip install -e .
```

The command is `conjecture`. The Python distribution is `conjecture-assurance`. The import name is
still `conjecture_behaviour_runner`, that of the project's first release; renaming it is planned,
with the old import name kept working.

Python 3.11 or later. The base install (`pydantic`, `PyYAML`, `SQLAlchemy` and `alembic`) runs
everything, with SQLite as the operational store: no database server to run. The `[platform]` extra
adds the PostgreSQL driver, for an installation that uses PostgreSQL instead
([docs/STORAGE.md](docs/STORAGE.md)). The other extras are `[scenarios]` (experimental scenario models),
`[deepeval]` (an LLM judge for content evaluation), `[control-plane]` (the conversation-control-plane
adapter) and `[dev]` (pytest).

---

## Adopt it in your repository

```bash
cd /path/to/your/repo
conjecture registry init --dir REPO [--include PATH] [--surface NAME] [--capability NAME=true|false ...]
                             # previews conjecture.yaml (+ a starter registry), writes only on --yes or a yes at the prompt;
                             # never overwrites, never commits. The console's Settings → Projects calls the same service
conjecture registry register --dir REPO   # an existing conjecture.yaml: validated and made known; nothing written into the repo
conjecture registry rename NAME --to NEW  # its conjecture.yaml, the known projects and the database row, together
conjecture registry delete NAME           # the project and everything this installation recorded for it (campaigns,
                                          # proposals, runs, decisions); previewed first, irreversible, an admin's in the
                                          # console; its repository and conjecture.yaml are not touched
conjecture registry check    # validates every file the project names; exits 1 on a problem
CONJECTURE_UI_HOST=127.0.0.1 conjecture ui --port 8765
```

**Workspaces.** Conjecture writes into a repository only inside a declared workspace, the same way
natively, in a container and in CI. `CONJECTURE_WORKSPACE_ROOTS` lists them (separated by `:`), each
`PATH` or `PATH=writable|readable|protected`; unset, your home directory is the one workspace,
writable. In a *writable* workspace the console and the CLI may initialize a project, apply an
accepted proposal and install the skills, each previewed with the files it writes and authorized by
its digest; a *readable* one is registered and read, never written; a *protected* one is never
written. Whatever is declared, Conjecture never writes through a symbolic link, outside the
repository, into `.git`, or into the code it is running. A writable filesystem is not permission.

`conjecture.yaml` is the project file, and Git owns it. Keep it at the root of your repository
or in its `.conjecture/` folder; every path it names resolves from the repository root either
way. Conjecture finds it from the working folder upward, or where `CONJECTURE_PROJECT` names it (a
file, or a folder holding one). A folder holding both is refused rather than guessed. In a
container, prefer `.conjecture/`: mount that folder writable to edit the file from the console,
and the rest of the repository stays read-only. A single mounted file stays bound to the file the
container started on, so after a Git checkout replaces it the console would see a stale copy.

A worked example:

```yaml
project: refunds-agent
system: Refunds agent
packs: [conversational_stateful]          # library knowledge you adopt
registries:
  - path: assurance/failure-modes.yaml     # your own failure modes
profile:
  access: white_box                        # white_box | grey_box | black_box
  capabilities: {persistent_task_state: true, executes_external_actions: true, delegates_to_other_agents: false}
engineering_context:
  - {path: AGENTS.md, kind: agent_instructions}         # cited by path, never copied
  - {path: assurance/constitution.yaml, kind: constitution}
release: assurance/release.yaml            # release criteria for the gate
agent_registry: {path: app/agents.py, symbol: AGENTS}   # where the system keeps its own list
agents:                                    # the system's own agents; `agents: []` says it has none
  - name: Refunds assistant
    tools: [lookup_order, issue_refund]
    skills:                                # the ways a person uses the agent, each with its tools or none
      - {name: Ask about a refund, tools: [lookup_order]}
      - {name: Request a refund, tools: [lookup_order, issue_refund]}
    prompts:                               # where each prompt lives, never its text
      - {key: refunds.system, role: system, where: prompt library}
```

```yaml
# assurance/failure-modes.yaml
entries:
  - id: refund_without_approval
    failure_mode: Refund issued without approval
    law: No refund above the limit is issued without a person's recorded approval.
    primary_domain: governance             # the responsibility it violates
    failure_family: Authority bypass
    verified_by: [tests/test_refunds.py]
    placement:                             # the classifications a person decided; the rest are draft
      primary_domain: {by: Jane, date: "2026-12-05", record: design review}
  - id: approval_prompt_loop
    type: anti_pattern                     # knowledge of its own, never counted as a failure
    name: Asking for approval again after it was given
    relations: [{type: makes_likely, to: refund_without_approval}]
```

```yaml
# assurance/constitution.yaml
rules:
  - id: code_owns_payments
    principle: The model proposes a refund; code decides and issues it.
    section: principle                      # principle | constraint | remediation | verification | practice | governance
    from: [AGENTS.md]                       # the declared document this rule codifies
    enforcement: required                   # required | recommended | advisory
    enforced_by: [tests/test_refunds.py]    # a file, a folder, or one test: path::Class::test
    guards: [refund_without_approval]       # the failure modes this rule prevents
```

Every failure mode carries its **provenance**, so you can always tell a pack's entry from your own.
Your project never changes a pack's definition silently. You relate your own knowledge to a pack's
entry by declaring it, in one of four ways:

| You want to | Declare |
|---|---|
| Keep the pack's entry and add your own form of it | a new id with `specialises: <pack id>` |
| Replace the pack's definition | `overrides: {id: <pack id>, reason: ...}` on an entry with the pack's id; it is shown as a conflict, with its reason |
| Leave an entry out | `exclude: [{id, reason}]` on the pack in `conjecture.yaml` |
| Bind your checks to the pack's entry | an entry with the pack's id and only `verified_by` |

An entry that reuses a pack's id any other way is a problem in `registry check`, and the pack's
definition stands. The profile's capabilities decide which modes apply: a capability you have not
declared is *unknown*, never *no*.

**Entries, classification and families.** A failure mode is one type of entry among several
(`type:` invariant, law, principle, anti-pattern, control, threat, vulnerability, exploit, hazard,
accepted behaviour, negative verification scenario); an entry of another type is complete without a
failure mode and is never counted as one. Each entry may name `related_domains`, a `scope` (otherwise
set from the capabilities it `requires`), and typed `relations`, which are served from both ends. A
classification is a **draft** until `placement` names who decided it and when, and every view says
so. A family is declared under `categories.families` with its own definition, boundary (`includes`,
`excludes`, `distinct_from`) and `status` (`proposed` until a person establishes it); it takes no
domain from its members, and whether it is populated, incident-backed or verification-ready is
computed.

Every key the file may hold, with its shape, is served by the agent operation `project_file_schema`
(`conjecture agent project_file_schema`); the capability keys are those `list_system_types` returns. A key
or capability outside them is reported by `conjecture registry check`.

Other keys: `categories` (your domains and families, inline or `{path: file}`), `engineering_context_parts` (the kinds of
context document you recognise), `skills` (where your own skills live, default `assurance/skills`)
and `host` (extensions for checks that need your code; see [Host extensions](#host-extensions)).

---

## The ontology

The Conjecture Ontology of Agentic System Assurance is the semantic foundation. People, coding
agents and models all speak through it. Conjecture holds it as data: 146 concepts, each with a
definition, typed relations and a **boundary** that separates it from the word it is most often
confused with. Some examples: a ratchet is not a regression test, a risk is not a failure mode, and a
verdict is a person's while a gate decision is computed by code. Each concept is marked *built*,
*declared by a project* or *proposed*, and tests check the ontology against the code, so it cannot
drift from what the system does.

It also states which relation may join which kinds of knowledge. A law, an invariant or a contextual
constraint *operationalizes* a principle (`rests_on`). It is *violated by* a failure mode
(`guards`). An anti-pattern *produces* a failure mode (`makes_likely`), and a control *prevents* or
*detects* one. A relation in a registry that no rule allows is a problem when the project loads.

The body of knowledge is expressed through the ontology, packs distribute it, and the assurance
engine applies it:

- **Foundation**: entries every project holds, such as the ten principles, each with one canonical
  id.
- **Packs**: compositions for one kind of system. A pack defines some entries and references others
  by id (`includes:`), along with catalog checks (`checks:`) and skills (`skills:`). Two adopted
  packs that name the same entry give one entry with two memberships, never two copies.
- **A project's registry**: its own entries, which may specialise, override or exclude a pack's.

Membership in a pack is not applicability, and applicability is not verification.

```bash
conjecture ontology define "failure mode"   # definition, relations both ways, boundaries
conjecture ontology list
conjecture ontology check                   # exit 1 if the ontology and the code disagree
```

The full reference is [docs/ontology.md](docs/ontology.md), generated from
`src/conjecture_behaviour_runner/knowledge/ontology.yaml`.

Code never matches a person's words against these definitions. `define` looks a concept up by its
exact key or label. An unknown term returns the whole list, for the asker (person or model) to
choose from by definition.

---

## Baseline, campaigns and posture

Four things are kept apart, because they answer different questions:

| | What it is | Question it answers |
|---|---|---|
| **Baseline** | A person accepting the declaration (the project file, the documents it binds, its engineering context) as a numbered version, recorded with the Git commit it was accepted at | What are we assuring? |
| **Posture** | An evaluation, computed now, of the accepted baseline over the whole scope under the project's policy | Where does the system stand? |
| **Campaign** | An undertaking with its own scope, policy, checks and acceptance rule | What must be established, this time? |
| **Execution** | An immutable record of what a campaign established, failed and left unproven, under which plan, baseline and software revision | What did we find? |

Posture and campaigns use one evaluator; a campaign is not a special posture, and posture is not a
campaign. Conjecture always reads the project file as it is on disk; the baseline is what a person
has accepted of it. Commit the file before accepting it, so the baseline names a revision.

**A campaign moves through six stages, each resting on the one before:** Baseline → Plan → Evidence
→ Execute → Assess → Decide. A plan is confirmed only against the accepted baseline. Evidence is
judged eligible or not, and a verification request asks someone for what is missing; a newer valid
result supersedes an older one on the same line of evidence. An execution goes out of date only
when something relevant to it changes. A stage whose prerequisite is not met is shown blocked,
never done.

**A decision never changes a result.** Waivers, risk acceptances and release decisions are recorded
beside it, naming who had the authority. Release can always be withheld or deferred; it is
authorised only on a current execution with every included obligation established, unless the
campaign's stated exception policy (`acceptance.release_exceptions`) lets a waiver or risk
acceptance cover what is open. The full model: [docs/console-assurance-lifecycle.md](docs/console-assurance-lifecycle.md).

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
one first-party evidence provider, behavioural verification, held to the same contract as any other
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

## Risk-informed assessment: risks, checks and evidence

Conjecture ships three things a project adopts rather than writes:

- **A risk registry** for agentic AI (`agentic_ai`: 146 risks, each with its threat, examples,
  mitigations, references into 31 public frameworks, and one of Conjecture's four domains: cognition,
  knowledge, operations, governance). The frameworks run from OWASP (LLM, Agentic, ASVS), NIST (AI
  RMF, 800-53, CSF, the generative AI profile) and ISO (42001, 23894) to the EU AI Act, MITRE ATLAS,
  CSA MAESTRO, the MAST multi-agent failure taxonomy, Microsoft's agentic failure modes, SOC 2 and the
  frontier-safety frameworks. A framework a risk cites is a reference, not a claim of conformance;
  MAST's multi-agent failures are cited by risks, and a multi-agent pack of failure modes is not yet
  written.
- **A check catalog** (`checks/catalog.yaml`, 33 checks across security, safety and reliability).
  Each says what it **verifies**, the failure modes it **exercises**, the weaknesses it **detects**
  and the risks it **contributes to** — partial assurance, never "covers". It names the kind of
  evidence that counts, the tools whose results count, its pass rule, how fresh the evidence must be,
  and the capabilities a system must have for it to apply.
- **Evidence judgement.** A check passes only when its evidence holds on five tests: provenance
  (where it came from), freshness, scope (what it covered), completeness (the run or scan finished)
  and sufficiency (it meets the pass rule). A pass inferred from a run that lists only its failures
  is not accepted unless the project says so (`assessment: {accept_inferred: true}`).

A project binds catalog checks to its own tests, scans and reviews, and may declare checks of its own:

```yaml
risk_registries: [agentic_ai]
checks:
  - {uses: tenant_isolation, test: tests/test_tenant_isolation.py}
  - {id: python_dependencies, uses: dependency_audit, scan: pip-audit}
  - {uses: external_pen_test, review: an outside pen test against the deployed system}
```

`risk_registries` names installed registries by name and the project's own registers by folder: a
path with a slash, relative to the project root, holding a `risks.yaml` in the same format (and,
optionally, a `crosswalk.yaml`). Two adopted registries may not share a risk id, since a check
names a risk by id alone; a clash is reported as a problem rather than resolved by load order.

**Where a check applies** is decided from three sources: what the project declares, what discovery
observed (once a person accepts it), and what the declaration's own structure implies (an agent that
hands work to another delegates). A check is *applicable*, *not applicable*, *undetermined* or
*disputed* (declared absent, found present). Undetermined and disputed checks stay in the count:
missing context never improves a score.

**Coverage is not the same as assurance.** Each lens reports both: how many applicable checks are
**covered** by a binding, and how many are **established** — their evidence holds.

**You run the scanners; Conjecture judges the evidence.** Conjecture installs and runs no scanner.
Run the tools your project chose, with SARIF output, and file each log in `.conjecture/scans/` (or
have a coding agent call `file_scan_results`, stating who ran it and what was scanned). Each finding
is mapped to the adopted risks by its code — a CWE, an OWASP LLM or OWASP agentic identifier — never
by its wording.

---

## The stack inventory

Conjecture reads the system's technology stack from the repository's own files: Python
requirements and `pyproject.toml`, npm `package.json`, Dockerfiles, Docker Compose files and
Terraform. It writes a CycloneDX 1.5 inventory, grouped into runtimes and images, frameworks,
models and agents, data, identity and secrets, observability, cloud and network, and deployment
units.

```bash
conjecture stack scan                                   # show the stack
conjecture stack scan --write assurance/stack.cdx.json  # write it (only when the stack changed)
conjecture stack check                                  # exit 1 when it is stale, naming the file
```

```yaml
# conjecture.yaml
stack: {path: assurance/stack.cdx.json, exclude: [vendor]}
```

**Kept current without a schedule.** The inventory records a fingerprint of every file it was
read from. Each time it is read, Conjecture compares those fingerprints with the files as they are
now: the inventory is *current* when none has changed and no manifest has appeared, and *stale*
otherwise, naming what moved. Run `conjecture stack check` in CI or a pre-push hook to fail when
it is stale. Initializing a project writes its inventory along with `conjecture.yaml`. An
inventory written by syft or cdxgen in CycloneDX JSON is read the same way, though without that
record of its source files, so only its date can be shown.

Packages can come from cdxgen instead (`stack: {path: …, packages: cdxgen}`, or
`conjecture stack scan --packages cdxgen`). cdxgen reads lockfiles, so the inventory names every
installed package and the dependency graph between them; Conjecture still reads the images,
deployment units and cloud resources itself, adds each known component's role, and records the
lockfiles so a change to one makes the inventory stale. A package a manifest declares that cdxgen
did not resolve (no lockfile names it, or the lockfile is stale) is kept from the manifest and
marked unresolved. cdxgen is optional (`npm install -g @cyclonedx/cdxgen`, or `CONJECTURE_CDXGEN`);
`--packages-from <file>` reuses an inventory it already wrote, and `stack check` never needs it.

---

## What Conjecture reads

An integration is a format Conjecture consumes. A tool is supported when it writes one of these.
Conjecture runs its own behavioural proofs through a driver your project supplies, and can grade
answers with DeepEval; for everything else it reads the evidence your tools produce, and judges it.

| Format | Evidence of | Written natively by | Where Conjecture reads it |
|---|---|---|---|
| JUnit XML | test results | `pytest --junitxml`, Playwright's junit reporter, Jest (`jest-junit`), most CI test steps | `conjecture gate --evidence report.xml@<commit>` |
| Conjecture run record (JSON) | a run that lists what failed or errored, with commit, time and mode | the regression runner and scenario driver | `conjecture gate --run-record run.json` |
| SARIF 2.1.0 | scan findings, mapped to risks by CWE and OWASP codes | Semgrep `--sarif`, CodeQL, gitleaks `--report-format sarif`, osv-scanner `--format sarif`, Bandit `-f sarif` (`bandit[sarif]`), ZAP's `sarif-json` report | `.conjecture/scans/*.sarif`, or `file_scan_results` |
| Conjecture scan report (JSON) | triaged findings with tool, rule, severity and weakness codes | a host extension that runs scanners | the host's `security_scan_*.json` |
| CycloneDX JSON (1.4–1.6) | the technology stack | `conjecture stack scan`, syft, cdxgen | `stack:` in `conjecture.yaml` |
| Conjecture project files (YAML) | the system, its knowledge, rules, checks and release criteria | people, and accepted proposals | `conjecture.yaml` and the files it names |

Not read today: pip-audit JSON, npm audit JSON, SPDX SBOMs, ZAP XML or HTML,
OpenTelemetry traces, LangSmith runs. Conjecture writes a summary of an eval report to MLflow and
reads nothing back. For a dependency audit in SARIF, use osv-scanner.

---

## Coding agents: the doors, proposals and skills

Conjecture is built to be adopted by a coding agent on a developer's behalf.

```bash
conjecture skill install                     # .claude/skills/conjecture-*/SKILL.md
claude mcp add conjecture -- conjecture mcp  # the tools, over MCP (any MCP client works)
conjecture agent                             # the same operations as a JSON CLI
conjecture agent define --term ratchet
```

There are 49 operations (`conjecture agent` lists them). Most read: the project and `status`,
`survey`, failure modes, rules, packs, risk registries, the ontology (`define`), the method and its
skills, the stack inventory, journeys, `runnable_checks` and `get_test_run` (what the Test & Eval engine can run, and what a run showed), campaigns (`list_campaigns`, `get_campaign`: status, plan, baseline, executions and open verification requests), `test_regime` (the system's own tests and what each is
mapped to), `risk_test_plan`, coverage, verdicts, `match_symptoms` (the failure modes a recorded trajectory met, named by code from each mode's symptom condition, citing turn and field) and `alignment` (how the project's rules
correspond to the foundation obligations that apply, in both directions). 14 write, and
none of them decides anything: `propose`, `propose_journey`, `submit_claims`, `open_change_set` and
`add_to_change_set` file proposals; `assess_alignment` records one consolidated alignment assessment
and files only its conflicts and judgment calls, as one change set; `withdraw_proposal` takes back an agent's own waiting proposal and
`reconcile_proposals` marks superseded the ones the project's sources already establish; `observe_capability`, `observe_surface` and `note_gap` file
discovery observations, which are proposals too; `request_test_run` asks the Test & Eval engine to run a check by a command a person accepted, and
`stop_test_run` stops a run an agent asked for; `file_scan_results` keeps a scan log under
`.conjecture/scans/`. Proposals are kept in the installation's database (proposals written as files
under `.conjecture/proposals/` before it are imported on first use). None of them records a verdict
or edits the project.

**Discovery.** The declaration in `conjecture.yaml` is a claim. Ask the coding agent to run
discovery (`conjecture-discover`): it reads `discovery_contract`, reads the code, and reports each
capability as present, absent or uncertain, each way into the system under a declared product
surface or as undeclared, and what it could not settle, citing files inside the scope. The tools'
values come from the ontology and the taxonomy, and every observation is checked before it is
filed. Once a person accepts them, Conjecture reconciles them with the declaration (agrees,
discrepancy, undeclared, not yet observed). An accepted observation can widen which failure modes
apply, never narrow them.
There is deliberately no accept operation. A person decides in the console, or with:

```bash
conjecture proposals list
conjecture proposals accept <id> --as ana   # asks for ana's console password; or: reject <id> --note "…"
conjecture proposals apply <id> --dry-run   # an accepted proposal, written as a reviewable diff
```

A proposal that replaces an earlier one names it (`supersedes`); accepting the replacement marks
the earlier one superseded, so two are never left live for one decision. Proposals that belong together are filed as one change set, each naming the step it follows; the Review inbox shows the set as one card and refuses a step decided out of order.

**What is missing.** `conjecture status` (the agent's `status` operation, and a card on Posture
and the system's Overview) lists, from the record, what stands between the project and numbers
that mean something: the system described, the project file committed, proposals decided and
applied, checks bound to evidence, discovery done, a campaign executed on the current project.
Each step names who acts (you, or an agent), the skill that does it and where in the console.
Every skill starts from it, so an agent resumes where the last session stopped. A 0% figure with
no check bound means no evidence, not failure.

An agent never copies the text of a repository's agent-instruction files into a proposal; it
cites their paths. Every operation is logged with the door it came through.

**The method.** A skill is the procedure for doing one stage of the assurance method well, in the
SKILL.md format coding agents load. Skills grow from practice: when work follows a procedure that
works, an agent proposes it as a skill and a person decides.

| Stage | Purpose | Skill |
|---|---|---|
| frame | know the system, its capabilities, boundaries and engineering discipline | `conjecture-adopt`, `conjecture-discover`, `conjecture-engineering-context` |
| baseline | which failure modes apply, and how far each is carried | `conjecture-adopt`, `conjecture-check-before-change` |
| diagnose | find what actually failed, at the earliest wrong layer, and name its class | none yet |
| seal | make the class unable to return: rule, check, links | `conjecture-check-before-change` |
| evidence | run the checks within a declared budget, keep the record | `conjecture-assess-risks`, `conjecture-test-and-eval` |
| adjudicate | decide what each finding is, on its evidence | none yet |
| recommend | state residual risk and release readiness | none yet |

---

## Behavioural verification

Behavioural verification checks what a system did across a multi-turn interaction, not only what it
said. Conjecture's runner plays a script against your system through its real surface and checks,
after each turn, that the stated rules still held. It catches failures that still look fine in the
conversation: for agentic products with durable work (claims, tickets, cases, multi-step operations),
the question after each turn is who owns the work, what is pinned, and when ownership may yield.
Getting the wording right is not the question. The model's decisions can be pinned or frozen so the
check is repeatable. Test the model's classification separately; the runner asks whether, *given
these decisions*, the system kept its rules.

Behavioural verification is a technique, not a lens. What a script challenges and asserts decides
which lens its evidence serves. Today's scripts assert authority and continuity laws (who owns the
work, what stays pinned) on conversational systems. A script whose turn attempts an injection that
must be refused would serve the security lens, once evidence records that its challenge was
adversarial (proposed). Driving a product through its UI is a different technique: Conjecture
defines the step grammar and the run budget, and the browser driver (Playwright, Cypress) is yours.

Five concepts: **Script · Turn · Driver · Observation · Invariant check.** An invariant check is how
the runner checks an invariant (knowledge) against what it observed; script files list them under
`invariant_checks`, and the earlier `invariants` key and names keep working.

```bash
conjecture path-faithful --prove-bugs                     # a healthy run passes; three planted bugs fail
PYTHONPATH=src python proofs/run_external_http_proof.py --prove-bugs   # the system under test never imports Conjecture
```

```python
from conjecture_behaviour_runner import (
    ConjectureScript, DialogueTurn, InvariantCheckSpec, CognitionPin, run_script, LlmMode,
)
from conjecture_behaviour_runner.path_faithful import MiniAppAdapter, MiniChatApp

# The mini-app's demo vocabulary: kind "cost_out", pin "workflow_id". Use your own ledger's strings.
script = ConjectureScript(
    script_id="demo", description="continue keeps the owner and the pin", conversation_id="c1",
    turns=[
        DialogueTurn(user_text="cost out the onboarding workflow",
                     pin=CognitionPin(task_intent="new_task", read_kind="cost_out"),
                     invariants=[InvariantCheckSpec(kind="exclusive_owner", expected="cost_out"),
                                 InvariantCheckSpec(kind="pin_present", expected="workflow_id")]),
        DialogueTurn(user_text="make the volume 10k", pin=CognitionPin(task_intent="continue"),
                     invariants=[InvariantCheckSpec(kind="exclusive_owner", expected="cost_out"),
                                 InvariantCheckSpec(kind="pin_equals", expected={"key": "workflow_id", "value": "wf_1"})]),
    ],
)
assert run_script(script, adapter=MiniAppAdapter(MiniChatApp()), llm_mode=LlmMode.STUB).passed
```

This example uses stub cognition: each turn's decision is written into the script. It establishes
that the deterministic implementation handles the supplied decision correctly (who owns the work,
what stays pinned). It does not establish that a live model would make that decision on its own;
that takes pinned or live cognition.

Drive your own app over HTTP with `contrib.http_json.HttpJsonAdapter` (dotted JSON paths for owner,
pins and outcome). The ledger can live anywhere (your database, LangGraph, Temporal), as long as
an adapter can project owner, pins and outcome after the turn. Step and trajectory invariant-check kinds,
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

`conjecture ui` serves a local web console that follows the assurance cycle: **Posture** (where the
system stands now, against the accepted baseline), **System & Baseline** (the system under assurance,
its engineering context, adopted knowledge and verification regime, and accepting a baseline),
**Campaigns** (each campaign a workspace through its six stages), **Review** (every decision waiting
on a person: proposals, baseline changes, governance), the **Knowledge Library**, **Settings**
(projects, the project file, integrations and agent access, including an MCP inspector) and **Help**.

It is plain HTML, CSS and JavaScript shipped inside the package (`static/console/`), with no
framework and no build step: installing Conjecture is still only `pip install`. The page asks the
server for everything it shows through the same JSON API agents use; why, and when that would
change, is in [docs/adr/0001](docs/adr/0001-console-frontend-architecture.md).

**Sign-in.** The console asks for a user name and password. The first sign-in to a new
installation creates `admin` / `admin`, and the console says so until it is changed. **Account**
(beside Sign out) changes your password and adds another person; `conjecture user password <name>`
does both from a terminal. A decision made in the console is recorded as made by whoever signed in.

**Roles.** Sign-in says who someone is; a role says which decisions are theirs: **reviewer**
(decides proposals in Review), **assurance owner** (accepts the baseline, confirms plans, executes,
asks for verification, records waivers), **verifier** (returns requested evidence), **release
authority** (records release decisions) and **admin** (adds people, gives roles). An admin gives
roles on the Account page; the first user holds them all, and a decision a person holds no role for
is refused with who does. A campaign's next step names the people who hold its role.

**What waits for you.** The Review entry in the navigation carries the count of decisions waiting
and of verification requests addressed to you, wherever you are. A campaign names only the waiting
proposals that would change what its plan uses. A verification request goes to whoever does the
work: the project's coding agent (which lists its open requests with the `verification_requests`
operation and records the run under the request's id) or a named person.

**Agents propose; today a person decides.** The agent doors (`conjecture agent`, MCP) have no operation that
accepts, rejects or applies, and what an agent files is recorded as an agent's whatever name it
gives: it cannot file as a person or as Conjecture's own discovery agent. A decision is made by a
signed-in person in the console, or from the CLI with `--as <name>` and that person's console
password (`--accepted-by <name>` likewise when initializing from a proposal).

**Local-only.** The console is a developer tool for your own machine, and signing in does not
change that. So it is held to this machine:

- It binds `127.0.0.1` by default. Binding any other address is refused unless you pass
  `--allow-network` (or set `CONJECTURE_UI_ALLOW_NETWORK=1`), and then it prints a warning. In a
  container it must bind `0.0.0.0` inside, so publish the port on loopback only
  (`127.0.0.1:8765:8765`), never on a network interface.
- A request whose `Host` is not a loopback name is refused, so a web page cannot reach the console
  by pointing a DNS name at 127.0.0.1. Add a name on purpose with `CONJECTURE_UI_ALLOWED_HOSTS`.
- A write carrying a browser `Origin` from anywhere but loopback is refused, so another site open
  in the same browser cannot post to it.
- Files are served by id from the console's own folders; an id that is a path is answered as not
  found.

A hosted console, with roles and tokens for agents and pipelines, is on the roadmap, not in v1.

**Storage.** Git owns the knowledge (your `conjecture.yaml`, registries, constitution). What
happens to it (proposals, change sets, decisions, verdicts, the operation log, sign-in) is kept in the
installation's own database, outside any repository: an embedded SQLite file in the application data
directory (`~/.local/share/conjecture` on Linux; set `CONJECTURE_HOME` to move it), or PostgreSQL
when you set `CONJECTURE_DATABASE_URL`. The CLI and the console use the same one. Design:
[docs/STORAGE.md](docs/STORAGE.md).

```bash
conjecture store status                # where the database is, what this project holds there
conjecture store migrate               # import proposals still kept as files (repeatable)
conjecture store export ./history      # this project's history, as versioned files with digests
conjecture store import ./history      # ...into another installation, SQLite or PostgreSQL
export CONJECTURE_DATABASE_URL=postgresql://conjecture:…@localhost/conjecture   # optional: PostgreSQL
conjecture registry sync     # apply the Git files to the database (Git stays the authority)
```

Verdicts, the operation log and recorded test runs are kept there too; the JUnit a run was read
from is kept in the installation's artifact store (`<home>/artifacts/`), and so is the console's
list of projects and every campaign with its executions. Records written as files before the
database are imported the first time they are read (or by `conjecture store migrate`); the files
are left in place for you to remove.

Or, from a clone of this repository, run the console in a container: one service, its database on a
volume, the console on `127.0.0.1:8765` and your repository mounted read-only:

```bash
PROJECT_DIR=/path/to/your/repo docker compose -f /path/to/conjecture/deploy/docker-compose.yml up -d
```

---

## Host extensions

Some checks need your own code: an architecture audit of your agents, security scans, an inventory
of your tests and fixtures. A project declares them in the `host:` block of `conjecture.yaml`: a
driver, plus extension modules for the slots `quality`, `architecture_audit`, `security_scan`,
`inventory` and `snapshot`, and where their reports land. The package never names a host. Pages
whose extension is not declared say *not configured*.

---

## Where Conjecture came from

Conjecture began as a multi-turn behaviour runner for conversational agents, published as
`conjecture-behaviour-runner` 0.1.7 on 2026-11-12. That work is all still here: behavioural
verification, and CAQ (Conversational Authority Quality), the practice for conversational systems
that became the platform's first and most mature pack. Everything the platform now does in general,
it first did there:

| What CAQ built | What it is in the platform |
|---|---|
| Doctrine for conversational systems (the Control Plane SDK's anti-patterns) | principles and anti-patterns |
| The failure-mode registry, and a catalog of incident patterns | the `conversational_stateful` pack (55 modes) and `incidents/` |
| Unit ratchets and contracts | static checks |
| Scripts, freezes and candidate scenarios | behavioural verification |
| The coverage battery and the surface × failure-mode matrix | evidence on the assurance ladder |
| Author → Runner → Verdict | proposal → run → finding → verdict |
| The Quality Console | the assurance console |
| The golden turn (stages 0–6 + 5b) | where to look first when a conversational mode burns |

The method it practised is the platform's method: start from a failure mode; diagnose by root and
stage before patching; carry a path from open trajectory to sealed pattern; turn every real failure
into a pattern. The full account, including where each Quality Console view now lives and what the
next system type needs before it is called mature, is
[docs/conversational-systems.md](docs/conversational-systems.md).

---

## Where to go

| Need | Path |
|---|---|
| The vocabulary | [docs/ontology.md](docs/ontology.md) |
| Conversational systems: CAQ, the golden turn, the method as first practised | [docs/conversational-systems.md](docs/conversational-systems.md) · [docs/conversational-authority-quality.md](docs/conversational-authority-quality.md) |
| Behavioural verification: scripts, invariants and the runner | [docs/SPEC.md](docs/SPEC.md) |
| Working on Conjecture with a coding agent | [AGENTS.md](AGENTS.md) |
| Contributing | [CONTRIBUTING.md](CONTRIBUTING.md) |
| Who decides, and how a change reaches `main` | [docs/GOVERNANCE.md](docs/GOVERNANCE.md) |
| Reporting a vulnerability | [SECURITY.md](SECURITY.md) |
| Conduct | [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) |
| What changed in each release | [CHANGELOG.md](CHANGELOG.md) |
| Failure patterns and how to land one | [incidents/README.md](incidents/README.md) · [incidents/CATALOG.md](incidents/CATALOG.md) |
| Runnable examples | [examples/](examples/) |
| Script and candidate templates | [templates/](templates/) |

The platform's design specification (registries, method, ladder, gates, vocabulary) is maintained
alongside its first adopting project and is not yet published here.

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE). Releases up to 0.1.7, published as
`conjecture-behaviour-runner`, were licensed under MIT.
