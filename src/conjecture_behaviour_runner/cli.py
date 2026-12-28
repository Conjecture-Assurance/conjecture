"""Conjecture CLI — discover and run scripts, path-faithful demo, reports."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Optional

from conjecture_behaviour_runner import (
    CognitionPin,
    ConjectureScript,
    DialogueTurn,
    InvariantCheckSpec,
    LlmMode,
    NullControlPlaneAdapter,
    run_script,
)
from conjecture_behaviour_runner._version import get_version
from conjecture_behaviour_runner.discover import discover_scripts_with_skips
from conjecture_behaviour_runner.report import (
    results_to_json_report,
    write_json_report,
    write_junit_report,
)


def _cmd_demo(_: argparse.Namespace) -> int:
    script = ConjectureScript(
        script_id="public_demo",
        description="null-adapter smoke",
        conversation_id="conv_public_demo",
        turns=[
            DialogueTurn(
                user_text="hello",
                pin=CognitionPin(task_intent="continue", reason="demo"),
                invariants=[InvariantCheckSpec(kind="always_true")],
            ),
        ],
    )
    result = run_script(
        script, adapter=NullControlPlaneAdapter(), llm_mode=LlmMode.STUB
    )
    print(json.dumps(result.to_dict(), indent=2))
    return 0 if result.passed else 1


def _cmd_path_faithful(args: argparse.Namespace) -> int:
    from conjecture_behaviour_runner.path_faithful import (
        prove_planted_bugs,
        run_path_faithful_demo,
    )

    if args.prove_bugs:
        report = prove_planted_bugs()
        print(json.dumps(report, indent=2))
        ok = (
            report["clean_passes"]
            and report.get("owner_steal_caught", report.get("dual_owner_caught"))
            and report["drop_pin_caught"]
            and report["illegal_restart_caught"]
        )
        return 0 if ok else 1
    result = run_path_faithful_demo(bug=args.bug or None)
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


def _cmd_run(args: argparse.Namespace) -> int:
    roots = args.paths or ["."]
    pairs, skipped = discover_scripts_with_skips(
        roots,
        tags=args.tag or (),
        script_id_prefix=args.script_id or "",
    )
    errors = [s for s in skipped if s["kind"] == "error"]
    for s in errors:
        print(f"[ERROR] {s['path']}: {s['reason']}", file=sys.stderr)
    others = len(skipped) - len(errors)
    if others:
        print(f"({others} other file(s) under those paths are not scripts and were not run)", file=sys.stderr)
    if not pairs and not errors:
        print("No scripts discovered.", file=sys.stderr)
        return 2

    # Adapter selection
    adapter_name = args.adapter or "null"
    if adapter_name == "null":
        adapter = NullControlPlaneAdapter()
    elif adapter_name == "path-faithful":
        from conjecture_behaviour_runner.path_faithful import MiniAppAdapter, MiniChatApp

        adapter = MiniAppAdapter(MiniChatApp(bug=args.bug or None))
    elif adapter_name == "control-plane":
        try:
            from conjecture_behaviour_runner.contrib.control_plane import (
                ControlPlaneStreamAdapter,
            )

            adapter = ControlPlaneStreamAdapter()
        except ImportError as exc:
            print(f"control-plane adapter unavailable: {exc}", file=sys.stderr)
            return 2
    else:
        print(f"Unknown adapter {adapter_name!r}", file=sys.stderr)
        return 2

    from conjecture_behaviour_runner.budget import RunBudget

    freeze_dir = args.freeze_dir
    mode = args.mode or "stub"
    root = Path(args.root) if args.root else Path.cwd()
    results = []
    for path, script in pairs:
        # The providers this command builds (stub, freeze, record from pins) never call a model, so
        # the call count is known to be zero; the time cap is the run's own.
        budget = RunBudget(model_calls=lambda: 0, max_model_calls=0, max_seconds=args.max_seconds)
        result = run_script(
            script,
            adapter=adapter,
            llm_mode=mode,
            freeze_dir=freeze_dir,
            budget=budget,
        )
        result.script_path = str(path)
        results.append(result)
        status = "PASS" if result.passed else "FAIL"
        print(f"[{status}] {script.script_id}  ({path.name})  environment={result.environment or 'unknown'}")
        if not result.passed:
            for f in result.failures:
                print(f"        {f}")

    report = results_to_json_report(results, skipped=skipped)
    if args.json_report:
        write_json_report(args.json_report, report)
        print(f"Wrote JSON report: {args.json_report}")
    if args.junit:
        write_junit_report(args.junit, results, root=root, skipped=skipped)
        print(f"Wrote JUnit report: {args.junit}")

    failed = sum(1 for r in results if not r.passed)
    tail = f", {len(errors)} did not load" if errors else ""
    print(f"\n{report['total']} scripts, {report['passed']} passed, {failed} failed{tail}")
    return 1 if failed or errors else 0


def _cmd_stack(args: argparse.Namespace) -> int:
    """The stack inventory: scan the manifests (and write the inventory), or check it is current."""
    import json
    from pathlib import Path

    from . import stack
    from .registry import load_project
    proj = load_project(Path(args.project) if args.project else None)
    root = proj.root if proj.file is not None else Path.cwd()
    cfg = proj.stack or {}
    exclude = args.exclude if args.exclude else cfg.get("exclude") or []
    target = args.write or cfg.get("path")
    if args.action == "check":
        if not target:
            print("No stack inventory is declared (stack: in conjecture.yaml), and --write names none.", file=sys.stderr)
            return 2
        d = stack.describe(root, target, exclude)
        if d.get("problem"):
            print(d["problem"], file=sys.stderr)
            return 2
        f = d["freshness"]
        print(f"{target}: {f['state']} · {d['components']} components · generated {d['generated_at']}")
        for k in ("changed", "added", "removed"):
            for r in f[k]:
                print(f"  {k}: {r}")
        if f["state"] == "stale":
            print("Rescan with: conjecture stack scan --write " + target, file=sys.stderr)
            return 1
        return 0
    source = args.packages or cfg.get("packages") or "manifests"
    packages = None
    if args.packages_from:
        try:
            packages = json.loads(Path(args.packages_from).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"{args.packages_from}: cannot read as JSON ({e.__class__.__name__})", file=sys.stderr)
            return 2
    elif source == "cdxgen":
        try:
            packages = stack.run_cdxgen(root, exclude)
        except RuntimeError as e:
            print(f"Packages come from cdxgen, which could not run: {e}", file=sys.stderr)
            return 2
    bom = stack.scan(root, proj.system if proj.file is not None else "", exclude, packages=packages)
    if args.write:
        wrote = stack.write(root / args.write, bom)
        n = sum(1 for p in bom["metadata"]["properties"] if p["name"] == "conjecture:manifest")
        print(f"{'wrote' if wrote else 'unchanged'} {args.write}: {len(bom['components'])} components "
              f"from {n} manifests (packages from {'cdxgen' if packages is not None else 'the manifests'})")
        return 0
    if args.format == "json":
        print(json.dumps(bom, indent=2))
        return 0
    inv = stack.load_dict(bom)
    for layer in stack.summary(inv):
        print(f"{layer['label']}: " + ", ".join(i["name"] + (f" {i['versions'][0]}" if i["versions"] else "") for i in layer["items"]))
    return 0


def _cmd_registry(args: argparse.Namespace) -> int:
    """Your own failure modes and categories: init, check, sync."""
    import json
    from pathlib import Path

    from .registry import load_project
    if args.registry_cmd == "rename":
        # The same service the console calls: preview what changes, authorize, then rename.
        from . import project_init as pi
        plan = pi.plan_rename(args.name, args.to)
        for c in plan.get("changes") or []:
            print(f"would change: {c}")
        if not plan["ok"]:
            print("\n".join(plan["problems"]), file=sys.stderr)
            return 2
        if not args.yes:
            if not sys.stdin.isatty():
                print("Nothing changed. Re-run with --yes to authorize.", file=sys.stderr)
                return 2
            if input("Authorize? [y/N] ").strip().lower() not in ("y", "yes"):
                print("Nothing changed.")
                return 1
        out = pi.rename(args.name, args.to, plan["digest"], door="cli")
        if not out["ok"]:
            print("\n".join(out["problems"]), file=sys.stderr)
            return 2
        print(f"renamed {out['was']} to {out['project']}. {out['note']}")
        return 0
    if args.registry_cmd == "delete":
        # The same service the console calls: preview what goes, authorize, then delete.
        from . import project_init as pi
        plan = pi.plan_delete(args.name)
        for c in plan.get("changes") or []:
            print(f"would delete: {c}" if not c.startswith(("kept:",)) else c)
        if not plan["ok"]:
            print("\n".join(plan["problems"]), file=sys.stderr)
            return 2
        if not args.yes:
            if not sys.stdin.isatty():
                print("Nothing deleted. Re-run with --yes to authorize.", file=sys.stderr)
                return 2
            if input("Delete it? This cannot be undone. [y/N] ").strip().lower() not in ("y", "yes"):
                print("Nothing deleted.")
                return 1
        out = pi.delete(args.name, plan["digest"], door="cli")
        if not out["ok"]:
            print("\n".join(out["problems"]), file=sys.stderr)
            return 2
        print(f"deleted {out['project']}. {out['note']}")
        return 0
    if args.registry_cmd in ("init", "register"):
        # The same service the console calls: preview, authorize, then write (never overwrite).
        from . import project_init as pi
        caps: dict = {}
        for c in getattr(args, "capability", None) or []:  # name=true|false; anything else is reported by the service
            k, _, v = c.partition("=")
            caps[k.strip()] = {"true": True, "false": False}.get(v.strip().lower(), v.strip())
        scope = {k: v for k, v in (("include", getattr(args, "include", None) or []),
                                   ("exclude", getattr(args, "exclude", None) or []),
                                   ("surfaces", [{"name": n} for n in (getattr(args, "surface", None) or [])])) if v} or None
        proposal = getattr(args, "from_proposal", None) or ""
        accepted_by = ""
        if proposal:
            if not (getattr(args, "accepted_by", None) or "").strip():
                print("--from-proposal needs --accepted-by <your console user name>: the person who accepts it is recorded",
                      file=sys.stderr)
                return 2
            accepted_by = _person(args.accepted_by, bool(getattr(args, "password_stdin", False)))
            if accepted_by is None:
                return 2
        plan = (pi.plan_init(args.dir, project=args.name or "", system=args.system or "", scope=scope, capabilities=caps, proposal=proposal) if args.registry_cmd == "init"
                else pi.plan_register(args.dir))
        for f in plan.get("files") or []:
            print(f"--- {f['path']}" + (" (already exists, read only)" if args.registry_cmd == "register" else " (would be written)"))
            print(f["content"].rstrip())
        for k in plan.get("kept") or []:
            print(f"--- {k} (already exists, kept)")
        for x in plan.get("pending_proposals") or []:
            print(f"note: {x['author']} proposed a project file for this repository ({x['id']}); "
                  f"preview it with --from-proposal {x['id']} --accepted-by <your name>")
        if not plan["ok"]:
            print("\n".join(plan["problems"]), file=sys.stderr)
            return 2
        if not args.yes:
            if not sys.stdin.isatty():
                print("Nothing written. Re-run with --yes to authorize.", file=sys.stderr)
                return 2
            if input("Authorize? [y/N] ").strip().lower() not in ("y", "yes"):
                print("Nothing written.")
                return 1
        out = (pi.initialize(args.dir, plan["digest"], project=args.name or "", system=args.system or "",
                             scope=scope, capabilities=caps, door="cli", proposal=proposal,
                             decided_by=accepted_by)
               if args.registry_cmd == "init" else pi.register(args.dir, plan["digest"], door="cli"))
        if not out["ok"]:
            print("\n".join(out["problems"]), file=sys.stderr)
            return 2
        for w in out.get("written") or []:
            print(f"wrote {w}")
        print(out.get("note") or f"registered {out['project']}")
        return 0
    proj = load_project(Path(args.project) if args.project else None)
    if args.registry_cmd == "check":
        print(json.dumps(proj.summary(), indent=2, default=str))
        return 1 if proj.problems else 0
    if args.registry_cmd == "sync":
        if proj.file is None:
            print("\n".join(proj.problems), file=sys.stderr)
            return 2
        try:
            from .store import session
            from .store.sync import sync_project
            with session() as s:
                out = sync_project(s, proj)
        except ImportError as exc:
            if _store_missing(exc):
                return _explain_store_missing("registry sync", exc)
            raise
        print(json.dumps({k: out[k] for k in ("project", "system", "failure_modes", "by_provenance", "categories",
                                              "added", "updated", "removed", "problems")}, indent=2))
        return 0
    print("Usage: conjecture registry {init|register|check|sync}", file=sys.stderr)
    return 2


def _cmd_agent(args: argparse.Namespace) -> int:
    """One agent_api operation, JSON out: ``conjecture agent search_failure_modes --query pin``."""
    import json

    from . import agent_api
    if not args.operation:
        print(json.dumps({name: {"description": agent_api.description(name), "params": sorted(op["params"]),
                                 "required": op["required"]} for name, op in agent_api.OPERATIONS.items()},
                         indent=2))
        return 0
    kv: dict = {}
    rest = list(args.rest or [])
    while rest:
        k = rest.pop(0)
        if not k.startswith("--") or not rest:
            print(json.dumps({"ok": False, "error": f"expected --name value, got {k!r}"}))
            return 2
        v = rest.pop(0)
        try:
            kv[k[2:].replace("-", "_")] = json.loads(v) if v[:1] in "[{0123456789" or v in ("true", "false") else v
        except ValueError:
            kv[k[2:].replace("-", "_")] = v
    out = agent_api.call(args.operation, kv)
    print(json.dumps(out, indent=2, default=str))
    return 1 if out.get("ok") is False else 0


def _cmd_mcp(_: argparse.Namespace) -> int:
    from .mcp_server import serve
    return serve()


def _cmd_status(args: argparse.Namespace) -> int:
    """What is missing before the project's assurance numbers mean something, and who acts next.
    Exit 0 when nothing is missing, 1 otherwise (so a pipeline can tell)."""
    import json

    from .readiness import status
    out = status(args.project)
    if args.json:
        print(json.dumps(out, indent=2))
        return 0 if out.get("ready") else 1
    print(f"{out.get('project') or 'No project'}: " + ("nothing missing" if out.get("ready") else f"{out.get('missing')} missing"))
    for i in out["items"]:
        mark = {"done": "\u2713", "unknown": "?"}.get(i["state"], "\u00b7")
        print(f"  {mark} {i['label']} ({'you' if i['actor'] == 'person' else 'agent'}): {i['detail']}")
        if i["state"] != "done":
            how = i.get("next") or ""
            if i.get("skill"):
                how += f" Skill: /{i['skill']}."
            if i.get("where"):
                how += f" Console: {i['where']}."
            print(f"      next: {how.strip()}")
    return 0 if out.get("ready") else 1


def _person(name: Optional[str], password_stdin: bool) -> Optional[str]:
    """A person deciding from the CLI proves who they are with their console password, so a
    decision is never recorded under a name anyone can type. Returns ``person:<name>``, or None
    after saying why not."""
    import getpass

    from .console_auth import check_password
    name = (name or "").strip()
    if not name:
        print("A decision is a person's: name yourself with --as <your console user name>.", file=sys.stderr)
        return None
    if password_stdin:
        pw = sys.stdin.readline().rstrip("\n")
    elif sys.stdin.isatty():
        pw = getpass.getpass(f"Console password for {name}: ")
    else:
        print("A decision needs your console password: run it in a terminal, or pass --password-stdin.",
              file=sys.stderr)
        return None
    if not check_password(name, pw):
        print(f"That is not {name}'s console password; nothing was decided.", file=sys.stderr)
        return None
    return f"person:{name}"


def _cmd_proposals(args: argparse.Namespace) -> int:
    """A person's review of what agents proposed: list, accept, reject."""
    import json

    from . import agent_api
    if args.action in (None, "list"):
        out = agent_api.op_list_proposals(status=args.status or "")
    elif args.action == "apply":
        from .apply import apply_proposal
        if not args.id:
            print("Usage: conjecture proposals apply <id> [--dry-run]", file=sys.stderr)
            return 2
        out = apply_proposal(args.id, dry_run=bool(args.dry_run))
        if out.get("diff"):
            print(out.pop("diff"))
    else:
        if not args.id:
            print("Usage: conjecture proposals {accept|reject|reopen} <id> [--note …]", file=sys.stderr)
            return 2
        who = _person(args.as_user, args.password_stdin)
        if who is None:
            return 2
        out = agent_api.decide_proposal(args.id, {"accept": "accepted", "reject": "rejected", "reopen": "reopened"}[args.action],
                                        args.note or "", decided_by=who)
    print(json.dumps(out, indent=2, default=str))
    return 1 if out.get("ok") is False else 0


