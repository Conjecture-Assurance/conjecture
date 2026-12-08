---
name: conjecture-discover
description: Establish what an agentic system actually is and does by reading its implementation, independently of what its project declares — its capabilities, the ways into it, and what cannot be settled — and file each observation, with evidence, for a person to review. Use when asked to run Conjecture discovery, to check a project's declared capabilities or surfaces against the code, or to find what changed since the last discovery.
metadata:
  stages: [frame]
  version: "1"
  draws_on: [agent_instructions]
---

# Discover the implemented system

The project declares what its system can do (`conjecture.yaml`: `profile`, `scope`). **The
declaration is a claim, not proof.** You establish each fact from the code. A person reviews what
you file in the Conjecture console; reconciliation and applicability are computed from what they
accept.

**You observe; you do not decide.** You have read operations and three ways to report. You cannot
declare a capability, decide whether a failure mode applies, exclude anything, record a verdict or
state a discrepancy, and you do not edit `conjecture.yaml` to make it agree with what you found.

Tools: the MCP server if registered (`claude mcp add conjecture -- conjecture mcp`), otherwise
`conjecture agent <operation> --name value` (JSON).

**Start with `status`.** It lists what is missing before the project's numbers mean something,
who acts on each step (a person, or an agent like you) and the skill that does it. Take the agent
steps this skill covers; tell the person about theirs (decide, apply, commit, execute) and never do
them yourself.

## Steps

1. `discovery_contract`. It gives the system as declared, its scope and product surfaces, and the
   vocabulary you report in, with what each term means. Use those terms and no others.
2. `survey` the repository, then read the code within the scope with your own tools.
3. For each capability in the contract, look where it would be implemented and settle it:
   `observe_capability(capability, state, reason, evidence, at_surface)`.
   - `present` — cite the files and lines that show it.
   - `absent` — cite where you looked.
   - `uncertain` — say what you read and why it does not settle it.
   Settle each one from the code even when the declaration already answers it: agreement is
   evidence only when it was established, not read back.
4. Find the ways into the system — routes, tools, jobs, agent entry points, pages:
   `observe_surface(name, paths, reason, declared_surface)`. Name the declared product surface it
   belongs to; leave `declared_surface` out when none fits, and it is reported as undeclared.
5. The system's own agents. Most agent platforms keep a list of their agents: find it (a
   registry, a catalog, a configuration file) and read it rather than inferring agents from the
   code. Propose the `agents` section of `conjecture.yaml` with `propose(kind="project_file")`:
   for each agent its `name`, `id`, `description`, the `surfaces` it is on, its `tools`, its
   `prompts` (`key`, `role` and `where` the prompt lives; never the prompt's text) and its `skills`
   — the ways a person uses it, each with the tools it calls or none. Name where you read the list
   in `agent_registry` (`path`, `symbol`). State only what the registry records; leave a skill or
   prompt out rather than guess it, and note what is missing with `note_gap`. A system with no
   agents of its own declares `agents: []`.
6. What you cannot settle: `note_gap(subject_type, subject, question, would_settle)`. If the
   person you are working with can answer, ask them, then report what they told you as an
   observation that cites the files they pointed you to.
7. Tell the person how many observations you filed, which disagree with the declaration, and the
   gaps; they review them in the console (Findings → Review inbox).

## Rules

- Every observation cites files you read, inside the system's scope. A refused call lists every
  reason: correct them and call again.
- One observation per capability and per surface, so each can be accepted or rejected on its own.
- Put your name and model in `author`. Your observations are recorded as the project's own agent:
  evidence, not independent verification.
- Never copy a file's content into an observation: cite its path and lines.
