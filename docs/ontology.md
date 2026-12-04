# Conjecture's vocabulary

_Generated from `src/conjecture_behaviour_runner/knowledge/ontology.yaml` by `conjecture ontology write`. Edit the YAML, not this file._

The concepts of agentic engineering assurance, how they relate, and the boundary that separates each from the word it is most often confused with. **built**: exists in Conjecture's code. **declared**: a project declares it in its own files. **proposed**: named by the design, not built yet.

## The assurance argument

Conjecture keeps this chain connected — why a check is necessary, which risk it addresses, what evidence it produces, and whether that evidence is sufficient.

1. **principle** — What must remain true?
2. **risk** — What harm follows if it does not?
3. **failure mode** — How would the system fail that way?
4. **verification requirement** — What evidence would show it does not?
5. **check** — Which test or evaluation produces that evidence?
6. **evidence** — What was observed, and at which commit?
7. **gate** — Does the evidence meet the release criteria?
8. **gate decision** — Met, not met, insufficient, or undecidable?

## The system under assurance

### system · _declared_

The agentic system being assured — its code, prompts, models, configuration and data, as one thing whose behaviour must hold.

- has **capability**
- has **boundary**
- has **engineering context**
- is classified by **system type**

### capability · _built_

Something the system can do that makes a class of failure possible — keeps state across turns, executes external actions, delegates to other agents. Capabilities, not the system's type, decide which failure modes apply.

- _Not system type:_ A system type is a common bundle of capabilities used to browse; two systems of one type can differ in a capability, and the capability decides.

### system type · _built_

A recognisable kind of agentic system (conversational and stateful, coding agent, autonomous task agent, agentic workflow, multi-agent, computer-use) — an overlapping grouping of capabilities, for finding what usually applies.

- has **capability**

### boundary · _declared_

A line the system's design says must never be crossed — model output proposes and code owns state; every tenant read is scoped.


### engineering context · _declared_

The documents that state how the team builds — agent instructions, the constitution, practices, guidance, governance, remediation and verification rules. The project's engineering discipline, read locally and cited, never copied.


### reference system · _built_

A small system of one system type, built to behave correctly and to take a planted fault on demand — used to prove that checks can fail and to show a pack working end to end.

- is a kind of **system**
- is classified by **system type**
- _Not system:_ The system is the one being assured; a reference system exists only to prove the checks, and passing against it proves nothing about the system.

### change · _built_

A modification to the system under assurance — code, prompt, model, configuration or data — judged by a gate before it is released. Today a change is identified by its commit; a candidate configuration (a model swap on one hop) is proposed.

- _Not proposal:_ A proposal changes Conjecture's knowledge about the system (a rule, a failure mode, a link); a change changes the system itself.

## Assurance knowledge

### principle · _built_

A statement of what must remain true, held in the constitution with an id, a version, a section, an enforcement level and the checks that enforce it.

Also called: rule, constitution rule, engineering rule.

- is part of **constitution**
- is classified by **enforcement level**
- addresses **risk**
- guards against **failure mode**
- is verified by **check**
- _Not boundary:_ A boundary is the system's own design line; a principle is the engineering rule the team holds itself to, which may state a boundary.

### constitution · _declared_

The project's principles as versioned rules — the engineering discipline distilled into statements a gate can hold the system to.

- is part of **engineering context**

### enforcement level · _built_

How strongly a principle binds — required, recommended or advisory. At a gate it becomes block, warn or inform.

- Values: `required`, `recommended`, `advisory`

### risk · _proposed_

A potential adverse consequence, in the terms of the people the system serves — the system acts without a person's authority; work is reported done that was not done. It arises through failure modes.

- is realised as **failure mode**
- _Not failure mode:_ A risk is what could go wrong for people; a failure mode is how the system could fail. Several modes can realise one risk, and one mode can create several risks.

### failure mode · _built_

A class of way the system can fail, named by what goes wrong and stated as the law it breaks — never a single incident and never a fix.

