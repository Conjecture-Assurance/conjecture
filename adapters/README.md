# Adapters

The public harness talks to a host through `ControlPlaneAdapter`
(`conjecture_behaviour_runner.protocol`).

| Binding | Location | Status |
|---|---|---|
| **Null** | `NullControlPlaneAdapter` in package | ✅ packaging smoke |
| **Bot0 monorepo** | `regression_suite/conjecture.py` (deep) | ✅ reference — exclusive owner, pins, cost_out goldens |
| **conversation-control-plane** | future `adapters/ccp.py` | planned — bind to portable SDK types |

Do **not** copy Bot0 product goldens into the public repo until they are
rewritten against the portable adapter (epic §8 extraction gates).
