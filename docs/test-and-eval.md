# Test & Eval: run a project's own tests from the console

A person can press **Run** on a check and see what its tests say now. The console does not run
anything. A small process in the project's folder, the **Test & Eval engine**, runs the project's own
command and returns the result.

Today it starts tests that report in JUnit XML. CI jobs, scans and evals are
[proposed](discussions/connecting-a-projects-tests-and-evals.md).

## Connect a project

**1. Say how the tests are started**, in `conjecture.yaml`:

```yaml
test_eval:
  - id: unit
    kind: test
    start: {command: [.venv/bin/python, -m, pytest, "{tests}", "--junitxml={out}"]}
    returns: junit
    limits: {seconds: 600}
```

| Filled in | With |
|---|---|
| `{tests}` | The tests the check already names in the project file, as separate arguments |
| `{out}` | Where the report must be written |

With Node's own test runner (see [the example](../examples/javascript/conjecture.yaml)):
`[node, --test, --test-reporter=junit, "--test-reporter-destination={out}", "{tests}"]`.

If the project has more than one entry, a check says which it uses: `test_eval: unit`.

**2. Accept the command** in the console, under **Campaigns → Plan → Checks and risks**. This needs the assurance
owner role. A changed command has to be accepted again.

**3. Start the engine**, in the project's folder and its own environment:

```bash
conjecture test-eval check   # tries one test per entry; records nothing
conjecture test-eval         # runs what is asked for, until Ctrl-C
```

The engine and the console must share one installation (`CONJECTURE_HOME`, see [STORAGE.md](STORAGE.md)).

**4. Press Run** on a check. No button is shown when it could not work; the page says what is missing.

## Ask your coding agent instead

With Conjecture's tools and skills installed (`conjecture skill install`,
`claude mcp add conjecture -- conjecture mcp`), ask: *test the approval flow and tell me what is wrong*.
The agent chooses the checks, asks the same engine to run them, and explains the recorded results.

| The agent can | Only a person can |
|---|---|
| See what can be run, and ask for a run | Accept a command, or change its limit |
| Read a result, with each failing test's message | Start the engine |
| Stop a run an agent asked for | Stop a run a person asked for |

The console shows which runs an agent asked for. They count exactly as a person's do.

## What a result means

| Result | Effect on the check |
|---|---|
| Passed or failed, on committed code | Counts as evidence for that check, at that commit. No other check changes |
| Passed or failed, with uncommitted changes | Shown as *your working copy*. It is not evidence |
| Passed after failing at the same commit | The check stays failing: the code did not change, so the result is not dependable |
| Could not run, or stopped | The check stays as it was, and the page says why |

A run "could not run" when the command does not start, reaches its limit, writes no readable report,
or ends with an error although its report shows no failure.

Untracked files count as uncommitted changes, so put generated files in `.gitignore`.

## Limits to know

- The command is a list of arguments and never goes through a shell.
- What the command prints stays in the engine's window. Only the report is kept, and a report can hold
  failure messages, so keep secrets out of those. A coding agent that reads a run reads them too.
- Python tests run together. For any other language each test file is run on its own, because many
  reports do not say which file a test is in. The command must run only the files it is given.
- One engine per project, on Linux or macOS.
