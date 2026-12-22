---
name: conjecture-read-journey-run
description: Read a journey run and say what it established about the system, step by step, from the recorded trajectory rather than the replies' wording, and what to do next. Use when asked why a journey failed, what a run proved, or whether a failure is the system, the journey or the environment.
metadata:
  stages: [evidence]
  version: "2"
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
5. Name the failure modes the record shows, by code before by reading: when the run or the
   conversation it drove has recorded turns (owner, kind, pins and the extras the host projects),
   call `match_symptoms` with them. Each mode it returns as met cites the turn and the fields;
   report those as found. Modes it lists as not assessable state no symptom condition: classify
   those by hand only, say that you did, and propose a symptom condition for a mode you matched
   by hand (`propose`, kind failure_mode), so the next reading does not need you.
6. Say what to do next:
   - a system failure becomes a finding named by its failure mode (`match_symptoms`, then
     `search_failure_modes` for what it did not name);
   - a journey failure becomes a corrected journey (the conjecture-author-journey skill);
   - an environment or budget stop becomes a note for whoever runs it.

## Do not

- Do not record a verdict. Adjudication is a person's; you may propose one with `propose`.
- Do not rerun the journey to look again. Read the record that exists.
