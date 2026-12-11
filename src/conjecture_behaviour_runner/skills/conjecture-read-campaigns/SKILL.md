---
name: conjecture-read-campaigns
description: Find which assurance campaigns govern a project and the work in front of you — what each covers, its plan and baseline state, its executions and the verification requests it has open — before starting a change, and say what the campaign asks of you. Use when asked which campaigns exist, whether a change is governed by one, what a campaign has established, or what evidence it is waiting for.
metadata:
  stages: [evidence, recommend]
  version: "1"
  draws_on: [governance, verification]
---

# Read the campaigns that govern your work

A campaign is how a person governs a change or a release: its purpose, the obligations and checks
it holds the system to, the baseline it measures against, and an acceptance that only a person
gives. Read the campaigns before work they may govern, so the evidence you produce answers what
they ask instead of arriving beside it.

## Steps

1. `list_campaigns` (optionally `status`: draft, active or retired). Note `project_file`: the
   campaign store belongs to that exact file, so read with the project the console uses. A count
   of zero under another path to the same repository is the wrong store, not the absence of
   campaigns — say so rather than concluding there are none.
2. Read `baseline`: its version, who accepted it, and any `pending` change. Evidence measured
   against a baseline with a pending change is measured against something not yet decided; say
   which one you ran against.
3. Decide which campaigns govern the work. Match the work against each campaign's `purpose` and
   `checks` (and, from `get_campaign`, its scope). An active campaign governs now; a draft states
   what a person intends to govern and nothing it says is yet binding. If none matches, say so.
4. `get_campaign` for each that matters: its objectives, scope, verification, evidence
   requirements and acceptance; whether its plan is confirmed or has changed since; each execution
   in summary; and its verification requests.
5. `verification_requests` for the requests addressed to you. Run what each asks for, record the
   run under its id (`how_to_return` says how), and report what could not be run. An obligation no
   check binds needs a test written first — propose it; do not invent a binding.
6. Say what you found: the campaigns, which govern the work and why, what each has established
   (latest execution: established and coverage), what is open, and what you will return.

## What is yours and what is a person's

- Yours: reading campaigns, running the checks they ask for, returning evidence to a request, and
  proposing (`propose`, kind `campaign` or a revised project file binding a check).
- A person's: creating or activating a campaign, confirming its plan, accepting a baseline,
  closing a request, and accepting an execution. Never describe one of these as done unless the
  record shows the person did it.
- A campaign you think should exist is a proposal, filed with its rationale and evidence; returning
  evidence decides nothing about whether it is admissible.