- is part of **failure family**
- is part of **pack**
- is classified by **domain**
- is classified by **assurance ladder**
- has **provenance**
- requires **capability**
- is verified by **check**
- _Not incident:_ An incident is one occurrence; the failure mode is the class it belongs to.
- _Not bug:_ A bug is a defect in particular code that may realise a failure mode; fixing the bug without sealing the mode lets the class return.

### failure family · _built_

The generalised kind above a failure mode that carries across architectures — semantic interpretation failure, state integrity failure.


### domain · _built_

Where a failure mode sits on the reference model — cognition, knowledge, operations or governance.


### incident · _built_

One recorded occurrence of a failure — what happened, where, and the state it happened in. Evidence for a failure mode, kept out of public packs.

- is an instance of **failure mode**

### anti pattern · _built_

A construction practice that makes a failure mode likely — authorisation enforced only by a prompt, a phrase list deciding what a person meant.

- makes likely **failure mode**

### mitigation · _built_

A pattern that reduces a failure mode's likelihood or impact — a deterministic gate before an external action, a sole owner for a decision.

- addresses **failure mode**
- _Not control:_ A control is a particular mechanism in a particular system; a mitigation is the reusable pattern it implements.

### control · _proposed_

The mechanism in this system that constrains a risk — the authorisation gateway, the transaction guard — whose working is what evidence must prove.

- addresses **risk**
- is an instance of **mitigation**

### pack · _built_

A reusable set of failure modes for a kind of system, shipped without anyone's test results or incident evidence. A project adopts packs and adds its own registry beside them.


### provenance · _built_

Where a piece of knowledge came from — a library pack, the project's own registry — so a local entry that overrides a pack's says so.


### stage model · _proposed_

The stages of one correct unit of work for a system type — for conversational systems, the golden turn from cognition through authority and delivery to execution — used to place each failure mode at the stage where it breaks, and to say where to look first when one occurs.

- is part of **pack**
- is about **system type**
- _Not domain:_ The domain places a failure mode on the reference model shared by every system type; a stage places it within one system type's unit of work.

### maturity · _proposed_

How far the knowledge and techniques for a system type, or a technique itself, have been carried — proposed, seeded, maturing, mature — computed from a stated checklist and never claimed. For a system type the checklist is doctrine, failure modes, a stage model, a reference system with sensitivity proofs, static and behavioural checks, an observe battery, a catalog of failure classes, and evidence a gate has bound.

- is about **system type**
- is about **technique**
- _Not assurance ladder:_ The ladder says how far each failure mode of one project has been carried; maturity says how complete the knowledge and techniques for a whole system type are.

## Verification

### verification requirement · _built_

What evidence is sufficient to say a failure mode is held or a principle is enforced — which checks, and (proposed) in which environment, above which threshold and how fresh. Today its string form is a mode's verified_by or a rule's enforced_by.

- is about **failure mode**
- is about **principle**
- names **check**

### check · _built_

The unit a verification requirement names — a test file, one test, a script or scenario, an eval or a scanner rule — bound exactly to the evidence that is about it.

- _Not test case:_ A check may hold many test cases; the requirement names the check, the evidence reports the cases.

### test case · _built_

One executable assertion — inputs, an action and an expected outcome — and the unit a test report records as passed, failed, errored or skipped.

- is part of **check**
- reads **fixture**
- _Not eval:_ A test case is deterministic with the model frozen; an eval measures a model-in-the-loop behaviour over many cases against a threshold.

### regression test · _built_

A test that keeps a fixed failure fixed — it fails without the fix, on the path the person actually hits. The regression suite is the set of them.

Also called: regression, anchor.

- is a kind of **test case**
- _Not regression:_ In everyday speech a regression is a behaviour that got worse; Conjecture calls that a failing check or a regressed eval, and keeps 'regression test' for the proof that a fix stays fixed.
- _Not ratchet:_ A regression test proves one fix stays fixed; a ratchet limits one important metric.

### ratchet · _proposed_

A one-way limit on an important metric — the count of unscoped statements, the number of failing tests against a baseline — that may only move toward better.

