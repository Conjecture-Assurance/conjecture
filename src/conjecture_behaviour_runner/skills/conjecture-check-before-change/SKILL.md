---
name: conjecture-check-before-change
description: Before changing code in a repository that uses Conjecture, look up the failure modes and constitution rules that guard the area, and the checks that prove them, so the change does not weaken them unnoticed. Use before editing code, tests or checks that a failure mode or rule may guard.
metadata:
  stages: [baseline, seal]
  version: "1"
  draws_on: [constitution, verification]
---

# Check before you change

A failure mode that is verified has named checks; a rule that is enforced names its checks too.
Changing code without knowing which of them guard it is how a proven property quietly stops being
proven.

## Steps

1. `search_failure_modes` with words for the area you are about to change (the component, the
   behaviour), and `list_rules`. Read the matches with `get_failure_mode` / `get_rule`.
2. For each match, note its checks (`verified_by`, `enforced_by`) and whether they touch the files
   you will change.
3. If your change would remove, weaken or skip one of those checks, **say so before making it**,
   and why. A check is weakened when it asserts less, runs on fewer paths, or is excluded.
4. After the change, run the checks you noted — the scoped ones, not the whole suite — and report
   which ran and their result.
5. If the change fixes a failure, it is a seal, not an edit: name the failure mode it belongs to,
   make sure a check on the user's path fails without the fix, and propose the `verified_by` link.

## Rules

- A green run of unrelated tests is not evidence for this area.
- Never delete or loosen a check to make a change pass. If the check is wrong, propose the change
  to it as its own decision.
