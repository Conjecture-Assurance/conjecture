---
name: conjecture-adopt
description: Set up Conjecture (agentic engineering assurance) in a repository — study the system, then propose its project file, the failure modes the packs miss, and the links between rules, failure modes and the checks that prove them. Use when asked to adopt or set up Conjecture, or to assess which failure modes an agentic system can suffer.
metadata:
  stages: [frame, baseline]
  version: "1"
  draws_on: [agent_instructions, constitution, practices]
---

# Adopt Conjecture in a repository

Conjecture keeps a project's engineering-assurance knowledge: the **failure modes** its agentic
system can suffer, the **engineering constitution** (rules) it holds itself to, and the **checks**
that prove each one. A person reviews everything in the Conjecture console.

**You propose; a person decides.** You have read operations and one write, `propose`. You never
edit `conjecture.yaml`, a registry or the constitution unless the person asks you to apply a
proposal they accepted.

Tools: the MCP server if registered (`claude mcp add conjecture -- conjecture mcp`), otherwise
`conjecture agent <operation> --name value` (JSON). `get_method` shows the method and its skills.

**Start with `status`, every time.** It says, from the record, what is missing and who acts next:
`next_for_agent` names your step. With no project file, begin at *Frame the system*; with the
project file applied, begin at *Establish the baseline*, wherever an earlier session stopped. Tell
the person about the steps that are theirs (decide, apply, commit, execute); never do them.

## Frame the system

1. `survey` the repository. Read the code it points to until you can say what the system is: its
   architecture, its boundaries, and above all its **capabilities** (`list_system_types`; each is
   true or false, and one you cannot settle from the code is left out — undetermined, never a guess).
   Capabilities, not the system type, decide which failure modes and checks apply.
2. Find the documents that state how the team builds — agent instructions, architecture,
   contribution and review practice. They are the project's engineering discipline. Follow the
   `conjecture-engineering-context` skill to read them.
3. `list_packs` and choose the packs whose system type matches. `list_risk_registries` and choose the
   risk registries worth assessing against (Conjecture ships `agentic_ai`).
4. `project_file_schema` gives every key the project file may hold and its shape. Draft the file
   from it: `project`, `system`, `packs`, `risk_registries`, `profile` (access, architecture,
   capabilities, boundaries), `scope` if only part of the repository is the system, and
   `engineering_context` (each document's path and `kind`). Never copy another project's file.
5. Propose it (`kind: project_file`, payload `{content: "<yaml>"}`). If it replaces a proposal of
   yours that is waiting or accepted but not applied, name that one in `supersedes`. When the repository has no
   project yet, the answer says how a person takes it in: by initializing the project from your
   proposal (console: Settings → Projects → Initialize new project; or
   `conjecture registry init --from-proposal <id> --accepted-by <name>`). Stop and tell them; the
   rest of the method reads the accepted file.

## Establish the baseline (once the project file is accepted)

6. `risk_test_plan`: its `recommended` lists the catalog checks that apply to this system, and
   which the project binds. For each, look for a test, scan or review the project already has that
   proves it. Propose the bindings as a revised project file (`checks: {uses: <id>, test|scan|review: ...}`),
   one decision per proposal where they could be judged apart, citing each test. A check you find no
   evidence for stays unbound: that is a gap to report, not a binding to invent.
   `test_regime` lists every test module the latest recorded run ran and what each is mapped to;
   for one mapped to nothing, propose a mapping when a check, failure mode or rule fits it, and
   when none does, consider whether it guards a failure mode the knowledge does not name (step 7).
7. Propose **failure modes** the packs do not cover but the code shows a risk of: id, name, a
   one-sentence definition, domain, family, `requires` (capabilities), and `evidence` (the files).
8. Submit **links** as claims (`submit_claims`): `verified_by` from a failure mode or rule to the
   tests that prove it; `guards` from a rule to the failure modes it prevents. Give each its
   source, and a quote when it comes from prose. Conjecture reconciles each one: a link a declared
   source already states is established and files nothing; only new or conflicting links reach a
   person; one naming what does not exist comes back to you. When the project's tests already
   declare what they verify, propose declaring that source in the project file instead of one
   link per test.
9. If the repository has its own driver or quality tooling, propose the `host` block.
10. Tell the person how many proposals you filed and where to review them (console: Review, or
    `conjecture proposals`). When they ask, apply accepted ones with
    `conjecture proposals apply <id> --dry-run`, show the diff, then apply. Never accept one yourself.
    Then follow `conjecture-assess-risks` to run the checks and file the evidence.

## Rules

- Every proposal has a `rationale` and `evidence` (paths). No evidence, no proposal.
- A failure mode is a class of failure, named by what goes wrong — not one incident, not a fix.
- One proposal per decision, so each can be accepted or rejected on its own.
- A proposal that replaces one of yours names it in `supersedes`; never leave two live for one decision.
- Proposals that belong together (a project file and the rules or bindings it makes room for) go in one
  change set: `open_change_set` with a title saying what the change is, then `propose(change_set=…, after=…)`,
  where `after` names the proposal that must be applied first. The person then reviews one change, in order.
  Never rely on filing order or timestamps to say what belongs together.
- Finish by calling `status` again and telling the person what is now missing and whose it is.
