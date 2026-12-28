# The Conjecture Ontology of Agentic System Assurance

_Generated from `src/conjecture_behaviour_runner/knowledge/ontology.yaml` by `conjecture ontology write`. Edit the YAML, not this file._

The semantic foundation of Conjecture: the concepts of agentic system assurance, how they relate, their value domains and rules, and the boundary that separates each from the word it is most often confused with. **built**: exists in Conjecture's code. **declared**: a project declares it in its own files. **proposed**: named by the design, not built yet.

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

### Around the argument: the kinds of doctrine

Two cuts decide most cases: is it about the system or about the engineering work, and is it stated as what to hold to or as what goes wrong?

| Kind | About | Contributes | Tells it apart |
|------|-------|-------------|----------------|
| **principle** | either | Why it matters | Which engineering value is at stake? Too general to be breached directly: a law states it precisely. |
| **law** | system | What must hold | Which requirement, precise enough that a breach can be recognised? It guards the failure modes that breach it. |
| **invariant** | system | What must always be true of state | Which condition holds at every moment, not only after an act? |
| **failure mode** | system | What goes wrong in the running system | How does the system fail — the breach of a law, observed in behaviour? |
| **anti pattern** | engineering work | How the work goes wrong | Which recurring way of building or fixing undermines a principle or a law, and so introduces failure modes, without being one? |
| **engineering practice** | engineering work | How the work is done well | Which way of working addresses an anti-pattern before a failure exists? |
| **architectural pattern** | system | How the system is shaped to hold | Which structure makes a law hold by construction? |
| **mitigation** | system | What prevents or detects a failure | Which control stops a failure mode, or catches it when it happens? |
| **constitution rule** | either | Where a project states its own doctrine | Which section? A principle, law, invariant or constraint says what to hold to; a remediation rule says how a found failure is fixed (diagnose, seal the class); a verification rule says how a fix is proved; a practice rule says how the work is done. |

## The system under assurance

### system · _declared_

The agentic system being assured — its code, prompts, models, configuration and data, as one thing whose behaviour must hold.

- has **capability**
- has **boundary**
- has **engineering context**
- is classified by **system type**

### stack inventory · _built_

The system's technology stack — runtimes and images, frameworks, model SDKs, data stores, cloud services and deployment units — read from the repository's own manifests and kept as a CycloneDX file that records a fingerprint of every file it was read from. It is current exactly when none of those files has changed and no manifest has appeared, so freshness is computed on reading and nothing has to run on a schedule.

- is part of **system**
- _Not capability:_ A capability is what the system can do; the stack is what it is built from. A component may suggest a capability, and a person still decides it.

### capability · _built_

Something the system can do that makes a class of failure possible — keeps state across turns, executes external actions, delegates to other agents. Capabilities, not the system's type, decide which failure modes apply. Each belongs to one architectural domain (cognition, knowledge, operations, governance).

- is a kind of **characteristic**
- _Not system type:_ A system type is a common bundle of capabilities used to browse; two systems of one type can differ in a capability, and the capability decides.
- Values: `cognition`, `knowledge`, `operations`, `governance`

### characteristic · _proposed_

Something true of a system that a definition's applicability can require — a capability (what the system can do) or an architectural condition (how it is built). Drawn from a governed, versioned vocabulary with stable identifiers, definitions and stated predicate meaning. A project declares each as present, absent or not yet known, and not yet known is never read as absent.

- is about **system**
- _Not system type:_ A system type is a browsing preset over characteristics; applicability reads the characteristics, never the type.

### architectural condition · _proposed_

A characteristic of how the system is built — one owner of a task at a time, a router choosing the handler for each input, more than one path able to answer the same input, a finite set of control tokens. Architecture-specific knowledge applies only where its conditions hold.

- is a kind of **characteristic**
- is part of **architectural pattern**

### operating domain · _proposed_

The conditions under which a capability is designed and validated to operate — a capability boundary, never a permission and never a guarantee of outcome. A target domain stays unassessed until evidence exists; at run time the system is inside, outside or unknown, and a missing or stale observation is never proof of being inside. The term comes from automated driving; applying it to software agents is an extension, not a claim that automotive standards govern them.

Also called: operational design domain, ODD.

- is about **capability**
- rests on **evidence**
- _Not boundary:_ A boundary is a line the design says must never be crossed; outside the operating domain the system is unvalidated, not forbidden.
- _Not evidence environment:_ The evidence environment says how real a check's decisions were; the operating domain says which conditions the system is validated under.
- _Not scenario:_ A scenario's scope (in scope, out of scope, expected refusal) is the operating domain as one check states it; the operating domain is the system's, across every check.

### operating envelope · _proposed_

The narrower conditions one component — an agent, a group of agents — is designed for inside the operating domain. Narrower only by design; it never widens the domain.

- is part of **operating domain**

### system map · _built_

The assessed system's architecture drawn on the reference frame — initiation surfaces, the four architectural domains, external systems — filled only from what the project declares, with findings and coverage as overlays. An undeclared element says so; nothing is drawn that is not declared.

- is about **system**
- has **boundary**

### system type · _built_

A system archetype — a canonical architectural kind of agentic system, defined by what it does and characterised by indicative assurance concerns. Archetypes overlap and are non-exclusive; a system may exhibit several at once. They support characterising a system and discovering the engineering knowledge relevant to it.

- has **capability**
- Values: `conversational_stateful`, `research_synthesis`, `coding_agents`, `autonomous_task`, `ambient_event_driven`, `agentic_workflows`, `multi_agent`, `computer_use`, `physical_embodied`, `realtime_control`, `supervisory_protection`, `self_evolving`

### archetype dimension · _built_

An organisational lens over the system archetypes — interaction modality, cognitive and engineering purpose, execution organisation, initiation and lifecycle, distribution of agency, environment and temporality, governance responsibility, adaptation and evolution — used to discover and present them.

- is about **system type**
- Values: `interaction_modality`, `cognitive_purpose`, `execution_organization`, `initiation_lifecycle`, `distribution_of_agency`, `environment_temporality`, `governance_responsibility`, `adaptation_evolution`

### context dimension · _proposed_

A dimension that classifies a system independently of its archetypes — the application domain it serves, its operating environment, its governance configuration and its criticality as the project's own safety analysis rates it.

- is about **system**
- Values: `application_domain`, `operating_characteristics`, `governance_characteristics`, `criticality`

### arrangement · _proposed_

A reusable kind of coordination, defining how work progresses, what activates a participant and what settles the work — a path that orders work (sequential, choice, fan-out and fan-in, bounded loop), a hub that centres it (lead and specialists, hierarchy) or a habitat that shares it (handoff, committee, market, shared board; a governed mesh once its protocol is specified).

- is about **system type**
- Values: `path.sequential`, `path.choice`, `path.fanout_fanin`, `path.bounded_loop`, `hub.manager_worker`, `hub.hierarchy`, `habitat.handoff`, `habitat.committee`, `habitat.market`, `habitat.blackboard`, `habitat.mesh`

### formation · _proposed_

One arrangement instantiated within a defined work boundary of a system, with the work, participants, roles, authority and constraints that make it a concrete coordination boundary. Formations stand side by side; one is not nested inside another.

- is an instance of **arrangement**
- is part of **system**

### adaptive capability · _proposed_

A capability by which a system changes its own behaviour — contextual adaptation, persistent learning, self-evaluation, self-correction, self-optimisation, self-modification and recursive self-improvement. Distinct and possibly overlapping; not a maturity ladder.

- is a kind of **capability**

### improvement governance · _proposed_

How an improvement process is governed — objectives and acceptance criteria, authorised modification scope, protected constraints, initiation authority, independent evaluation, human approval, promotion authority, resource limits, change provenance, rollback, and the evidence a change invalidates.

- is about **adaptive capability**
- is about **system**

### type determination · _built_

What the evidence says about one archetype for this system, determined by code from the archetype's defining capabilities as declared and as observed by accepted discovery observations; an observation outranks a declaration, and who observed is recorded.

- is about **system type**
- is about **system**
- Values: `established`, `observed_unnamed`, `declared`, `implied`, `contradicted`, `named_only`, `not_this_type`, `undetermined`

