"""Symptoms: naming the failure modes a recorded trajectory met, by code.

A person reading a broken conversation can usually say which failure mode it met: "the decision
filled the slot, and the tool was called without it". Until now that classification was done by hand,
because a failure mode stated its law and its symptom only as prose, and nothing could be matched
against a recorded turn.

A failure mode may now state its symptom as a **symptom condition** (``symptom_condition`` on its
registry entry): a condition on the observations of recorded turns, in a small closed language,
evaluated by code. The observations are the ones a driver already reads back
(:class:`~conjecture_behaviour_runner.protocol.TurnObservation`): owner, active kind, pins, context,
outcome, and whatever the host projects into ``extras`` (the decided act and slots, the tool calls and
their arguments, the size of what the model was shown, whether the reply asks for a value). Host
vocabulary stays in the host's registry and its projection; this module knows none of it.

Rules:

* **Code reads fields, never prose.** No operator reads the wording of a reply. A fact such as "the
  reply asks for a value" is projected by the host from a typed source (a card, a decided act), not
  inferred here from text.
* **Closed language, fail closed.** An unknown operator or a malformed condition is a problem reported
  against the mode; the mode is then not assessed, and never counted as met or as clean.
* **Not knowing is said.** A mode with no symptom condition is listed as not assessable, so a clean
  result never claims more than was checked.
* **No model call.** Matching reads a recorded trajectory. A replay builds one from a stored
  conversation through a host's :class:`TrajectorySource`, which reads records; nothing here calls a
  model or the system under test.

The language (``path`` is dotted over one turn; a ``*`` segment fans out over a list)::

    {all: [c, ...]}            every condition holds
    {any: [c, ...]}            at least one holds
    {not: c}                   c does not hold
    {present: path}            the value is there and not empty
    {absent: path}             missing, null, "", [] or {}
    {equals: [path, value]}    some value at path equals value
    {at_least: [path, n]}      some numeric value at path is >= n
    {keys_missing: [a, b]}     a mapping at path a has keys that no mapping at path b has
    {not_in: [a, b]}           a value at path a is none of the values at path b (a list at b is
                               read as its items)
    {previous: c}              c holds on the turn before (false on the first turn)

A turn's fields: ``index`` (0-based), ``owner``, ``kind``, ``pins``, ``context``, ``outcome`` and
``extras``.
"""
from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

OPERATORS = ("all", "any", "not", "present", "absent", "equals", "at_least", "keys_missing", "not_in", "previous")
TURN_FIELDS = ("index", "owner", "kind", "pins", "context", "outcome", "extras")
_ALIASES = {"exclusive_owner": "owner", "active_kind": "kind", "observed_outcome": "outcome"}
_MISSING = object()


@runtime_checkable
class TrajectorySource(Protocol):
    """A host's reader of stored conversations: the recorded turns of one conversation, as
    observations, built from what the host already stored (its decision record, tool calls, ledger),
    with no model call and no call to the running system."""

    def turns(self, conversation: str) -> Iterable[Any]:
        ...


# ── turns ────────────────────────────────────────────────────────────────────────────────────────

def as_turn(obs: Any, index: int) -> dict[str, Any]:
    """One recorded turn as the plain mapping conditions read: a TurnObservation or a mapping with
    the same fields (the protocol's names are accepted too). Pure."""
    raw: Mapping[str, Any]
    if is_dataclass(obs) and not isinstance(obs, type):
        raw = asdict(obs)
    elif isinstance(obs, Mapping):
        raw = obs
    else:
        raise TypeError(f"turn {index} is not an observation or a mapping")
    given = raw.get("index")
    turn: dict[str, Any] = {"index": given if isinstance(given, int) and not isinstance(given, bool) else index,
                            "pins": {}, "context": {}, "extras": {}}
    for k, v in raw.items():
        key = _ALIASES.get(str(k), str(k))
        if key in TURN_FIELDS and key != "index":
            turn[key] = v if v is not None or key not in ("pins", "context", "extras") else {}
    return turn


def load_trajectory(path: Path) -> list[dict[str, Any]]:
    """A recorded trajectory from a file: a JSON list of turns, an object with ``turns``, or JSON
    lines (one turn per line)."""
    text = Path(path).read_text(encoding="utf-8")
    try:
        doc = json.loads(text)
    except ValueError:
        doc = [json.loads(line) for line in text.splitlines() if line.strip()]
    if isinstance(doc, Mapping):
        doc = doc.get("turns") or []
    if not isinstance(doc, list):
        raise ValueError("a trajectory is a list of turns")
    return [as_turn(t, i) for i, t in enumerate(doc)]


# ── the language ─────────────────────────────────────────────────────────────────────────────────

def problems(cond: Any, where: str = "condition") -> list[str]:
    """What is wrong with a condition, or [] when it is well formed. Pure."""
    if not isinstance(cond, Mapping) or len(cond) != 1:
        return [f"{where}: a condition is a mapping with exactly one operator"]
    (op, arg), = cond.items()
    if op not in OPERATORS:
        return [f"{where}: unknown operator {op!r} (known: {', '.join(OPERATORS)})"]
    if op in ("all", "any"):
        if not isinstance(arg, list) or not arg:
            return [f"{where}.{op}: a non-empty list of conditions"]
        return [p for i, c in enumerate(arg) for p in problems(c, f"{where}.{op}[{i}]")]
    if op in ("not", "previous"):
        return problems(arg, f"{where}.{op}")
    if op in ("present", "absent"):
        return [] if _is_path(arg) else [f"{where}.{op}: a dotted path"]
    if op == "equals":
        return [] if isinstance(arg, list) and len(arg) == 2 and _is_path(arg[0]) else [f"{where}.equals: [path, value]"]
    if op == "at_least":
        ok = isinstance(arg, list) and len(arg) == 2 and _is_path(arg[0]) and _is_number(arg[1])
        return [] if ok else [f"{where}.at_least: [path, number]"]
    ok = isinstance(arg, list) and len(arg) == 2 and all(_is_path(a) for a in arg)
    return [] if ok else [f"{where}.{op}: [path, path]"]


