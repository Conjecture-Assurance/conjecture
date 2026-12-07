"""The journey agent: writes, checks and reads journeys, mostly by code.

A journey is a scenario file whose steps cross the system's surfaces the way a person working a
case does (a chat turn, an API call, a screen) with what must hold after each step and a budget
for what the run may spend. A driver maps each step's ``maneuver`` onto the system: HTTP, a
browser, an in-process call.

What is code here, and what is the model's:

- **Code** states the step grammar, reads the journey settings, asks the declared driver which
  maneuvers it supports, checks a journey against both, and files a checked journey as a
  proposal. A person accepts or rejects it; nothing here writes a journey file or runs one.
- **Skills** carry the judgement: ``conjecture-author-journey`` turns a described business case
  into a journey; ``conjecture-read-journey-run`` reads a run and says what it established. A
  model follows them through these operations; whatever it writes is checked again here.

Settings come from the project file's ``journeys:`` block, then the environment:

    journeys:
      dir: scenarios/journeys            # CONJECTURE_JOURNEYS_DIR
      runs_dir: ~/.cache/…/journey-runs  # CONJECTURE_JOURNEY_RUNS_DIR
      driver: my_host.journey_driver     # module publishing journey_maneuvers()
      budget: {llm_calls: 20, seconds: 900}   # the default a journey states when it uses a model

A driver publishes ``journey_maneuvers() -> {name: {"description": str, "writes": bool,
"runs_in": "api" | "browser"}}``. One driver runs a file, so a file's maneuvers all run in one
place; a browser scenario is run from a journey's ``ui`` step.
Without one, maneuvers cannot be checked and the check says so rather than passing them.
"""
from __future__ import annotations

import importlib
import os
import re
from pathlib import Path
from typing import Any, Optional

# The step grammar: every field a step may carry, and what it is for.
STEP_FIELDS: dict[str, str] = {
    "id": "Unique within the journey, lower_snake_case: what this step does",
    "actor": "Who acts: user, agent, system or a named role",
    "control_point": "Where it acts: a surface (chat, api, canvas, console) or testid:<element>",
    "maneuver": "What it does: one of the driver's maneuvers",
    "entry_surface": "For a navigation: the path opened",
    "payload": "The maneuver's input (its fields are the driver's)",
    "wait": "How the step settles: {type, settle_condition, timeout_ms}",
    "capture": "Values kept for later steps: {NAME: dotted.path}; a later step reads ${NAME}",
    "nondeterminism": "For a step that crosses a model: type, allowed_outcomes, required_invariants",
    "evidence": "What the step records beyond its result",
    "known_finding": "A product defect this step is known to meet: recorded, and the journey goes on",
}
REQUIRED_STEP_FIELDS = ("id", "actor", "control_point", "maneuver")
JOURNEY_FIELDS: dict[str, str] = {
    "scenario_id": "The journey's stable id",
    "scenario_class": "What kind of journey (business_journey, canvas_…, console)",
    "goal_state": "The states the journey must reach",
    "initial_state": "What must be true before it starts (authenticated, …)",
    "execution_profiles": "Device, network and time limits it runs under",
    "steps": "The ordered steps",
    "terminal_states": "{expected: [...]}: the states that end it",
    "writes": "What a run writes into the system under test, in a sentence; 'nothing' when it only reads",
}
WAIT_TYPES = ("render_wait", "async_job_wait", "network_idle", "none")
# Invariants a step may require, by their leading form. Each is checked by the driver.
INVARIANT_FORMS: dict[str, str] = {
    "llm_calls_at_most:N": "The whole journey makes at most N model calls so far",
    "step_llm_calls_at_most:N": "This step makes at most N model calls",
    "json:<path>~<text>": "The response at <path> contains <text> (!~ for must not)",
    "text:testid:<id>~<text>": "The element shows <text>",
    "visible:testid:<id>": "The element is visible",
}
_ID = re.compile(r"^[a-z0-9][a-z0-9_.-]*$")
_VAR = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")
_BUDGET = re.compile(r"^(step_)?llm_calls_at_most:\d+$")
# A parenthetical that cites a record row or a date is where a description came from, not what
# the maneuver does: it is dropped before the description is shown to an author.
_TICKET = re.compile(r"\s*\([^)]*\b(?:[A-Z]{1,3}-\d+|\d{2}-\d{2})\b[^)]*\)")
# A sentence that quotes someone on a date ("<Name> 10-25: ...") is a record of a decision.
_ATTRIBUTED = re.compile(r"\b[A-Z][a-z]+ \d{2}-\d{2}\b")
# A bare record row leading a clause ("XY-12: ...").
_ROW = re.compile(r"\b[A-Z]{1,3}-\d+\b:?\s*")


def _clean(text: str) -> str:
    """A maneuver's description as an author needs it: what it does, without where it came from."""
    text = _TICKET.sub("", text)
    sentences = re.split(r"(?<=[.!?])\s+", text)
    kept = [_ROW.sub("", x) for x in sentences if not _ATTRIBUTED.search(x)]
    return re.sub(r"\s{2,}", " ", " ".join(x for x in kept if x.strip())).strip()