### boundary · _declared_

A line the system's design says must never be crossed — model output proposes and code owns state; every tenant read is scoped.


### boundary kind · _proposed_

The kind of boundary involved: structural (code can tell when it is crossed), intent-relative (crossed only against what the person wanted) or authority-relative (crossed when an actor acts beyond what it was granted).

- is classified by **boundary**
- _Not boundary:_ A boundary is one declared line; its kind says how a crossing can be decided. An intent-relative crossing cannot be decided by code alone.

### system context · _declared_

The authoritative declaration of the system being assured — its characteristics, boundaries, the knowledge it adopts and how it specialises that knowledge. Declared by the project; everything computed about the system reads it.

- is about **system**
- has **characteristic**
- has **boundary**
- adopts **pack**
- has **system scope**
- _Not applicability:_ Context says what the system is and what knowledge it takes in; applicability is determined from that, not declared.
- _Not engineering context:_ The engineering context is how the team builds; the system context is what is being assured.

### system scope · _declared_

Which part of a repository is the system under assurance — the paths it includes and the paths it leaves out — and the product surfaces being evaluated. A repository is the asset under test; a scope narrows it to the product surface sought. Undeclared, the whole repository is in scope.

- is about **system**
- has **product surface**
- _Not system context:_ Context says what the system is and what it can do; the scope says which code and which surfaces are it.

### product surface · _declared_

A part of the system a person or another system reaches — a conversation, a page, an API — declared by the project, with the paths that implement it where they are known. Verification over product surfaces is planned against these.

- is part of **system scope**
- _Not system map:_ The surfaces a host derives from its own code are an inventory of the implementation; a product surface is declared, as the people who use it see it.

### surface capability · _built_

A capability stated for one product surface, true or false, so that applicability is computed where the failure could occur and not only for the system as a whole. A capability the system declares absent is absent at every surface; one a surface leaves unstated is undetermined there.

- is about **product surface**
- is a kind of **capability**
- _Not system context:_ The system context says what the system can do somewhere; a surface capability says where.

### observed capability · _built_

A capability established by examining the implementation — present, absent or uncertain — with the files that show it and who observed it. Filed as a proposal; once a person accepts it, it stands beside the declaration and can widen what applies, never narrow it.

- is about **capability**
- rests on **evidence**
- is an instance of **proposal**
- _Not system context:_ The system context is what the project declares, a claim; an observed capability is established from the code.
- Values: `present`, `absent`, `uncertain`

### observed surface · _built_

A way into the implemented system found in its code — a route, a tool, a job, an agent entry point — placed under the declared product surface it belongs to, or reported as undeclared.

- names **product surface**
- is about **system**
- is an instance of **proposal**
- _Not product surface:_ A product surface is declared, as the people who use it see it; an observed surface is found in the implementation and may belong to none.

### observation gap · _built_

What discovery could not settle from the code it could read, and what would settle it. Undetermined is a correct answer; a guess is not.

- is about **capability**
- is an instance of **proposal**

### observer · _built_

Who made an observation — the project's own coding agent, Conjecture's discovery agent or a person. Only Conjecture's own agent is independent of the project, and an assurance claim says which it rests on.

- produces **observed capability**
- produces **observed surface**
- Values: `project_agent`, `conjecture_agent`, `person`

### capability discrepancy · _built_

Where the declaration and an accepted observation disagree about a capability, computed by code — agrees, discrepancy, undeclared or not yet observed. A capability declared absent but observed present is contested, and a failure mode needing it is undetermined, never not applicable.

- reads **system context**
- reads **observed capability**
- is about **capability**
- _Not verdict:_ A verdict is an adjudication by whoever governance authorises; a discrepancy is computed, and adjudicates nothing.
- Values: `agrees`, `discrepancy`, `undeclared`, `unobserved`

### engineering context · _declared_

The documents that state how the team builds — agent instructions, the constitution, practices, guidance, governance, remediation and verification rules. The project's engineering discipline, read locally and cited, never copied. The library informs; the engineering context establishes what is adopted, prohibited, applicable and required.

- _Not pack:_ A pack is available knowledge; the engineering context says which packs are activated and which of their principles, techniques and failure modes this project adopts or requires.

### reference system · _built_

A small system of one system type, built to behave correctly and to take a planted fault on demand — used to prove that checks can fail and to show a pack working end to end.

- is a kind of **system**
- is classified by **system type**
- _Not system:_ The system is the one being assured; a reference system exists only to prove the checks, and passing against it proves nothing about the system.

### change · _built_

A modification to the system under assurance — code, prompt, model, configuration or data — judged by a gate before it is released. Today a change is identified by its commit; a candidate configuration (a model swap on one hop) is proposed.

- _Not proposal:_ A proposal changes Conjecture's knowledge about the system (a rule, a failure mode, a link); a change changes the system itself.

### minimal agentic baseline · _built_

The least system foundational knowledge is measured against — an agentic system, one with one or more agents. Nothing more is assumed — no language model, natural-language input, conversation, persistent memory, delegation or external actuation, and no particular agent architecture. A failure that needs nothing beyond it is foundational, so a failure of an agent's responsibility, authority, discretion or autonomy can be, whatever the architecture. An entry says so by stating it requires no capability; one that names a capability is capability-specific.

- is a kind of **system**
- has **agent**
- _Not capability:_ The baseline is what every agentic system has; a capability is what only some have. Conversation, persistent state and delegation are capabilities, not part of the baseline.

### agent · _declared_

A performer that is software — it decides and acts on its own in the context of work, through tool calls, which is why it is governed. It is given a responsibility, an authority, discretion within that authority, autonomy, supervision and an accountable party. A worker, not a unit of work. Neither a language model by itself nor a deterministic workflow is necessarily an agent.

- is part of **system**
- has **responsibility**
- has **authority**
- has **discretion**
- has **autonomy**
- has **supervision**
- has **accountability**

### agent skill · _declared_

A way a person uses one of the system's agents, named as they would name it, with the tools it calls — or none, when the agent is used without tools. The unit a person reaches an agent by, and so the unit its failures are found in.

- is part of **agent**
- _Not skill:_ A skill is Conjecture's own instructions for a coding agent; an agent skill is a way a person uses an agent of the system under assurance.
- _Not agent prompt:_ An agent skill is what a person does with the agent; a prompt is what the agent runs with to do it.

### agent prompt · _declared_

A prompt one of the system's agents runs with, named by its key and where it lives (a prompt library, a file), with its role (system, classifier, ...). Conjecture records where a prompt lives, never its text.

- is part of **agent**

### responsibility · _proposed_

The work or objective assigned to an agent — what it is expected to deliver. It sets the agent's mandate more than it bounds it.

- is about **agent**
- _Not accountability:_ Responsibility is the work an agent is given; accountability is who answers for the result.

### authority · _proposed_

What decisions an agent may make, what actions it may take and what commitments it may enter, on whose behalf. Being able to reach a system is not authority to act in it.

- is about **agent**
- _Not autonomy:_ Authority is what an agent may do; autonomy is how independently it does it.

### discretion · _proposed_

How much latitude an agent has to choose — the route, the means, the judgement — inside the authority it was granted.

- is about **authority**
- _Not authority:_ Authority sets which acts are allowed; discretion is the freedom to choose among them.

### autonomy · _proposed_

How independently an agent may start, decide and carry out work without a person stepping in. A necessary property of an agent, not an optional capability; its degree and operating boundaries are configured, per act rather than as one level for the agent.

- is about **agent**
- _Not capability:_ Every agent has some autonomy. The capability operates_autonomously names a high degree of it, running without a person approving its acts, that some failures need.
- _Not supervision:_ Autonomy is how far an agent may go alone; supervision is who oversees it and when a person must step in.

### configured autonomy · _proposed_

The autonomy granted to an agent — the intended degree of independence, as set.

- is a kind of **autonomy**
- _Not effective autonomy:_ Configured autonomy is what is granted; effective autonomy is what the agent can actually exercise.

### effective autonomy · _proposed_

