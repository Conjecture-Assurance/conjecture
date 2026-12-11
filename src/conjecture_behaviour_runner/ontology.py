"""Conjecture's ontology — its own vocabulary, held as data and checked against the code.

``knowledge/ontology.yaml`` names every concept of agentic engineering assurance with a definition,
typed relations to the others, and **boundaries**: the sentence that separates a concept from the
word it is most often confused with (a regression test is not a ratchet; a risk is not a failure
mode). People, coding agents and models all speak through it.

Code never reads a person's words to decide which concept they meant — that is the model's job,
done by reading these definitions. Code looks a concept up only by its exact key or label
(``define``), and lists them; a term it does not know returns the concept list to choose from.
"""
from __future__ import annotations

import functools
import re
from pathlib import Path
from typing import Any, Optional

from . import yaml_io

__all__ = ["ontology", "define", "concepts", "problems", "markdown", "STATUSES"]

_HERE = Path(__file__).resolve().parent
STATUSES = ("built", "declared", "proposed")


@functools.lru_cache(maxsize=1)
def ontology() -> dict[str, Any]:
    return yaml_io.safe_load((_HERE / "knowledge" / "ontology.yaml").read_text(encoding="utf-8")) or {}


def concepts(band: str = "") -> list[dict[str, Any]]:
    return [c for c in ontology().get("concepts") or [] if not band or c.get("band") == band]


def _norm(text: str) -> str:
    return " ".join(str(text).lower().replace("_", " ").replace("-", " ").split())


def define(term: str) -> dict[str, Any]:
    """One concept by its key or its label (``failure_mode`` / ``failure mode``), with the concepts
    it relates to and those whose boundaries name it. An unknown term is not guessed at: the answer
    lists every concept so the asker (a person or a model) chooses."""
    want = _norm(term)
    by = {_norm(c["key"]): c for c in concepts()}
    c = by.get(want)
    referred = [{"key": x["key"], "says": b["says"]} for x in concepts() for b in x.get("boundaries") or []
                if _norm(b["term"]) == want]
    if c is None:
        out: dict[str, Any] = {
            "ok": False, "error": f"no concept {term!r}",
            "concepts": [{"key": x["key"], "band": x["band"], "definition": x["definition"]} for x in concepts()],
            "hint": "choose the concept whose definition matches what is meant"}
        if want in {_norm(w) for w in ontology().get("everyday_words") or []}:
            out["everyday_word"] = True
            out["referred_to_by"] = referred  # what Conjecture calls the thing instead
        return out
    out = {k: v for k, v in c.items()}
    out["referred_to_by"] = referred
    types = ontology().get("relation_types") or {}
    out["relations"] = [{**r, "says": (types.get(r["type"]) or {}).get("says", r["type"])} for r in c.get("relations") or []]
    out["inbound"] = [{"from": x["key"], "type": r["type"], "says": (types.get(r["type"]) or {}).get("inverse", r["type"])}
                      for x in concepts() for r in x.get("relations") or [] if r["to"] == c["key"]]
    steps = [a["concept"] for a in ontology().get("argument") or []]
    if c["key"] in steps:
        out["in_argument"] = {"step": steps.index(c["key"]) + 1, "of": len(steps),
                              "asks": (ontology()["argument"][steps.index(c["key"])]).get("asks")}
    if c.get("domain"):
        out["values"] = ((ontology().get("domains") or {}).get(c["domain"]) or {}).get("values")
    return out


