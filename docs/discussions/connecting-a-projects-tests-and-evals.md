# Test & Eval: connecting a project's tests and evals

**Status: slice 1 is built (2026-12-27); how to use it is in [test-and-eval.md](../test-and-eval.md). Slices 2 to 5 are
proposed.** It answers step 5 of
[existing-regimes-targets-and-campaigns.md](existing-regimes-targets-and-campaigns.md) §1a, "let me
run those suites and bring the results back". It builds on the verification request
([console-assurance-lifecycle.md](../console-assurance-lifecycle.md) §7).

## 1. The problem

A person wants one place to see every test and eval, start them, and see what the results
establish. Conjecture can read results, but a person cannot start a project's own tests from it.

Every project tests differently: pytest, Jest, an eval framework, a script, a CI workflow, a coding
agent. Conjecture cannot import each project's harness, and a project should not have to rewrite its
harness for Conjecture. So the connection must be a small contract that any project can meet.

## 2. The proposal in one paragraph

**The project declares how its tests are started and what they return. Conjecture sends a request;
something on the project's side runs it and returns the evidence under the request's id.** That
something can be a command, a CI workflow or an agent. The request, the evidence and the judging are
the same in all three cases. Conjecture never imports the project's code to do this.

```
 Person clicks Run ──► request (what, which commit, budget)
                          │
          ┌───────────────┼────────────────┐
       command            CI             agent         how the project says it runs
          └───────────────┼────────────────┘
                          ▼
       results in a standard format, under the request's id
                          ▼
       evidence ──► checks, failure modes, posture
```

## 3. What exists, and what is missing

| Part | Today | Missing |
|---|---|---|
| What proves what | `checks` and `verified_by` in `conjecture.yaml` bind tests to checks and failure modes | Nothing |
| How to start a test | — | **No declaration.** The file names the test, never how to run it |
| Asking for a run | Verification requests, with an id, a commit and an assignee | They need a campaign; a person cannot simply re-run a check |
| An agent picks it up | The `verification_requests` operation and the `conjecture-assess-risks` skill | Nothing starts the agent; it sees the request when someone next runs it |
| A script or CI picks it up | — | **Nothing listens for requests** |
| Returning results | JUnit (`conjecture evidence record --correlation`), SARIF (`file_scan_results`) | No eval format. SARIF returns under no request. The console's own project is refused by `evidence record` and must supply its own run catalog |
| Progress | — | A request is open or returned; "running" and "could not run" cannot be said |

## 4. The declaration

A new block in `conjecture.yaml`. The field names are for discussion.

```yaml
test_eval:
  - id: unit
    kind: test
    start: {command: [.venv/bin/python, -m, pytest, "{tests}", "--junitxml={out}"]}
    returns: junit
    limits: {seconds: 600}

  - id: nightly
    kind: test
    start: {ci: github, workflow: nightly.yml}
    returns: junit
    limits: {seconds: 7200}

  - id: answer-quality
    kind: eval
    start: {command: [.venv/bin/python, -m, evals.run, --suite, "{suite}", --out, "{out}"]}
    suites: [glossary, routing]
    returns: eval-result
    limits: {seconds: 1800, usd: 2.00}

  - id: pen-test
    kind: scan
    start: {agent: coding_agent, skill: conjecture-assess-risks}
    returns: sarif
```

- `{tests}`, `{suite}` and `{out}` are the only things Conjecture fills in. A value for `{tests}`
  must already be named in the project file; it is never free text.
- A check needs no change. It names its test, and the entry is found by kind. It names one
  (`test_eval: unit`) only when two could apply.
- `limits` is required, with `usd` for anything that calls a paid model.
- `host.driver`, `host.extensions` and `journeys.driver` keep working. They remain the deeper
  integration, for a project that wants Conjecture to drive conversations through its code.

## 5. Three ways to run

| | Command | CI | Agent |
|---|---|---|---|
| **Best for** | Fast checks on this machine | The full suite, on a clean machine | Work needing judgement: a pen test, a missing test |
| **Who starts it** | The project's Test & Eval engine (§6) | The same engine, by triggering the workflow | The same engine, by starting the agent's own command; or the agent finds the request when next used |
| **Who returns it** | The engine | The engine fetches the job's result file | The agent, through the operations it has today |
| **Code tested** | The working tree | A pushed commit | Whichever the request names |

The agent in this table does the work itself. In §13 the same coding agent chooses and explains, and the engine runs.
An agent's own statement that something passed is never evidence. It returns the same result file a
command would.