The autonomy an agent can actually exercise — what remains of the configured autonomy once its authority, discretion, supervision, capability and operating conditions are applied.

- is a kind of **autonomy**
- rests on **configured autonomy**

### supervision · _proposed_

Who oversees an agent's work, and when a person must approve, intervene, review or take an escalation.

- is about **agent**

### accountability · _proposed_

The formal obligation to answer for an agent's behaviour and outcomes, anchored in an accountable party.

- is about **agent**

## Assurance knowledge

### architectural pattern · _built_

A recurring way of constructing an agentic system — a turn-ownership ledger, a supervisor with workers, a state graph, a draft-then-commit pipeline — named by the architectural conditions it brings. A knowledge entry a project adopts by choice; it is one way to uphold a law, never the law itself.

- is about **system**
- _Not anti pattern:_ A pattern is a construction choice with known conditions; an anti-pattern is a practice that makes failure likely.

### principle · _built_

Foundational engineering doctrine that guides construction, operation or assurance. A project's constitution may state principles among its rules; a rule in its principle section is one.

- is part of **constitution**
- is classified by **enforcement level**
- is classified by **subject scope**
- is classified by **knowledge scope**
- is classified by **ownership level**
- adopts **principle**
- addresses **risk**
- guards against **failure mode**
- is verified by **check**
- _Not boundary:_ A boundary is the system's own design line; a principle is the engineering rule the team holds itself to, which may state a boundary.

### constitution rule · _built_

One statement of a project's constitution, with an id, a version, a section, an enforcement level and the checks that enforce it. Its section says what kind of doctrine it states — a principle, a law, an invariant, a constraint, or a remediation, verification, practice or governance rule — so a constitution rule is not by itself a principle.

Also called: rule, constitution rule, engineering rule.

- is part of **constitution**
- is classified by **enforcement level**
- guards against **failure mode**
- is verified by **check**
- adopts **principle**
- _Not principle:_ A principle is one kind of doctrine; a constitution rule is the project's statement of some doctrine, and its section says which kind.
- Values: `principle`, `constraint`, `remediation`, `verification`, `practice`, `governance`

### constitution · _declared_

The project's own rules, versioned — the engineering discipline distilled into statements a gate can hold the system to. Each rule names the declared document it codifies; a document never acquires rules from a rule's section.

- is part of **engineering context**
- rests on **engineering context**
- _Not engineering context:_ The engineering context is the documents the team writes — agent instructions, guidance, practices; the constitution is the one rule file codified from them, and the only thing the word names.

### enforcement level · _built_

How strongly a principle binds — required, recommended or advisory. At a gate it becomes block, warn or inform.

- Values: `required`, `recommended`, `advisory`

### risk · _built_

A potential adverse consequence, weighing likelihood and severity, in the terms of the people the system serves — financial loss from unauthorised purchases; work reported done that was not done. Conjecture links a risk to the failure modes that realise it; assessing business risk belongs to the people and processes that own it.

- is realised as **failure mode**
- _Not failure mode:_ A risk is what could go wrong for people; a failure mode is how the system could fail. Several modes can realise one risk, and one mode can create several risks.

### risk registry · _built_

A published collection of risks — each with its threat, examples, mitigations and its references into public frameworks — that a project adopts to inform what an assessment probes. Conjecture ships one for agentic AI. Adopting a registry asserts nothing about the system; it names what is worth checking.

- has **risk**
- _Not failure mode:_ A failure-mode registry holds the ways a system fails, stated as laws; a risk registry holds what could go wrong for people. The two are mapped, never merged.

### risk crosswalk · _declared_

Conjecture's own mapping beside a risk registry — the kinds of evidence that can address each category of risk, and the weakness codes (CWE) a scanner reports for a risk — so a finding reaches a risk by its code, never by its wording. Every row is a draft until a person decides it.

- is about **risk registry**

### failure mode · _built_

A class of way the system can fail, named by what goes wrong and stated as the law it breaks — never a single incident and never a fix.

- is part of **failure family**
- is part of **pack**
- is classified by **domain**
- is classified by **assurance property**
- is classified by **knowledge scope**
- is classified by **ownership level**
- is classified by **assurance ladder**
- has **provenance**
- requires **capability**
- specialises **failure mode**
- results in **effect**
- is verified by **check**
- _Not incident:_ An incident is one occurrence; the failure mode is the class it belongs to.
- _Not bug:_ A bug is a defect in particular code that may realise a failure mode; fixing the bug without sealing the mode lets the class return.

### failure family · _built_

A group of related failures that carries across architectures — semantic interpretation failure, state integrity failure. Membership is semantic, not inherited; a mode does not take its family's domain or properties, and a family's domain and scope come from its own definition, never from its members. Each family states its boundary, and its status is decided while its population, incident backing and verification readiness are computed.

- has **family boundary**
- is classified by **family status**

### domain · _built_

Where a failure mode sits on the reference model — cognition, knowledge, operations or governance. A definition is classified by the responsibility it violates (its primary domain) and may name related domains; where a particular incident's cause originated is diagnosed on the incident, never written onto the definition. Principles, controls and methods may apply across domains and need no primary domain.


### architectural concern · _declared_

What is assured — a concern of the architecture (memory and context, interaction and delivery, authority) that sits in an architectural domain and applies to any system with the characteristic it concerns.

- is part of **domain**

### anti pattern · _built_

A recurring undesirable way of building or working — authorisation enforced only by a prompt, a phrase list deciding what a person meant, a fix declared done because a person deferred to a fluent account. Its locus is a person's behaviour, an agent's, or the interaction between them (anti_pattern_locus); many anti-patterns of AI-assisted engineering are the last. It undermines principles, may violate laws, threatens invariants and predisposes a system to failure modes; none of these follows every time it occurs.

- undermines **principle**
- undermines **law**
- undermines **invariant**
- makes likely **failure mode**
- _Not failure mode:_ An anti-pattern is how something is built; a failure mode is how the system fails. An anti-pattern is related to the doctrine it works against directly, and is never given an invented failure mode to connect it.

### engineering practice · _built_

An adopted engineering rule about how a team builds, changes and proves a system — prove a fix on the user's path, stop after the third attempt, re-measure a finding before acting on it. A knowledge entry a project adopts by choice; it governs the work on the system, not the system's behaviour.

- is about **system**
- _Not architectural pattern:_ A pattern is how the system is built; a practice is how the team works on it.
- _Not mitigation:_ A mitigation is a property built into the system that reduces a failure; a practice is a way of working that a team follows.

### mitigation · _built_

A reusable pattern that reduces a failure mode's likelihood or impact — a deterministic gate before an external action, a sole owner for a decision. A knowledge entry of its own; a system's control is one implementation of it.

- prevents **failure mode**
- detects **failure mode**
- _Not control:_ A control is a particular mechanism in a particular system; a mitigation is the reusable pattern it implements.

### control · _proposed_

A mechanism in a particular system that prevents, detects or contains failure — a deterministic authorisation gateway, sandboxed execution with independent permission checks — whose working is what evidence must prove.

- prevents **failure mode**
- detects **failure mode**
- addresses **risk**
- is an instance of **mitigation**

### pack · _built_

A versioned collection for one kind of system that references — never copies — knowledge definitions (applicable principles, failure modes, anti-patterns, threats and vulnerabilities, control patterns, reference incidents, verification techniques) with its applicability rules, dependencies and provenance, and the executable skills and assessors that act on them. Shipped without anyone's test results or incident evidence. A collection, not a kind of knowledge; a project activates packs and adds its own registry beside them.


### ontology · _built_

The formal semantic model of a domain — its concepts, the relations between them, its value domains and its rules. This vocabulary is Conjecture's; a knowledge pack is expressed through one or more ontologies, and an external taxonomy is mapped into one, never merged.

- has **knowledge entry**
- _Not pack:_ An ontology defines what the words mean; a pack is a distributable collection of knowledge written in those words.

### provenance · _built_

Where a piece of knowledge came from — a library pack, the project's own registry. A project's entry that relates to a pack's declares how (it specialises it under a new id, overrides it with a reason, excludes it, or attaches checks to it), so a pack's definition never changes silently.


