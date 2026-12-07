---
name: conjecture-read-journey-run
description: Read a journey run and say what it established about the system, step by step, from the recorded trajectory rather than the replies' wording, and what to do next. Use when asked why a journey failed, what a run proved, or whether a failure is the system, the journey or the environment.
metadata:
  stages: [evidence]
  version: "1"
  draws_on: [verification]
---

# Read a journey run

A run's record is evidence. What it establishes is narrower than whether it passed: a pass proves
the checks that ran on the path that ran; a failure is a symptom whose cause is still to be found.

## Steps

1. `get_journey_run` for the run, and `get_journey` for the journey it ran.
2. For each step, in order: what it did, what it checked, what was observed, and whether it held.
   Quote the recorded values; do not paraphrase a reply as if it were state.
3. For the first step that failed, place the cause in one of four, with the evidence for it:
   - **the system**: the checked state was wrong on the path a person takes;
   - **the journey**: a wrong path, test id, wait or expectation (the system did what it should);
   - **the environment**: the account, data, rate limits or a service that was down;
   - **the budget**: the run stopped on its model-call or time limit.
   If the evidence does not settle it, say so and name what would settle it.
4. Look for a second cause before concluding. A step that failed after an earlier one held only
   by its wording may share its cause.
5. Say what to do next:
   - a system failure becomes a finding named by its failure mode (`search_failure_modes`);
   - a journey failure becomes a corrected journey (the conjecture-author-journey skill);
   - an environment or budget stop becomes a note for whoever runs it.

## Do not

- Do not record a verdict. Adjudication is a person's; you may propose one with `propose`.
- Do not rerun the journey to look again. Read the record that exists.