def _cmd_measure(args: argparse.Namespace) -> int:
    from conjecture_behaviour_runner import process_measures as pm

    cfg = pm.config_from_project(args.repo)
    out = pm.measure(args.repo, since_days=args.since_days, depth=args.depth, window_days=args.window_days,
                     limit=args.limit,
                     symptom_pattern=args.symptom_pattern or str(cfg.get("symptom_pattern") or ""),
                     record_paths=args.record_path or [str(x) for x in (cfg.get("record_paths") or [])],
                     seal_pattern=args.seal_pattern or str(cfg.get("seal_pattern") or "") or pm.DEFAULT_SEAL)
    if args.out:
        print(pm.write_report(out, args.out))
    else:
        print(json.dumps(out, indent=2))
    return 0


def _cmd_ontology(args: argparse.Namespace) -> int:
    """Conjecture's vocabulary: list | define <term> | check (exit 1 on a problem) | write (docs/ontology.md)."""
    from . import ontology
    if args.action == "list":
        for c in ontology.concepts():
            print(f"{c['band']:13} {c['key']:26} {c['status']:9} {c['definition'][:90]}")
        return 0
    if args.action == "define":
        out = ontology.define(args.term or "")
        print(json.dumps(out, indent=1))
        return 0 if out.get("ok") is not False else 2
    if args.action == "check":
        problems = ontology.problems()
        print("\n".join(problems) if problems else f"ok: {len(ontology.concepts())} concepts, no problems")
        return 1 if problems else 0
    dest = Path(args.out)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(ontology.markdown(), encoding="utf-8")
    print(f"wrote {dest}")
    return 0


