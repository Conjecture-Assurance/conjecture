# ADR 0002: A pack is a list of pointers, and a campaign adopts it

- Status: proposed
- Date: 2026-12-11
- Decided by: the maintainer (pending)

## Context

The ontology already defines a pack as *"a versioned collection for one kind of system that
references — never copies — knowledge definitions … A collection, not a kind of knowledge."* The
shipped packs do not work that way, and the console shows the difference as confusion: a pack looks
like a second library beside the foundation.

Measured on 2026-12-11:

| Source | Defines | Points at |
|---|---|---|
| Foundation | 54 entries: 10 principles, 16 laws, 15 invariants, 10 anti-patterns, 2 mitigations, 1 verification requirement | — |
| `engineering_practices` | 60 entries: 27 patterns, 16 practices, 8 mitigations, 9 anti-patterns | — |
| `ai_assisted_engineering` | 19 anti-patterns | — |
| `conversational_stateful` | 53 failure modes, 1 anti-pattern, 1 negative verification scenario | 4 foundation principles, 7 checks |

Three problems follow:

1. **Packs are shelves, not packs.** Each one is sorted by *kind* of entry: patterns in one,
   anti-patterns in another, failure modes in a third. None answers "what do I need to assure this?",
   because risks live in a separate risk registry and checks in a separate check catalog.
2. **A definition lives where it was first written.** An entry that two packs need is either copied or
   left in one pack, so a pack carries knowledge, not a selection of it.
3. **A campaign is scoped by picking and choosing.** A campaign starts from every applicable obligation,
   then narrows it with domain filters, per-entry exclusions and a list of checks. Each campaign rebuilds
   its scope item by item, and two campaigns with the same purpose can end up with different scopes for
   no reason anyone recorded.

## Decision

### 1. One library defines everything once

Every definition lives in exactly one place:

- **Knowledge library.** Principles, laws, invariants, anti-patterns, patterns, practices, mitigations
  and failure modes, each with its scope and domain.
- **Risk registries**, as now (`agentic_ai`).
- **Check catalog**, as now. It already records which risks a check contributes to and which failure
  modes it exercises.

**Foundation** is the part of the knowledge library that every project holds automatically, because it
passed the admission test. It is not a pack, and nobody adopts it.

### 2. A pack is a named list of pointers

A pack defines nothing. Each item is an id resolved in the library, the risk registry or the check
catalog. A pack may also point at other packs.

```yaml
pack: deferred_work
version: 1
aligned_to: {concern: "Work handed off to run later stays owned until its outcome is recorded"}
requires: [runs_asynchronously]
includes:
  risks:         [OPS-09]
  failure_modes: [connection_loss_hollow_resume_loop, resume_without_rehydrate]
  discipline:    [deferred_work_stays_open]
  checks:        [deferred_work_keeps_its_task]
```

A pack is aligned to one of three things. The alignment is a statement of purpose; the mechanism is
the same for all three.

| Aligned to | Question it answers | Example |
|---|---|---|
| A **concern** | How do I assure this concern? | turn ownership, deferred work, delegation and oversight, engineering with coding agents |
| A **system profile** | What should a system like mine be held to? | conversational, stateful and multi-agent: points at the concern packs that apply |
| A **release type** | What must hold before this kind of release ships? | a model or prompt change, a new agent or tool, a first external customer |

### 3. A campaign adopts packs

Adopting a pack is a **campaign** decision, made once, when a person confirms the campaign's plan.
It is no longer a list of items assembled by hand.

```yaml
campaign: model_change_2026_12
packs: [conversational_stateful_multi_agent, model_change_release]
exclude:
  - {id: resume_without_rehydrate, reason: "the change touches no resume path"}
```

- **What the campaign assures:** the applicable foundation entries, plus everything its packs point at,
  each counted once. Capability filtering applies exactly as it does today.
- **Exclusion is the exception.** A person can still leave an item out, but only with a reason. It shows
  as a deviation from the pack, never as the way a scope is built.
- **Confirming the plan adopts the packs.** One decision covers the whole set. The plan records the
  version of each pack, so a later change to a pack counts as knowledge drift and asks for the plan to
  be confirmed again, as a change to the baseline does today.
- **Domain and lens filters become views.** They remain for reading results and for a deliberately
  narrow review, but they stop being the default way to define what a campaign covers.

### 4. The project file declares the standing packs

The project file's `packs:` names what the system is held to continuously: its standing posture, in
practice its profile pack and any concern packs it always keeps. A campaign starts from those and adds
the packs for its own purpose, such as a release pack.

### 5. The current packs become library content

| Today | After |
|---|---|
| `engineering_practices` (60 definitions) | Definitions move to the library. A pack of the same name points at them, so ids, adoptions and exclusions keep working |
| `ai_assisted_engineering` (19) | Same. It becomes the concern pack "engineering with coding agents" |
| `conversational_stateful` (55) | Failure modes move to the library. The pack becomes a profile pack pointing at concern packs |

Ids do not change. Bot0's references to pack entries, its exclusions and its relations resolve as
before; only the label for where an entry is held changes, from "X pack" to "library, via X".

## What does not change

- Applicability by capability.
- Ids, relations and correspondences between project knowledge and library knowledge.
- Review: adopting packs is one proposal on the campaign plan (or on the project file for standing
  packs), decided by a person.
- Gates and release criteria. A release pack supplies *what* must hold; the release criteria still say
  how much evidence each gate needs and who may waive it.

## Consequences

- One click in the console says what a campaign assures, and two campaigns with the same purpose get
  the same scope.
- Packs can be composed and shared without copying definitions.
- The 115 pack entries with no domain have to be classified when they move into the library.
- The Library shows one library, and a pack as a lens over it.

## Open questions for the maintainer

1. Should the standing posture itself become a campaign (the continuous one), so that only campaigns
   adopt packs and the project file holds none?
2. Who may author packs: only Conjecture's maintainers, or an organisation and a project too, pointing
   at their own registries as well as the library?
3. Should a release pack also be able to name release criteria, such as a gate's evidence freshness, or
   stay purely a list of what must hold?

## Slices, once accepted

1. Library: move the pack definitions into library files, ids unchanged, and classify the 115 entries.
2. Packs: pointer format, resolved by the loader; the current three packs rewritten as pointers.
3. Campaign plans adopt packs; obligations are computed from foundation plus packs; exclusions carry a reason.
4. Console: a pack page shows its risks, failure modes, discipline and checks side by side, and a
   campaign shows its packs and its deviations.
5. Author the first concern packs, Bot0's profile pack and a model-change release pack, as proposals.
