# Conjecture Behaviour Runner

| Field | Value |
|---|---|
| **Status** | Living epic (merged 2026-07-11) — **Slice 0 shipped** (control-plane multi-turn harness) |
| **Short name** | Conjecture |
| **One line** | Behaviour-based evaluation for agentic multi-turn systems — **invariants and allowed outcomes**, not string equality |
| **First cut** | Multi-turn **conversation control-plane** invariant testing (what runs today) |
| **Code (monorepo)** | `(monorepo) regression_suite/conjecture.py` · `regression_suite/conjecture_freezes/` · `regression_suite/scenario_runner/` (scenario contract skeleton) · `scenarios/` |
| **Regs** | `test_conjecture_harness.py` · scenario_runner model pins (as present) |
| **Absorbs** | [user_flow_behaviour_runner.md](user_flow_behaviour_runner.md) (redirects here) · backlog “Conjecture multi-turn dialogue harness” |
| **Companion product** | Second OSS extract (same pathway as control plane) — public repo **`conjecture-behaviour-runner`** under `walidnegm` (see §8) |
| **Staging** | `extract/conjecture-behaviour-runner/` · sync/publish scripts · pathway pin `test_conjecture_extract_pathway.py` |

---

## 0. Why merge two epics

We had two documents that described **one product idea** from different entry points:

| Former artifact | Emphasized | Gap |
|---|---|---|
| **User-flow behaviour runner** ([legacy](user_flow_behaviour_runner.md)) | Scenario YAML, Playwright, distribution over N runs, code bootstrap, explorer, adversarial generation | Playwright never wired; bootstrap/adversary backlog; weak link to *control-plane* invariants |
| **Conjecture harness** (backlog near-term) | In-process multi-turn scripts, stub/freeze cognition, sole-continue / pin / exclusive-owner | Framed as a small tool, not as the behaviour-eval product |

**Merge rule:** one epic, one name, ordered slices.  
**Conjecture Behaviour Runner** = the product.  
**Slice 0** = multi-turn control-plane testing (shipped and growing).  
Later slices re-absorb the old runner’s good ideas *without* the wrong MVP assumption that “browser first” was required.

---

## 1. Problem (behaviour, not strings)

LLM and agentic systems fail in **behaviour space**:

- Wrong *owner* of the turn (glossary steals cost-out continue)
- Lost *pin* / identity across turns
- Detour vs continue vs capability vs adversarial probe — different user *styles*, same contracts
- Pass/fail cannot be “assistant said exactly this sentence”

So evaluation must pin:

1. **Required invariants** (always true — e.g. sole-continue exclusive owner, no foreign tenant, no phantom id)
2. **Allowed outcomes** (envelope of legal behaviours)
3. Optionally **distribution** (outcome rates over N runs when cognition is live)

That is the load-bearing idea from the old behaviour-runner epic. Conjecture is the first *runner* that implements it where it matters most: the **turn-ownership control plane**.

---

## 2. Reference architecture (read these — do not re-derive)

