# Conjecture's own test regime, mapped (2026-12-09)

The first use of step 1 of [existing-regimes-targets-and-campaigns.md](existing-regimes-targets-and-campaigns.md)
on Conjecture itself.

**The run:** `full-20261209T120549`, recorded at commit `a2e133400`: 84 test modules, 564 tests,
all passing. Before mapping, 7 modules were mapped and 77 were mapped to nothing.

**What was filed:** change set `set_20261209170852_d07118`, "Map Conjecture's own tests to the
checks they prove", with six `project_file` proposals, one per check. Each is written against the
current project file and stands alone, so accept or reject each on its own. A `project_file`
proposal is shown, never written, so apply the accepted ones by hand.

Mappings were not forced. A module is mapped only where its tests assert what the check requires.

## A. Assurance evidence for an applicable check: proposed

| Check | Tests proposed | What they assert |
|---|---|---|
| `human_approval_gates` | test_agents_propose_people_decide, test_journey_agent, test_discovery | No agent operation decides. A CLI decision needs the person's password. Only a checked journey is filed, and propose can't bypass the check. An observation waits for a person and changes nothing until accepted |
| `caller_identity_propagated` (unbound until now) | test_console_auth, test_agents_propose_people_decide, test_ledger_store | A person decides under their own name. An agent can't file as a person. A verdict names who made it and the revision |
| `endpoint_ownership` | test_console_auth, test_ledger_store | Signed out, the API returns 401. Expired sessions are refused. Projects don't see each other's records |
| `stale_write_refused` | test_project_file, test_store_portable, test_store_engines | A save over a newer file is refused. A file changed after export is refused. Two people deciding one proposal at once get one decision |
| `unproven_change_not_applied` | test_project_file, test_journey_agent | An edit that adds a problem is not saved. A broken journey is refused with its reason |
| `identifiers_verified` | test_ontology, test_retired_ids, test_discovery, test_store_portable, test_evidence_environment | Define is exact and never guesses. A retired id is never reused. An observation outside the contract is refused. An id from another project is refused. An unknown mode is refused, not defaulted |

## B. Close to a check but not sufficient: not proposed

| Check | Module | Why not |
|---|---|---|
| `secret_scan` | test_portable_no_host_secrets | It checks the current tree for addresses, credentials and secret-shaped values. The check asks for a scanner over the tree **and its history** |
| `async_work_budgeted` | test_run_budget_and_ui_grammar | A run's spending budget is enforced, but the check is about long model work running as a job with a status a person can follow |
| `schema_changes_safe` | test_store_engines | The migrations build the same tables on SQLite and PostgreSQL. The check also asks that every change applies to an existing database, applies twice without harm, and keeps its readers working |

These three are gaps to report, not bindings.

## C. Evidence about the assurance method itself: nothing to map to yet

These modules guard claims Conjecture makes about its own method. Conjecture's project file
declares no constitution rules, so there's nothing to map them to. Each is a candidate rule, with
subject scope `assurance`, if you want Conjecture's own constitution written down:

| Module | The claim it guards |
|---|---|
| test_applicability_states | Missing context is undetermined, never excluded |
| test_project_test_runs | A check is judged on its own test's recorded outcome, never by absence |
| test_readiness | 0% with nothing bound means no evidence, not failure; accepting a replacement retires what it supersedes |
| test_evidence_environment | Every run states its evidence environment from one closed set |
| test_system_type_specificity | A failure mode is specific to a system type only when it needs that type's defining capability |
| test_capability_taxonomy_reads_whole | Every capability reads whole |
| test_knowledge_entries, test_rule_relations | Who decided each classification is kept; a relation is a draft until a person accepts it |
| test_lineage | Nothing published is lost without a record |
| test_retired_ids | Retired ids stay traceable (also in A) |
| test_pack_composition, test_normalised_entries | One entry has one canonical id across packs |
| test_assessment, test_assurance_policy | Risks, checks and evidence age are read as the project declares them |
| test_act_pipeline_laws, test_invariants, test_temporal, test_path_faithful | The runner's trajectory and invariant checks are sound |
| test_test_regime | The regime is read from the recorded run |

## D. Internal plumbing: not assurance evidence

test_cli, test_report, test_templates, test_http_json, test_http_e2e, test_external_http_proof,
test_public_surface, test_install_surface, test_packaged_console, test_console_modules,
test_console_script_parses, browser/test_console_browser, test_docs_links,
test_readme_states_the_agent_operations, test_no_host_spec_citations, test_pins_generic,
test_script_io_and_scope, test_invariant_check_names, test_harness_contracts, test_cognition,
test_content_invariants, test_content_reports, test_control_plane_adapter, test_candidate_author,
test_findings_author, test_host_limits, test_incidents_library, test_pipeline_tracker,
test_portable_failure_registry, test_review_backlog, test_still_open_foundations, test_ui_server,
test_discover, test_experimental_quarantine, test_journeys, test_console_value_sources,
test_project_layout, test_project_file_schema, test_project_risk_registry, test_declared_formations,
test_declared_programs, test_system_agents, test_system_scope, test_stack, test_registry,
test_process_measures, test_registry_profile_boundaries.

Some of these are important product correctness, such as packaging and the console parsing. They
aren't evidence about an agentic risk or the assurance method, which is what a mapping is for.

## If all six are accepted

Mapped modules go from 7 to 18 (11 more). `caller_identity_propagated` moves from unbound to bound, so 11
of the 24 recommended checks that apply are bound. The three in B remain gaps.