## 6. The Test & Eval engine

`conjecture test-eval`, shipped with Conjecture and the same for every project. A person starts it in the
project's folder, in the project's own environment. It:

1. reads the project file and takes the open requests for that project;
2. starts the declared command, workflow or agent, within its limits;
3. reports queued, running, finished or could not run, and can be stopped;
4. returns the result file under the request's id.

The console stays unable to run programs. If no engine is connected, the page says so and shows the
command to start one. It does not offer a button that cannot work.

**Safety.** The project file now names commands, so changing it can change what runs on a machine:

- Commands are lists of arguments and never go through a shell.
- The engine runs only declarations a person has accepted. A changed or new one is shown and must be
  accepted first, as a baseline change is today.
- An agent may propose a declaration. It may not accept one.
- The engine takes requests from a signed-in person on the local console, or from the project's coding agent working
  on that person's question (§13). It refuses anything outside the accepted declarations and their limits, whoever asks.
- Credentials stay in the project's environment. They are never in the file, a request or a result.

## 7. What comes back

| Kind | Format | Why |
|---|---|---|
| Test | JUnit XML | Most test runners write it |
| Scan | SARIF | Most scanners write it |
| Eval | `conjecture-eval-result/1` (new, small JSON) | Evals need more than pass or fail |

An eval result holds, per case: id, score, threshold, outcome, and how many times it was run. For the
whole run: suite, model, prompt version, commit, tokens and cost. Prompts and answers stay out unless
the project chooses to include them. An existing eval framework needs a short converter, not a
rewrite.

Every result records the commit, whether there were uncommitted changes, the request and the declaration it ran.
**A partial run updates only the checks it ran**, and never stands for the whole suite.

"Could not run" is not a failure and not a pass. It leaves the check as it was and says why.

## 8. What the person sees: Tests & evals

- **At the top:** for each group (safety, security, reliability, regression, evals), the result, its
  age, and the commit it tested, with how far that is behind the current one.
- **Run** on a group, a check or a failure mode. A run that costs money shows its limit first.
- **Failure modes by standing:** failing, unproven, out of date, proven; each with its tests.
- **Runs in progress**, with Stop, and what each run changed.

Navigation was settled with care: today it leads with Posture, and this page would sit beside it.

## 9. Connecting a new project

A new skill, `conjecture-connect-tests`, does for tests and evals what `conjecture-adopt` does for the project
file:

1. The coding agent reads the repository's test configuration, scripts and CI workflows.
2. It proposes the `test_eval` block, and which existing tests bear on which failure modes.
3. A person reviews and accepts.
4. `conjecture test-eval check` runs one small test per entry and confirms the result comes back.

The target: an ordinary pytest or Jest project connects **without writing any code**.

## 10. Order of work

| Slice | Delivers | Done when |
|---|---|---|
| **1. The round trip** | `test_eval` with `command` and JUnit; requests without a campaign; the engine; one Run button per check | One check re-runs from the console on two unrelated projects, with no code specific to either |
| **2. The page** | Tests & evals, with groups, failure modes by standing, age and commit | A person answers "what is failing, and how old is this?" from one page |
| **3. CI and scans** | `ci` start and fetch; SARIF returned under a request | The nightly result arrives without anyone fetching it |
| **4. Evals** | The eval format, cost limits, one converter | An eval suite runs from the page and stops at its limit |
| **5. The skills** | The connect skill (§9); the Test & Eval skill (§13); starting a coding agent for a request | A new project connects through its agent, and a person asks "test the approval flow and tell me what is wrong" and gets an answer resting on recorded runs |

Slice 1 is tested on Conjecture itself, on its first adopting product, and on a small JavaScript
example, so that nothing about one project leaks into the contract.

## 11. Not proposed

- A plug-in framework, or importing a project's harness into Conjecture.
- A scheduler. CI already has one.
- Conjecture choosing which tests a project should run without a person asking.

## 12. Decisions needed

| # | Question | Recommendation |
|---|---|---|
| 1 | Does Conjecture start runs at all? Today the skill says "You run the tools; Conjecture keeps the evidence" | **Yes, by request.** The project's side still runs them, so the principle holds |
| 2 | Is the first way to run a command, CI or an agent? | **A command.** It is the simplest and costs nothing. An agent can use the same request later |
| 3 | Must a run belong to a campaign? | **No.** Re-running a check is everyday work. A campaign can still ask for one |
| 4 | Does a run on uncommitted code count towards posture? | **No.** Show it as "your working copy", beside the posture |
| 5 | Our own eval format, or adopt a framework's? | **Our own, very small**, with converters, so no project must adopt a framework |
| 6 | What do we call it? "Runner" already names the part that plays conversation scripts | **Decided 2026-12-27: Test & Eval**, kept distinct from the Runner. The ontology defines both terms before anything is built |
| 7 | Does Conjecture build its own Test & Eval agent? | **Decided 2026-12-27: no, not now.** The project's coding agent already reasons and calls tools; it needs the engine and a skill (§13). Our own agent only if people need this without a coding agent, for example from the console |

