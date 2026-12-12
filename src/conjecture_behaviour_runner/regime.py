"""A system's own test regime, in Conjecture's terms.

A system under assurance arrives with its own tests. Conjecture sees the ones a project has bound
to a check, a failure mode or a rule; this module shows all of them: every test module the latest
recorded run ran, its outcome, and what each is mapped to, if anything. A module mapped to nothing
is either a test about something the ontology does not name yet or a test that is not about
assurance; both are worth knowing, and an agent may propose a mapping for it. Mappings named in
the project that the run did not contain are listed too: they bind a test the evidence does not
hold.

``execution`` is the same comparison made exactly, for every declared test reference including a
single case: declared verification against executed verification, the gap between what a project
says is verified and what its runs actually execute.

Nothing here is decided or written. The mapping is read from what the project declares
(``checks``, a failure mode's ``verified_by``, a rule's ``enforced_by``); changing it is a proposal.
Discussion: docs/discussions/existing-regimes-targets-and-campaigns.md (step 1).
"""
from __future__ import annotations

from typing import Any, Optional


def _name(test: str) -> str:
    """The module a reference names: ``tests/test_x.py::case`` and ``tests.test_x`` are both test_x."""
    return test.split("::")[0].split("/")[-1].removesuffix(".py")


def _is_test_ref(ref: str) -> bool:
    # A test module: a .py file, or one case in it. A scenario script or a scan is another kind of check.
    return ref.split("::")[0].endswith(".py")


def _matches(module: str, name: str) -> bool:
    # The same rule the assessment judges a bound test by (assessment.check_status).
    return module == name or module.endswith("." + name) or module.endswith("/" + name)


def _tails(module: str) -> list[str]:
    """Every name ``_matches`` accepts for this module: itself, and what follows each "." or "/"."""
    return [module] + [module[i + 1:] for i, ch in enumerate(module) if ch in "./"]


def _links(proj: Any) -> list[tuple[str, dict[str, Any]]]:
    """(module name, what it is mapped to) for every test the project names."""
    out: list[tuple[str, dict[str, Any]]] = []
    for c in getattr(proj, "checks", None) or []:
        if c.get("kind") == "test":
            for t in c.get("test") or []:
                out.append((_name(str(t)), {"kind": "check", "id": c.get("id"), "name": c.get("name") or c.get("id"),
                                            "lens": c.get("lens"), "ref": str(t)}))
    for kind, entries, field in (("failure_mode", getattr(proj, "modes", None) or [], "verified_by"),
                                 ("knowledge", [k for k in getattr(proj, "knowledge", None) or [] if k.get("verified_by")], "verified_by"),
                                 ("rule", getattr(proj, "rules", None) or [], "enforced_by")):
        for e in entries:
            for ref in e.get(field) or []:
                if isinstance(ref, str) and _is_test_ref(ref):
                    key = e.get("key") or e.get("id")
                    out.append((_name(ref), {"kind": kind, "id": key, "name": e.get("name") or e.get("principle") or key,
                                             "ref": ref}))
    return out


EXECUTION_STATES = ("executed", "skipped", "not_executed", "cannot_tell")


def _prefixed(sorted_ids: list[str], prefix: str) -> list[str]:
    """The ids in ``sorted_ids`` that begin with ``prefix`` (the only ones ``_binds`` can accept)."""
    import bisect
    i = bisect.bisect_left(sorted_ids, prefix)
    out = []
    while i < len(sorted_ids) and sorted_ids[i].startswith(prefix):
        out.append(sorted_ids[i])
        i += 1
    return out


def _ran(c: dict[str, Any]) -> int:
    return sum(int(c.get(k) or 0) for k in ("passed", "failed", "errors"))


