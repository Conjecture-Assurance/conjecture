# Changelog

Conjecture follows [semantic versioning](https://semver.org); before 1.0 a minor version may change
what a project file, the database or an agent operation looks like, and the notes say how to move.

## Unreleased

## 0.1.10 — 2026-12-31

Test & Eval: a person, or the project's coding agent, starts a check's own tests.

- A person runs a check's own tests from the console. The project says how they are started
  (`test_eval` in `conjecture.yaml`), a person accepts the command, and `conjecture test-eval`, started
  in the project's folder, runs it and returns the JUnit report ([docs/test-and-eval.md](docs/test-and-eval.md)).
- A run of a check's own tests on committed code is evidence for that check only. A pass does not
  replace a failure at the same commit.
- The project's coding agent can ask for the same runs and explain them: `runnable_checks`,
  `request_test_run`, `get_test_run` and `stop_test_run`, and the skill `conjecture-test-and-eval`.
  It has no operation to accept a command or change a limit.

## 0.1.9 — 2026-12-23

- The release ships its knowledge library. 0.1.8's package-data glob `knowledge/*` did not
  reach `knowledge/library/`, so an installed 0.1.8 loaded no library failure modes and every
  pack naming one reported it undefined. Use 0.1.9; 0.1.8 is otherwise identical.

## 0.1.8 — 2026-12-23

The first public release. Conjecture 0.1.7 was a behaviour runner for conversational systems; this
release makes it agentic engineering assurance: a project declares its system, adopts knowledge,
binds checks to evidence, and runs assurance campaigns whose results a person decides on.

### Symptom conditions

- A failure mode may state its symptom as a condition on recorded turns (`symptom_condition`), in a
  small closed language evaluated by code. `match_symptoms` (agent API and MCP, read-only) names the
  modes a recorded trajectory met, citing turn and field; a mode with no condition is listed as not
  assessable. A host replays stored conversations through a `TrajectorySource`, with no model call.
- Operators: `all`, `any`, `not`, `present`, `absent`, `equals`, `at_least`, `keys_missing`, `not_in`
  (a value outside what is allowed, such as a tool call to a target outside the stated scope), `previous`.

### Qualified labels for shared words

- `effect` is also called *failure effect*, and `evidence` *assurance evidence*. Where an adopting
  product uses the same word for something else, it maps the two by qualified identifier on its own
  side; Conjecture's vocabulary names no host and imports nothing.

### Assurance campaigns

- A campaign moves through Baseline → Plan → Evidence → Execute → Assess → Decide. One server
  function says its stage, the next action and who owes it.
- **Baseline.** A person accepts the declaration (the project file, the documents it binds, its
  engineering context) as a numbered baseline version, recorded with the Git commit it was accepted at.
- **Plan.** A plan is confirmed against the accepted baseline; a change to what the plan uses
  unconfirms it, an unrelated change does not.
- **Evidence.** Evidence eligibility is judged beside its presence. Verification requests ask for
  evidence and correlate what comes back by request id. A newer valid result supersedes an older one
  on the same line of evidence; across lines a failure still wins.
- **Execute.** An execution is an immutable record of what was established, failed and unproven,
  under which plan, baseline and software revision. It goes out of date only when something relevant
  to it changes.
- **Assess and Decide.** Waivers, risk acceptances and release decisions are recorded beside the
  result, never folded into it, and can be revoked or expire.

### Posture

- The standing posture is evaluated against the accepted baseline over the whole scope, with the
  same evaluator campaigns use; before a baseline exists it is labelled provisional.

### Knowledge

- The foundation (ontology, principles, check catalog, risk registries, packs) with an explorer
  that filters by category, needed capability and relationship.
- Risk register entries say what kind of thing they are, in the ontology's words.

### Agents and people

- Agents propose; people decide, and the console enforces it: named users with passwords, every
  decision recorded with who made it. Review decisions are classed (baseline, knowledge, assurance,
  governance).
- Related proposals are reviewed as one change set, applied in order, each as the previewed change.
- Agent operations over the CLI (`conjecture agent`) and an MCP server (`conjecture mcp`), and Agent
  Skills for adopting, discovering, assessing risks and authoring journeys.

### Storage and deployment

- A project can be deleted (Settings → Projects → Delete, or `conjecture registry delete NAME`):
  its database row and everything recorded for it (campaigns, proposals and their history, runs,
  decisions) go, after a preview that counts them and with the preview's digest. In the console it
  needs the admin role. The project's repository and its `conjecture.yaml` are left alone.
- Proposals, verdicts, campaigns, recorded test runs and the project list live in the installation's
  database (SQLite by default, PostgreSQL optional), with export, import and migration of a project's
  history.
- One rule decides what Conjecture may write in each workspace, the same natively and in a container.

### Status and coverage

- `conjecture status` and the console list what is missing before the numbers mean something, and
  who acts next.
- The system's own test regime is shown in Conjecture's terms and how much of it is mapped.
- The technology stack is read from the repository's manifests (packages via cdxgen).

### License

- Licensed under Apache 2.0 (0.1.7 was MIT).

## 0.1.7 — 2026-11-12

The behaviour runner and Quality Console for conversational systems. Its README is kept as
[docs/history/runner-era.md](docs/history/runner-era.md).