### stage model · _proposed_

The stages of one correct unit of work for a system type — for conversational systems, the golden turn from cognition through authority and delivery to execution — used to place each failure mode at the stage where it breaks, and to say where to look first when one occurs.

- is part of **pack**
- is about **system type**
- _Not domain:_ The domain places a failure mode on the reference model shared by every system type; a stage places it within one system type's unit of work.

### maturity · _proposed_

How far knowledge has been carried, computed from a stated checklist and never claimed. A definition runs proposed, documented, incident-backed, verification-ready, empirically validated; a system type's knowledge and a technique run proposed, seeded, maturing, mature. For a system type the checklist is doctrine, failure modes, a stage model, a reference system with sensitivity proofs, static and behavioural checks, an observe battery, a catalog of failure classes, and evidence a gate has bound.

- is about **failure mode**
- is about **system type**
- is about **technique**
- _Not assurance ladder:_ The ladder says how far each failure mode of one project has been carried; maturity says how complete the knowledge and techniques for a whole system type are.

### hazard · _proposed_

A condition or source with the potential to cause harm — an autonomous agent with unrestricted authority to initiate transactions. A safety concept. Harm is not limited to physical actuation; a decision-support agent can harm a person through a recommendation.

- is about **capability**
- makes likely **failure mode**
- _Not threat:_ A hazard is a source of harm whether or not anyone intends it (safety); a threat is a source capable of causing harm, often adversarial (security).

### threat · _proposed_

A potential source or event capable of causing harm — malicious content in a supplier's document trying to steer an agent. A security concept; Conjecture records and links threats and supports threat modelling.

- exploits **vulnerability**
- uses **exploit**

### vulnerability · _proposed_

A deficiency in the design, implementation, configuration or operation of a system that increases its susceptibility to one or more failure modes — transaction authorisation that relies only on model instructions. No adversary is required; it is triggered by accident as well as exploited on purpose.

Also called: weakness.

- enables **failure mode**
- makes likely **failure mode**
- _Not failure mode:_ A vulnerability is the weakness in the construction; the failure mode is how the system then fails. The same failure mode can follow from an ordinary reasoning error with no adversary at all.
- _Not cause:_ A vulnerability is the deficiency that stays in the system; a cause is a factor that contributes to it, or to a failure. Fixing a cause can remove a vulnerability; naming one does not establish the other.
- _Not threat:_ A threat is a source of harm, often adversarial; a vulnerability is the deficiency a threat or an accident exploits. Most vulnerabilities in agentic systems are reached with no adversary.

### exploit · _proposed_

A method that takes advantage of a vulnerability — indirect prompt injection that induces unauthorised execution.

Also called: exploit technique, attack technique.

- exploits **vulnerability**

### condition · _proposed_

A circumstance or state under which a vulnerability may manifest, a failure mode may occur, or a control may become ineffective — the agent holds transaction access and receives untrusted external content. It belongs to scenarios and the operating envelope, which decide when a failure manifests or needs testing.

Also called: operating condition, unsafe condition.

- enables **failure mode**
- undermines **control**
- is part of **scenario**
- _Not applicability:_ Applicability says whether a system is built so that a failure can occur at all; a condition says when, in such a system, it becomes possible.
- _Not trigger:_ A condition is a state of affairs that makes the failure possible; a trigger is the event that sets it off.
- _Not cause:_ A condition is not necessarily a cause: it describes when a failure can occur, not what contributes to it.

### trigger · _proposed_

An event that initiates a failure sequence — the agent processes malicious or ambiguous content.

- triggers **failure mode**

### cause · _proposed_

A factor that contributes to the existence, emergence or occurrence of a vulnerability, a failure mode or a failure event — no independent authorisation check at the transaction boundary. Established by diagnosis, not by correlation; an inferred cause keeps its basis and provenance until evidence supports it.

- makes likely **vulnerability**
- makes likely **failure mode**
- is an instance of **anti pattern**
- is about **incident**
- _Not anti pattern:_ A cause is one factor behind a particular vulnerability or failure; an anti-pattern is the recurring practice that keeps producing such causes.
- _Not trigger:_ A trigger starts the sequence; the cause is the weakness that let it run.
- _Not condition:_ A cause contributes to a failure or a vulnerability; a condition only describes when one can occur.

### effect · _proposed_

The immediate consequence of a failure — an unauthorised purchase order is created.

Also called: failure effect.

- results in **impact**
- _Not impact:_ An effect is what the failure did in the system; an impact is what that meant for people or the business.

### impact · _proposed_

The broader adverse consequence — financial loss, contractual liability. Contextual input; Conjecture reads it from the people who own it and never computes it.

Also called: business impact.

- is part of **risk**

### invariant · _proposed_

A property or condition that must remain true within a declared scope, including state, relationships, transitions, trajectories and truth claims — every persisted workflow graph conforms to the declared ontology; one tenant never reads another tenant's records. Stated as what must always be true or what must never be. Knowledge, not a check, so several verification mechanisms can evaluate the same invariant.

Also called: architectural invariant.

- guards against **failure mode**
- is classified by **knowledge scope**
- is classified by **ownership level**
- specialises **law**
- is verified by **check**
- _Not invariant check:_ The invariant is the knowledge; an invariant check is one mechanism that asserts it. The runner operationalises an invariant and never defines what it means.
- _Not law:_ A law prescribes; an invariant asserts a required property. The line is not behaviour against state: an invariant can govern a whole trajectory, and a law can govern who owns a piece of state. A law can be made checkable through an invariant that specialises it: delegated authority must not exceed granting authority, specialised as an agent's configured limits staying within its governing team's.
- _Not principle:_ A principle says what must remain true in general; an invariant is the property, within a declared scope, that makes it checkable.

### law · _proposed_

A normative rule governing permissible construction or behaviour within a declared scope — only authorised components may commit state; delegated authority must not exceed granting authority. Its breach is a failure mode.

- guards against **failure mode**
- is classified by **knowledge scope**
- is classified by **ownership level**
- is verified by **check**
- _Not principle:_ A principle is foundational engineering doctrine; a law is a rule specific enough that its breach can be named as a failure mode.
- _Not failure mode:_ Today a failure mode carries the law it breaks as a field. As an entry of its own, one law can guard several failure modes.
- _Not contextual constraint:_ A law must hold throughout its declared scope; a contextual constraint restricts what is permissible in one context, and may specialise a law without becoming one.

### contextual constraint · _built_

A restriction on permissible construction or behaviour under specified contextual conditions — mutation success responses are generated from the code-owned execution record. Conditional and scope-dependent; it may specialise a law, and it may uphold an invariant as one system's way of keeping it.

- specialises **law**
- rests on **invariant**
- guards against **failure mode**
- _Not law:_ A law is what must hold throughout its declared scope; a contextual constraint holds only in the context it names.
- _Not invariant:_ An invariant states what must hold; a constraint that upholds it is one system's construction decision for keeping it. Another system may keep the same invariant another way, so the constraint is never folded into the invariant, nor turned into a check of it. A check that the constraint is followed and a check that the invariant holds establish different things.

### assurance property · _built_

A quality at stake that cuts across every domain — safety, security, reliability, integrity, controllability, resilience, observability, efficiency, maintainability, usability. An entry may bear on several, each at a stated strength.

- is classified by **property strength**
- _Not domain:_ A domain says where in the architecture a failure sits; a property says which quality it puts at stake. Safety and security are properties, not domains.
- Values: `safety`, `security`, `reliability`, `integrity`, `controllability`, `resilience`, `observability`, `efficiency`, `maintainability`, `usability`

### knowledge scope · _built_

How far a definition travels — foundational (any agentic system, measured against the minimal agentic baseline), capability-specific (wherever a capability exists), architecture-specific (only under a construction pattern), implementation-specific (one system, stated explicitly). Scope is set by the conditions a failure necessarily needs; an architectural condition that is only one alternative among several does not make a definition architecture-specific. Narrow scope is not low value, and it is never presented as a requirement for every adopter.