def problems(root: Optional[Path] = None) -> list[str]:
    """Everything that makes the vocabulary untrustworthy: unknown bands, statuses or relation
    targets, a built concept whose module or symbol is gone, a domain that disagrees with the code."""
    # Code reading code: the symbol must appear as a whole token, so a concept cannot stay "built" on
    # the strength of a longer name that happens to contain it.
    root = root or _HERE
    o = ontology()
    bands = {b["key"] for b in o.get("bands") or []}
    keys = [c["key"] for c in concepts()]
    out = [f"concept {k} is defined twice" for k in {k for k in keys if keys.count(k) > 1}]
    known = set(keys)
    types = o.get("relation_types") or {}
    words = set(o.get("everyday_words") or [])
    linked = {k for c in concepts() for r in c.get("relations") or [] for k in (c["key"], r.get("to"))}
    for c in concepts():
        k = c["key"]
        if k not in linked:
            out.append(f"{k}: related to no other concept")
        for bd in c.get("boundaries") or []:
            if bd.get("term") not in known | words:
                out.append(f"{k}: boundary names {bd.get('term')!r}, which is neither a concept nor a declared everyday word")
        if c.get("band") not in bands:
            out.append(f"{k}: unknown band {c.get('band')!r}")
        if c.get("status") not in STATUSES:
            out.append(f"{k}: status must be one of {', '.join(STATUSES)}")
        if not c.get("definition"):
            out.append(f"{k}: no definition")
        for r in c.get("relations") or []:
            if r.get("to") not in known:
                out.append(f"{k}: relation {r.get('type')} names an unknown concept {r.get('to')!r}")
            if r.get("type") not in types:
                out.append(f"{k}: relation type {r.get('type')!r} is not one of the declared relation types")
        if c.get("domain") and c["domain"] not in (o.get("domains") or {}):
            out.append(f"{k}: names an unknown value domain {c['domain']!r}")
        if c.get("status") == "built":
            f = root / str(c.get("where") or "")
            if not c.get("where") or not f.is_file():
                out.append(f"{k}: built, but {c.get('where')!r} is not a file in the package")
            elif c.get("symbol") and not re.search(r"(?<![\w-])" + re.escape(str(c["symbol"])) + r"(?![\w-])",
                                                    f.read_text(encoding="utf-8")):
                out.append(f"{k}: built, but {c['symbol']!r} no longer appears in {c['where']}")
        if c.get("status") == "proposed" and c.get("where"):
            out.append(f"{k}: proposed concepts name no location until they are built")
    from .registry import ENTRY_TYPES
    nameable = set(ENTRY_TYPES) | known
    for i, row in enumerate(o.get("knowledge_relations") or []):
        if row.get("type") not in types:
            out.append(f"knowledge_relations {i}: relation type {row.get('type')!r} is not one of the declared relation types")
        for side in ("from", "to"):
            for t in row.get(side) or []:
                if t not in nameable:
                    out.append(f"knowledge_relations {i}: {side} names {t!r}, which is neither an entry type nor a concept")
    steps = [a.get("concept") for a in o.get("argument") or []]
    edges = {frozenset((c["key"], r.get("to"))) for c in concepts() for r in c.get("relations") or []}
    for a, b in zip(steps, steps[1:]):
        if frozenset((a, b)) not in edges:
            out.append(f"argument: {a} → {b} is not joined by any relation")
    keys = {c["key"] for c in concepts()}
    for d in o.get("doctrine") or []:
        if d.get("concept") not in keys:
            out.append(f"doctrine: {d.get('concept')!r} is not a concept")
    for name, d in (o.get("domains") or {}).items():
        try:
            code = _code_values(str(d.get("source") or ""))
        except Exception as e:  # noqa: BLE001 — a source that no longer resolves is itself the finding
            out.append(f"domain {name}: source {d.get('source')!r} does not resolve ({type(e).__name__}: {e})")
            continue
        if code != [str(v) for v in d.get("values") or []]:
            out.append(f"domain {name}: the vocabulary says {d.get('values')}, the code says {code}")
    return out


def _code_values(source: str) -> list[str]:
    """The values a closed domain takes in the code, in the code's order (order is meaning: evidence
    statuses are listed by precedence). ``module.NAME`` or ``module.fn()``; a dict gives its keys, a
    list of records gives each record's ``key``."""
    import importlib
    mod, _, attr = source.partition(".")
    v: Any = getattr(importlib.import_module(f"conjecture_behaviour_runner.{mod}"), attr.removesuffix("()"))
    if attr.endswith("()"):
        v = v()
    if isinstance(v, (set, frozenset)):
        raise TypeError("an unordered set cannot state an order; use a tuple")
    items = list(v.keys()) if isinstance(v, dict) else list(v)
    return [str(i["key"] if isinstance(i, dict) else i) for i in items]