def _project_block() -> tuple[dict[str, Any], Optional[Path]]:
    from .registry import _yaml, find_project_file, project_root
    f = find_project_file()
    if f is None:
        return {}, None
    try:
        doc = _yaml().safe_load(f.read_text(encoding="utf-8")) or {}
    except Exception:  # noqa: BLE001 -- an unreadable project file is reported on its own page
        return {}, project_root(f)
    block = doc.get("journeys") if isinstance(doc, dict) else None
    return (block if isinstance(block, dict) else {}), project_root(f)


def settings() -> dict[str, Any]:
    """The journey settings, each with where its value came from."""
    block, root = _project_block()

    def pick(key: str, env: str, default: Any = None) -> dict[str, Any]:
        if block.get(key) not in (None, ""):
            v = block[key]
            if key in ("dir", "runs_dir") and root is not None:
                v = str((root / str(v)).expanduser()) if not str(v).startswith(("/", "~")) else str(Path(str(v)).expanduser())
            return {"value": v, "source": "project file", "from": f"conjecture.yaml (journeys.{key})"}
        if env and (os.getenv(env) or "").strip():
            return {"value": os.environ[env].strip(), "source": "environment", "from": env}
        return {"value": default, "source": "default", "from": env or "none"}

    budget = block.get("budget") if isinstance(block.get("budget"), dict) else {}
    return {
        "dir": pick("dir", "CONJECTURE_JOURNEYS_DIR"),
        "runs_dir": pick("runs_dir", "CONJECTURE_JOURNEY_RUNS_DIR", "~/.cache/conjecture/journey-runs"),
        "driver": pick("driver", "CONJECTURE_JOURNEY_DRIVER"),
        "budget": {"llm_calls": budget.get("llm_calls", 20), "seconds": budget.get("seconds", 900),
                   "source": "project file" if budget else "default"},
    }


def maneuvers() -> dict[str, Any]:
    """The maneuvers the declared driver supports, as it publishes them."""
    drv = settings()["driver"]["value"]
    if not drv:
        return {"ok": False, "driver": None, "maneuvers": {},
                "reason": "No journey driver is declared (journeys.driver), so maneuvers cannot be checked."}
    mod_name, _, attr = str(drv).partition(":")
    try:
        from .host_adapter import host_root
        root = host_root()
        if root is not None and str(root) not in __import__("sys").path:
            __import__("sys").path.insert(0, str(root))
        fn = getattr(importlib.import_module(mod_name), attr or "journey_maneuvers", None)
    except Exception as e:  # noqa: BLE001 -- the reason is shown; a broken driver is not a pass
        return {"ok": False, "driver": drv, "maneuvers": {}, "reason": f"The driver {mod_name} could not be loaded ({e.__class__.__name__})."}
    if not callable(fn):
        return {"ok": False, "driver": drv, "maneuvers": {},
                "reason": f"The driver {mod_name} does not publish journey_maneuvers()."}
    out: dict[str, Any] = {}
    for name, meta in (fn() or {}).items():
        meta = meta if isinstance(meta, dict) else {"description": str(meta)}
        desc = _clean(str(meta.get("description") or ""))
        out[str(name)] = {"description": desc, "writes": bool(meta.get("writes", True)),
                          "runs_in": str(meta.get("runs_in") or "")}
    return {"ok": True, "driver": drv, "maneuvers": dict(sorted(out.items()))}


def contract() -> dict[str, Any]:
    """Everything an author needs before writing a journey: the grammar, the driver's maneuvers,
    the settings and the rules a journey is checked against."""
    return {"journey_fields": JOURNEY_FIELDS, "step_fields": STEP_FIELDS, "required_step_fields": list(REQUIRED_STEP_FIELDS),
            "wait_types": list(WAIT_TYPES), "invariant_forms": INVARIANT_FORMS,
            "settings": settings(), "driver": maneuvers(),
            "rules": [
                "Every step has id, actor, control_point and maneuver; ids are unique and lower_snake_case.",
                "A maneuver is one the driver publishes.",
                "A ${NAME} is captured by an earlier step, set by a maneuver, or listed under variables (the runner supplies it).",
                "A journey that crosses a model states its budget: llm_calls_at_most:N on a step's required_invariants.",
                "A journey says what it writes into the system under test (writes:), or 'nothing'.",
                "A journey that writes runs on a copy of the person's data, never on the original.",
            ]}