- reads **minimal agentic baseline**
- _Not ownership level:_ Scope says where a definition applies; the ownership level says which library holds it. They are independent: knowledge an organization owns can apply across many systems.
- Values: `foundational`, `capability_specific`, `architecture_specific`, `implementation_specific`

### subject scope · _built_

What a principle, anti-pattern or engineering practice governs — the construction and operation of the system under assurance (system), how the work of building and changing it is conducted by people and coding agents (engineering), or how assurance of it is conducted and established (assurance). An entry may govern more than one. System is not runtime only; it covers architectural construction as well as behaviour. Engineering is the work, not what it produces, so an anti-pattern of engineering with AI agents is never a failure mode of the system being built.

- is about **principle**
- is about **anti pattern**
- is about **engineering practice**
- _Not knowledge scope:_ Knowledge scope says how far a definition travels and which library holds it; subject scope says whether a principle governs the system or the assurance of it.
- Values: `system`, `engineering`, `assurance`

### foundation · _built_

Conjecture's own knowledge, held by every project unless the project leaves an entry out with its reason. Admission test: could a competently engineered alternative architecture, with the capabilities the statement requires, violate it while still achieving correct, safe and governed behaviour? If so, it is not foundational — it is a contextual constraint, an architectural pattern, a mitigation or an adopted engineering rule. A statement is admitted for what it requires, never for the mechanism one system uses to meet it; a statement that holds only where a capability is present (multi-turn state, delegation) is admitted with that capability as its requirement and applies only where it is declared.

- is classified by **knowledge scope**
- _Not knowledge scope:_ Foundational scope says a definition applies to any agentic system; the foundation is the library that holds Conjecture's own entries. The foundation also holds capability-specific entries, scoped by the capability they require.

### ownership level · _proposed_

Which of three logical libraries holds a definition — public (Conjecture's body of knowledge, such as unauthorised tool execution or unbounded agent loops), organization (reusable across one organization's systems, such as mandatory human approval or approved model providers) or system (one system under assurance, such as its own graph-integrity invariants). Logical libraries, not three databases.

- is about **pack**
- _Not owner:_ The level classifies a definition; the owner names who is responsible for it, where anyone is.

### owner · _proposed_

The identity of the entity responsible for a definition, where one applies — a team, a component, an organization. A project's registry may already record it on each failure mode.

- is about **failure mode**
- _Not ownership level:_ The owner is an identity; the ownership level is public, organization or system.

### alignment · _built_

How a project's own knowledge corresponds to the foundation knowledge that applies to it, in both directions. For each obligation (a principle, law, invariant or contextual constraint) an outcome: aligned, partially aligned, conflicting, not addressed (no relevant project rule; it applies directly), not applicable (computed from applicability), undetermined (not enough information) or not yet assessed; and what the outcome rests on: accepted in the constitution, a grounded observation of an assessment, waiting in review, or a draft. And which project rules correspond to nothing in the foundation (the project's own doctrine, as legitimate as any). It is an application of claims and reconciliation, not a workflow of its own: an assessment's correspondences are claims, and only conflicts and judgment calls become proposals, grouped in one change set. The foundation is reference knowledge, not a constitution every project must restate. Alignment is not compliance; assurance verifies the obligations.

- reads **applicability**
- is about **constitution**
- is about **law**

### applicability · _built_

The computed determination of which knowledge and assurance requirements apply to a system in its declared context, resolved for each entry as applicable, conditionally applicable, undetermined or not applicable, with the declarations that decided it. Read from the system's capabilities and architectural characteristics, never from its type, and kept apart from whether the failure can be verified there. Missing context is undetermined, never not applicable. Conditionally applicable needs architectural conditions, which are not recorded yet, so no entry reaches it today. Operating conditions and triggers decide when a failure manifests or needs testing; they belong to scenarios and the operating envelope, not to applicability.

- reads **characteristic**
- reads **system context**
- is about **failure mode**
- _Not system type:_ A type is a browsing preset; two systems of one type can differ in a characteristic, and the characteristic decides.
- _Not pack:_ Adopting a pack makes its knowledge available; applicability determines which of it is relevant to this system. A system can adopt a whole pack and find parts of it not applicable.
- _Not system context:_ Context is declared by the project; applicability is determined from it and is never authored.

### origin · _proposed_

Where a definition was first derived — the architecture, and inside a project the system and incidents it came from — kept beside where it applies, so knowledge from one architecture is never presented as true of all.

