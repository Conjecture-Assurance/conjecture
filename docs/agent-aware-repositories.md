# Agent-Aware Repository Principles

A reference model for making any software repository work well with AI agents, whatever its
purpose, language or stack. It stands on its own: it is not part of Conjecture's assurance
ontology, and no tool's checks define it. Conjecture can assess a repository against it; that
assessment follows from these principles, never the other way round.

**Status:** reference model, first version (2026-12-09).

## Definition

An **agent-aware repository** is designed to be discoverable, understandable, adoptable,
integrable, operable and verifiable by AI agents, under explicitly governed authority. It carries
enough machine-readable context for agents to work with it reliably across agents, environments
and sessions.

Being agent-aware doesn't mean letting agents act on their own. A repository can be fully
agent-aware and still let every outside agent only read.

## Two independent axes

### Capability maturity: what agents can do with the repository

| Level | Agents can… |
|---|---|
| **Agent-readable** | Discover and understand it |
| **Agent-operable** | Interact with it and execute its operations reliably |
| **Agent-integrable** | Adopt it into another environment and integrate it there |

### Governance: what agents are permitted to do

Governance is a separate axis that applies at every maturity level. It is not a fourth level
above them. The postures below are illustrative:

| Posture | Agents may… |
|---|---|
| **Read-only** | Read |
| **Observe and propose** | Read, record observations and propose changes; people decide |
| **Delegated execution** | Also carry out authorized work: run checks, submit evidence |
| **Delegated change authority** | Also make specified changes within stated limits |

More delegated authority doesn't mean more architectural maturity. A highly agent-aware
repository can deliberately restrict every outside agent to read-only access.

Governance is separate from capability. Six questions keep them apart:

| Question | Asks |
|---|---|
| **Capability** | What can the software do? |
| **Exposure** | Which operations are offered to agents? |
| **Authority** | What is this particular agent permitted to do? |
| **Autonomy** | Under what conditions can it act on its own? |
| **Supervision** | When must a person step in? |
| **Accountability** | Who initiated, authorized and executed each operation? |

Every repository should state its own governance model for the agents that work on it.

## Principles

These are architectural principles, not a mandatory checklist. **Each applies only where the
repository has what it is about.** For example, a repository with no long-running operations
doesn't need cancellation, and a read-only library doesn't need agent-to-agent interoperability
or persistent workflow state.

| Principle | What it asks | Applies when |
|---|---|---|
| **Discoverability** | A root `AGENTS.md` (or equivalent) is the entry point for any arriving agent | Always |
| **Understandability** | Architecture, vocabulary, purpose, conventions and constraints are accessible | Always |
| **Self-description** | Native manifests, dependency declarations, lockfiles and a discoverable technology inventory | The repository has dependencies |
| **Installability** | Documented, reproducible installation, initialization, configuration and removal | It is meant to be installed |
| **Host awareness** | It can understand the environment and repository it is introduced into | It is adopted into other repositories |
| **Integrability** | Explicit integration points, contracts, dependencies and compatibility requirements | It connects to other systems |
| **Operability** | Machine-readable operation schemas with typed inputs, outputs and errors | It offers operations |
| **Interoperability** | Standard interfaces: CLI, API, MCP, and A2A where an agentic service accepts delegated work | It offers operations to agents |
| **Governability** | Authority, permissions, supervision and approval policies an agent can discover | Agents can act through it |
| **Identity** | Human, agent and service principals can be told apart | Anything is attributed |
| **Procedural knowledge** | Reusable procedures (skills) that are discoverable and versioned | It has procedures worth repeating |
| **Idempotency** | Retrying an operation causes no unintended duplicate effect | Operations write |
| **Concurrency safety** | Several agents can work without corrupting shared state | State is shared |
| **Interruptibility** | Long-running operations can be cancelled safely | Operations run long |
| **Resumability** | Work state persists across sessions and interruptions | Work spans sessions |
| **Transferability** | Structured handoffs between agents, and between agents and people | Work passes between actors |
| **Traceability** | Actions, decisions and their origins can be audited | Anything consequential happens |
| **Verifiability** | Evidence is bound to source files, revisions and execution environments | Claims rest on evidence |
| **Evolvability** | Controlled ways to improve procedures, knowledge and capabilities | It is meant to improve over time |

### What a consequential operation records

| Field | Records |
|---|---|
| Principal | The authenticated agent or person |
| On behalf of | The developer or organization |
| Channel | Console, CLI, API, MCP, A2A |
| Authority | The permissions it held |
| Session or task | A correlation identifier |
| Repository revision | The commit |
| Outcome | Completed, rejected or failed |

An operation limit only holds if the files themselves are protected. An agent with filesystem
access can edit the underlying files or database directly, so repository permissions, protected
branches, integrity validation and review must back up the authority model.

## Contextual adoption

Software introduced into another repository has to understand its surroundings as well as
describe itself. An agent shouldn't install software blindly from its README. It should first
understand the host, establish compatibility, and choose how to install and integrate.

An adopting agent needs four descriptions:

| Description | Answers |
|---|---|
| **Software manifest** | What does this software require? |
| **Host inventory** | What already exists in the host? |
| **Integration contract** | How do the two connect? |
| **Governance policy** | What is the agent authorized to do? |

From these, the agent can tell, for example, whether the host:

- runs on Docker, bare metal or managed cloud services;
- already has a database, identity provider or API gateway;
- uses particular package managers and dependency versions;
- has CI/CD pipelines and test infrastructure;
- defines its own engineering rules;
- permits additional services, dependencies or configuration changes.

Reuse the host's infrastructure where it fits, rather than bringing parallel infrastructure in.

A contextual adoption produces:

| Output | Purpose |
|---|---|
| Host inventory | Understand the existing technology stack |
| Host engineering context | Understand conventions and constraints |
| Compatibility assessment | Identify conflicts and prerequisites |
| Integration contract | Establish how the adopted software connects to the host |
| Installation plan | Say what gets installed, where and why |
| Change footprint | Identify the files, dependencies, services and permissions affected |
| Verification plan | Say how successful adoption is shown |
| Removal plan | Say how to reverse the adoption |

## The adoption lifecycle

| # | Stage | What happens |
|---|---|---|
| 01 | Discover | Find the repository, its capabilities and entry points |
| 02 | Understand | Read its architecture, contracts, skills and constraints |
| 03 | Inspect the host | Discover the host's stack, topology and engineering practices |
| 04 | Reconcile | Weigh requirements, compatibility and integration options |
| 05 | Authorize | Establish the permitted scope of agent activity |
| 06 | Adopt | Install, configure and integrate where necessary |
| 07 | Verify | Confirm that installation and integration work |
| 08 | Operate | Carry out authorized work through supported interfaces |
| 09 | Resume or hand off | Keep the work, context, evidence and decisions |
| 10 | Evolve or remove | Upgrade, extend or cleanly uninstall |

An adoption ends installed, configured, connected and verified.

## MCP and A2A

They complement each other rather than compete:

- **MCP** exposes tools, resources and prompts. An agent invokes an operation.
- **A2A** lets independent agents discover each other, delegate tasks, exchange results and manage
  a task's lifecycle. One agent hands another a whole task, for example "assess the assurance impact of
  this pull request, run the authorized checks and return the findings".

Design for A2A once the software offers an agentic service that can take delegated work.
Don't build an A2A server just to wrap existing operations; for a deterministic application,
MCP and an API are enough.