def _cmd_skill(args: argparse.Namespace) -> int:
    """The assurance method's skills: list (stages and gaps) | show <name> | install [<name>] (never overwrites)."""
    from .skills import list_skills, method
    if args.action == "list":
        print(json.dumps(method(), indent=1))
        return 0
    shipped = {s["name"]: s for s in list_skills() if s["provenance"] == "conjecture"}
    if args.action == "show":
        s = shipped.get(args.name or "") or next((x for x in list_skills() if x["name"] == args.name), None)
        if s is None:
            print(f"no skill {args.name!r}; skills: {', '.join(sorted(shipped))}", file=sys.stderr)
            return 2
        print(Path(s["path"]).read_text(encoding="utf-8"))
        return 0
    # The console's Settings → Agent access → Skills calls the same service. Running the command is
    # the authorization, so the preview's own digest is passed straight back.
    from .skills import install, plan_install
    names = [args.name] if args.name else None
    plan = plan_install(str(Path(args.dir).resolve()), names)
    out = install(str(Path(args.dir).resolve()), names, digest=plan.get("digest", ""), door="cli") if plan["ok"] else plan
    if not out["ok"]:
        for p in out.get("problems") or []:
            print(p, file=sys.stderr)
        return 2
    for f in out["kept"]:
        print(f"exists, not overwritten: {Path(out['repository']) / f}")
    for f in out["written"]:
        print(f"wrote {Path(out['repository']) / f}")
    print("Register the tools too: claude mcp add conjecture -- conjecture mcp")
    return 0