| Document | What Conjecture tests against |
|---|---|
| [conversation-control-plane-sdk.md](conversation-control-plane-sdk.md) | Portable contract: ledger L1/L2, multi-turn stream, sole-continue, delivery order, anti-patterns |
| [conversation-control-plane-implementation.md](conversation-control-plane-implementation.md) | Bot0 monorepo playbook / gauntlet / adoption status |
| [agent-architecture-reference-and-audit.md](agent-architecture-reference-and-audit.md) | Product architecture; §2.11–2.12 (async, NL+P, private cognition); multi-agent ownership |
| [chat-complete-multi-turn-task-contract.md](chat-complete-multi-turn-task-contract.md) | Chat-complete sole-continue substrate (#10j) — primary *what* Slice 0 proves |
| [sdk-grade-a-adoption.md](sdk-grade-a-adoption.md) | Peer kind adoption checklist C1–C12 — scripts should grow with Grade A kinds |
| [local-cognition-tier-spike.md](local-cognition-tier-spike.md) | Optional live cognition path (`--mode local`) for enum parity |
| [agentic-safety-plus_engineering.md](agentic-safety-plus_engineering.md) | Scenario corpus + local LLM posture (cost-controlled behaviour runs) |
| [the-language-of-building-ai-products.md](../the-language-of-building-ai-products.md) | Lexicon: seal, steal, substrate, slice, applicability |

**Invariant:** Conjecture scripts assert **control-plane / product contracts** documented above. They do not invent a second product model.

---

## 3. Product shape

```text
                    ┌─────────────────────────────────────┐
                    │   Conjecture Behaviour Runner        │
                    │   Scenario + Trajectory + modes      │
                    └─────────────────────────────────────┘
           ┌────────────────┬─────────────────┬──────────────────┐
           ▼                ▼                 ▼                  ▼
     Slice 0 (now)    Slice 1             Slice 2            Slice 3+
     Control-plane    Live chat() /       Scenario YAML      Generation:
     multi-turn       SSE path-faithful   + optional         code bootstrap,
     invariants       driver              Playwright UI      explorer,
     (stub/freeze/                        surface            adversarial /
      local enum)                                            OOD probes
```

| Layer | Owns | Bot0 today |
|---|---|---|
| **Script / scenario** | Multi-turn steps, pins, expected owner, allowed outcomes | `ConjectureScript` in `conjecture.py`; YAML contract in `scenario_runner/models.py` (merge over time) |
| **Cognition mode** | How labels are obtained | `stub` · `freeze` · `record` · `local` (#11) · later `cloud` soak |
| **Driver** | How a step is applied | In-process exclusive-owner + ledger helpers (S0); later `bot0.chat()` / SSE; later Playwright |
| **Trajectory** | Evidence of one run | Conjecture artifact JSON; `scenario_runner/trajectory.py` for UI-class runs |
| **Corpus** | Goldens humans own | Scripts + freezes; sample `scenarios/*.yaml` |

---

## 4. Slice plan

### Slice 0 — Multi-turn control-plane invariants ✅ (first cut)

**Goal:** Prove sole-continue, pins, exclusive turn owner, front-door block — **without** free live LLM on every CI run.

| Piece | Location |
|---|---|
| Harness | `(monorepo) regression_suite/conjecture.py` |
| Freezes | `regression_suite/conjecture_freezes/` |
| Goldens | `cost_out_sole_continue`, `cost_out_inventory_blocked` (extend per Grade A kinds) |
| Reg | `test_conjecture_harness.py` |
| Cognition | stub / freeze default; `--mode local` for private-endpoint enum parity |

**Run:**

```bash
.bot0venv/bin/python -m regression_suite.conjecture --list
.bot0venv/bin/python -m regression_suite.conjecture --script cost_out_sole_continue
# Optional private cognition soak (#11):
BOT0_LOCAL_COGNITION=1 BOT0_LOCAL_LLM_BASE_URL=http://127.0.0.1:11434/v1 \
  .bot0venv/bin/python -m regression_suite.conjecture --mode local --script cost_out_sole_continue
```

**Invariants class (examples):**

- `active_task.kind` stickiness under continue
- Typed entity pins (`workflow_id`, later `project_id` / `run_id`)
- Exclusive turn owner on follow-ups (no concept-gate / inventory steal)
- Front-door leaves blocked while sole-continue owns the stream
- Detour / `new_task` escapes when classifier (or pin) says so

**Not in Slice 0:** browser, distribution N-runs, adversarial generator.

### Slice 1 — Path-faithful chat driver

- In-process or HTTP `bot0.chat()` / SSE with **mocked or frozen** cognition by default
- Same scripts; driver swaps from “ledger helper sim” → production order of authority
- Path-faithful proof discipline (AGENTS.md: same entrypoint / loop / ledger state)

### Slice 2 — Scenario contract unification + UI runner (optional surface)

Absorb the old **scenario YAML** contract where it still earns its keep:

- Structural / temporal / nondeterminism / evidence layers
- `Trajectory` as the common run record
- Playwright (or any UI harness) as **one driver**, not the definition of the product

Wire only when Slice 0–1 scripts need a UI surface assertion (widget open, chip click).  
Deterministic UI stays plain Playwright — do not force YAML for button→text.

### Slice 3 — Corpus generation (behaviour seeds)

Reconciled from the old epic — **generation is a later slice**, not the MVP:

| Seed modality | Examples | Notes |
|---|---|---|
| **Code / contracts** | Routers, `task_kind_rules`, delivery-order table, steals table | Highest trust; bootstrap draft scripts |
| **Cognitive user styles** | Sparse intake, collaborative paste, ordinal pick, “yes save it” finite confirm | Script families, not phrase laundry lists |
| **Detouring** | Glossary how-to mid cost-out; scorecards vs O&V; session status | Exclusive-owner + delivery-order pins |
| **Capability / inventory** | List workflows, pick by name, marketplace browse | Must lose to sole-continue when kind sticky |
| **Adversarial / OOD** | `scope.out_of_scope`, injection, expected refusal | Formal pass later; never sole CI green without human promote |
| **Explorer (“agent plays the game”)** | Nightly discovery candidates | Forward-looking; ≥3 repro before promote |

### Slice 4 — Distribution monitoring (live cognition only)

When cognition is live (`local` / cloud soak): N runs, aggregate allowed outcomes, pin rates.  
Stub mode stays single-run deterministic.

---

## 5. Reconciling old behaviour-runner assumptions

| Old assumption | Status after merge |
|---|---|
| Playwright + dialogue is the **first MVP** | **Revised.** First MVP is control-plane multi-turn (Conjecture Slice 0). Playwright is Slice 2 **surface driver**. |
| Scenario YAML is required for all agentic tests | **Revised.** YAML optional; Conjecture scripts are first-class. Unify models when cost of two shapes exceeds benefit. |
| Bootstrap from code / OpenAPI / prompts | **Kept** as Slice 3 seed modality |
| Agent-plays-the-game explorer | **Kept** as Slice 3 forward-looking discovery |
| Adversarial generation from `in_scope` / `out_of_scope` / `expected_refusal` | **Kept** as Slice 3; OOD-style, not CI gate alone |
| Distribution monitoring N=20–50 | **Kept** for live cognition (Slice 4); not for stub |
| Tier pre-flight vs setup_error vs regression | **Kept** — any driver that needs tenant/tier must classify setup errors separately |
| Evidence types (api_contract, regression_test, db_assertion, ui_component) | **Kept** for UI/API trajectories; Slice 0 evidence is invariant results + artifact JSON |
| Doc path `docs/methodology/user_flow_behaviour_runner.md` | **Retired** — canonical is this file; legacy epic redirects |
| Branch `feature/auto-scenario-testing` | Historical; work continues on main product branch under this epic |

**What we do *not* throw away:** nondeterminism envelope, three-bucket terminal states (expected / degraded / failure+graceful), trajectory-as-evidence, separation of setup vs regression.

---

## 6. Cognition modes (Slice 0+)

| Mode | Cognition | Proves |
|---|---|---|
| `stub` (default) | Pin on turn | Control-plane invariants only — CI-safe |
| `freeze` / `record` | JSON freezes | Replay / capture router labels |
| `local` | Real bounded classifiers via `llm_factory` private route (#11) | **Enum parity** vs stub pin + same invariants |
| `cloud` soak (later) | Staging models | Distribution + parity; not default CI |

Private cognition admin: Superadmin → LLM Config → endpoint + per-candidate Route  
(see agent-arch §2.12, [local-cognition-tier-spike.md](local-cognition-tier-spike.md)).

---

## 7. Relationship to other test layers

| Layer | Tool | Role |
|---|---|---|
| Unit / contract regs | `regression_suite/test_*.py` | Fast pins on helpers and ratchets |
| **Conjecture Behaviour Runner** | this epic | Multi-turn behaviour envelopes |
| Live HTTP adversarial | `scripts/adversarial_harness.py` | Auth, IDOR, abuse — complementary security probes |
| Full regression gate | pre-push / suite | Volume of unit pins; Conjecture goldens should stay fast and selected |

Do not collapse security adversarial harness into Conjecture scripts; they share *philosophy* (behaviour), not process.

---

## 8. Open-source — second public project

**Yes.** Same extraction pattern as the Conversation Control Plane SDK.

### Locked names (2026-07-11)

| Surface | Value |
|---|---|
| **GitHub repo (create under `walidnegm`)** | **`conjecture-behaviour-runner`** |
| URL | `https://github.com/walidnegm/conjecture-behaviour-runner` |
| PyPI / project name | `conjecture-behaviour-runner` |
| Python import | `conjecture_behaviour_runner` |
| CLI | `conjecture` |
| Companion runtime | `https://github.com/walidnegm/conversation-control-plane` |

**Why this name (not shorter `conjecture`):** discoverable, pairs with
`conversation-control-plane`, matches the epic title, avoids clashing with math
“conjecture” repos. British *behaviour* matches the monorepo epic; US
`conjecture-behavior-runner` was considered and rejected for dual-name drift.

| Project | Public role |
|---|---|
| **conversation-control-plane** | Runtime: ledger, multi-turn stream, sole-continue |
| **conjecture-behaviour-runner** | Test kit: scripts, modes, trajectories, adapters |

### Extraction pathway (shipped in monorepo)

```text
(monorepo) regression_suite/conjecture.py     ← internal depth (Bot0 goldens + live contracts)
        │
        ▼  (portable surface + docs + scenario models)
extract/conjecture-behaviour-runner/
        │  ./scripts/sync_conjecture_behaviour_runner_extract.sh
        ▼
./scripts/publish_conjecture_behaviour_runner_public_repo.sh --repo ~/src/conjecture-behaviour-runner
        │
        ▼
github.com/walidnegm/conjecture-behaviour-runner
```

| Artifact | Path |
|---|---|
| Staging | `extract/conjecture-behaviour-runner/` |
| Manifest | `extract/conjecture-behaviour-runner/MANIFEST.yaml` |
| Sync | `scripts/sync_conjecture_behaviour_runner_extract.sh` |
| Publish | `scripts/publish_conjecture_behaviour_runner_public_repo.sh` |
| Pathway pin | `regression_suite/test_conjecture_extract_pathway.py` |

**Create empty public repo once**, then:

```bash
git clone https://github.com/walidnegm/conjecture-behaviour-runner.git ~/src/conjecture-behaviour-runner
./scripts/sync_conjecture_behaviour_runner_extract.sh
./scripts/publish_conjecture_behaviour_runner_public_repo.sh --repo ~/src/conjecture-behaviour-runner
# commit + push from the public clone
```

### Depth vs portable surface

| Layer | Lives where |
|---|---|
| Cost_out goldens, exclusive-owner, factory local mode | Monorepo `(monorepo) regression_suite/conjecture.py` |
| Script / pin / mode / adapter protocol / null harness | Public package `conjecture_behaviour_runner` |
| Scenario YAML models / trajectory skeleton | Synced from `scenario_runner/` into package |
| Bot0 adapter | Monorepo today; `adapters/` note in extract |

### Extraction gates (before claiming production-grade OSS)

1. Bot0 adapter extracted behind `ControlPlaneAdapter` without monorepo imports in core  
2. Stable Trajectory + `LlmMode` API  
3. ≥3 non-Bot0 example scripts (or clearly marked adapters)  
4. Docs cite control-plane SDK, not only monorepo paths  
5. MIT + claim discipline parity with control-plane extract  

**Strategic note:** pair the repos in READMEs — *ownership* (control plane) + *proof* (Conjecture).

---

## 9. Immediate backlog (ordered)

1. **Grow Slice 0 scripts** with Grade A kinds (cyber mid-flight, drafting IR pin, project workspace, O&V vs scorecards detour) — each script = one contract from [sdk-grade-a-adoption](sdk-grade-a-adoption.md) / multi-turn epic  
2. **Slice 1** in-process `chat()` driver with frozen cognition (path-faithful)  
3. Unify `ConjectureScript` fields with `scenario_runner.models` where duplication hurts  
4. Slice 3 starter: generate draft scripts from `STEAL_INCIDENT_TABLE` + sole-continue kinds (code seed)  
5. Create public GitHub repo `conjecture-behaviour-runner` + first publish from staging (§8)  
6. Adapter extraction gates before production-grade OSS claims

---

## 10. Explicit non-goals

- Replacing the entire `regression_suite` with YAML scenarios  
- Live LLM on every PR by default  
- Browser as the only truth for control-plane bugs (most steals never need a pixel)  
- Phrase laundry lists as scenario generators (NL cognition stays LLM-owned; scripts pin *outcomes and owners*)

---

## 11. Status snapshot (2026-07-11)

| Item | State |
|---|---|
| Slice 0 harness + cost_out goldens | ✅ shipped |
| Local cognition mode + admin private endpoint | ✅ shipped (#11) |
| Playwright runner | Skeleton only (`runner_playwright.py`) |
| Auto-bootstrap / adversarial generator | Not built |
| Public Conjecture package | Not extracted — intentional |
| Legacy epic | Redirect banner → this file |

---

## 12. Name

**Canonical:** Conjecture Behaviour Runner  
**CLI / module:** `conjecture` (`python -m regression_suite.conjecture`)  
**Avoid:** “Playwright scenario framework” as the product name — that was an implementation assumption, not the product.
