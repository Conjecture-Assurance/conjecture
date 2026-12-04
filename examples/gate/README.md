# Worked example: a behavioural run decides a release gate

The runner is Conjecture's own evidence provider, held to the same contract as pytest. This folder
is a complete project: one failure mode, one required rule that guards it, one behavioural script
that verifies both, and a `merge` gate.

| File | What it is |
|---|---|
| `conjecture.yaml` | The project: its registry, its constitution, its release criteria |
| `failure-modes.yaml` | `owner_steal`, verified by `scripts/sole_continue.json` |
| `rules.yaml` | `continue_keeps_its_owner` (required), enforced by the same script |
| `release.yaml` | The `merge` gate: evidence at the same commit, at most a day old |
| `scripts/sole_continue.json` | Two turns against the reference chat app: open the work, continue it; the owner and the pinned record must hold |

Run it from this folder, which is the project root the gate names checks from:

```bash
conjecture run scripts/ --adapter path-faithful --junit out/conjecture.xml
conjecture gate check --gate merge --evidence out/conjecture.xml --commit "$(git rev-parse HEAD)"
```

The report names the script's file (`file="scripts/sole_continue.json"`), states when it ran, and
says the environment its decisions came from (`stub`: the script pins each decision). The gate
binds the rule's and the failure mode's requirement to that test case and says **MET** (exit 0).

Plant a fault in the reference app and the same script fails, so the gate says **NOT_MET** (exit 1):

```bash
conjecture run scripts/ --adapter path-faithful --bug owner_steal --junit out/conjecture.xml
```

A report that states no time is never treated as fresh: the gate says **INSUFFICIENT** (exit 3).
`tests/test_honest_runner.py` runs all three.