- is a kind of **check**
- _Not regression test:_ Pinning a fix's own source text is not a ratchet; a ratchet measures something that matters across the whole system.

### eval · _built_

A measurement of a behaviour that involves a live model, over a set of golden cases, scored against a stated threshold and run with a declared budget. Its result is evidence in the live-cognition environment.

Also called: evaluation, model eval.

- is a kind of **check**
- reads **golden case**
- _Not test case:_ Tests with the model frozen prove the code handles a decision; only an eval shows whether a model makes it. A model swap is judged on evals, not on frozen tests.

### fixture · _built_

The recorded input and state a check runs against — a conversation, a pasted document, a seeded database — kept so the check runs the same way every time.

- _Not golden case:_ A fixture is input and state; a golden case is a fixture together with the outcome it must produce.
- _Not test case:_ The test case is the assertion; the fixture is what it is asserted over.

### golden case · _built_

A fixture with its expected outcome — the decision a router must make for this message, what must never appear — used by evals and behavioural scripts.

- is a kind of **fixture**

### script · _built_

The runnable form of a multi-turn behavioural check — its turns, each with a stimulus, an optional pinned decision and the invariants to hold after it — played back through the system's real surface by a driver, asserting state laws over the whole trajectory rather than the wording of replies.

Also called: behavioural script, golden.

- is a kind of **check**

### scenario · _built_

A described multi-turn path through the system — the authored trajectory of twists that could break a state law, its scope and the outcomes it must reach. Conjecture compiles one into a script to run it; another tool's journey (a browser scenario) is a scenario that tool's driver runs.

Also called: journey.

- is a kind of **check**
- produces **script**
- has **trajectory**
- _Not script:_ A scenario describes the path; a script is the runnable form Conjecture's runner plays back. Conjecture's scenario language is experimental; its scripts are the stable form.

### turn · _built_

