# Existing test regimes, assurance targets and campaigns

**Status: for discussion. §4a is decided (2026-12-09); the rest is not.** Once the questions in §5 are settled, the
outcome is recorded as an ADR in `docs/adr/` and the ontology and README are updated to match.

## 1. The idea

A system under assurance rarely arrives with nothing. It brings its own test suites, evals, scans
and reviews. The proposal is to:

1. **Map that regime onto Conjecture's ontology.** For each test or eval, say which check, failure
   mode or risk it bears on. Some match nothing in the ontology.
2. **Show the mapping**: what the system's own regime already covers, in Conjecture's terms, and
   what it does not.
3. **Let a person adopt the ontology and set assurance targets**, meaning what they want
   established and to what standard.
4. **Derive new tests from the gap** between the targets and what the regime already proves, and
   track them in Conjecture as the assurance proceeds.
5. **Do 3 and 4 per campaign.** The system under assurance stays the same across campaigns, at
   least for now.

Agents matter more under this model, but their role doesn't change: they propose, and a person
decides.

## 1a. The person's path

This is the order a person thinks in, and the console should follow it:

1. **Is my system assured against my own targets?**
2. **Is it assured against Conjecture's broader targets?** That means the foundation, the packs
   adopted, and the catalog checks that apply to the system's capabilities.
3. **I already have my own test results.** Show me what they establish.
4. **Take my targets and show me proposals** for test suites and eval suites that would reach
   them.
5. **Let me run those suites and bring the results back** into Conjecture.
6. **Let me do all of this as campaigns, and compare them.**

Where each step stands today:

| Step | Built | Missing |
|---|---|---|
| 1. My targets | Campaigns with purpose, objectives, policy and acceptance; executions judged against the confirmed plan | Targets as data. Objectives are free text, and acceptance is one percentage |
| 2. Conjecture's targets | Posture, Coverage, the assurance ladder, Risk-informed checks, all against the foundation and adopted packs | Shown as a target set a person can put beside their own. Today it is the whole console, not one comparable thing |
| 3. My results | `conjecture evidence record` (JUnit runs, module by module, with the commit), `file_scan_results` (SARIF), the host's run catalog | A view of the whole regime in Conjecture's terms. Only tests already bound to a check are visible |
| 4. Proposals to reach targets | Unbound recommended checks reported as gaps; author-journey for journeys | Proposals driven by a target, and a proposal kind for a test or eval suite |
| 5. Run and bring back | The same doors as step 3; the journey runner | A trace from a proposed suite to its results to the target it serves |
| 6. Compare campaigns | Two executions of one campaign compare (`campaigns.compare`) | Two campaigns side by side |

One way to make steps 1, 2 and 6 one thing: **Conjecture's broader targets are themselves a
campaign** that every project has, so that "mine against Conjecture's" is a comparison of two
campaigns, not two different pages. This is a question for §5, not a decision.

## 2. What already exists, and must not be thrown away

Most of this model is already in the console and the code. The navigation was settled with care,
and this proposal works inside it.

| Step of the idea | Where it lives today |
|---|---|
| The system, described once | **System Under Assurance**: profile, map, engineering context. Declared in `conjecture.yaml` (`system`, `profile`, `scope`, `stack`, `agents`, `engineering_context`) |
| The knowledge | **Knowledge**: the ontology, the foundation, packs, risks and failure modes, checks |
| The system's own regime | **Assurance Mechanisms**: Test assets (declared in `conjecture.yaml`: suites, drivers, batteries), Providers (third-party tools whose reports Conjecture reads), Programs |
| Mapping the regime onto the ontology | **Declared checks** in `conjecture.yaml` `checks`: each binds one test, scan or review to a catalog check (`uses:`) and the risks it bears on. Also `verified_by` links from a failure mode or rule to a test |
| What applies | **Applicability (derived)** and **Risk-informed checks**, computed from capabilities, never chosen |
| Adopting the ontology | **Knowledge selection**: the project adopts packs and risk registries, and holds the foundation unless it leaves an entry out with a reason |
| A campaign | **Assurance Plan → Campaigns**: purpose, objectives, scope, knowledge (what this campaign leaves out, and why), policy, verification (which checks), evidence requirements, acceptance (`established_min_pct`). A person confirms each plan version; every execution records the system, plan, policy and knowledge versions it ran against |
| Proposing new tests | Unbound recommended checks are reported as gaps; the author-journey skill drafts journeys; all of it goes through the Review inbox |

So the system is described once, campaigns are separate undertakings against it, agents propose,
and people confirm. All of that stands.

## 3. What is missing

1. **An inventory of the system's own regime.** Conjecture only knows the tests a project has
   already bound to a check. It has no list of all the system's tests and evals, so it can't say
   "these 40 evals map onto nothing", or which ones it hasn't looked at yet. A test that maps
   onto nothing is either a failure mode the ontology doesn't name or a test that isn't about
   assurance. Both are worth knowing.
2. **Targets as data.** A campaign's `objectives` are free text, and its `acceptance` is one
   percentage. A target such as "unauthorised tool execution held, at the regression rung, on
   the chat surface" can't be stated in a form the console can measure against.
