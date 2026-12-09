"""What is missing before a project's assurance numbers mean something, and who acts next.

One list, computed from what is on record, never authored: the project file, git, the
proposals, the checks the project binds against the ones that apply, discovery, and the
campaigns. The console shows it, the agent reads it first (``status``), and the CLI
prints it (``conjecture status``). It answers the question a 0% figure raises: is the
system failing, or is nothing yet able to prove anything?

Each item says who acts: a ``person`` (decide, commit, confirm, execute) or an ``agent``
(propose bindings, run discovery). An agent never does a person's item, and the list
never says a step is done that the record does not show.
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any, Optional

__all__ = ["status"]

# The proposal kinds that change a file when applied (the others apply themselves or by hand).
_WRITES = ("project_file", "failure_mode", "rule", "guards", "verified_by", "skill")


# Where a person does each step in the console, by the label the item names.
_ROUTES = {"Findings → Review inbox": "proposals", "Assurance campaigns": "campaigns",
           "System under assurance → Overview": "system-under-assurance",
           "Settings → Projects → Initialize new project": "projects",
           "Engineering context": "engineering-context"}


def _item(key: str, label: str, done: bool, actor: str, detail: str, next_step: str = "",
          skill: str = "", where: str = "") -> dict[str, Any]:
    return {"key": key, "label": label, "state": "done" if done else "missing", "actor": actor,
            "detail": detail, **({} if done else {"next": next_step, "skill": skill, "where": where,
                                                  "route": _ROUTES.get(where, "")})}


def _git_state(root: Path, rel: str) -> Optional[str]:
    """``clean``, ``untracked``, ``modified``, or None when git cannot say (no git, not a repository)."""
    try:
        out = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--", rel],
                             capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    line = out.stdout.strip()
    return "clean" if not line else "untracked" if line.startswith("??") else "modified"


def status(project: Optional[str] = None, campaigns_store: Any = None) -> dict[str, Any]:
    """The readiness list for the project at ``project`` (a conjecture.yaml path; default: the
    console's own). ``campaigns_store`` names the project its campaigns are kept under, when not its file."""
    from conjecture_behaviour_runner.agent_api import _proposal_dir, op_list_proposals, op_risk_test_plan
    from conjecture_behaviour_runner.registry import load_project

    proj = load_project(Path(project) if project else None)
    if proj.file is None:
        return {"ok": True, "project": None, "ready": False, "items": [
            _item("project_file", "Project file", False, "agent",
                  "No conjecture.yaml: nothing is declared, so nothing applies yet.",
                  "Study the repository and propose its project file; a person initializes the project from it.",
                  "conjecture-adopt", "Settings → Projects → Initialize new project")]}
    items: list[dict[str, Any]] = []
    rel = str(proj.file.relative_to(proj.root)) if proj.file.is_relative_to(proj.root) else proj.file.name
    import yaml
    try:
        raw = yaml.safe_load(proj.file.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        raw = {}
    raw = raw if isinstance(raw, dict) else {}
    caps = (proj.profile or {}).get("capabilities") or {}
    stated = sum(1 for v in caps.values() if v is not None)
    items.append(_item("described", "System described", stated > 0 and bool(raw.get("packs") or raw.get("risk_registries")),
                       "agent", f"{stated} capabilities stated, {len(raw.get('packs') or [])} packs, "
                       f"{len(raw.get('risk_registries') or [])} risk registries.",
                       "Propose a revised project file that states the capabilities, packs and risk registries.",
                       "conjecture-adopt", "Findings → Review inbox"))

    git = _git_state(proj.root, rel)
    if git is None:
        # Not knowing is said, never dropped: a console without git (a container) cannot tell.
        items.append({"key": "committed", "label": "Project file committed", "state": "unknown", "actor": "person",
                      "detail": f"Git cannot be read here, so whether {rel} is committed is not known.",
                      "next": f"Check {rel} is committed: `conjecture status` where git is installed says.",
                      "skill": "", "where": "", "route": ""})
    else:
        items.append(_item("committed", "Project file committed", git == "clean", "person",
                           {"clean": f"{rel} is committed.", "untracked": f"{rel} is not in git yet.",
                            "modified": f"{rel} has changes that are not committed."}[git],
                           f"Review {rel} and commit it: Conjecture never commits."))

    props = op_list_proposals(project=str(proj.file))["items"]
    waiting = [p for p in props if p.get("status") == "proposed"]
    unapplied = [p for p in props if p.get("status") == "accepted" and p.get("kind") in _WRITES and not p.get("applied_at")]
    items.append(_item("decided", "Proposals decided", not waiting, "person",
                       f"{len(waiting)} waiting for a decision." if waiting else "None waiting.",
                       "Preview each change and accept or reject it.", "", "Findings → Review inbox"))
    items.append(_item("applied", "Accepted changes applied", not unapplied, "person",
                       f"{len(unapplied)} accepted but not applied: {', '.join(p['id'] for p in unapplied)}." if unapplied
                       else "Every accepted change that writes a file is applied.",
                       "Preview the change and apply it, or reopen the proposal if it should not be.", "",
                       "Findings → Review inbox"))

    # The discipline the system is held to lives in the team's own documents, one or more per part.
    # A part with no document is said, by name: nothing downstream can cite a rule nobody wrote.
    have = {c["kind"] for c in proj.context if c.get("exists")}
    parts = [p for p in proj.context_parts if p.get("key")]
    empty = [p for p in parts if p["key"] not in have]
    rules = len(proj.rules)
    items.append(_item("context", "Engineering context declared", not empty and rules > 0, "person",
                       (f"No document for: {', '.join(p.get('label') or p['key'] for p in empty)}. " if empty else
                        "Every part has a document. ")
                       + (f"{rules} constitution rules." if rules else "No constitution rule yet."),
                       ("Write down the missing parts, or declare the documents that already hold them under "
                        "engineering_context in the project file; then an agent proposes constitution rules from them, "
                        "each with the checks that enforce it." if empty else
                        "An agent reads the documents and proposes constitution rules, each with the checks that enforce it."),
                       "conjecture-engineering-context", "Engineering context"))

    plan = op_risk_test_plan(project=str(proj.file))
    rec = plan.get("recommended") or [] if plan.get("ok") else []
    bound = [x for x in rec if x.get("bound")]
    declared = plan.get("checks") or [] if plan.get("ok") else []
    # The system's own tests, and how many of them are mapped to anything Conjecture names (regime.py).
    from conjecture_behaviour_runner.regime import inventory
    own_file = load_project().file
    reg = inventory(proj, home=own_file is not None and Path(own_file).resolve() == proj.file.resolve())
    regime = (f" Of the system's own tests, {reg['counts']['mapped']} of {reg['counts']['modules']} modules in the latest "
              f"full run are mapped to a check, failure mode or rule (test_regime lists the rest)."
              if reg.get("available") else "")
    items.append(_item("checks_bound", "Checks bound to evidence", bool(declared) and len(bound) >= len(rec),
                       "agent", f"{len(declared)} checks declared; {len(bound)} of the {len(rec)} recommended checks that apply are bound."
                       + (" Until a check is bound, coverage and established read 0%: no evidence, not failures." if not declared else "")
                       + regime,
                       "Find the test, scan or review that proves each recommended check and propose the binding; "
                       "report a check with no evidence as a gap. For a module of the system's own tests that is mapped "
                       "to nothing, propose a mapping when one fits.", "conjecture-adopt", "Findings → Review inbox"))

    # Bound tests are judged on a recorded run. The console's own project reads its host's run
    # catalog; another project hands its run over (conjecture evidence record).
    from conjecture_behaviour_runner.run_records import latest_full
    home_file = load_project().file
    is_home = home_file is not None and Path(home_file).resolve() == proj.file.resolve()
    tested = [c for c in declared if c.get("kind") == "test"]
    if not is_home:
        run = latest_full(proj.project) if tested else None
        cmd = (f"pytest --junitxml=report.xml, then: conjecture evidence record --project {proj.project} "
               "--junit report.xml --mode full --root <repository>")
        items.append(_item("evidence", "Test evidence recorded", run is not None, "person",
                           (f"A full run is recorded ({str(run.get('ran_at') or '')[:16]}, "
                            f"{run.get('tests_run')} tests, {run.get('failures', 0)} failures).") if run
                           else ("No check is bound to a test yet." if not tested else
                                 f"{len(tested)} checks are bound to tests, but no full test run is recorded, so each reads as not run."),
                           ("Bind checks to tests first." if not tested else
                            f"Run the suite with JUnit output and record it (in CI, or by hand): {cmd}."), "", "Assurance campaigns"))

    from conjecture_behaviour_runner.discovery import reconcile
    dv = reconcile(proj)
    items.append(_item("discovered", "Discovery observed the system", dv.get("accepted", 0) > 0, "agent",
                       f"{dv.get('accepted', 0)} observations accepted, {dv.get('pending', 0)} waiting."
                       + (" Every system type rests on the declaration alone." if not dv.get("accepted") else ""),
                       "Read the implementation and file what it shows, with evidence.", "conjecture-discover",
                       "System under assurance → Overview"))

    from conjecture_behaviour_runner import campaigns as _cp
    if campaigns_store is None:
        # The console's own project is named by its file; another project by its name (as the
        # campaigns API does). Either way its campaigns are in the installation's database.
        home = load_project()
        same = home.file is not None and Path(home.file).resolve() == proj.file.resolve()
        campaigns_store = proj.file if same else proj.project
    camps = [c for c in _cp.list_campaigns(campaigns_store) if c.get("status") != "retired"]
    if not camps:
        items.append(_item("campaign", "Campaign executed", False, "person", "No campaign is defined.",
                           "Define a campaign, confirm its plan and execute it.", "", "Assurance campaigns"))
    else:
        mtime = proj.file.stat().st_mtime
        stale = []
        for c in camps:
            e = c.get("latest_execution")
            if not c.get("plan_confirmed"):
                stale.append(f"{c['name']}: plan v{c.get('plan_version')} not confirmed")
            elif not e:
                stale.append(f"{c['name']}: not executed")
            else:
                from datetime import datetime
                try:
                    at = datetime.fromisoformat(str(e.get("started_at"))).timestamp()
                except ValueError:
                    at = 0
                if at < mtime:
                    stale.append(f"{c['name']}: last executed before the project file changed")
        items.append(_item("campaign", "Campaign executed on the current project", not stale, "person",
                           "; ".join(stale) + "." if stale else f"{len(camps)} campaign(s) executed since the project last changed.",
                           "Confirm the plan and execute the campaign again.", "", "Assurance campaigns"))

    missing = [i for i in items if i["state"] == "missing"]
    unknown = [i for i in items if i["state"] == "unknown"]
    nxt = next((i for i in missing if i["actor"] == "person"), None), next((i for i in missing if i["actor"] == "agent"), None)
    return {"ok": True, "project": proj.project, "file": str(proj.file), "ready": not missing and not unknown, "items": items,
            "missing": len(missing), "unknown": len(unknown), "proposals_dir": str(_proposal_dir(str(proj.file))),
            "next_for_person": nxt[0]["key"] if nxt[0] else None, "next_for_agent": nxt[1]["key"] if nxt[1] else None}