## 13. The coding agent decides and explains, the engine runs, a person accepts

A person deals with an agent, not with an engine. They ask their coding agent to "test the approval flow and tell me
what is wrong". It follows the Test & Eval skill and asks the engine to run.

| Part | What it is | In Test & Eval |
|---|---|---|
| **Agent** | A reasoner: a model in a reasoning pattern (a loop, ReAct, a graph) that calls tools. It may use skills | The project's own coding agent |
| **Skill** | A procedure in its own `SKILL.md`: the steps an agent follows | `conjecture-test-and-eval`, built |
| **Engine** | Code | Runs the tests, built |
| **LLM call** | One prompt, one reply | None needed |

```
 Person ──► coding agent + skill ──► engine ──► recorded results
   ▲              │                                   │
   └── accepts    └───── reads and explains ◄─────────┘
```

What decides whether a job belongs to the agent or to code: does it need judgement, or must it come out the same
every time?

| Job | Judgement or deterministic | Why | Who does it |
|---|---|---|---|
| Decide what to test, and see what has no test | Judgement | Depends on the question asked and on what could go wrong | Coding agent, following the skill |
| Choose which run to ask for | Judgement | Several tests may bear on one question | Coding agent, following the skill |
| Check the run is allowed | Deterministic | It is on the accepted list and within its limits, or it is not | Engine (code) |
| Run the test and record what happened | Deterministic | The same steps every time, so a changed result means the system changed | Engine (code) |
| Decide pass or fail against the stated checks | Deterministic | The same result must always get the same answer | Code |
| Explain a failure and suggest what to do next | Judgement | The cause has to be worked out from the evidence | Coding agent, following the skill |
| Accept a declaration, a test or a result | Judgement, with accountability | Someone must answer for the decision | A person |

New conversation scenarios are still written through the scenario inventor and the author-journey skill.

There are two engines, and the agent uses both: the **Runner**, which plays Conjecture's own conversation scripts,
and **Test & Eval** (§6), which starts the project's own tests, scans and evals. The person need not know which ran.

**Why the engines stay code**

- **A result must mean something.** When a test passed yesterday and fails today, the system changed, not the way
  it was run.
- **Evidence must not rest on what it judges.** Conjecture assures systems that use models. A model that ran the
  tests and reported on them would itself need assuring.
- **Cost and safety.** A run of ordinary tests costs no model calls, and a model never chooses commands for a
  person's machine.

**What the agent may do**

| May | May not |
|---|---|
| Propose the declaration, and name failure modes with no test | Accept a declaration or a test |
| Ask for a run of an accepted entry, within its limits | Have the engine run an entry nobody accepted, or raise a limit |
| Follow a run, stop it, ask for it again | Change a result, or call a failure a pass |
| Explain what a run established, citing the recorded result | Record a verdict |

The engine enforces this for every run it makes; that does not rest on the agent's instructions. A coding agent can
also run commands in its own shell, which Conjecture does not control. Such a run is not evidence: only a result the
engine recorded, or one returned under a request (§5), counts. A re-run never replaces
an earlier result: both are kept, so a failure cannot be repeated away. A run that costs money shows its limit and
waits for the person.

**Where each part is registered**

| Part | Registered in |
|---|---|
| Runner | `harness.py`, `script.py` |
| Test & Eval engine | New module; what it may run is the project's `test_eval` block |
| Discovery, findings author, scenario inventor | `conjecture_agents.py`, which calls them agents. By the definition above none is: discovery is code that makes several LLM calls, and the other two make one each. The name is worth correcting separately |
| Skills | `skills/<name>/SKILL.md`, and the project's own skills folder |
| MCP tools | `OPERATIONS` in `agent_api.py`; `runnable_checks`, `request_test_run`, `get_test_run`, `stop_test_run` |

**Order.** The engine comes first (slice 1), because the agent has nothing to ask until it exists. The skill follows,
and also explains runs of the project's own tests; the findings author keeps explaining candidate runs.