def _cmd_gate(args: argparse.Namespace) -> int:
    """Release gate: exit 0 met · 1 refuted · 2 usage · 3 insufficient · 4 undecidable."""
    import datetime as _dt

    from . import gate
    try:
        if args.action == "requirements":
            out = gate.requirements(args.gate, project=args.project, criteria=args.criteria)
            if args.format == "paths" and out.get("ok"):
                print("\n".join(c["check"] for c in out["checks"]))
            else:
                print(json.dumps(out, indent=1))
            return int(out.get("exit_code", 0))
        now = _dt.datetime.fromisoformat(args.now.replace("Z", "+00:00")) if args.now else None
        if now is not None and now.tzinfo is None:
            now = now.astimezone()
        r = gate.evaluate(args.gate, evidence=args.evidence, run_records=args.run_record, commit=args.commit,
                          now=now, project=args.project, criteria=args.criteria)
        if args.json:
            Path(args.json).write_text(json.dumps(r, indent=1, default=str), encoding="utf-8")
        md = gate.markdown(r)
        if args.summary:
            with open(args.summary, "a", encoding="utf-8") as fh:  # $GITHUB_STEP_SUMMARY is appended to
                fh.write(md)
        print(md if args.format != "json" else json.dumps(r, indent=1, default=str))
        return int(r["exit_code"])
    except Exception as e:  # noqa: BLE001 — never let a crash exit 1, which means "refuted"
        print(f"conjecture gate: undecidable — internal error: {type(e).__name__}: {e}", file=sys.stderr)
        return 4


# SQLAlchemy and Alembic are required; only the PostgreSQL driver is an extra.
_STORE_MODULES = ("psycopg2",)


def _store_missing(exc: ImportError) -> bool:
    """True when the optional store's own dependency is absent — the one ImportError the CLI
    turns into an install hint. Any other ImportError is a defect and propagates."""
    return (getattr(exc, "name", "") or "").split(".")[0] in _STORE_MODULES


def _explain_store_missing(command: str, exc: ImportError) -> int:
    print(f"conjecture {command}: a PostgreSQL database needs the [platform] extra "
          f"(missing {exc.name}). Install it with: pip install 'conjecture-assurance[platform]'",
          file=sys.stderr)
    return 2


def _cmd_db(args: argparse.Namespace) -> int:
    try:
        from .store import upgrade
        upgrade()
    except ImportError as exc:
        if _store_missing(exc):
            return _explain_store_missing("db upgrade", exc)
        raise
    print("conjecture database at head")
    return 0


