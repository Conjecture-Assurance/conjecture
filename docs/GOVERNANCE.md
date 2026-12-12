# Governance

Who may decide what in Conjecture, how a change reaches `main`, and how an exception is made.
[CONTRIBUTING.md](../CONTRIBUTING.md) says how to make a change; this page says who decides.

## Agents propose; decisions follow governance

Who may take a decision is a matter of governance, set by the organisation that runs the system:
how its agents work as coders and in execution, and under which supervision, is declared in its
project (engineering context, constitution, agents, formations) and assured by Conjecture against
evidence.

For Conjecture's own records the policy is fixed today, and these rules state it. A configurable
decision-authority policy, letting an organisation say who may take each class of decision, is
proposed (console-assurance-lifecycle.md §8); until it exists, these rules hold everywhere.

- An agent, a model or a code path may **propose** a change to a project's knowledge: its project
  file, failure modes, constitution rules, links, journeys, skills and verdicts. Only a person
  **accepts** one. No code path accepts a proposal or records a verdict on its own, and no
  operation offered to agents can.
- An accepted proposal that changes a file is applied only as the change the person previewed: the
  write carries the digest of that preview, and a file that moved since is refused, not merged.
- A proposal that replaces an earlier one names it (`supersedes`). Accepting the new one marks the
  old one superseded; nothing is deleted.
- A model's output is a *proposed classification*. A *verdict* is a person's decision.

## What Conjecture may write

- Conjecture writes only its own records and the files a person accepted a change to. It never
  commits, pushes or opens a pull request: the person who accepted the change commits it.
- A project's engineering documents are its team's private knowledge. Conjecture cites them by path
  and rule id and never copies their text into anything that leaves the repository.

## Foundation and project knowledge

Foundation (the ontology, foundation principles, the check catalog, the risk registries and the
packs Conjecture ships) changes only with the maintainer's acceptance. A project's own knowledge
changes with that project's person's acceptance. See *Who adds what* in CONTRIBUTING.md.

## How a change reaches `main`

- The maintainer merges. A change lands through a branch and a pull request that passes CI, as
  CONTRIBUTING.md describes.
- Contributors and their agents always work through a pull request. An agent never pushes, opens
  a pull request or merges unless the person it works for says so for that change.
- **Standing exception, the maintainer's only (from 2026-12-08, until the pull-request pipeline is
  in place):** the maintainer works on `main` directly, and agents working for the maintainer
  commit there without pushing.
- History that has been pushed is never rewritten.
- The repository is private. Its history names the internals of the system it was extracted from,
  so making it public is the maintainer's decision alone, taken after that history is dealt with.

## Exceptions

An exception to a rule on this page or in [REMEDIATION.md](REMEDIATION.md) is written down where
the work is recorded (the commit body, or this page for a standing one): what rule, why, who
allowed it, and until when. An exception nobody wrote down is a defect.