def markdown() -> str:
    """The vocabulary as a reference document (``conjecture ontology write`` → docs/ontology.md)."""
    o = ontology()
    types = o.get("relation_types") or {}
    label = lambda k: k.replace("_", " ")  # noqa: E731
    lines = ["# The Conjecture Ontology of Agentic System Assurance", "",
             "_Generated from `src/conjecture_behaviour_runner/knowledge/ontology.yaml` by "
             "`conjecture ontology write`. Edit the YAML, not this file._", "",
             "The semantic foundation of Conjecture: the concepts of agentic system assurance, how they relate, "
             "their value domains and rules, and the boundary that separates each "
             "from the word it is most often confused with. **built**: exists in Conjecture's code. **declared**: a "
             "project declares it in its own files. **proposed**: named by the design, not built yet.", "",
             "## The assurance argument", "",
             "Conjecture keeps this chain connected — why a check is necessary, which risk it addresses, what "
             "evidence it produces, and whether that evidence is sufficient.", ""]
    for n, a in enumerate(o.get("argument") or [], 1):
        lines.append(f"{n}. **{label(a['concept'])}** — {a['asks']}")
    lines.append("")
    if o.get("doctrine"):
        lines += ["### Around the argument: the kinds of doctrine", "",
                  "Two cuts decide most cases: is it about the system or about the engineering work, and is it "
                  "stated as what to hold to or as what goes wrong?", "",
                  "| Kind | About | Contributes | Tells it apart |", "|------|-------|-------------|----------------|"]
        lines += [f"| **{label(d['concept'])}** | {d.get('about', '')} | {d.get('says', '')} | {d.get('asks', '')} |"
                  for d in o["doctrine"]]
        lines.append("")
    for b in o.get("bands") or []:
        lines += [f"## {b['label']}", ""]
        for c in concepts(b["key"]):
            lines += [f"### {label(c['key'])} · _{c['status']}_", "", c["definition"], ""]
            if c.get("also_called"):
                lines += [f"Also called: {', '.join(c['also_called'])}.", ""]
            for r in c.get("relations") or []:
                lines.append(f"- {(types.get(r['type']) or {}).get('says', label(r['type']))} **{label(r['to'])}**")
            for bd in c.get("boundaries") or []:
                lines.append(f"- _Not {label(bd['term'])}:_ {bd['says']}")
            if c.get("domain"):
                vals = ((o.get("domains") or {}).get(c["domain"]) or {}).get("values") or []
                lines.append(f"- Values: {', '.join('`' + str(v) + '`' for v in vals)}")
            lines.append("")
    lines += ["## Relation types", ""]
    for k, t in types.items():
        lines.append(f"- **{t.get('says', label(k))}** (`{k}`) — {t.get('definition', '')}")
    rows = o.get("knowledge_relations") or []
    if rows:
        lines += ["", "## Relationships between kinds of knowledge", "",
                  "Which relation may join which kinds of entry. A relation an entry declares must match a row; "
                  "rows carried by a field say which.", "",
                  "| From | Reads as | To | Relation type | Carried by |", "|---|---|---|---|---|"]
        for r in rows:
            lines.append(f"| {', '.join(label(x) for x in r['from'])} | {r['reads_as']} | {', '.join(label(x) for x in r['to'])} "
                         f"| `{r['type']}` | {('`' + r['via'] + '`') if r.get('via') else 'relations'} |")
    words = o.get("everyday_words") or []
    if words:
        lines += ["", f"Everyday words this vocabulary does not adopt as concepts: {', '.join(words)}. "
                  "A boundary above says what Conjecture calls the thing instead."]
    return "\n".join(lines).rstrip() + "\n"
