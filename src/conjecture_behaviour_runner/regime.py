"""A system's own test regime, in Conjecture's terms.

A system under assurance arrives with its own tests. Conjecture sees the ones a project has bound
to a check, a failure mode or a rule; this module shows all of them: every test module the latest
recorded run ran, its outcome, and what each is mapped to, if anything. A module mapped to nothing
is either a test about something the ontology does not name yet or a test that is not about
assurance; both are worth knowing, and an agent may propose a mapping for it. Mappings named in
the project that the run did not contain are listed too: they bind a test the evidence does not
hold.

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


def _links(proj: Any) -> list[tuple[str, dict[str, Any]]]:
    """(module name, what it is mapped to) for every test the project names."""
    out: list[tuple[str, dict[str, Any]]] = []
    for c in getattr(proj, "checks", None) or []:
        if c.get("kind") == "test":
            for t in c.get("test") or []:
                out.append((_name(str(t)), {"kind": "check", "id": c.get("id"), "name": c.get("name") or c.get("id"),
                                            "lens": c.get("lens"), "ref": str(t)}))
    for kind, entries, field in (("failure_mode", getattr(proj, "modes", None) or [], "verified_by"),
                                 ("rule", getattr(proj, "rules", None) or [], "enforced_by")):
        for e in entries:
            for ref in e.get(field) or []:
                if isinstance(ref, str) and _is_test_ref(ref):
                    key = e.get("key") or e.get("id")
                    out.append((_name(ref), {"kind": kind, "id": key, "name": e.get("name") or e.get("principle") or key,
                                             "ref": ref}))
    return out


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
    if not run:
        return {"available": False, "home": home, "reason": "no complete full run is recorded",
                "named": len({n for n, _ in links})}
    outcomes = run.get("outcomes")
    if not isinstance(outcomes, dict):
        return {"available": False, "home": home, "reason": f"the latest full run ({run.get('file') or run.get('name') or 'unnamed'}) "
                                              "records failures only, not every outcome; the next full run that records "
                                              "every outcome will show here", "named": len({n for n, _ in links})}
    modules, seen = [], set()
    for m in sorted(outcomes):
        c = outcomes[m] or {}
        mapped = [x for n, x in links if _matches(m, n)]
        seen.update(n for n, _ in links if _matches(m, n))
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
            "named_not_run": [{"module": n, "mapped_to": xs} for n, xs in sorted(absent.items())]}
