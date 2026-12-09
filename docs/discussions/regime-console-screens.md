# Regime screens, sketched for review

**Status: for review. Nothing here is built except "Your regime".** It follows the distinction
decided in [existing-regimes-targets-and-campaigns.md](existing-regimes-targets-and-campaigns.md)
§4a:

- **Reference baseline:** what Conjecture recommends verifying.
- **Project targets:** what the organization commits to verifying.
- **Campaign:** an organized effort to verify selected targets.
- **Results:** what the evidence establishes.

The screens work within the existing navigation. Two pages are new (Targets, Proposed suites),
two existing ones change, and none moves.

| Person's path | Where it lives | New or changed |
|---|---|---|
| 1. Assured against my targets? | Assurance Plan → **Targets**, and Results on Posture | New page |
| 2. Assured against Conjecture's? | Assurance Plan → **Reference baseline** (today's Risk-informed checks) | Renamed, plus one column |
| 3. My own results | Assurance Mechanisms → **Your regime** | Built |
| 4. Proposals to reach my targets | Assurance Mechanisms → **Proposed suites** | New page |
| 5. Run and bring back | Proposed suites → each suite's runs; Evidence → Execution records | Changed |
| 6. Campaigns, compared | Assurance Plan → **Campaigns** | Changed |

## 1. Assurance Plan → Reference baseline

What Conjecture recommends for a system with these capabilities. Nothing here is a commitment.

```
Reference baseline                     foundation + 3 adopted packs · 24 checks apply
──────────────────────────────────────────────────────────────────────────────────────
Check                          Why it applies              Evidence today   Target?
tool_grants_enforced           executes external actions   passing          ✓ adopted
caller_identity_propagated     acts for a person           none             [Adopt as target]
secret_scan                    always                      none             [Adopt as target]
schema_changes_safe            persistent state            none             not adopted: "no
                                                                            schema yet" (Ana)
```

- The rows come from applicability, which the engine computes; the reason is the capability.
- **Adopt as target** opens the target form below with the check filled in. Choosing not to
  adopt is recorded with its reason and who decided, the same as a knowledge exclusion.

## 2. Assurance Plan → Targets

What the organization commits to verifying. Each target is a verification requirement, adopted
with its scope and acceptance criteria.

```
Targets                                         11 targets · 8 established · 2 open · 1 failing
──────────────────────────────────────────────────────────────────────────────────────────────
Target                             Scope              Rung         Fresh    Result
Tools run only inside the grant    chat surface       regression   7 days   ✓ established
Every action carries its person    all                regression   7 days   ○ no evidence
No credential in tree or history  repository         scan         30 days  ✗ failing (1)
                                                                     [+ Add a target]
```

- **A target names:** what must be verified (a failure mode, a risk, a property or a check), its
  scope (a surface or the whole system), the rung it must reach, how fresh its evidence must be,
  and an optional threshold.
- **Result** is computed from evidence and never edited here. Overriding a result is an
  adjudication, recorded beside it.
- Targets that came from the baseline say so. A target the baseline doesn't name is the
  organization's own.

## 3. Assurance Mechanisms → Your regime (built)

Every module of the latest full run, its outcome, and what it proves. One addition once Targets
exists: a column naming the target each module serves.

## 4. Assurance Mechanisms → Proposed suites

Proposals that would close the gap between the targets and what the regime proves.

```
Proposed suites                                      for 3 open targets
───────────────────────────────────────────────────────────────────────
Target: Every action carries its person          ○ no evidence
  ▸ Test suite: identity through background jobs     proposed by claude
    covers: worker re-entry, CLI decisions             [Review]
  ▸ Journey: a decision made in the console          proposed by claude
    is attributed to the signed-in person              [Review]
Target: No credential in tree or history         ✗ failing
  ▸ Scan: gitleaks over history                      proposed by claude   [Review]
```

- Grouped by target, so every proposal says which target it serves.
- **Review** opens the proposal in the Review inbox. Accepting a suite adds it to the regime; it
  doesn't run it.

## 5. Run and bring back

A suite's runs are recorded through the doors that exist today (`conjecture evidence record`,
`file_scan_results`, the journey runner). Each run names the suite it ran. On the Proposed suites
and Targets pages, the target then shows which run moved it.

## 6. Assurance Plan → Campaigns

A campaign selects targets and verifies them. It isn't where intent comes from.

```
Campaigns
──────────────────────────────────────────────────────────────────────────────
Campaign                 Targets   Last executed      Established   Change
Release 0.4 assurance    11 / 11   Dec 9, 12:05       8 of 11       +2 since Dec 2
Nightly continuous        6 / 11   Dec 9, 03:00       5 of 6        —
                                                       [Compare selected]
```

- **Compare** puts two executions side by side, from the same campaign or two campaigns. For each
  target it shows the result in each, and whether a difference comes from the system, the
  evidence or the plan. Executions already record the versions they ran against.

## Questions for review

1. Rename "Risk-informed checks" to **Reference baseline**, or keep the name and add the Target
   column?
2. Can a target name a **failure mode or risk** directly (resolved to the checks that bear on it),
   or only a check?
3. Is choosing **not** to adopt a baseline check a recorded decision with a reason, as sketched?
4. Should **Posture** lead with targets ("8 of 11 targets established") rather than today's
   measures?
