# Conjecture incident catalog

Index of patterns under `patterns/`. One row per failure class.

| Slug | Class | Law broken | Host kind example | Status | Notes |
|------|-------|------------|-------------------|--------|-------|
| `owner_steal_mid_continue` | owner steal | exclusive_owner must stay mid-flight kind on continue | demo: `cost_out` | portable seed | Mini-app planted bug `owner_steal` |
| `drop_pin_mid_continue` | pin drop | pin_equals / pin_present on continue | demo: `workflow_id` | portable seed | Mini-app planted bug `drop_pin` |
| `illegal_restart_mid_continue` | illegal restart | mid-flight must not wipe active task | demo: `cost_out` | portable seed | Mini-app planted bug `illegal_restart` |

Add a row when you land `patterns/<slug>/` with at least `INCIDENT.md` + `script.json`.

**Host vocabulary:** replace demo kinds/pins with your ledger types when porting.