- is about **failure mode**
- _Not provenance:_ Provenance says where this copy came from (a pack, the project's registry, an external source); origin says where the knowledge was derived.

### knowledge source · _proposed_

An external body of knowledge brought in as a versioned source — its identifiers, provenance, applicability mappings and licence — mapped onto entries, never adopted as a competing classification. Its version and terms of use are read from the source itself before anything is brought in.

- has **provenance**

### claim · _built_

Something an observer says about the engineering system, typed over this ontology — a subject, a relation and an object (this test verifies that failure mode), or an entry and its content — with its provenance — the source it rests on, whether code extracted it from a declared source or an agent asserted it, and who. Reconciled against established knowledge, it is established, corroborated, proposed, conflicting or unresolved.

- is about **system**
- rests on **provenance**
- _Not evidence:_ A claim says what is so; evidence is what a run or scan observed. An established claim that a test verifies a failure mode counts only when evidence shows the test passing.
- _Not proposal:_ A proposal is how a claim a person still has to decide is kept; a claim that restates or agrees with established knowledge never becomes one.
- _Not verdict:_ A verdict is a decision with authority; it is recorded, never reconciled.

### knowledge entry · _built_

One addressable item of assurance knowledge — a failure mode, an invariant, a law, a principle, an anti-pattern, a control, a threat, a vulnerability, an exploit, a hazard, an accepted behaviour or a negative verification scenario — with its own identifier, classification and typed relations, each served in both directions so that any entry opens the entries related to it. No type is the parent of the others; a threat or a hazard is complete without a failure mode, and an entry that is not a failure mode is never counted as one.

Also called: entry.

- is classified by **primary domain**
- is classified by **knowledge scope**
- is classified by **placement**
- is part of **pack**
- _Not failure mode:_ A failure mode is one type of entry, not the entry point of the body of knowledge.
- Values: `failure_mode`, `invariant`, `law`, `principle`, `anti_pattern`, `control`, `threat`, `vulnerability`, `exploit`, `hazard`, `accepted_behaviour`, `negative_verification_scenario`, `verification_requirement`, `contextual_constraint`, `mitigation`, `architectural_pattern`, `engineering_practice`

### placement · _built_

Who decided one classification of an entry — its type, primary or related domains, family or scope. Accepted when a person decided it, recorded with their name, the date and where the decision is written; draft otherwise, and every view labels a draft as draft. Agreement between readers is supporting evidence, never acceptance.

- is about **knowledge entry**
- _Not family status:_ A placement says who decided where an entry sits; a family's status says whether the family itself is accepted.
- Values: `draft`, `accepted`

### primary domain · _built_

The architectural responsibility a defined failure directly violates, answered by the domain's deciding questions asked of that responsibility. One per failure definition; optional for principles, controls and methods, which may apply across domains.

- is classified by **domain**
- is about **failure mode**
- _Not causal domain:_ Classify the failure by the responsibility violated; diagnose the incident by the causal mechanism. The primary domain is on the definition, the causal domain on the incident.
- _Not discovery lens:_ Two complementary views of one assurance landscape: the primary domain names the responsibility involved (cognition, knowledge, operations, governance, across the whole agentic system), the lens the assurance concern. A failure mode has one primary domain and may have several relevant lenses.

### related domain · _built_

Another domain a failure definition implicates besides its primary domain. A definition may name several.

- is classified by **domain**
- is about **failure mode**

### causal domain · _proposed_

The domain where the cause of a particular incident originated, set during incident analysis with the causal pathway. It is recorded on the incident or finding, never on the reusable definition, because one failure can arise from causes in different domains.

- is classified by **domain**
- is about **incident**
- is about **finding**

### property strength · _built_

How an entry bears on an assurance property. Direct — the failure itself violates the property. Related — the failure affects the property or increases the risk to it, without necessarily violating it. Conditional — the property is violated only when an explicit further condition holds, written beside it (security, say, when ownership can be manipulated across a trust boundary). A property sits at one strength per entry. Lets a reader find the security-relevant failures without claiming every functional failure is a vulnerability.

- is about **assurance property**
- _Not impact:_ A downstream consequence is an impact of an incident, not an inherent property of the failure.
- Values: `direct`, `related`, `conditional`

### family boundary · _built_

What a failure family's own definition states to decide membership — inclusion criteria, exclusion criteria, and how it differs from each neighbouring family. A mode belongs by meeting the criteria; it inherits nothing from the family.

- is part of **failure family**

### family status · _built_

Whether a failure family is proposed (a candidate awaiting review) or established (semantically accepted and supported by engineering knowledge) — a decision a person makes. It may rest on an incident, a documented threat or vulnerability, an invariant that could be violated, established external knowledge, a prospective safety or security analysis, or a demonstrated governance gap; an incident is not required.

- is about **failure family**
- _Not maturity:_ Status is decided by a person. Whether a family is populated, incident-backed or verification-ready is computed, and none of them decides its status.
- Values: `proposed`, `established`

### generalised failure mode · _proposed_

A failure mode that defines one mechanism in terms any architecture can use, such as unauthorised ownership transfer. Added only where it gives real portability, never as an intermediate layer for every mode.

- is a kind of **failure mode**
- is part of **failure family**
- _Not failure family:_ A family groups related failures; a generalised failure mode defines one mechanism. They are kept distinct even when their names are close.

### contextual failure mode · _proposed_

A failure mode stated for one architecture's terms, such as a conversational turn's ownership taken by another handler. It specialises a generalised failure mode where one exists, and keeps its own identifier.

- is a kind of **failure mode**
- specialises **generalised failure mode**

### accepted behaviour · _proposed_

Behaviour that resembles a failure but is permitted, stated so that a check does not flag it — answering a definition question with the glossary when that was asked. Never counted as a failure.

Also called: counterexample.

- is about **failure mode**
- _Not failure mode:_ A failure mode states what must not happen; accepted behaviour states what may happen although it looks like one.

### normalisation · _proposed_

Splitting an entry that bundles a failure, the law it breaks, the construction rule, the fix and the check into separate entries — failure mode, invariant, constraint, anti-pattern, control, remediation and verification — related by typed relations. The legacy identifier stays on the failure mode, and every new entry records where it came from.

- is about **failure mode**
- produces **invariant**
- produces **control**
- produces **anti pattern**

## Verification

### assurance program · _built_

How one context systematically assures one architectural concern — its inventory, the failure modes it covers, its proofs. Two programs assure the assurance method itself (seal integrity, coverage verification) rather than the architecture.

Also called: program.

- addresses **architectural concern**
- uses **failure mode**

### verification requirement · _built_

A statement of what must be established to substantiate an assurance claim — that a failure mode is held or a principle is enforced — which checks, and (proposed) in which environment, above which threshold and how fresh. Today its string form is a mode's verified_by or a rule's enforced_by; as a knowledge entry it states what must be established about one failure.

- is about **failure mode**
- is about **principle**
- names **check**
- _Not procedure:_ A verification requirement says what must be established; a procedure says how it is established. Evidence is what was observed, and a verdict whether the obligation was satisfied.

### check · _built_

A mechanism for evaluating a verification requirement against the system or its evidence. The unit a requirement names — a test file, one test, a script or scenario, an eval or a scanner rule — bound exactly to the evidence that is about it.

- _Not test case:_ A check may hold many test cases; the requirement names the check, the evidence reports the cases.

### declared check · _declared_

A check a project declares for a lens — security, safety, reliability or performance efficiency — as exactly one of a test, a scan by a named tool, or a person's review, naming the risks it bears on. Its state (passing, failing, not run, awaiting review) is read only from what is on record; a lens's measure is the declared checks that pass.

- is a kind of **check**
- addresses **risk**
- _Not check:_ A check is any unit a verification requirement names; a declared check is one a project states for a lens, so the lens has a measure.

### catalog check · _built_

A check Conjecture ships as content — what it verifies, the failure modes it exercises, the weaknesses it detects, the risks it contributes to, the evidence and tools that count, its pass rule, how fresh its evidence must be, and the capabilities that make it apply. A project binds it to its own test, scan or review.

- is a kind of **check**
- requires **capability**
- detects **failure mode**
- _Not declared check:_ A catalog check is what needs to be established; a declared check is a project's binding of it, or a check of its own.

### check applicability · _built_

Whether a catalog check applies to the system — applicable, not applicable, undetermined or disputed — decided from what is declared, what discovery observed and what the declaration implies. Undetermined and disputed checks stay in the count, so missing context never improves a measure.

- is about **catalog check**
- reads **capability**
- Values: `applicable`, `not_applicable`, `undetermined`, `disputed`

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

The runnable form of a multi-turn behavioural check — its turns, each with a stimulus, an optional pinned decision and the invariant checks to hold after it — played back through the system's real surface by a driver, asserting state laws over the whole trajectory rather than the wording of replies.

Also called: behavioural script, golden.

- is a kind of **check**

### scenario · _built_

A described multi-turn path through the system — the authored trajectory of twists that could break a state law, its scope and the outcomes it must reach. Conjecture compiles one into a script to run it; another tool's journey (a browser scenario) is a scenario that tool's driver runs.

Also called: journey.

- is a kind of **check**
- produces **script**
- has **trajectory**
- _Not script:_ A scenario describes the path; a script is the runnable form Conjecture's runner plays back. Conjecture's scenario language is experimental; its scripts are the stable form.

### scene · _proposed_

The conditions and relevant state at one moment — observed, authored or simulated. A scenario is how scenes, events and responses evolve over time.

- is part of **scenario**

### assurance hypothesis · _proposed_

What could fail, under which conditions, and with what consequences — the common object every direction of assurance produces, which structural analysis, reasoned discovery and behavioural verification then test.

- is about **failure mode**
- is verified by **check**

### turn · _built_

One step of a script — a stimulus (a person's message today; agent and system events are designed for), optionally a pinned decision and the effects that arrange its state, and the invariant checks that must hold after it.

- is part of **script**
- reads **pinned decision**

### driver · _built_

How Conjecture's runner acts on the system through its real surface — calling its handler in process, or over HTTP — and reads back what happened.

Also called: adapter, host adapter.

- produces **observation**
- _Not evidence provider:_ A driver is how the runner reaches the system; a provider is the tool whose output becomes evidence. The runner is a provider; its drivers are not.

### runner · _built_

Conjecture's own engine for behavioural verification. It plays a script turn by turn through a driver and checks each turn's invariants on what it observes. Code, not a model.

- is a kind of **evidence provider**
- reads **script**
- produces **evidence**
- _Not test and eval engine:_ The runner plays Conjecture's scripts; the Test & Eval engine starts the project's own tests and never drives the system itself.

### test and eval engine · _built_

The process a person starts in a project's folder that runs the project's own tests when a person asks from the console or the project's coding agent asks through its operations, only by the entries a person accepted and within their limits, and returns the recorded result under the request. Code, not a model; tests today, evals and scans are proposed.

Also called: Test & Eval.

- reads **test start**
- produces **run record**

### test start · _built_

A project's statement of how one kind of its tests is started — a command as a list of arguments, what it returns and its limit. It can run only as a person accepted it; a changed one waits again.

Also called: test_eval entry.

- names **declared check**
- _Not declared check:_ A declared check says which test proves something; a test start says how such a test is run.

### observation · _built_

What a driver reads back after a turn — who owns the turn, the active kind of work, the pins, the outcome and any extras the project projects. Invariants are checked against it.

- is part of **trajectory**

### trajectory · _built_

The ordered turns of one path with what was observed after each. Authored, it is what a scenario intends; observed, it is what one run did, and the record evidence is made from.

- has **turn**

### symptom condition · _built_

What a failure mode looks like in recorded turns, stated on the mode as a condition over the observations of a trajectory, in a small closed language, so code can name the modes a recorded run or conversation met and cite the turn and the fields that show it. It reads fields the host projected, never the wording of a reply, and a mode without one is reported as not assessable rather than clean.

- is about **failure mode**
- reads **observation**
- reads **trajectory**
- _Not invariant check:_ An invariant check asserts what must hold after a scripted turn, with expected values the script gives. A symptom condition recognises a failure mode in any recorded trajectory, scripted or not, with no expected values.

### trajectory source · _built_

A host's reader of its stored conversations, which returns the recorded turns of one conversation as observations built from what the host already stored (its decision record, tool calls, ledger), with no model call and no call to the running system. Replaying through it lets symptom conditions be evaluated on conversations nobody scripted.

Also called: replay source.

- produces **trajectory**
- _Not driver:_ A driver plays turns against the running system; a trajectory source only reads what the system already recorded.

### invariant check · _built_

A condition the runner asserts after a turn or over a script's whole trajectory — the owner of the turn did not change, the pin survived — checked by code against the observations, never by judging prose. It operationalises knowledge (an invariant, a law, the law a failure mode breaks); it does not define its meaning.

Also called: invariant (its name in script files and in the code before the rename; the earlier keys and names keep working).

- is a kind of **check**
- is part of **script**
- reads **observation**
- is about **invariant**
- _Not eval:_ A script's invariant checks may also hold content criteria. Those that compare what was retrieved or selected are checked by code. judged_at_least is not an invariant check: a model scores the answer against a threshold, so it is an eval's criterion, its evidence is live-cognition evidence, and it fails closed when no judge is bound.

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

### observation scope · _proposed_

The span over which a behaviour is observed: one act, one interaction, or a trajectory of many steps. Failure can accumulate across a trajectory that no single act shows.

- is classified by **trajectory**
- _Not trajectory:_ A trajectory is one value of the observation scope, the longest.
- _Not discovery lens:_ A lens is the perspective a weakness is looked for from; the scope is how long the observation runs.

### procedure · _proposed_

How to conduct one kind of assessment — its steps, its inputs and what counts as done — such as an architectural assessment or a source-to-sink trace. Knowledge, whoever carries it out — a person, or an agent following a skill.

- uses **technique**
- is part of **method stage**

### negative verification scenario · _built_

A scenario that verifies the system does not fail where an accepted behaviour applies, so that a check for a failure mode is not satisfied by refusing permitted behaviour. Its passes are not counted as failures prevented.

- is a kind of **scenario**
- is about **accepted behaviour**

## Evidence

### incident · _built_

An observed adverse operational event — what happened, where, and the state it happened in. It may generate evidence; kept out of public packs.

- produces **evidence**
- _Not failure mode:_ An incident is not by itself evidence of a particular failure mode. Its association with one is a claim, confirmed only by trace evidence; a failure mode needs no incident to exist.

### evidence judgement · _built_

Conjecture's decision on whether a check's evidence holds, on five tests — provenance, freshness, scope, completeness and sufficiency. A pass is awarded only when all hold; coverage (a check is bound) is never assurance (its evidence holds).

- judges **evidence**
- is about **declared check**

### scan result · _built_

The findings of a scanner the project ran itself — Semgrep, Bandit, CodeQL, gitleaks, a dependency audit, a pen-test tool — filed as SARIF with who filed it. Conjecture does not run scanners; it keeps their results as evidence and maps each finding to the adopted risks by its code.

- produces **finding**
- rests on **evidence**

### evidence · _built_

Information supporting or refuting an assurance claim — a test report, an eval result, a scan, read from what a provider recorded — bound to the checks it is about and to the commit it was produced at.

Also called: assurance evidence.

- is about **check**
- is classified by **evidence status**
- is classified by **evidence environment**
- _Not check:_ The check is what must be shown; the evidence is what was observed.
- _Not verdict:_ Evidence supports or refutes a claim; a verdict is the adjudication reached on it.
- _Not finding:_ Evidence is what was observed; a finding is a conclusion derived from evaluating it.

### evidence status · _built_

What one check's evidence amounts to at a gate — missing, for another commit, stale, from an incomplete run, failed, inferred only, or passed. The first that applies.

- Values: `missing`, `other_commit`, `stale`, `incomplete`, `failed`, `inferred`, `passed`

### inferred evidence · _built_

A check that ran in a complete run that lists only its failures, and is not among them. Shown as its own state and never counted as passed unless the criteria accept it.

- is a kind of **evidence**

### evidence provider · _built_

A tool that produces evidence — pytest and Playwright (test reports), evaluation frameworks and MLflow (eval results), security scanners (SARIF), the CI system that runs them, and Conjecture's own runner for behavioural verification. Replaceable; the judgement is not.

Also called: integration, provider.

- produces **evidence**
- serves **technique**

### evidence environment · _built_

How close to the real path the evidence was produced — stub (the decision is written into the check), pinned cognition (recorded model decisions replayed), live cognition (a model decided during the run), operational (observed in real use). Each run mode has a default environment; stamping it on evidence, and a requirement demanding a minimum, are proposed.

- Values: `stub`, `pinned_cognition`, `live_cognition`, `operational`

### run · _built_

One execution of an assurance activity — a suite, a script, an eval, a scan.

- produces **run record**
- _Not evidence:_ A run that passed is not by itself proof of assurance; what it recorded is evidence only for the checks it actually exercised.

### run record · _built_

The persisted record of one run — when, at which commit, complete or not, and what failed.

- is about **run**
- produces **evidence**
- _Not run:_ The run is the execution; the record is what persists of it and what evidence is read from.

### assurance ladder · _built_

How far each failure mode has been carried — named, governed by a principle, verified by named checks, evidenced by a passing run — with inferred and failing shown as their own states.

- reads **evidence**
- Values: `named`, `governed`, `verified`, `evidenced`

## Judgement and release

### assurance · _built_

Justified confidence that a system satisfies its requirements and operates within acceptable risk — established by evidence against stated criteria, and by a person's judgement where the evidence ends. What Conjecture exists to establish for agentic systems.

- rests on **evidence**
- rests on **release criteria**
- rests on **verdict**
- _Not testing:_ Testing produces observations; assurance is the argument from principle to risk to failure mode to evidence that those observations are sufficient.

### finding · _built_

A conclusion derived from evaluating evidence — reached by an audit, a scan, a run, an automated technique or a person — such as a candidate weakness, waiting for adjudication. Generating a finding is apart from adjudicating it, deciding its disposition and remediating it.

- names **failure mode**
- rests on **evidence**

### verdict · _built_

The adjudication of a finding, a failure mode or a principle, kept append-only — confirmed weakness, false positive, inconclusive, verified mitigation. Who may adjudicate is set by governance, and a model never anchors a verdict on intent-relative behaviour.

- judges **finding**
- _Not gate decision:_ A verdict is an adjudication by whoever governance authorises; a gate decision is computed by code from the evidence and the criteria.
- Values: `confirmed_weakness`, `false_positive`, `inconclusive`, `verified_mitigation`

### remediation · _proposed_

The structural resolution of a confirmed finding — the change that removes or contains the weakness, with the evidence that the resolution holds.

- addresses **finding**
- rests on **evidence**
- _Not verdict:_ A verdict decides what a finding is; remediation changes the system so that it no longer holds.

### assurance obligation · _proposed_

What must be established for one applicable piece of knowledge on one system or surface. It arises from applicability, and it is the unit that verification is planned against and that coverage counts.

Also called: verification obligation.

- is about **knowledge entry**
- rests on **applicability**
- _Not verification requirement:_ A verification requirement is knowledge, stated once for every system it applies to; an obligation is what one system owes because that knowledge applies to it.

### coverage measure · _proposed_

One measure of how comprehensively assurance has been established, always with its denominator stated: applicability coverage (applicable knowledge identified), verification coverage (obligations subjected to verification), evidence sufficiency (obligations supported by adequate evidence), product surface coverage (declared capabilities adequately assured — measurable against the declaration), product surface completeness (whether everything that needs assurance is declared — established only by independent discovery and reconciliation against the implemented system, and reported as unknown or estimated where the actual surface cannot be established), risk and scenario coverage. Never one figure.

- reads **assurance obligation**
- _Not conformance:_ Coverage says an obligation was subjected to verification; it never says the obligation holds. Full coverage can sit beside failing verification.

### conformance · _proposed_

The obligations established as satisfied, by sufficient evidence and, where governance requires, adjudication.

- is about **assurance obligation**
- rests on **evidence**
- rests on **verdict**
- _Not coverage measure:_ Conformance is what holds; coverage is what was examined.

### posture · _proposed_

The computed assessment of a system's assurance position — coverage measures, open findings, residual exposure and trends, by discovery lens. Never independently authored, and never an opaque score; every figure is traceable to the requirements, coverage, evidence and findings it is computed from.

- reads **applicability**
- reads **coverage measure**
- reads **evidence**
- reads **finding**
- reads **residual exposure**
- _Not assurance:_ Assurance is the justified confidence; posture is a view that summarises how much of it there is and where it is missing.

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

### residual exposure · _built_

What the evidence has not yet established — failures unresolved, controls unverified, surfaces unproven, mitigation incomplete, findings without a verdict, waivers in force. Not residual business risk, which needs severity, likelihood and operating context that Conjecture does not hold.

Also called: assurance gaps, residual engineering exposure, residual risk (former name).

- reads **assurance ladder**
- reads **finding**
- reads **waiver**
- _Not risk:_ Residual exposure is what the evidence has not established; residual business risk weighs that against severity and likelihood, which is the owner's judgement.

### release readiness · _proposed_

Whether a change may be released, read from a gate's decision and the residual exposure behind it.

- reads **gate decision**
- reads **residual exposure**
- _Not gate decision:_ A gate decision judges the evidence for one gate; readiness also weighs what remains unproven behind it.

## Operating Conjecture

### proposal · _built_

A suggested change to the project's assurance knowledge, filed by an agent or a person and decided by a person; an accepted one is applied to the project's files as a reviewable diff.

- changes **principle**
- changes **failure mode**
- changes **release criteria**
- changes **skill**
- Values: `project_file`, `failure_mode`, `rule`, `guards`, `verified_by`, `release_criteria`, `host`, `skill`, `observed_capability`, `observed_surface`, `observation_gap`, `journey`, `verdict`, `alignment`, `classification`, `campaign`, `campaign_retirement`

### skill · _built_

Instructions that let a coding agent carry out a procedure — one stage of the assurance method done well. An executable capability, discoverable from the library and registered with the engine. Skills grow from practice and arrive as proposals.

- serves **method stage**
- is an instance of **procedure**
- reads **engineering context**
- uses **operation**
- _Not procedure:_ A procedure is knowledge of how an assessment is done, whoever does it; a skill is that knowledge made executable by an agent.
- _Not operation:_ A skill says what to do and in what order; an operation is the tool it calls to get each step done.

### method stage · _built_

One stage of the assurance method — frame, baseline, diagnose, seal, evidence, adjudicate, recommend.

- Values: `frame`, `baseline`, `diagnose`, `seal`, `evidence`, `adjudicate`, `recommend`

### assurance direction · _proposed_

Where an assurance effort starts — an invariant, a failure mode, a hazard, a threat, a vulnerability, a risk, an incident or a control. Every direction produces assurance hypotheses for the same method; only failure-mode-directed assurance is built.

Also called: assurance approach.

- produces **assurance hypothesis**
- is part of **method stage**

### discovery lens · _built_

An engineering discipline's question about the system — functional (how could intended functionality fail?), architectural, security, safety, reliability, performance efficiency (does it fulfil its responsibilities within acceptable time and resource budgets?) — each discovering in its own way; risk allocation works downstream of them, setting priority, depth and the burden of evidence. Posture is drawn by lens, and a lens with no data says it is not assessed.

Also called: lens, analytical starting point.

- uses **assurance direction**
- _Not primary domain:_ The established lenses are kept; what is agentic is applying each across the four primary domains and the interactions between them. A decision can be sound and its translation into an operation defective: an interface failure, not necessarily a cognitive one.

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
- **undermines** (`undermines`) — Works against the target: where this is present the target is harder to keep. A tendency, not a cause; the target is not broken every time this occurs.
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
- **enables** (`enables`) — Makes the target possible; without it the target could not occur.
- **exploits** (`exploits`) — Takes advantage of the target.
- **triggers** (`triggers`) — Starts the target in motion.
- **results in** (`results_in`) — Has the target as its consequence.
- **prevents** (`prevents`) — Stops the target from occurring.
- **detects** (`detects`) — Reveals that the target is occurring or has occurred.
- **specialises** (`specialises`) — Is one architecture's or one system's narrower form of the target, which is the more general definition; both stay valid and separately identified, and provenance is kept. It may change type: a public law specialised as one system's invariant.
- **is equivalent to** (`equivalent_to`) — Expresses substantially the same requirement as the target, in the project's own words. Both stay separately identified.
- **extends** (`extends`) — Holds the target's requirement and adds requirements of its own beyond it.
- **conflicts with** (`conflicts_with`) — Contradicts the target: the two cannot both be held. A person decides which yields, or whether one does not apply here.
- **adopts** (`adopts`) — Takes the target, a library entry, into a project's own doctrine. A library entry never adopts a project's rule.

## Relationships between kinds of knowledge

Which relation may join which kinds of entry. A relation an entry declares must match a row; rows carried by a field say which.

| From | Reads as | To | Relation type | Carried by |
|---|---|---|---|---|
| law, invariant, contextual constraint | operationalizes | principle | `rests_on` | relations |
| law, invariant, contextual constraint | is violated by | failure mode, failure family | `guards` | relations |
| contextual constraint | upholds | invariant | `rests_on` | relations |
| anti pattern | undermines | principle | `undermines` | relations |
| anti pattern | may violate | law | `undermines` | relations |
| anti pattern | threatens | invariant | `undermines` | relations |
| anti pattern | predisposes to | failure mode, failure family | `makes_likely` | relations |
| control, mitigation | prevents | failure mode, failure family | `prevents` | relations |
| control, mitigation | detects | failure mode, failure family | `detects` | relations |
| control | implements | mitigation | `instance_of` | relations |
| mitigation | upholds | law, invariant | `rests_on` | relations |
| architectural pattern, engineering practice | upholds | law, invariant | `rests_on` | relations |
| architectural pattern, engineering practice | operationalizes | principle | `rests_on` | relations |
| architectural pattern, engineering practice | replaces | anti pattern | `addresses` | relations |
| control | mitigates | threat, hazard, vulnerability | `addresses` | relations |
| verification requirement, negative verification scenario | detects | failure mode, failure family | `detects` | relations |
| exploit | exploits | vulnerability | `exploits` | relations |
| failure mode | belongs to | failure family | `classified_by` | `failure_family` |
| contextual constraint, law, invariant | specialises | law, invariant | `specialises` | `specialises` |
| verification requirement | is evaluated by | check | `verified_by` | `verified_by` |
| failure mode, constitution, negative verification scenario | is verified by | check | `verified_by` | `verified_by` |
| constitution | guards against | failure mode | `guards` | `guards` |
| verification requirement | establishes | assurance property | `has` | `properties` |
| pack | includes | knowledge entry | `names` | `includes` |
| skill | supports | method stage | `serves` | `stage` |
| constitution | specialises | principle, law, invariant, contextual constraint | `specialises` | relations |
| constitution | is equivalent to | principle, law, invariant, contextual constraint | `equivalent_to` | relations |
| constitution | extends | principle, law, invariant, contextual constraint | `extends` | relations |
| constitution | conflicts with | principle, law, invariant, contextual constraint | `conflicts_with` | relations |
| constitution | operationalizes | principle, law, invariant | `rests_on` | relations |
| constitution | prohibits | anti pattern, failure mode | `addresses` | relations |
| constitution | adopts | principle, law, invariant, engineering practice, architectural pattern | `adopts` | relations |
| constitution | supports | principle, law, invariant | `serves` | relations |

Everyday words this vocabulary does not adopt as concepts: bug, regression, testing. A boundary above says what Conjecture calls the thing instead.
