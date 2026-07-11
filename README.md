# Conjecture Behaviour Runner

*Behaviour-based multi-turn evaluation* for agentic systems — **invariants and allowed outcomes**, not string equality.

Reference implementation by [Bot0.ai](https://bot0.ai) · companion to the [Conversation Control Plane](https://github.com/walidnegm/conversation-control-plane)

| | |
|---|---|
| **GitHub** | [github.com/walidnegm/conjecture-behaviour-runner](https://github.com/walidnegm/conjecture-behaviour-runner) |
| **PyPI (future)** | `conjecture-behaviour-runner` |
| **Import** | `conjecture_behaviour_runner` |
| **CLI** | `conjecture` / `python -m conjecture_behaviour_runner` |

> **Pairing:** control plane = *who owns the turn*; Conjecture = *prove it across turns*.

### Quickstart (when published)

```bash
git clone https://github.com/walidnegm/conjecture-behaviour-runner.git
cd conjecture-behaviour-runner
pip install -e ".[dev]"
pytest tests/ -q
python examples/minimal_script.py
```

```python
from conjecture_behaviour_runner import (
    LlmMode,
    CognitionPin,
    DialogueTurn,
    InvariantSpec,
    ConjectureScript,
    run_script,
    NullControlPlaneAdapter,
)

script = ConjectureScript(
    script_id="demo_continue",
    description="sole-continue owns the turn",
    conversation_id="conv_demo",
    turns=[
        DialogueTurn(
            user_text="continue with the estimate",
            pin=CognitionPin(task_intent="continue", reason="stub"),
            invariants=[
                InvariantSpec(kind="exclusive_owner", expected="cost_out"),
            ],
        ),
    ],
)
result = run_script(script, adapter=NullControlPlaneAdapter(), llm_mode=LlmMode.STUB)
assert result.passed, result.failures
```

---

## Why this exists

LLM and agentic evals fail when they pin **prose**. Real failures live in **behaviour**:

- Wrong turn owner (glossary steals a cost-out continue)
- Lost entity pin across turns
- Detour vs continue vs capability vs adversarial probe

Conjecture pins **required invariants** + **allowed outcomes** (and later, distributions over live cognition).

### First cut (Slice 0)

Multi-turn **control-plane** invariant testing — stub/freeze cognition by default (CI-safe); optional local private LLM for enum parity.

Later slices: path-faithful chat drivers, optional UI/Playwright, corpus generation (code seed / user styles / detours / OOD), distribution monitoring.

Full epic (monorepo): `docs/epics/conjecture-behaviour-runner.md`  
Synced public copy: [docs/conjecture-behaviour-runner.md](docs/conjecture-behaviour-runner.md)

---

## Architecture

```text
        Conjecture Behaviour Runner
     scripts · modes · trajectories
                 │
     ┌───────────┼───────────┐
     ▼           ▼           ▼
  stub/freeze  local LLM   later: chat/SSE / UI
     │
     ▼
  ControlPlaneAdapter  ──►  conversation-control-plane
                            (or your host’s ledger)
```

**Internal depth (Bot0 monorepo):** full goldens against live contracts  
(`regression_suite/conjecture.py`, sole-continue kinds, private cognition).  
**Public package:** portable script model + adapter protocol + scenario contract skeleton.

---

## Monorepo extraction pathway

| Step | Where |
|---|---|
| Deep implementation | Bot0Platform `regression_suite/conjecture*` |
| Staging extract | `extract/conjecture-behaviour-runner/` |
| Sync | `./scripts/sync_conjecture_behaviour_runner_extract.sh` |
| Publish to clone | `./scripts/publish_conjecture_behaviour_runner_public_repo.sh --repo ~/src/conjecture-behaviour-runner` |

Create the empty public repo once:

```bash
# On GitHub: new repo under walidnegm named exactly:
#   conjecture-behaviour-runner
git clone https://github.com/walidnegm/conjecture-behaviour-runner.git ~/src/conjecture-behaviour-runner
# From Bot0 monorepo:
./scripts/sync_conjecture_behaviour_runner_extract.sh
./scripts/publish_conjecture_behaviour_runner_public_repo.sh --repo ~/src/conjecture-behaviour-runner
# Then commit + push from the public clone.
```

---

## Companion runtime

Install / use the control plane for real ownership semantics:

- [conversation-control-plane](https://github.com/walidnegm/conversation-control-plane)

Optional extra: `pip install conjecture-behaviour-runner[control-plane]` (when both are on PyPI).

---

## Status

**Alpha.** Public surface is intentional and small. Bot0 product scripts and factory routing remain monorepo-depth until adapter extraction gates clear (epic §8). MIT license.
