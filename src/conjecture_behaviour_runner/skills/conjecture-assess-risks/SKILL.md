---
name: conjecture-assess-risks
description: Run a risk-informed assessment of an agentic system — fetch the risks its project adopts and the checks it declares, run the project's own tests, scans and pen tests, and file the scan results as evidence. Use when asked to run security, safety or reliability checks, a pen test or a vulnerability scan with Conjecture, or to see which risks no check covers yet.
metadata:
  stages: [evidence]
  version: "1"
  draws_on: [agent_instructions]
---

# Assess against the adopted risks

A project adopts a **risk registry** (`conjecture.yaml`: `risk_registries`) — Conjecture ships one,
`agentic_ai` — and declares its **checks** (`checks`): each is a test, a scan by a named tool, or a
person's review, and names the risks it bears on. A lens's measure is the declared checks that pass.
Nothing counts that is not on record.

**You run the tools; Conjecture keeps the evidence.** The project chooses and installs its scanners
(Semgrep, Bandit, CodeQL, gitleaks, pip-audit, npm audit, osv-scanner, ZAP, …). Conjecture does not
run them. You file what they produce. Filing changes no verdict and no file of the project.

Tools: the MCP server if registered (`claude mcp add conjecture -- conjecture mcp`), otherwise
`conjecture agent <operation> --name value` (JSON).

**Start with `status`.** It lists what is missing before the project's numbers mean something,
who acts on each step (a person, or an agent like you) and the skill that does it. Take the agent
steps this skill covers; tell the person about theirs (decide, apply, commit, execute) and never do
them yourself.

## Steps

0. **Do what was asked of you first.** `verification_requests` lists the open requests a person
   addressed to you, the project's coding agent, for evidence a campaign needs. For each, run the
   checks it names at the commit it names, and record the run with
   `conjecture evidence record --correlation <id>` so the evidence returns to that request. Say which
   obligations it names that no check binds: those need a test, which you propose.
1. **Read the plan.** `risk_test_plan` (optionally `lens: security|safety|reliability`). It returns
   the declared checks with their state (`passing`, `failing`, `not_run`, `awaiting_review`) and
   the basis for it, every adopted risk with the checks that bear on it, the kinds of evidence that
   can address it, and `uncovered` — risks no check names.
2. **Run what is declared.** For a test check, run the named test files with the project's own
   runner. For a scan check, run the named tool over the project's scope **with SARIF output**
   (`semgrep --sarif`, `bandit -f sarif`, `gitleaks detect --report-format sarif`,
   `osv-scanner --format sarif`, CodeQL's SARIF). Do not install a tool the project has not chosen;
   say it is missing.
3. **File each scan.** `file_scan_results` with `sarif` (the log as produced, one per tool) and
   `author` (you, with your model). The answer says how many findings it holds, how many are open,
   which risks they reach and how many reached none. Findings reach risks by their CWE or OWASP code,
   never by their wording; a finding with no code reaches nothing, and that is reported, not guessed.
4. **Propose what is missing.** For an uncovered risk you have evidence for — a test that already
   exercises it, a scan the project runs — `propose` (`kind: project_file`) a check for
   `conjecture.yaml`, citing the file. Do not edit `conjecture.yaml` yourself.
5. **Report plainly.** Which checks pass, which fail and why, which were not run, which wait for a
   person's review, and which risks still have no check. A pen test by a person is a `review` check:
   say it awaits that person; never mark it passed.

## Do not

- Do not state a check passed that you did not run, or a risk covered that no check names.
- Do not change a finding's severity or suppress it to make a check pass; triage is a person's.
- Do not file a scan you did not run, or one log under another tool's name.