One step of a script — a stimulus (a person's message today; agent and system events are designed for), optionally a pinned decision and the effects that arrange its state, and the invariants that must hold after it.

- is part of **script**
- reads **pinned decision**

### driver · _built_

How Conjecture's runner acts on the system through its real surface — calling its handler in process, or over HTTP — and reads back what happened.

Also called: adapter, host adapter.

- produces **observation**
- _Not evidence provider:_ A driver is how the runner reaches the system; a provider is the tool whose output becomes evidence. The runner is a provider; its drivers are not.

### observation · _built_

What a driver reads back after a turn — who owns the turn, the active kind of work, the pins, the outcome and any extras the project projects. Invariants are checked against it.

- is part of **trajectory**

### trajectory · _built_

The ordered turns of one path with what was observed after each. Authored, it is what a scenario intends; observed, it is what one run did, and the record evidence is made from.

- has **turn**

### invariant · _built_

A state law asserted after a turn or over a script's whole trajectory — the owner of the turn did not change, the pin survived — checked by code against the observations, never by judging prose.

- is part of **script**
- reads **observation**
- _Not eval:_ A script's invariant list may also hold content criteria. Those that compare what was retrieved or selected are checked by code. judged_at_least is not an invariant: a model scores the answer against a threshold, so it is an eval's criterion, its evidence is live-cognition evidence, and it fails closed when no judge is bound.

### pinned decision · _built_

A model's decision for one turn — the label a classifier or router chose — recorded once, with where it came from, and replayed, so a check proves what the code does with that decision repeatably and without calling the model.

Also called: cognition pin, freeze.

- is a kind of **fixture**
- is classified by **evidence environment**
- _Not golden case:_ A golden case states what the model must decide; a pinned decision replays what was decided, and says nothing about whether the model would decide it again — only an eval shows that.

### run budget · _built_

The declared ceiling on what one run may spend — model calls and seconds — checked before every step. A run over it stops with the reason; a run that cannot measure its spending refuses to start. The default is zero.

- is part of **run**

### sensitivity proof · _built_

The proof that a check can fail — the same check, run against a reference system with a fault planted in it, goes red. A check that passes on a planted fault proves nothing.

Also called: planted fault, planted bug.

- is about **check**
- reads **reference system**

### technique · _proposed_

A way of producing evidence — static analysis, tests with the model frozen, behavioural scripts under pinned decisions, evals with a live model, security scanning — with the evidence format it yields and the environment its evidence comes from.

- produces **evidence**
- is classified by **evidence environment**
- _Not evidence provider:_ A technique is the method; a provider is the tool that carries it out. One technique can have several providers.

## Evidence

### evidence · _built_

What a provider observed — a test report, an eval result, a scan — bound to the checks it is about and to the commit it was produced at.

- is about **check**
- is classified by **evidence status**
- is classified by **evidence environment**
- _Not check:_ The check is what must be shown; the evidence is what was observed.
- _Not verdict:_ Evidence is an observation; a verdict is a person's judgement on it.

### evidence status · _built_

What one check's evidence amounts to at a gate — missing, for another commit, stale, from an incomplete run, failed, inferred only, or passed. The first that applies.

- Values: `missing`, `other_commit`, `stale`, `incomplete`, `failed`, `inferred`, `passed`

### inferred evidence · _built_

A check that ran in a complete run that lists only its failures, and is not among them. Shown as its own state and never counted as passed unless the criteria accept it.

- is a kind of **evidence**

### evidence provider · _built_

A tool that produces evidence — pytest and Playwright (test reports), evaluation frameworks and MLflow (eval results), security scanners (SARIF), the CI system that runs them, and Conjecture's own behaviour runner. Replaceable; the judgement is not.

Also called: integration, provider.

- produces **evidence**
- serves **technique**

### evidence environment · _built_

How close to the real path the evidence was produced — stub (the decision is written into the check), pinned cognition (recorded model decisions replayed), live cognition (a model decided during the run), operational (observed in real use). Each run mode has a default environment; stamping it on evidence, and a requirement demanding a minimum, are proposed.

- Values: `stub`, `pinned_cognition`, `live_cognition`, `operational`

### run · _built_

One execution of a suite recorded by the host — when, at which commit, complete or not, and what failed.

- produces **evidence**

### assurance ladder · _built_

How far each failure mode has been carried — named, governed by a principle, verified by named checks, evidenced by a passing run — with inferred and failing shown as their own states.

- reads **evidence**
- Values: `named`, `governed`, `verified`, `evidenced`

## Judgement and release

### assurance · _built_

Justified confidence that a system satisfies its requirements and operates within acceptable risk — established by evidence against stated criteria, and by a person's judgement where the evidence ends. What Conjecture, an assurance platform, exists to establish.

- rests on **evidence**
- rests on **release criteria**
- rests on **verdict**
- _Not testing:_ Testing produces observations; assurance is the argument from principle to risk to failure mode to evidence that those observations are sufficient.

### finding · _built_

A candidate weakness surfaced by an audit, a scan or a run, waiting for a person's verdict.

- names **failure mode**

### verdict · _built_

A person's adjudication of a finding, a failure mode or a principle, kept append-only — confirmed weakness, false positive, inconclusive, verified mitigation.

- judges **finding**
- _Not gate decision:_ A verdict is a person's; a gate decision is computed by code from the evidence and the criteria.
- Values: `confirmed_weakness`, `false_positive`, `inconclusive`, `verified_mitigation`

### proposed classification · _built_

A model's reading of a run or a finding — pass, fail or inconclusive, with its reasons and the failure mode it suspects — offered to a person, who records the verdict.

- is about **finding**
- _Not verdict:_ A proposed classification is a model's; a verdict is a person's, and only a verdict stands. Some older code names the model's field verdict; it is the model's proposal all the same.

### release criteria · _declared_

The project's stated standard for releasing — its gates, the evidence rules each applies, and who may grant a waiver. A person's decision, changed through review.


### gate · _built_

A named point in a pipeline (merge, deploy) at which Conjecture decides whether the evidence satisfies the release criteria. It runs nothing and deploys nothing.

- is part of **release criteria**
- reads **evidence**
- judges **change**
- produces **gate decision**

### gate decision · _built_

The gate's answer — met, met with warnings, not met (refuted by evidence), insufficient (not known), undecidable (the inputs could not be trusted) — each with its own exit code.

- Values: `MET`, `MET_WITH_WARNINGS`, `NOT_MET`, `INSUFFICIENT`, `UNDECIDABLE`

### waiver · _proposed_

A person's recorded acceptance that a subject may release without sufficient evidence — who, why, until when, for which gates and which statuses. Never an agent's.

Also called: accepted risk, exception.

- is part of **release criteria**
- is about **verification requirement**

### residual risk · _built_

The exposure that remains — failure modes unproven, evidence missing, findings without a verdict, waivers in force.

- reads **assurance ladder**
- reads **finding**
- reads **waiver**

### release readiness · _proposed_

Whether a change may be released, read from a gate's decision and the residual risk behind it.

- reads **gate decision**
- reads **residual risk**
- _Not gate decision:_ A gate decision judges the evidence for one gate; readiness also weighs what remains unproven behind it.

## Operating Conjecture

### proposal · _built_

A suggested change to the project's assurance knowledge, filed by an agent or a person and decided by a person; an accepted one is applied to the project's files as a reviewable diff.

- changes **principle**
- changes **failure mode**
- changes **release criteria**
- changes **skill**
- Values: `project_file`, `failure_mode`, `rule`, `guards`, `verified_by`, `release_criteria`, `host`, `skill`, `verdict`

### skill · _built_

The procedure for doing one stage of the assurance method well, written so a coding agent can follow it. Skills grow from practice and arrive as proposals.

- serves **method stage**
- reads **engineering context**
- uses **operation**

### method stage · _built_

One stage of the assurance method — frame, baseline, diagnose, seal, evidence, adjudicate, recommend.

- Values: `frame`, `baseline`, `diagnose`, `seal`, `evidence`, `adjudicate`, `recommend`

### operation · _built_

One thing Conjecture can be asked to do, served identically through the command line and the MCP server. Agents have read operations and one write, propose.

- produces **proposal**

### door · _built_

The way a request reached Conjecture — the command line, the MCP server, the console — recorded on every operation. Authority is enforced in Conjecture, whichever door is used.

- exposes **operation**

## Relation types

- **is a kind of** (`is_a`) — Everything true of the target is true of this.
- **is part of** (`part_of`) — Held inside the target, which is the whole it belongs to.
- **has** (`has`) — Carries the target as a declared property or part of its description.
- **is classified by** (`classified_by`) — Takes its value, or its place, from the target's set of values.
- **requires** (`requires`) — Applies only where the target is present.
- **guards against** (`guards`) — States the law whose breach is the target.
- **addresses** (`addresses`) — Exists to prevent the target or reduce it.
- **is realised as** (`realised_as`) — Comes about through the target.
- **makes likely** (`makes_likely`) — Raises the chance of the target.
- **is an instance of** (`instance_of`) — Is one particular case of the target, which is the general class.
- **is verified by** (`verified_by`) — Is shown to hold by the target. A rule lists these as enforced_by, a failure mode as verified_by.
- **names** (`names`) — Refers to the target by its identifier, so the two can be bound exactly.
- **is about** (`about`) — Says something about the target and is bound to it.
- **reads** (`reads`) — Takes the target as an input to a judgement or a procedure.
- **produces** (`produces`) — Brings the target into existence when it runs or decides.
- **judges** (`judges`) — Decides something about the target.
- **rests on** (`rests_on`) — Is justified by the target; without it the claim does not stand.
- **serves** (`serves`) — Carries out the target.
- **uses** (`uses`) — Calls on the target to get its work done.
- **exposes** (`exposes`) — Makes the target reachable.
- **changes** (`changes`) — When accepted and applied, alters the target.

Everyday words this vocabulary does not adopt as concepts: bug, regression, testing. A boundary above says what Conjecture calls the thing instead.
