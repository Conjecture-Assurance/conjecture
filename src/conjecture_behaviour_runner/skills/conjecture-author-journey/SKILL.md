---
name: conjecture-author-journey
description: Turn a described business case, a reported failure or a failure mode into a journey (a scenario that crosses the system's surfaces the way a person does, with what must hold after each step and a budget), check it, and file it for a person to accept. Use when asked to write, draft or add a journey, or to turn an incident into a run that would catch it again.
metadata:
  stages: [seal, evidence]
  version: "1"
  draws_on: [verification]
---

# Write a journey

A journey proves something about the system on the path a person takes. It is worth writing
when it states what must hold, at the step where it must hold, in a form the driver can check.
**Code checks what you write; you decide what is worth checking.**

Tools: the MCP server (`claude mcp add conjecture -- conjecture mcp`), otherwise
`conjecture agent <operation> --name value`.

**Start with `status`.** It lists what is missing before the project's numbers mean something,
who acts on each step (a person, or an agent like you) and the skill that does it. Take the agent
steps this skill covers; tell the person about theirs (decide, apply, commit, execute) and never do
them yourself.

## Steps

1. `journey_contract`. Read the step grammar, the driver's maneuvers (with what each does and
   whether it writes), the settings and the rules. Use only those maneuvers. If the driver
   publishes none, say so and stop: a journey that cannot be checked is not one to file.
2. `list_journeys`, then `get_journey` for the two or three closest to the case. Reuse their
   shape, their variables and their waits; a journey that reads like its neighbours is one a
   person can review.
3. Name the claim before the steps. One sentence: what must be true at the end, and which
   failure mode or reported symptom it would catch. That sentence opens the file as a comment.
4. Write the steps.
   - One step per thing a person does. The `id` says what the step does.
   - Put each check on the step where it must first hold (`nondeterminism.required_invariants`),
     not all at the end.
   - Check state the system records (`json:` paths, `text:testid:`), not only wording.
   - A value a later step needs is captured (`capture: {NAME: path}`) and read as `${NAME}`.
     A value the runner supplies is listed under `variables`.
5. State the budget and the writes.
   - A step that crosses a model carries `step_llm_calls_at_most:N`; the journey states
     `llm_calls_at_most:N` on its last model step. Take N from the settings' default unless the
     case needs more, and say why.
   - `writes:` says in one sentence what a run writes into the system, or `nothing`. A journey
     that writes runs on a copy of the person's data, never on the original: say which copy.
6. `validate_journey`. Fix every problem. Read every warning and fix it or say why it stands.
7. `propose_journey` with `path` (use_case/name.yaml) and a `rationale` that repeats the claim
   and names what you could not settle.

## Do not

- Do not run the journey. A run spends money and writes into the system; a person runs it, with
  the budget the file states.
- Do not invent a maneuver, a test id or a response path. If the contract or a neighbour does not
  show it, list it in the rationale as unknown.
- Do not weaken a check to make a journey pass. A journey that fails on a real defect is filed
  with `known_finding` naming it.
