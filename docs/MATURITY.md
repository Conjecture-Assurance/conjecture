# Maturity

Scope is what Conjecture is designed to assure. Maturity is what it can assure today. The README
states both, and gives the status of every capability (built, experimental or proposed):
[Scope and maturity](../README.md#scope-and-maturity). This page holds what that table does not.

## When a system type is called mature

Conversational systems are the only mature system type. The bar the next one must meet before it
is called mature is set out in
[Conversational systems: what "mature" means](conversational-systems.md#what-mature-means-the-bar-for-the-next-system-type).
The other five types have their capabilities and typical concerns named, but no pack.

## The runnable battery (measured 2026-12-06)

The conversational pack's incident registry, [`incidents/registry.yaml`](../incidents/registry.yaml),
has 32 entries: 7 runnable, 1 partial, 14 with a seed pending, 9 host-only, and 1 not applicable.
Every runnable entry has a pattern folder under [`incidents/patterns/`](../incidents/patterns/) with
a script and an incident write-up.

**Verification gap.** `repair_claims_unearned_progress` was marked runnable from 2026-08-12 with no
seed, so no run ever exercised its law. It is now marked seed pending and carries a
`verification_gap` note in the registry. A green CI run says nothing about it: the package's test
run prints it as a warning every time, until a seed is written.

## Known gaps

- Five of the six system types have no pack.
- Behavioural verification records the environment its decisions came from, but not whether a
  script challenged the system ordinarily or adversarially. A security requirement therefore
  cannot yet demand adversarial evidence (proposed).
- Release gates read JUnit and run-record evidence. SARIF and evaluation results are proposed.
- Playwright's JUnit reporter writes no `file` attribute, so a check bound to a spec file reads
  *missing* until the report carries one.
- The console is local-only and has no sign-in. It binds loopback by default and refuses a foreign
  Host or Origin; a hosted console with authentication is on the roadmap.

## Earlier

The readiness disclosure written for 0.1.x: [history/maturity-0.1.7.md](history/maturity-0.1.7.md).
