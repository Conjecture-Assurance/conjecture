# Maturity

Scope is what Conjecture is designed to assure. Maturity is what it can assure today. The README
states both, and gives the status of every capability (built, experimental or proposed):
[Scope and maturity](../README.md#scope-and-maturity). This page holds what that table does not.

## When a system type is called mature

Conversational systems are the only mature system type. The bar the next one must meet before it
is called mature is set out in
[Conversational systems: what "mature" means](conversational-systems.md#what-mature-means-the-bar-for-the-next-system-type).
The other five types have their capabilities and typical concerns named, but no pack.

## The runnable battery (measured 2026-12-05)

The conversational pack's incident registry, [`incidents/registry.yaml`](../incidents/registry.yaml),
has 32 entries: 8 marked runnable, 1 partial, 13 with a seed pending, 9 host-only, and 1 not
applicable. Seven runnable entries have a pattern folder under [`incidents/patterns/`](../incidents/patterns/)
with a script and an incident write-up. One entry, `repair_claims_unearned_progress`, is marked
runnable with no seed. `tests/test_portable_failure_registry.py` fails on it until its seed is
written or its status is corrected.

## Known gaps

- Five of the six system types have no pack.
- Behavioural verification records the environment its decisions came from, but not whether a
  script challenged the system ordinarily or adversarially. A security requirement therefore
  cannot yet demand adversarial evidence (proposed).
- Release gates read JUnit and run-record evidence. SARIF and evaluation results are proposed.
- Playwright's JUnit reporter writes no `file` attribute, so a check bound to a spec file reads
  *missing* until the report carries one.
- The console is for local use. Its HTTP API, including deciding proposals and recording verdicts,
  is not authenticated.

## Earlier

The readiness disclosure written for 0.1.x: [history/maturity-0.1.7.md](history/maturity-0.1.7.md).
