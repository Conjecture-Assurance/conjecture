# Performance doctrine: one change set

**Status:** decided by the maintainer on 2026-12-11 and written by an agent on branch
`agent-proposes-campaign`. It lands when the maintainer reviews and merges the change set. The shelf's
entries stay drafts (no placement record) until their classifications are reviewed.

## The doctrine

Performance efficiency is an assurance lens. The knowledge is classified mostly in the operations
domain; the lens and the domain answer different questions. There are four laws, one obligation each,
and a system can satisfy any of them while violating another:

| Law | Governs | Question | Rests on |
|-----|---------|----------|----------|
| Work is bounded (`work_is_bounded`, foundation) | Limits | Can resource consumption grow without effective limits? | *hybrid architectural integrity* (unchanged) |
| Computational work is proportionate | Efficiency | Are we doing unnecessary or disproportionately expensive work? | *computational proportionality* |
| Performance budgets are declared and satisfied | Operational performance | Does the system deliver within its declared operational requirements? | *operational fitness* |
| Resources have a managed lifecycle | Resource sustainability | Is what the system acquires or retains owned and released? | *resource efficiency* |

One failure mode may be guarded by more than one law, each for its own reason. A failure mode no law
guards is a knowledge gap, recorded as such, not a link to invent.

## What changed

- **`knowledge/library/performance_engineering.yaml`** holds 39 draft entries:
  - 15 failure modes, in four families: disproportionate work, latency and throughput, resource
    consumption, stale reuse.
  - 12 anti-patterns.
  - Three principles: computational proportionality, resource efficiency, operational fitness.
  - Three laws: the last three rows of the table above.
  - The cache-consistency invariant.
  - Five engineering practices.
- **`packs/performance_engineering/pack.yaml`** is a dedicated pack. It requires no capability, so it
  applies to conventional and agentic software alike. It points at the shelf, at `work_is_bounded`,
  and at two catalog checks, `response_time_budget` and `model_consumption_bounded`. No project adopts
  it yet.
- **`knowledge/foundation.yaml`**: `work_is_bounded` gains three guard links. Its name, definition and
  placement are unchanged. Each link was checked against the existing wording, which names time,
  retries, model and tool calls, tokens, concurrency and breadth of delegation:
  - unbounded execution;
  - request amplification, where fan-out is unbounded;
  - excessive model consumption, past a declared limit.

## Guards, failure mode by failure mode

| Failure mode | Guarded by |
|--------------|------------|
| Computational amplification · redundant computation · redundant data loading | proportionality |
| Request amplification · excessive model consumption | bounded work and proportionality |
| Unbounded execution | bounded work |
| Excessive response latency · throughput degradation · performance regression · load-induced degradation · contention-induced delay · cascading performance degradation | performance budgets |
| Resource exhaustion | performance budgets (a breached consumption budget) and resource lifecycle (where it results from unreclaimed resources) |
| Unbounded resource growth | resource lifecycle |
| Cache coherence failure | cache consistency |

## Matched, not created

The lifecycle law also addresses memory and connection leaks, accumulation of abandoned tasks, and
orphaned execution resources. No failure mode in the foundation, the library or Bot0's registry
names any of these, so no entry was created for them. They are the next candidates if the failure
modes are refined.

Nearby, and left unchanged:
- `completion_and_abandonment_are_distinct`, a foundation invariant about recording outcomes;
- `paused_work_has_a_lifetime`, an architectural pattern on the engineering-practices shelf, which is
  a lifecycle mechanism and could later rest on the lifecycle law.

## Next

The doctrine stops expanding here. The work moves to the quality of the failure modes and their
verification. Only two of the fifteen failure modes have a catalog check behind them.