def execution(proj: Any, run: Optional[dict[str, Any]]) -> dict[str, Any]:
    """Declared verification against executed verification: each test the project names as proving
    something (a check's test, a failure mode's or entry's verified_by, a rule's enforced_by), and
    whether the run executed it. Read from the run record alone, exactly as the assessment binds a
    test: a module by its dotted name, a case by its own outcome. ``cannot_tell`` when the record does
    not keep what would answer it (no per-module outcomes, or a case and no per-case outcomes) — said,
    never counted as executed. A declared test the run did not execute is a gap between what the
    project says is verified and what is: it is read the same way for any host, whatever runs its
    tests."""
    from .evidence import _binds, check_module
    links = _links(proj)
    refs: dict[str, list[dict[str, Any]]] = {}
    for _, x in links:
        refs.setdefault(x["ref"], []).append({k: x[k] for k in ("kind", "id")})
    outcomes = (run or {}).get("outcomes") if isinstance((run or {}).get("outcomes"), dict) else None
    cases = (run or {}).get("cases") if isinstance((run or {}).get("cases"), dict) else None
    # Case ids sorted, so a declared case finds its own (the id itself, or ids it is a prefix of)
    # by bisection rather than by testing every case of the run against every declaration.
    case_ids = sorted(cases) if cases is not None else []
    module_ids = sorted(outcomes) if outcomes is not None else []
    rows = []
    for ref, by in sorted(refs.items()):
        mod, node = check_module(ref)
        if outcomes is None:
            st, why = "cannot_tell", "the run records failures only, not every outcome"
        elif node:
            if cases is None:
                st, why = "cannot_tell", "the run records outcomes by module, not by case"
            else:
                got = [cases[cid] for cid in _prefixed(case_ids, f"{mod}.{node}") if _binds(ref, {"id": cid})]
                st = ("not_executed" if not got else "executed" if any(o != "skipped" for o in got) else "skipped")
                why = f"{len(got)} cases"
        else:
            hit = [outcomes[m] for m in _prefixed(module_ids, mod) if m == mod or m.startswith(mod + ".")]
            st = ("not_executed" if not hit else "executed" if any(_ran(c) for c in hit) else "skipped")
            why = f"{sum(_ran(c) for c in hit)} tests ran" if hit else "not in the run"
        rows.append({"ref": ref, "state": st, "basis": why, "declared_by": by})
    count = {s: sum(1 for r in rows if r["state"] == s) for s in EXECUTION_STATES}
    return {"run": (run or {}).get("file") or (run or {}).get("name"), "declared": len(rows), **count,
            "declarations": sum(len(r["declared_by"]) for r in rows),
            "not_executed_refs": [r for r in rows if r["state"] != "executed"], "refs": rows}


def _state(c: dict[str, Any]) -> str:
    if c.get("failed") or c.get("errors"):
        return "failing"
    return "passing" if c.get("passed") else "skipped"


def inventory(proj: Any, *, home: bool, run: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """Every test module of the system's latest recorded run, with its outcome and its mappings."""
    if run is None:
        from .assessment import project_run
        run, _ = project_run(proj, home=home)
    links = _links(proj)
    ex = execution(proj, run)
    if not run:
        return {"available": False, "home": home, "reason": "no complete full run is recorded",
                "named": len({n for n, _ in links}), "execution": ex}
    outcomes = run.get("outcomes")
    if not isinstance(outcomes, dict):
        return {"available": False, "home": home, "reason": f"the latest full run ({run.get('file') or run.get('name') or 'unnamed'}) "
                                              "records failures only, not every outcome; the next full run that records "
                                              "every outcome will show here", "named": len({n for n, _ in links}),
                "execution": ex}
    # Links by name, so each module looks up its own tails instead of testing every link (the same
    # rule as _matches; a run of 3,000 modules against 500 links was 1.5 million comparisons).
    by_name: dict[str, list[dict[str, Any]]] = {}
    for n, x in links:
        by_name.setdefault(n, []).append(x)
    modules, seen = [], set()
    for m in sorted(outcomes):
        c = outcomes[m] or {}
        names = [t for t in dict.fromkeys(_tails(m)) if t in by_name]
        mapped = [x for n in names for x in by_name[n]]
        seen.update(names)
        modules.append({"module": m, "state": _state(c),
                        "tests": sum(int(c.get(k) or 0) for k in ("passed", "failed", "errors", "skipped")),
                        "mapped_to": mapped})
    absent: dict[str, list[dict[str, Any]]] = {}
    for n, x in links:
        if n not in seen:
            absent.setdefault(n, []).append(x)
    mapped_n = sum(1 for x in modules if x["mapped_to"])
    return {"available": True,
            "run": {"name": run.get("file") or run.get("name"), "ran_at": run.get("ran_at"),
                    "commit": run.get("commit"), "mode": run.get("mode")},
            "counts": {"modules": len(modules), "mapped": mapped_n, "unmapped": len(modules) - mapped_n,
                       "tests": sum(x["tests"] for x in modules),
                       "tests_mapped": sum(x["tests"] for x in modules if x["mapped_to"]),
                       "named_not_run": len(absent)},
            "modules": modules,
            "named_not_run": [{"module": n, "mapped_to": xs} for n, xs in sorted(absent.items())],
            "execution": ex}