def _cmd_store(args: argparse.Namespace) -> int:
    """The installation's operational database: where it is, what a project holds, the import of
    records kept as files before the database, and a project's history moved between installations."""
    import json

    from . import agent_api
    from .installation import describe
    from .store import portable

    def root() -> Path:
        return agent_api._root(agent_api._proposal_dir(args.project)).resolve()

    try:
        if args.store_cmd == "status":
            out = {"installation": describe()}
            if args.project or os.environ.get("CONJECTURE_PROJECT") or Path("conjecture.yaml").exists():
                out["project"] = {"root": str(root()), "records": portable.counts(root())}
        elif args.store_cmd == "migrate":
            from . import ledger, run_records
            from .project_init import import_known_file
            from .proposal_store import _slug, import_files
            r = root()
            slug = _slug(r)
            found = {"proposals": import_files(r), "verdicts_and_operations": ledger.import_files(r),
                     "known_projects": import_known_file()}
            if slug and run_records._SLUG.match(slug):
                found["test_runs"] = run_records.import_files(slug)
            from . import campaigns
            found["campaigns"] = [campaigns.import_files(w) for w in
                                  [f for f in (r / "conjecture.yaml", r / ".conjecture" / "conjecture.yaml") if f.is_file()]
                                  + ([slug] if slug and run_records._SLUG.match(slug) else [])]
            out = {"root": str(r), "from_files": found, "now_in_database": portable.counts(r)}
        elif args.store_cmd == "export":
            if not args.dir:
                print("Usage: conjecture store export <directory> [--project …]", file=sys.stderr)
                return 2
            out = portable.export_project(root(), Path(args.dir))
        else:  # import
            if not args.dir:
                print("Usage: conjecture store import <directory> [--project …]", file=sys.stderr)
                return 2
            out = portable.import_project(Path(args.dir), root())
    except ImportError as exc:
        if _store_missing(exc):
            return _explain_store_missing(f"store {args.store_cmd}", exc)
        raise
    except (portable.ImportRefused, FileExistsError, ValueError) as e:
        print(f"Nothing written: {e}", file=sys.stderr)
        return 2
    print(json.dumps(out, indent=2, default=str))
    return 0


def _cmd_user(args: argparse.Namespace) -> int:
    """Set a console user's password (creates the user if needed). Asks for it twice; with
    --password-stdin reads one line, for scripts."""
    import getpass

    from .console_auth import set_password
    if args.password_stdin:
        pw = sys.stdin.readline().rstrip("\n")
    else:
        pw = getpass.getpass(f"New password for {args.name}: ")
        if pw != getpass.getpass("Again: "):
            print("The two passwords differ; nothing changed.", file=sys.stderr)
            return 2
    try:
        set_password(args.name, pw)
    except ValueError as e:
        print(f"Nothing changed: {e}", file=sys.stderr)
        return 2
    print(f"Password set for {args.name}. Their other sessions are signed out.")
    return 0


def _cmd_evidence(args: argparse.Namespace) -> int:
    """Record a test run as the project's evidence. Writes one file in the console's state folder;
    nothing in the project's repository."""
    from .run_records import record
    try:
        f, rec = record(args.project, Path(args.junit), mode=args.mode, root=Path(args.root), commit=args.commit or None,
                        correlation=args.correlation or None)
    except (OSError, ValueError) as e:
        print(f"Not recorded: {e}", file=sys.stderr)
        return 2
    print(json.dumps({"recorded": str(f), "commit": rec.get("commit"), "worktree_dirty": rec.get("worktree_dirty"),
                      "tests_run": rec["tests_run"], "failures": rec["failures"], "errors": rec["errors"],
                      "modules": len(rec["outcomes"]), "correlation_id": rec.get("correlation_id")}, indent=1))
    return 0


