# Conversational systems: the first system type

Conversational, stateful agentic systems are where Conjecture began, and they are its most mature
**system type**. Everything the platform now does in general (name failure modes, carry them to
checks, judge the evidence) it first did here, under the name **CAQ: Conversational Authority
Quality**. This page keeps that work in one place and shows where each piece sits in the platform.

Other system types (coding agents, autonomous task agents, agentic workflows, multi-agent
coordination, computer-use agents) follow the same shape as they mature. What "mature" means is at
the end of this page.

---

## Why this system type came first

Multi-turn agents do not only fail by writing a bad answer. They fail when the reply looks right and
the **state law** underneath is wrong: the wrong owner holds the turn, the locked record changed,
finished work restarted, or "done" was claimed with nothing done. Wording scores and "something
returned" checks miss that class.

CAQ names those failures and proves them. It applies to systems with durable work, real records and
real handoffs (claims, tickets, cases, multi-step operations). Free-form question answering often
does not need it.

| Piece | Role |
|---|---|
| **Doctrine** | LLM proposes · code enforces. A model's proposal becomes an act only when code commits it |
| **Failure modes** | The named classes of authority failure: the map |
| **Conjecture** | Runs the proofs: a healthy run passes and a planted soft enforcement fails |
| **Memory** | Failure → Law → Proof |

The full thesis and taxonomy: [conversational-authority-quality.md](conversational-authority-quality.md).
The class list: [incidents/CATALOG.md](../incidents/CATALOG.md).

---

## What this system type has

