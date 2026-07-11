# Incident → Conjecture pattern library

When a multi-turn agent misbehaves, the bug is often **not** “the model said the
wrong words.” It is often: an agent **submitted the wrong type into the ledger**,
**ignored the ledger contract**, or **soft-enforced** sole-continue / pin /
handoff. If the **ledger SDK is complete**, those become **host implementation**
bugs — and many of them are exactly what Conjecture is for.

This directory is the **learning loop**:

```text
live bug (chat / logs / ledger row)
        │
        ▼
  Is it Conjecture-class?  ──no──► fix elsewhere (classifier, domain math, UI copy…)
        │ yes
        ▼
  Capture as Scenario (describe the twist + expected law)
        │
        ▼
  Compile / author Script (executable golden)
        │
        ▼
  Prove FAIL on the broken path, PASS after the fix
        │
        ▼
  Land under patterns/ + CATALOG.md  → forever regression
```

## 1. Classify: is this a Conjecture-type bug?

Answer **yes** only if **all three** hold (or two strongly + pin/freeze is usable):

| # | Question | Conjecture-class signal |
|---|----------|-------------------------|
| 1 | Did the **reply look fine** (or plausible) while **state law** was wrong? | User trusted prose; owner/pin/handoff was illegal |
| 2 | Is the expected rule expressible as **owner · kind · pin · blocks_resolve · outcome** after Act? | Maps to standard invariant kinds |
| 3 | Can we **pin/freeze cognition** (continue / detour / new_task / …) so the failure is deterministic in CI? | Not “live model vibe” |

### Usually **yes** (host implementation of ledger contract)

- Wrong `exclusive_owner` / `active_kind` after a turn (agent wrote the wrong type, or steal to front door)
- Pin dropped, swapped, or re-resolved while sole-continue owns the stream
- Illegal restart / greenfield wipe mid-flight
- Handoff / abandon / detour **not** applied when the rule-set required it — or applied when it must not
- Dual write / second owner while mid-flight
- Kind submitted as a synonym/display string that is not the ledger vocabulary

### Usually **no** (not Conjecture’s primary job)

| Class | Where it lives instead |
|-------|-------------------------|
| Classifier / router label wrong under free text | Cognition tests, prompt rubrics, freeze fixtures for labels |
| Ledger **SDK** itself incomplete (missing transition, bad API) | CCP / ledger package tests — fix the SDK first |
| Domain math, tables, financial formulas | Domain / renderer tests |
| Prose quality, tone, “helpful enough” | LLM eval — not state law |
| Pure infra (DB down, 500, worker dead) | Ops / integration health |

**Rule of thumb:** if the ledger contract already says what should happen and the
agent (or host glue) **did not perform according to that contract**, it is a
Conjecture-class implementation bug once you can pin the turn labels.

## 2. Capture: Scenario then Script

| Artifact | Role | When |
|----------|------|------|
| **`INCIDENT.md`** | Human story: symptom, layer, expected law, host kind/pin strings | Always |
| **`scenario.yaml`** (optional) | Rich description: twists, scope, expected refusal | Prefer for learning / ODD |
| **`script.json`** | **The CI golden** — turns + invariants + pins | Required for regression |

Workflow:

1. Write `INCIDENT.md` from the real failure (conversation id, turn, observed owner/pin vs expected).
2. Author **`scenario.yaml`** (or skip to script if short): twists that stress the broken law.
3. Emit **`script.json`** (`compile_scenario_to_script` or hand-write `ConjectureScript` shape).
4. Run under **STUB/FREEZE** with a Driver that hits the **production Act path** (or path-faithful mini-app for portable patterns).
5. **Red first:** script must FAIL on the bug (or on a planted equivalent). Then fix host; green.
6. Register in **`CATALOG.md`** and keep the folder under `patterns/<slug>/`.

Templates: [`_template/`](_template/).

Host kinds and pins are **your** vocabulary (`invoice_intake`, `claim_review`, …) —
demos use stand-ins only.

## 3. Layout

```text
incidents/
  README.md                 ← this playbook
  CATALOG.md                ← index of landed patterns
  _template/                ← copy to patterns/<slug>/
    INCIDENT.md
    scenario.yaml
    script.json
  patterns/
    <slug>/                 ← one failure class per folder
      INCIDENT.md
      scenario.yaml         ← optional
      script.json           ← required for CI
```

**Portable patterns** (no product secrets) may ship in this public tree.  
**Host-private** Bot0 incidents stay in the monorepo (see below) and must not
leak tenant or product-only goldens into the extract.

## 4. Monorepo (Bot0 dogfood)

Product-path goldens and chat-path drivers live with the host:

| Surface | Path |
|---------|------|
| Runnable host scripts | `regression_suite/conjecture.py` (`SCRIPTS`) |
| Chat-path driver | `regression_suite/conjecture_chat_driver.py` |
| Incident playbook (host) | `regression_suite/conjecture_incidents/` |
| Freezes | `regression_suite/conjecture_freezes/` |

When an agent (or human) triages a Bot0 chat bug: use the checklist in this README;
if Conjecture-class, add a pattern under `conjecture_incidents/patterns/` **and**
register a script in `conjecture.py` when it should run in CI.

## 5. Agent coder checklist (short)

```text
[ ] Symptom: looks fine in chat / wrong underneath?
[ ] Expected law named (owner K, pin P, no restart, …)
[ ] Cognition pin/freeze set (not free live LLM for the gate)
[ ] Scenario and/or Script authored with invariants (not empty tour)
[ ] FAIL proven on broken path; PASS after fix
[ ] CATALOG.md row + folder under patterns/
[ ] Host kinds/pins are host vocabulary (not assumed cost_out)
```

Prompt seed for script shape: [`../prompts/conjecture_script_author.seed.md`](../prompts/conjecture_script_author.seed.md).

## 6. What we learn over time

The catalog is the memory:

- Which **failure classes** recur (owner steal, pin drop, illegal restart, wrong kind write)
- Which **host kinds** are fragile (not Conjecture’s enum — yours)
- Whether fixes were **SDK** vs **implementation** (only the latter accumulate here if SDK is complete)

That is the point of Conjecture as a product: **executable memory of state-law breaks**.
