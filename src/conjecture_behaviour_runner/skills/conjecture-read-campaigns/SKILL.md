---
name: conjecture-read-campaigns
description: Find which assurance campaigns govern a project and the work in front of you — what each covers, its plan and baseline state, its executions and the verification requests it has open — before starting a change, and say what the campaign asks of you; and propose a campaign's start, replacement or retirement when the record calls for it. Use when asked which campaigns exist, whether a change is governed by one, what a campaign has established, what evidence it is waiting for, or whether a campaign should be replaced or retired.
metadata:
  stages: [evidence, recommend]
  version: "2"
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

## Propose a change to a campaign's life

A campaign begins, is replaced and ends by proposal; a person decides each one. Choose the one move
that fits, and say in the rationale which record shows it is needed.

| The record shows | Propose | Not |
|---|---|---|
| Work no campaign governs, and a person should govern it | `propose`, kind `campaign` | A campaign for a single check or a single fix |
| Your waiting proposal is wrong or overtaken, and you have its replacement | `propose` the replacement with `supersedes: <id>`; the old one is marked superseded only when the new one is accepted | Withdrawing first and filing a second proposal beside it |
| Your waiting proposal should not be decided at all | `withdraw_proposal` with the reason | Withdrawing a proposal you did not file |
| A campaign governs nothing any more: its work shipped, was abandoned, or another campaign now covers it | `propose`, kind `campaign_retirement`, payload `{campaign, reason}` | Retiring a campaign because its latest execution failed |

- Retiring keeps everything: the campaign is marked retired with who, when and why, and its plans,
  executions and requests stay readable. Nothing about a campaign is ever deleted, so never ask for
  that.
- A proposal someone else filed is theirs. If it looks wrong, say so to the person; do not withdraw
  or supersede it.
- A stale proposal still waiting for a decision is reported, not cleaned up: name it and what replaced
  it, and leave the rejection to a person.