| Asset | Where | Platform concept |
|---|---|---|
| Doctrine: *LLM proposes · code enforces*; the sibling [Conversation Control Plane](https://github.com/walidnegm/conversation-control-plane) SDK (ledger, `decide_turn`, anti-patterns A1–A22, roots M/E/S/D) | [CAQ](conversational-authority-quality.md) · the SDK | principle · anti-pattern |
| 55 entries (53 failure modes, an anti-pattern and a negative verification scenario), each with its law, domain, family, plane and context | the pack `conversational_stateful` | failure mode · failure family · pack |
| The portable registry: which modes have a runnable seed in this package | [incidents/registry.yaml](../incidents/registry.yaml) | (the bindings from failure mode to check) |
| The **golden turn**: the stages of one correct turn, used as the first place to look | [below](#the-golden-turn-where-to-look-first) · the CATALOG's stage column | stage model (a proposed concept) |
| Incident patterns: one folder per runnable seed, an `INCIDENT.md` and a `script.json` | [incidents/patterns/](../incidents/patterns/) | incident · check |
| Behavioural checks under pinned cognition: Script · Turn · Driver · Observation · Invariant | the runner, [SPEC.md](SPEC.md) | script · turn · driver · observation · invariant |
| Freezes: cognition recorded once and replayed, so a check is repeatable and cheap | `cognition.py` (`stub`, `freeze`, `record`) | pinned decision (a fixture) · evidence environment |
| Discovery: invent and expand candidate scenarios from the host's geometry | [SPEC.md §2.2](SPEC.md) · `candidate_author/` | proposal |
| Observe battery, surface × failure-mode matrix, seal grades | a host extension (`host:` block) | evidence · assurance ladder |

Two law books exist today: the pack (55 modes) and the portable registry (32). They overlap, and
they are being merged into one; see [Honest limits](#honest-limits).

---

## The original stack, and where it sits now

The Quality Console was built to rationalise several true things that felt like parallel products:
a failure-mode registry, seal scoreboards, freezes, coverage reports and the host's ratchets. It
joined them without merging their jobs:

```text
  Doctrine (SDK A1–A19 · CAQ · taxonomy)
              │
              ▼
  failure-mode registry
              │
      ┌───────┼────────────┬──────────────┐
      ▼       ▼            ▼              ▼
  purity    matrix      unit ratchets   Conjecture scripts
  grades    cells       contracts       freezes / candidates
      │           │            │              │
      └───────────┴──── law_seek / surface ───┘
                        (coverage battery)
                              │
                              ▼
                       Quality Console
```

That stack is this system type's instance of the argument the platform keeps connected (principle →
risk → failure mode → verification requirement → check → evidence → gate → gate decision):

| Original layer | What it is in the platform | Where it lives |
|---|---|---|
| Doctrine (SDK anti-patterns, CAQ, taxonomy) | principle · anti-pattern | this system type's doctrine; a project's constitution cites it |
| Failure-mode registry | failure mode · failure family | the `conversational_stateful` pack |
| Incidents and the CATALOG | incident (kept out of the pack) · the portable patterns | `incidents/` |
| Unit ratchets and contracts | check: static | the adopting project's tests |
| Scripts, freezes, candidates | check: behavioural | the runner |
| Surface × failure-mode matrix | coverage across a project's surfaces | Coverage → Coverage matrix (host extension) |
| Purity grades | how far a seal reaches | Coverage → Seal integrity (host extension) |
| Coverage battery (law seek) | evidence, read onto the assurance ladder | Assurance → Behavioural → Observe (host extension) |
| Author → Runner → Verdict | proposal → run → finding → verdict | Assurance → Behavioural · Findings |
| Quality Console | the assurance console | `conjecture ui` |

**What the platform adds** that CAQ did not have: risk as a first-class link above the failure
mode, a verification requirement that says what evidence would count, release gates that decide on
that evidence in CI/CD, and waivers (proposed).

**What this system type has** that the platform has not yet generalised: a stage model (the golden
turn), discovery geometry (surface × act × stealer), freezes, the surface × failure-mode matrix and
seal grades. Each becomes general only when a second system type needs it.

---

## The method, as practised here

The platform's assurance method (frame → baseline → diagnose → seal → evidence → adjudicate →
recommend) was learned on this system type. These are the forms it took here.

**Start from a failure mode.** The loop the console was built around:

```text
Incident → Failure mode → Category → Mitigation → Observe
```

Name the class a real incident is an instance of, file it under a category (authority, anti-pattern,
laundry, voice, purity, memory), put a mitigation in code (a contract and a check), then observe
whether evidence still shows the failure.

**Diagnose before patching.** The diagnostic ladder:

```text
what the user hit → failure-mode id → root (M/E/S/D) → anti-pattern (A#) → earliest wrong layer → seal + check
```

The roots: **M**, meaning authority leaks (weak evidence decides what the user meant); **E**, an
uncommitted proposal is treated as truth; **S**, competing mechanisms decide the continuation;
**D**, user-visible acts are chosen outside typed delivery policy.

**Carry a path to a sealed pattern.** Maturation:

```text
open trajectory → candidate scenario → sealed pattern → execution evidence
```

A failure-mode id is not an incident id, and neither is a scenario id. The script is the runnable
artifact. The proof is the evidence and the verdict.

**Discover paths from geometry.** The discovery ladder:

```text
host vocabulary → invent → expand → scenario → script → sealed
```

The inventor crosses exclusive surfaces with typed acts and pre-decide stealers. The expander
crosses sole-continue kinds with foreign leaves. An optional model proposes new surfaces and
stealers, and code checks each against the laws and the physics before it becomes a candidate.

**Keep the roles apart.** Conjecture holds itself to the progressive authority hardening it
assures in others. Generating a finding is not adjudicating it, and a verdict is not a remediation:

| Responsibility | Authority |
|---|---|
| Scenario authoring | An agent proposes |
| Scenario execution | The runner executes; it decides no meaning |
| Observation | The driver records what the system did |
| Deterministic assertions | Code evaluates the invariants |
| Semantic evaluation | A model evaluates against stated criteria |
| Finding generation | The session reviewer (an agent), an automated technique or a person classifies each result: caught by Conjecture, product bug, rate limit, infrastructure |
| Adjudication | A person, or an automated adjudicator the project's governance authorises, records the verdict |
| Disposition and remediation | An engineering agent or person acting within their authority |
| Remediation verification | An independent check: red on the defect, green after the fix |

**Turn every real failure into a pattern.** The learning loop, in
[incidents/README.md](../incidents/README.md): classify → capture (`INCIDENT.md`) → make it
executable (`script.json`) → red on the bug, green after the fix → catalog it.

---

## The golden turn: where to look first

The Control Plane SDK names one correct turn
([the golden turn](https://github.com/walidnegm/conversation-control-plane/blob/main/docs/conversation-control-plane-sdk.md#the-golden-turn--one-correct-turn-end-to-end),
stages 0–6 + 5b). Conjecture does not replace that picture. After each act it asks whether the
state law at that stage still held while the chat looked fine.

| Golden-turn stage | What a freeze typically proves |
|---|---|
| 3 stream / task | The kind stayed on the ledger; no silent restart |
| 4 authority | Exclusive owner; no steal or missed yield |
| 5 delivery | The open leaf is non-empty; the armed grammar held |
| **5b agent boundary** | A continuing act named its reader; the handoff was claimed once |
| 6 execution | Complete is not abandon; take-once was not run twice |

Diagnose by stage before patching: a steal is stage 4, a hollow open is stage 5, a continuing act
that never reaches its editor is stage 5b, and a "complete" that was an abandon is stage 6. The
[CATALOG](../incidents/CATALOG.md) gives each class its stage.

The golden turn is a lens for one kind of system. It covers multi-turn conversation, and it is one
part of that coverage, not all of it. A coding agent or a workflow engine has its own stages and
would need its own model.

---

## Conjecture and the Control Plane SDK

They are split on purpose and worth more together.

| | Control Plane SDK | Conjecture |
|---|---|---|
| **Face** | Wire multi-turn authority into your host | Catch when the chat looks fine and the state law is wrong |
| **Delivers** | Ledger · `decide_turn` · sole writer · multi-turn stream · anti-patterns | Failure modes · freezes · planted failures · checks · gates |
| **Answers** | Who owns the turn, and how is that enforced? | Did we name the law, seal it, and prove it across turns? |

Conjecture does not invent owner, pin or yield rules. It asserts them after every turn, under
pinned cognition, using the same failure-mode ids the SDK's anti-patterns map to.

---

## Where the Quality Console's views went

The console grew into the assurance console. Every view is still there:

| Quality Console (0.1.x) | Assurance console |
|---|---|
| Map (Proof & Seal home) | Split by what each part was. The loop (incident → failure mode → mitigation → observe) and the jobs: Knowledge → Method & skills. The heat map: Coverage → Surface map. Open work: Findings → Assurance gaps. Counters: Overview → Posture. `#/home` and `#/map` now open Context → System map, which maps the assessed system's own architecture |
| All modes | Knowledge → Risks & failure modes → Failure modes |
| Authority · Voice · Memory · Laundry programs | Assurance → Programs. Each program names the concern it assures: cognitive and architectural authority · interaction and delivery integrity · state, memory and context integrity · cognitive responsibility allocation |
| Anti-patterns (SDK A#) | Knowledge → Anti-patterns (the anti-patterns); Assurance → Programs (Construction integrity assessment) |
| Purity | Coverage → Seal integrity |
| Surface × law | Coverage → Coverage matrix (Coverage verification) |
| How we run | Assurance → Architecture → Techniques |
| Coverage battery | Assurance → Behavioural → Observe |
| Author · Runner | Assurance → Behavioural → Author proofs · Run proofs |
| Verdict (backlog) | Findings → Findings and verdicts |
| Architecture Audit | Assurance → Architecture → Architecture audit |
| Demo · Help | Settings → Demo · Help |

The two offers stay distinct jobs. **Proof & Seal** asks whether ownership and authority law held
across turns; it needs your ledger's shape. **Architecture Audit** asks whether a hybrid
probabilistic and deterministic system is consistent, resilient and well bounded; it starts from an
inventory, and ownership is only one of its axes.

---

## What "mature" means: the bar for the next system type

A system type is mature when it has all of these:

| | Conversational systems |
|---|---|
| Doctrine: the principles and anti-patterns its failures violate | yes: CAQ and the Control Plane SDK |
| A pack of named failure modes, each with its law | yes: 55 |
| A stage model: the stages of one correct unit of work | yes: the golden turn |
| Static and behavioural checks for its critical modes | yes: contracts in the adopting project, runnable seeds here |
| A way to make behavioural checks repeatable | yes: freezes and pinned cognition |
| A catalog of incident patterns that turns failures into checks | yes: the CATALOG and `patterns/` |
| Evidence a gate can judge | yes: JUnit and run records |

The other five system types are named in the taxonomy with their capabilities and typical concerns.
None has a pack yet. Each matures by filling the same table, not by copying the conversational one:
a coding agent's stages are not a conversation's.

---

## Honest limits

- **Two law books.** The pack has 55 modes and the portable registry 32. 26 modes are only in the
  pack, and 3 are only in the registry. One of those 3 is marked runnable with no seed folder, which
  is why two of this package's tests fail. They are being merged into one law book.
- **Thin portable battery.** 8 registry modes are marked runnable, and 7 have a seed folder under
  `patterns/`. Most modes are named, or proved only inside a host.
- **Host extensions.** The observe battery, the surface × failure-mode matrix and seal grades need
  the adopting project's own code (the `host:` block). Without it, those pages say *not configured*.
- **Maturity of the codebase.** [MATURITY.md](MATURITY.md) says what is mature today, and the runnable battery.