def _cmd_test_eval(args: argparse.Namespace) -> int:
    from .testeval import main as run
    return run(args.action, args.project)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="conjecture",
        description=(
            "Conjecture — Agentic Engineering Assurance: justified confidence in the architecture, "
            "behaviour and operation of agentic systems"
        ),
    )
    parser.add_argument("--version", action="store_true")

    sub = parser.add_subparsers(dest="command")

    p_demo = sub.add_parser("demo", help="Null-adapter smoke script")
    p_demo.set_defaults(func=_cmd_demo)

    p_run = sub.add_parser("run", help="Discover and run script JSON/YAML files")
    p_run.add_argument(
        "paths",
        nargs="*",
        help="Files or directories (default: .)",
    )
    p_run.add_argument(
        "--adapter",
        choices=["null", "path-faithful", "control-plane"],
        default="null",
        help="Host adapter binding",
    )
    p_run.add_argument("--mode", default="stub", help="stub|freeze|record")
    p_run.add_argument("--freeze-dir", default=None, help="Freeze artifact directory")
    p_run.add_argument("--tag", action="append", default=[], help="Require script tag")
    p_run.add_argument("--script-id", default="", help="script_id prefix filter")
    p_run.add_argument("--json-report", default=None, help="Write JSON report path")
    p_run.add_argument("--junit", default=None, help="Write JUnit XML path (each script's file= is relative to --root)")
    p_run.add_argument("--root", default=None,
                       help="the project root a release gate names scripts from (default: the current directory)")
    p_run.add_argument("--max-seconds", type=float, default=300.0,
                       help="time budget per script, checked before every turn (default 300)")
    p_run.add_argument(
        "--bug",
        default=None,
        help="path-faithful only: owner_steal|drop_pin|illegal_restart",
    )
    p_run.set_defaults(func=_cmd_run)

    p_pf = sub.add_parser(
        "path-faithful",
        help="Run mini-app vertical (Act through public handle)",
    )
    p_pf.add_argument(
        "--bug",
        choices=["owner_steal", "dual_owner", "drop_pin", "illegal_restart"],
        default=None,
        help="dual_owner is a legacy alias for owner_steal",
    )
    p_pf.add_argument(
        "--prove-bugs",
        action="store_true",
        help="Clean pass + three planted bugs must fail",
    )
    p_pf.set_defaults(func=_cmd_path_faithful)

    p_ui = sub.add_parser(
        "ui",
        help="The Conjecture console (a local-only web UI on 127.0.0.1:8765; sign in as admin/admin the first time)",
    )
    p_ui.add_argument(
        "--host",
        default=None,
        help="Bind address (default: CONJECTURE_UI_HOST or 127.0.0.1)",
    )
    p_ui.add_argument("--port", type=int, default=8765)
    p_ui.add_argument(
        "--allow-network",
        action="store_true",
        help="Allow a non-loopback bind; only for a container whose port is published on 127.0.0.1",
    )
    p_ui.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not open a browser tab automatically",
    )

    def _cmd_ui(ns: argparse.Namespace) -> int:
        from conjecture_behaviour_runner.ui_server import serve_ui

        serve_ui(
            host=ns.host,
            port=ns.port,
            open_browser=not ns.no_browser,
            allow_network=ns.allow_network,
        )
        return 0

    p_ui.set_defaults(func=_cmd_ui)

    # --- candidates author (portable Scenario precursor) ---
    p_cand = sub.add_parser(
        "candidates",
        help="Author candidate Scenario YAML from host vocabulary / example template",
    )
    p_cand_sub = p_cand.add_subparsers(dest="candidates_cmd")
    p_author = p_cand_sub.add_parser(
        "author",
        help="Code-seed candidates → write Conjecture Scenario YAML",
    )
    p_author.add_argument(
        "--example",
        action="store_true",
        help="Use shipped placeholder vocabulary/matrix/residuals",
    )
    p_author.add_argument(
        "--vocab",
        default=None,
        help="Path to host_vocabulary.yaml",
    )
    p_author.add_argument(
        "--matrix",
        default=None,
        help="Path to matrix cells YAML",
    )
    p_author.add_argument(
        "--residuals",
        default=None,
        help="Path to residual probes YAML",
    )
    p_author.add_argument(
        "--out",
        default="candidates/scenarios",
        help="Output directory for Scenario YAML + manifest",
    )
    p_author.add_argument(
        "--open-only",
        action="store_true",
        help="Only open + partial seals",
    )
    p_author.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Cap paths after priority sort",
    )
    p_author.add_argument(
        "--markdown",
        action="store_true",
        help="Also print markdown summary to stdout",
    )
    p_author.add_argument(
        "--invent-llm",
        action="store_true",
        help=(
            "LLM proposes new surfaces/stealers (CONJECTURE_INVENT_LLM_* env); "
            "code backchecks law+physics. Max proposals default 4."
        ),
    )
    p_author.add_argument(
        "--max-invent-scenarios",
        type=int,
        default=None,
        help="Cap inventive scenarios this turn (default CONJECTURE_INVENT_MAX_SCENARIOS=4)",
    )
    p_author.add_argument(
        "--max-invent-proposals",
        type=int,
        default=None,
        help="Cap LLM proposals this turn (default CONJECTURE_INVENT_MAX_PROPOSALS=4)",
    )

    def _cmd_candidates_author(ns: argparse.Namespace) -> int:
        from conjecture_behaviour_runner.candidate_author import (
            author_candidates,
            format_candidates_markdown,
            load_example_template_bundle,
            load_matrix_yaml,
            load_residuals_yaml,
            load_vocabulary_yaml,
            write_candidate_scenarios,
        )
        from conjecture_behaviour_runner.candidate_author.invent_config import (
            load_invent_config,
        )
        from conjecture_behaviour_runner.candidate_author.invent_propose import (
            merge_proposals_into_vocab,
            propose_geometry,
        )

        vocab = None
        matrix = []
        residuals = []
        if ns.example or not (ns.vocab or ns.matrix or ns.residuals):
            bundle = load_example_template_bundle()
            vocab = bundle.get("vocabulary")
            matrix = list(bundle.get("matrix_cells") or [])
            residuals = list(bundle.get("residuals") or [])
            print(f"Loaded example templates from {bundle.get('templates_dir')}")
        if ns.vocab:
            vocab = load_vocabulary_yaml(ns.vocab)
        if ns.matrix:
            matrix = load_matrix_yaml(ns.matrix)
        if ns.residuals:
            residuals = load_residuals_yaml(ns.residuals)

        cfg = load_invent_config()
        if ns.max_invent_scenarios is not None:
            import os

            os.environ["CONJECTURE_INVENT_MAX_SCENARIOS"] = str(
                max(1, ns.max_invent_scenarios),
            )
        if ns.max_invent_proposals is not None:
            import os

            os.environ["CONJECTURE_INVENT_MAX_PROPOSALS"] = str(
                max(1, ns.max_invent_proposals),
            )
            cfg = load_invent_config()

        if ns.invent_llm and vocab is not None:
            result = propose_geometry(
                vocab,
                use_env_llm=True,
                max_proposals=cfg.max_proposals,
            )
            if result.accepted:
                vocab = merge_proposals_into_vocab(vocab, result.accepted)
                print(
                    f"Invent LLM: accepted={len(result.accepted)} "
                    f"rejected={len(result.rejected)} "
                    f"(max_proposals={cfg.max_proposals})",
                )
            else:
                print(
                    f"Invent LLM: no accepted proposals "
                    f"(rejected={len(result.rejected)})",
                )

        paths = author_candidates(
            vocabulary=vocab,
            matrix_cells=matrix,
            residuals=residuals,
            open_only=ns.open_only,
            limit=ns.limit,
        )
        owner_map = dict(vocab.kind_to_owner) if vocab else {}
        report = write_candidate_scenarios(
            paths, ns.out, owner_for_kind=owner_map,
        )
        print(
            f"Wrote {len(report)} Scenario files → {ns.out}\n"
            f"  (Scenario = precursor to Script; open console with "
            f"CONJECTURE_CANDIDATES_DIR={ns.out})"
        )
        if ns.markdown:
            print(format_candidates_markdown(paths))
        return 0

    p_author.set_defaults(func=_cmd_candidates_author)

    # Back-compat: --demo / bare --version
    parser.add_argument(
        "--demo",
        action="store_true",
        help=argparse.SUPPRESS,
    )

    p_reg = sub.add_parser("registry", help="Your own failure modes and categories: init | register | rename | delete | check | sync")
    p_reg_sub = p_reg.add_subparsers(dest="registry_cmd")
    p_ri = p_reg_sub.add_parser("init", help="Initialize a new project in a repository: preview, authorize, write (never overwrites)")
    p_ri.add_argument("--dir", default=".", help="The repository (inside CONJECTURE_WORKSPACE_ROOTS, default your home directory)")
    p_ri.add_argument("--name", default=None, help="Project name (default: the repository's directory name)")
    p_ri.add_argument("--system", default=None)
    p_ri.add_argument("--include", action="append", metavar="PATH", help="A path that is the system (repeatable; none: the whole repository)")
    p_ri.add_argument("--exclude", action="append", metavar="PATH", help="A path the system leaves out (repeatable)")
    p_ri.add_argument("--surface", action="append", metavar="NAME", help="A product surface being evaluated (repeatable)")
    p_ri.add_argument("--capability", action="append", metavar="NAME=true|false",
                      help="What the system can do; decides which failure modes apply (repeatable). Unanswered stays undetermined")
    p_ri.add_argument("--from-proposal", default=None, metavar="ID",
                      help="Initialize from the project file a coding agent proposed for this repository")
    p_ri.add_argument("--accepted-by", default=None, metavar="NAME",
                      help="Your console user name: you accept that proposal (required with --from-proposal; "
                           "your password is asked for, and you are recorded on it)")
    p_ri.add_argument("--password-stdin", action="store_true", help="read your console password from stdin")
    p_ri.add_argument("--yes", action="store_true", help="Authorize the previewed files without asking")
    p_rr = p_reg_sub.add_parser("register", help="Register an existing project with this installation (writes nothing into the repository)")
    p_rr.add_argument("--dir", default=".")
    p_rr.add_argument("--yes", action="store_true", help="Authorize without asking")
    p_rn = p_reg_sub.add_parser("rename", help="Rename a project this console knows: its conjecture.yaml, the known projects and the database row")
    p_rn.add_argument("name", help="The project's current name")
    p_rn.add_argument("--to", required=True, help="The new name")
    p_rn.add_argument("--yes", action="store_true", help="Authorize without asking")
    p_rd = p_reg_sub.add_parser("delete", help="Delete a project from this installation: its database row and everything recorded for it (its repository is not touched)")
    p_rd.add_argument("name", help="The project's name")
    p_rd.add_argument("--yes", action="store_true", help="Authorize without asking")
    for name, hlp in (("check", "Validate conjecture.yaml and every file it names"),
                      ("sync", "Apply the files to the database (CONJECTURE_DATABASE_URL)")):
        pr = p_reg_sub.add_parser(name, help=hlp)
        pr.add_argument("--project", default=None, help="Path to conjecture.yaml (default: search upward)")
    p_reg.set_defaults(func=_cmd_registry, registry_cmd=None)
    p_ag = sub.add_parser("agent", help="Operations for coding agents, JSON out (no operation: list them)")
    p_ag.add_argument("operation", nargs="?", default=None)
    p_ag.add_argument("rest", nargs=argparse.REMAINDER)
    p_ag.set_defaults(func=_cmd_agent)
    p_mcp = sub.add_parser("mcp", help="Serve the agent operations as an MCP server on stdio")
    p_mcp.set_defaults(func=_cmd_mcp)
    p_st = sub.add_parser("status", help="What is missing before the assurance numbers mean something, and who acts next")
    p_st.add_argument("--project", default=None, help="Path to conjecture.yaml (default: search upward)")
    p_st.add_argument("--json", action="store_true")
    p_st.set_defaults(func=_cmd_status)
    p_pr = sub.add_parser("proposals", help="Review what agents proposed: list | accept <id> | reject <id> | reopen <id> | apply <id> [--dry-run]")
    p_pr.add_argument("action", nargs="?", choices=["list", "accept", "reject", "reopen", "apply"], default="list")
    p_pr.add_argument("--dry-run", action="store_true", help="apply: show the diff, write nothing")
    p_pr.add_argument("id", nargs="?", default=None)
    p_pr.add_argument("--note", default=None)
    p_pr.add_argument("--status", default=None)
    p_pr.add_argument("--as", dest="as_user", default=None, metavar="NAME",
                      help="accept/reject/reopen: your console user name (your password is asked for)")
    p_pr.add_argument("--password-stdin", action="store_true", help="read your console password from stdin")
    p_pr.set_defaults(func=_cmd_proposals)
    p_gt = sub.add_parser("gate", help="Release gate for a pipeline: check | requirements. "
                          "Exit 0 met, 1 refuted, 2 usage, 3 insufficient evidence, 4 undecidable")
    p_gt.add_argument("action", choices=["check", "requirements"])
    p_gt.add_argument("--gate", required=True, help="a gate declared in the release criteria (e.g. merge, deploy)")
    p_gt.add_argument("--evidence", action="append", default=[],
                      help="JUnit XML (repeatable; a glob; file@sha names the commit it was produced at)")
    p_gt.add_argument("--run-record", action="append", default=[], help="a host run record (JSON; repeatable; a glob)")
    p_gt.add_argument("--commit", help="the commit being judged (default: git HEAD). On a GitHub pull_request "
                                       "event pass the head SHA, not GITHUB_SHA (a synthetic merge commit)")
    p_gt.add_argument("--now", help="judge as of this time (ISO 8601; for reproducing a decision)")
    p_gt.add_argument("--criteria", help="release criteria file (default: release: in the project file)")
    p_gt.add_argument("--project", help="path to conjecture.yaml (default: search upward)")
    p_gt.add_argument("--json", help="write the full report here")
    p_gt.add_argument("--summary", help="append the Markdown summary here (e.g. $GITHUB_STEP_SUMMARY)")
    p_gt.add_argument("--format", choices=["text", "json", "paths"], default="text")
    p_gt.set_defaults(func=_cmd_gate)

    p_st = sub.add_parser("stack", help="The technology stack, read from the repository's manifests: "
                          "scan [--write FILE] | check (exit 1 when the inventory is stale)")
    p_st.add_argument("action", choices=["scan", "check"])
    p_st.add_argument("--write", help="write the CycloneDX inventory here (only when the stack changed)")
    p_st.add_argument("--exclude", action="append", default=[], help="a path the scan leaves out (repeatable)")
    p_st.add_argument("--format", choices=["text", "json"], default="text")
    p_st.add_argument("--packages", choices=["manifests", "cdxgen"],
                      help="where packages come from (default: stack.packages in conjecture.yaml, else manifests)")
    p_st.add_argument("--packages-from", help="a CycloneDX inventory cdxgen already wrote for this repository")
    p_st.add_argument("--project", help="path to conjecture.yaml (default: search upward)")
    p_st.set_defaults(func=_cmd_stack)

    p_on = sub.add_parser("ontology", help="Conjecture's vocabulary: list | define <term> | check | write")
    p_on.add_argument("action", choices=["list", "define", "check", "write"])
    p_on.add_argument("term", nargs="?", default="")
    p_on.add_argument("--out", default="docs/ontology.md")
    p_on.set_defaults(func=_cmd_ontology)

    p_sk = sub.add_parser("skill", help="The assurance method's skills for coding agents: list | show <name> | install [<name>]")
    p_sk.add_argument("action", choices=["list", "show", "install"])
    p_sk.add_argument("name", nargs="?", default="")
    p_sk.add_argument("--dir", default=".")
    p_sk.set_defaults(func=_cmd_skill)
    p_me = sub.add_parser("measure", help="Engineering-process rules measured from version history: fix-loops")
    p_me.add_argument("what", choices=["fix-loops"])
    p_me.add_argument("--repo", default=".")
    p_me.add_argument("--since-days", type=int, default=90)
    p_me.add_argument("--depth", type=int, default=0, help="0: an area is one source file; N: the first N directory components")
    p_me.add_argument("--window-days", type=int, default=14)
    p_me.add_argument("--limit", type=int, default=3)
    p_me.add_argument("--seal-pattern", default="", help="Regex for a file whose addition seals an area (default *_contract.py)")
    p_me.add_argument("--symptom-pattern", default="", help="Regex for a symptom identifier cited in commit messages")
    p_me.add_argument("--record-path", action="append", default=[], help="Path prefix whose change records a pause; repeatable")
    p_me.add_argument("--out", default="", help="File the report as process_measure_<time>.json in this directory")
    p_me.set_defaults(func=_cmd_measure)
    p_ev = sub.add_parser("evidence", help="Hand the console a project's test run: record --project <name> --junit <file> --mode full|scoped")
    p_ev.add_argument("ev_cmd", choices=["record"])
    p_ev.add_argument("--project", required=True, help="The project's name, as the console knows it")
    p_ev.add_argument("--junit", required=True, help="The run's JUnit XML file")
    p_ev.add_argument("--mode", required=True, choices=["full", "scoped"], help="What the run covered: the whole suite, or part of it")
    p_ev.add_argument("--root", default=".", help="The project's repository, for the commit the run was made at")
    p_ev.add_argument("--commit", default="", help="The commit, when it is not the repository's HEAD")
    p_ev.add_argument("--correlation", default="", help="The verification request this run answers (its id, vr-...)")
    p_ev.set_defaults(func=_cmd_evidence)
    p_te = sub.add_parser("test-eval", help="Be this project's Test & Eval engine: run the checks asked for in the console, with the "
                                            "commands conjecture.yaml declares and a person accepted, until Ctrl-C")
    p_te.add_argument("action", nargs="?", default="", choices=["", "check"],
                      help="check: try one test per entry and say whether its report comes back; nothing is recorded")
    p_te.add_argument("--project", default=None, help="Path to conjecture.yaml (default: search upward)")
    p_te.set_defaults(func=_cmd_test_eval)
    p_so = sub.add_parser("store", help="The operational database: status | migrate (import the files kept before it) "
                                        "| export <dir> | import <dir>, for one project")
    p_so.add_argument("store_cmd", choices=["status", "migrate", "export", "import"])
    p_so.add_argument("dir", nargs="?", default=None, help="export: a new directory; import: an export's directory")
    p_so.add_argument("--project", default=None, help="Path to conjecture.yaml (default: search upward)")
    p_so.set_defaults(func=_cmd_store)
    p_us = sub.add_parser("user", help="Console sign-in: password <name> sets a user's password (creates the user if new)")
    p_us.add_argument("user_cmd", choices=["password"])
    p_us.add_argument("name")
    p_us.add_argument("--password-stdin", action="store_true", help="Read the password from one line of stdin")
    p_us.set_defaults(func=_cmd_user)
    p_db = sub.add_parser("db", help="Conjecture's own database: upgrade")
    p_db.add_argument("db_cmd", choices=["upgrade"])
    p_db.set_defaults(func=_cmd_db)

    args = parser.parse_args(argv)
    if args.version:
        print(get_version())
        return 0
    if getattr(args, "demo", False) and not args.command:
        return _cmd_demo(args)
    if not args.command:
        parser.print_help()
        return 0
    if args.command == "candidates" and not getattr(args, "candidates_cmd", None):
        print("Usage: conjecture candidates author [--example] [--out DIR]", file=sys.stderr)
        return 2
    if not getattr(args, "func", None):
        parser.print_help()
        return 0
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