def _is_path(p: Any) -> bool:
    if not isinstance(p, str) or not p.strip():
        return False
    return p.split(".")[0] in TURN_FIELDS


def _is_number(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def values(turn: Mapping[str, Any], path: str) -> list[Any]:
    """Every value at ``path`` in one turn; ``*`` fans out over a list. A missing step yields
    nothing. Pure."""
    cur: list[Any] = [turn]
    for seg in path.split("."):
        nxt: list[Any] = []
        for v in cur:
            if seg == "*":
                if isinstance(v, list):
                    nxt.extend(v)
            elif isinstance(v, Mapping) and seg in v:
                nxt.append(v[seg])
            elif isinstance(v, list) and seg.isdigit() and int(seg) < len(v):
                nxt.append(v[int(seg)])
        cur = nxt
    return cur


def _empty(v: Any) -> bool:
    return v is None or v == "" or (isinstance(v, (list, dict, tuple, set)) and not v)


def holds(cond: Mapping[str, Any], turns: list[Mapping[str, Any]], i: int) -> tuple[bool, list[dict[str, Any]]]:
    """Whether a well-formed condition holds on turn ``i`` of a trajectory, and the fields that show
    it (path and value). Pure; call :func:`problems` first."""
    (op, arg), = cond.items()
    turn = turns[i]
    if op == "all":
        cites: list[dict[str, Any]] = []
        for c in arg:
            ok, cs = holds(c, turns, i)
            if not ok:
                return False, []
            cites.extend(cs)
        return True, cites
    if op == "any":
        for c in arg:
            ok, cs = holds(c, turns, i)
            if ok:
                return True, cs
        return False, []
    if op == "not":
        ok, _ = holds(arg, turns, i)
        return (not ok), []
    if op == "previous":
        if i == 0:
            return False, []
        ok, cs = holds(arg, turns, i - 1)
        return ok, [{**c, "turn": i - 1} for c in cs]
    if op == "present":
        found = [v for v in values(turn, arg) if not _empty(v)]
        return (bool(found), [{"path": arg, "value": found[0]}] if found else [])
    if op == "absent":
        found = [v for v in values(turn, arg) if not _empty(v)]
        return (not found), ([{"path": arg, "value": None}] if not found else [])
    if op == "equals":
        path, want = arg
        ok = any(v == want for v in values(turn, path))
        return ok, ([{"path": path, "value": want}] if ok else [])
    if op == "at_least":
        path, n = arg
        hit = next((v for v in values(turn, path) if _is_number(v) and v >= n), _MISSING)
        return (hit is not _MISSING), ([{"path": path, "value": hit}] if hit is not _MISSING else [])
    a, b = arg
    if op == "not_in":
        allowed: list[Any] = []
        for v in values(turn, b):
            allowed.extend(v if isinstance(v, list) else [v])
        outside = [v for v in values(turn, a) if not _empty(v) and v not in allowed]
        return bool(outside), ([{"path": a, "value": outside, "not_in": b}] if outside else [])
    have: set[str] = set()
    for m in values(turn, b):
        if isinstance(m, Mapping):
            have.update(str(k) for k in m)
    missing = sorted({str(k) for m in values(turn, a) if isinstance(m, Mapping) for k in m} - have)
    return bool(missing), ([{"path": a, "value": missing, "not_in": b}] if missing else [])


# ── matching ─────────────────────────────────────────────────────────────────────────────────────

def condition_of(mode: Mapping[str, Any]) -> Any:
    """A mode's symptom condition, from its registry entry (kept in the mode's metadata)."""
    return (mode.get("metadata") or {}).get("symptom_condition") or mode.get("symptom_condition")


def match(turns: Iterable[Any], modes: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """The failure modes a recorded trajectory met: for each mode with a symptom condition, every turn
    on which it holds, citing the fields that show it. Modes with no condition are listed as not
    assessable; a malformed condition is a problem and its mode is not assessed. Pure."""
    traj = [as_turn(t, i) for i, t in enumerate(turns)]
    met: list[dict[str, Any]] = []
    assessed: list[str] = []
    not_assessable: list[str] = []
    bad: list[str] = []
    for m in modes:
        key = str(m.get("key") or m.get("id") or "")
        cond = condition_of(m)
        if cond is None:
            not_assessable.append(key)
            continue
        errs = problems(cond, f"{key}.symptom_condition")
        if errs:
            bad.extend(errs)
            continue
        assessed.append(key)
        for i in range(len(traj)):
            ok, cites = holds(cond, traj, i)
            if ok:
                met.append({"mode": key, "name": m.get("name"), "turn": traj[i]["index"],
                            "cites": [{"turn": traj[i]["index"], **c} if "turn" not in c else c for c in cites]})
    return {"turns": len(traj), "met": met, "assessed": sorted(assessed),
            "not_assessable": sorted(not_assessable), "problems": bad}


def replay(source: TrajectorySource, conversation: str, modes: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Read one stored conversation through the host's source and name the modes it met."""
    turns = [as_turn(t, i) for i, t in enumerate(source.turns(conversation))]
    return {"conversation": conversation, **match(turns, modes)}


__all__ = ["OPERATORS", "TURN_FIELDS", "TrajectorySource", "as_turn", "condition_of", "holds", "load_trajectory",
           "match", "problems", "replay", "values"]