def validate(text: str) -> dict[str, Any]:
    """Check a journey's text against the grammar and the driver. Problems block it; warnings
    do not."""
    from .registry import _yaml
    try:
        doc = _yaml().safe_load(text)
    except Exception as e:  # noqa: BLE001 -- every YAML error is reported, with its position
        mark = getattr(e, "problem_mark", None)
        where = f" at line {mark.line + 1}" if mark is not None else ""
        return {"ok": False, "problems": [f"Not valid YAML{where}: {getattr(e, 'problem', None) or e}"], "warnings": []}
    problems: list[str] = []
    warnings: list[str] = []
    if not isinstance(doc, dict):
        return {"ok": False, "problems": ["A journey is a mapping with scenario_id and steps."], "warnings": []}
    for k in doc:
        if k not in JOURNEY_FIELDS and k != "variables":
            warnings.append(f"{k}: not a journey field (the driver may ignore it)")
    if not str(doc.get("scenario_id") or "").strip():
        problems.append("scenario_id: missing")
    steps = doc.get("steps")
    if not isinstance(steps, list) or not steps:
        problems.append("steps: a journey needs at least one step")
        steps = []
    drv = maneuvers()
    known = set(drv["maneuvers"]) if drv["ok"] else None
    used_in: set[str] = set()
    if known is None:
        warnings.append(drv["reason"])
    declared_vars = set(doc.get("variables") or []) if isinstance(doc.get("variables"), list) else set()
    captured: set[str] = set()
    seen: set[str] = set()
    budget = False
    uses_model = False
    writes = []
    unresolved: set[str] = set()
    for i, s in enumerate(steps):
        label = f"step {i + 1}"
        if not isinstance(s, dict):
            problems.append(f"{label}: must be a mapping")
            continue
        sid = str(s.get("id") or "")
        label = f"step {sid or i + 1}"
        for f in REQUIRED_STEP_FIELDS:
            if not s.get(f):
                problems.append(f"{label}: {f} is missing")
        if sid and not _ID.match(sid):
            problems.append(f"{label}: id must be lower case letters, digits, _ . or -")
        if sid in seen:
            problems.append(f"{label}: id is used twice")
        seen.add(sid)
        for k in s:
            if k not in STEP_FIELDS:
                warnings.append(f"{label}: {k} is not a step field")
        m = str(s.get("maneuver") or "")
        if known is not None and m and m not in known:
            problems.append(f"{label}: maneuver {m!r} is not one the driver publishes")
        elif known is not None and m:
            if drv["maneuvers"][m]["writes"]:
                writes.append(m)
            if drv["maneuvers"][m]["runs_in"]:
                used_in.add(drv["maneuvers"][m]["runs_in"])
        wait = s.get("wait")
        if isinstance(wait, dict) and wait.get("type") and wait["type"] not in WAIT_TYPES:
            warnings.append(f"{label}: wait type {wait['type']!r} is not one of {', '.join(WAIT_TYPES)}")
        nd = s.get("nondeterminism") if isinstance(s.get("nondeterminism"), dict) else {}
        if m == "chat" or nd.get("type") == "llm":
            uses_model = True
        for inv in nd.get("required_invariants") or []:
            if _BUDGET.match(str(inv)):
                budget = True
        for name in sorted(set(_VAR.findall(_yaml().safe_dump(s)))):
            if name not in captured and name not in declared_vars:
                unresolved.add(name)
        cap = s.get("capture")
        if isinstance(cap, dict):
            captured.update(str(k) for k in cap)
    if len(used_in) > 1:
        problems.append("The journey mixes api and browser maneuvers; one driver runs a file. Put the browser "
                        "steps in their own scenario and run it from a ui step.")
    runs_in = next(iter(used_in)) if len(used_in) == 1 else ""
    if unresolved:
        warnings.append("Not captured by an earlier step, so the runner must supply them (its vars file, or a "
                        "maneuver that sets them): " + ", ".join("${" + n + "}" for n in sorted(unresolved))
                        + ". List them under variables to say so.")
    if uses_model and not budget:
        problems.append("The journey crosses a model and states no budget: add llm_calls_at_most:N to a step's required_invariants.")
    if not str(doc.get("writes") or "").strip():
        warnings.append("writes: not stated. Say what a run writes into the system under test, or 'nothing'.")
    return {"ok": not problems, "problems": problems, "warnings": warnings,
            "summary": {"scenario_id": doc.get("scenario_id"), "steps": len(steps), "crosses_a_model": uses_model,
                        "budget_stated": budget, "writing_maneuvers": sorted(set(writes)), "runs_in": runs_in or "unstated",
                        "maneuvers_checked": known is not None}}


def propose(path: str, content: str, rationale: str = "", author: str = "agent",
            project: Optional[str] = None) -> dict[str, Any]:
    """File a checked journey as a proposal. Refused, with every reason, if it does not check."""
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./-]*\.ya?ml", path or "") or ".." in path:
        return {"ok": False, "error": "path must be a relative .yaml path inside the journeys folder, such as my_case/first_journey.yaml"}
    v = validate(content)
    if not v["ok"]:
        return {"ok": False, "error": "The journey does not check; nothing was filed.", **v}
    from .agent_api import op_propose
    out = op_propose("journey", {"path": path, "content": content, "check": v}, rationale=rationale,
                     evidence=[], author=author, project=project, _checked=True)
    return {**out, "warnings": v["warnings"]}