3. **A gap computed from targets.** Today the gap is "recommended checks that are unbound": what
   applies, minus what is bound. Under this model it would be "what the targets require, minus
   what the regime proves".
4. **Adoption per campaign.** A campaign can only leave knowledge out of the project's
   selection. It can't adopt a pack the project hasn't adopted.

## 4. The project file

`conjecture.yaml` holds three kinds of thing, which change for different reasons:

| Kind | Keys | Changes when |
|---|---|---|
| Description of the system | `project`, `system`, `profile`, `scope`, `stack`, `agents`, `formations`, `agent_registry`, `engineering_context`, `host` | the system changes |
| The regime and its mapping | `checks`, `journeys`, `programs` | the system's tests change |
| Assurance intent | `packs`, `risk_registries`, `registries`, `categories`, `foundation`, `process_measures` | someone's assurance goals change |

Under this model, the third kind moves toward campaigns and the second could become its own
record. The file would shrink to describing the system.

**This is the part that risks thrashing.** It would change what Knowledge selection means, what
the agents propose into, and what discovery reads. It shouldn't move until §5 is answered.

## 4a. Decided: baseline, targets, campaigns and results (2026-12-09)

Four things, kept apart:

| | What it is | Whose |
|---|---|---|
| **Reference baseline** | What Conjecture recommends verifying for a system with these capabilities: the foundation, the packs that apply, and the catalog checks that apply | Conjecture's |
| **Project targets** | What the organization commits to verifying | The organization's |
| **Campaign** | An organized effort to verify selected targets: scope, policy, schedule, executions | An execution construct |
| **Results** | What the evidence establishes | The evidence's |

- **A target** is a verification requirement (the ontology's term: what must be verified) adopted
  by the project, with its applicable scope and acceptance criteria. No new concept: a target
  reuses verification requirement.
- **A campaign is not the source of assurance intent.** Targets belong to the project. A campaign
  selects some of them and verifies them, and several campaigns may assess the same targets over
  time.
- **The reference baseline is something a project is assessed against, not a campaign.** No
  campaign is created automatically for any project.

This settles questions 4 and 5 below, and it changes question 1: adoption of knowledge and
targets lives with the project, and a campaign selects from it.

## 5. Questions to settle

1. **Where does adoption live?**
   - (a) It stays with the project, and campaigns narrow it, as today.
   - (b) It moves to each campaign, so two campaigns can hold different goals against the same
     system.
   - (c) The project holds a baseline, and a campaign may add packs to it as well as leave
     entries out.

   (c) keeps today's navigation and adds one capability. Recommendation: (c).
2. **Is the regime mapping a fact about the system, or a choice of a campaign?** It reads as a
   fact: a test proves what it proves whatever the goal. If so, it belongs to the project, and
   every campaign reads the same map.
3. **Does the mapping stay in `conjecture.yaml` (Git, reviewed like code) or move to the
   database (proposed and accepted record by record)?** Today Git owns knowledge and the database
   owns what happens to it (`docs/STORAGE.md`). A mapping that agents propose and people accept
   item by item looks like database work. A mapping teams want to review in a pull request looks
   like Git.
4. **What is a target?** The smallest useful form is a typed objective that names a scope (a
   failure mode, risk, property or surface), a rung on the assurance ladder, and optionally a
   threshold and a freshness. `verification requirement` in the ontology already says nearly
   this: "which checks, in which environment, above which threshold and how fresh". It may be
   that a target is a verification requirement a campaign adopts, not a new concept.
5. **Are Conjecture's broader targets a campaign every project has?** If so, steps 1, 2 and 6 of
   the person's path become one comparison.
6. **How far do agents go?** They could propose the regime inventory and its mapping, flag tests
   that map onto nothing as candidate failure modes, and propose tests or journeys for the gap.
   They wouldn't set targets, adopt knowledge or confirm a plan; those stay a person's decisions.

## 6. If we go ahead, in order

Each step is useful on its own and doesn't depend on the later ones. Each is tied to the step of
the person's path it serves.

1. **The regime inventory (step 3). Built:** Assurance Mechanisms → Your regime, the agent
   operation `test_regime`, `regime.py`. From the runs already recorded, list every test module the
   system's own regime ran, and say which are mapped to a check or failure mode and which are not.
   Agents read it and propose mappings for the unmapped ones. A view under Assurance Mechanisms
   shows "your regime in our terms". It needs no change to `conjecture.yaml` or campaigns.
2. **Targets on a campaign (step 1), and Conjecture's baseline as a campaign (step 2).** Targets
   are typed objectives, measured in the campaign's execution alongside today's acceptance, which
   stays as it is.
3. **The gap from targets, and proposals into it (step 4).** A campaign shows "what the targets
   require, minus what the regime proves", and agents propose tests, eval suites and journeys
   into it.
4. **Trace results back to targets (step 5).** A run recorded for a proposed suite names the
   suite, and the campaign shows which target it moved.
5. **Campaigns side by side (step 6).**
6. **Only then, if still wanted**, move assurance intent out of `conjecture.yaml` and decide
   question 1.

**The experience will need its own design pass** before steps 2 to 5 reach the console. The path
above is the brief for it.
