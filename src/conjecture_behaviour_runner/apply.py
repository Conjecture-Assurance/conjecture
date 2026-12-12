"""Apply an ACCEPTED proposal to the project's files — the step after a person's decision.

Git owns the declarative knowledge, so an accepted proposal becomes an edit to a file in the
repository, reviewed as a diff like any other change. The edit is textual and narrow (comments and
layout survive), and the project is re-validated afterwards: if the edit introduces a problem the
project did not have, the file is restored and the apply is refused.

Applied automatically: ``guards`` (a rule's guards list), ``rule`` (a new constitution rule),
``verified_by`` (a rule's enforced_by, or a failure mode's verified_by) and ``failure_mode`` (a new
entry in the project's own registry), ``skill`` (a SKILL.md in the project's skills folder) and
``alignment`` (a rule's relation to a foundation obligation, or a no_counterpart finding). ``project_file`` replaces the project file and, in the same
act, is accepted as the project's next baseline version by the person who accepted the proposal.
``host`` and ``release_criteria`` are shown,
never written: they change what the project IS, or the standard its own changes are judged against,
and a person edits them by hand.
"""
from __future__ import annotations

import difflib
import json
import re
from pathlib import Path
from typing import Any, Optional

__all__ = ["apply_proposal"]

_ID = re.compile(r"^[a-z][a-z0-9_]*$")


def _flow(items: list[str]) -> str:
    return "[" + ", ".join(items) + "]"


def _item(lines: list[str], key: str) -> Optional[tuple[int, int, str]]:
    """The YAML list item ``- id: <key>`` (at any indent): its line range and the indent of its
    fields. It ends at the next non-blank line indented no deeper than its dash."""
    pat = re.compile(r"^(\s*)- id: " + re.escape(key) + r"\s*$")
    for i, ln in enumerate(lines):
        m = pat.match(ln)
        if m:
            dash = len(m.group(1))
            j = i + 1
            while j < len(lines) and not (lines[j].strip() and len(lines[j]) - len(lines[j].lstrip()) <= dash):
                j += 1
            return i, j, " " * (dash + 2)
    return None


def _item_indent(text: str) -> str:
    """The indent of the file's existing ``- id:`` items, so a new one sits among them."""
    m = re.search(r"^(\s*)- id: ", text, re.M)
    return m.group(1) if m else ""


def _append_item(text: str, key: str, fields: list[tuple[str, Any]], list_key: str = "") -> str:
    """Add a ``- id:`` item. With no item yet, it goes under ``list_key``: an empty ``rules: []``
    (or a bare ``rules:``) becomes the block the item opens, and a file without the key gains it."""
    ind = _item_indent(text)
    if list_key and not re.search(r"^\s*- id: ", text, re.M):
        ind = "  "
        empty = re.compile(r"^" + re.escape(list_key) + r":[ \t]*(\[\s*\])?[ \t]*$", re.M)
        text = empty.sub(f"{list_key}:", text, count=1) if empty.search(text) else text.rstrip("\n") + f"\n{list_key}:"
    block = [f"{ind}- id: {key}"] + [f"{ind}  {k}: {_yaml_scalar(v)}" for k, v in fields if v not in (None, "", [])]
    return text.rstrip("\n") + "\n" + "\n".join(block) + "\n"


def _add_to_item(f: Path, key: str, field_for, items: list[str]) -> tuple[Path, Optional[str], Optional[str]]:
    lines = f.read_text(encoding="utf-8").split("\n")
    it = _item(lines, key)
    if it is None:
        return f, None, f"cannot find {key!r} in {f.name}"
    i, j, ind = it
    field = field_for(lines[i:j], ind) if callable(field_for) else field_for
    why = _merge_list_field(lines, (i, j), field, items, ind)
    return f, (None if why else "\n".join(lines)), why


def _merge_list_field(lines: list[str], rng: tuple[int, int], field: str, items: list[str],
                      field_indent: str) -> Optional[str]:
    """Add ``items`` to ``field`` inside a block: merge a flow list, append to a block list (one
    ``- item`` per line, an anchor on it kept, so an alias of it reads the same list), or insert the
    field at the end of the block. A list of anything but plain items is left for a person."""
    i, j = rng
    for k in range(i, j):
        m = re.match(r"^(\s*)" + re.escape(field) + r":\s*(.*)$", lines[k])
        if m and m.group(1) == field_indent:
            val = m.group(2).strip()
            if not val or re.fullmatch(r"&\S+", val):
                return _append_block_items(lines, k, j, field, items, field_indent)
            if not (val.startswith("[") and val.endswith("]")):
                return f"{field} is not a list here; edit it by hand"
            have = [x.strip() for x in val[1:-1].split(",") if x.strip()]
            lines[k] = f"{field_indent}{field}: {_flow(have + [x for x in items if x not in have])}"
            return None
    end = j
    while end > i + 1 and not lines[end - 1].strip():
        end -= 1
    lines.insert(end, f"{field_indent}{field}: {_flow(items)}")
    return None


def _append_block_items(lines: list[str], k: int, j: int, field: str, items: list[str],
                        field_indent: str) -> Optional[str]:
    """``field:`` at line ``k`` opens a block list: append the new items after its last one, at its
    items' indent. Refused (a reason) when an item is not a plain scalar, or the list is empty."""
    have, last, ind = [], None, None
    n = k + 1
    while n < j:
        ln = lines[n]
        if not ln.strip():
            n += 1
            continue
        m = re.match(r"^(\s*)- (.*)$", ln)
        lead = len(ln) - len(ln.lstrip())
        if m and lead >= len(field_indent) and (ind is None or m.group(1) == ind):
            v = m.group(2).strip()
            if re.match(r"^[\[{]|^[^\s'\"]+:\s", v) or v.endswith(":"):
                return f"{field} holds more than plain items here; edit it by hand"
            ind, last = m.group(1), n
            have.append(v.strip("'\""))
            n += 1
            continue
        if lead > len(field_indent) and last is not None:
            return f"{field} holds more than plain items here; edit it by hand"
        break
    if last is None:
        return f"{field} is an empty block here; edit it by hand"
    new = [x for x in items if x not in have]
    lines[last + 1:last + 1] = [f"{ind}- {_yaml_scalar(x)}" for x in new]
    return None


def _constitution(proj) -> Optional[Path]:
    c = next((c for c in proj.context if c["kind"] == "constitution" and c["exists"]), None)
    return proj.root / c["ref"] if c else None


def _registry_file(proj) -> Optional[Path]:
    src = next((s for s in proj.sources if s["kind"] == "registry"), None)
    return proj.root / src["ref"] if src else None


def _yaml_scalar(v: Any) -> str:
    if isinstance(v, list):
        if v and all(isinstance(x, dict) for x in v):  # a rule's relations: [{type: .., to: ..}]
            return "[" + ", ".join(_flow_map(x) for x in v) + "]"
        return _flow([str(x) for x in v])
    s = " ".join(str(v).split())
    return json.dumps(s) if re.search(r"[:#\[\]{},&*!|>'\"%@`]", s) or not s else s


def _flow_map(d: dict[str, Any]) -> str:
    return "{" + ", ".join(f"{k}: {_yaml_scalar(v)}" for k, v in d.items()) + "}"


def _alignment_edit(proj, pl: dict[str, Any], pid: str) -> tuple[Optional[Path], Optional[str], Optional[str]]:
    """An accepted alignment: the rule's relation, written as accepted by this proposal (a draft of the
    same relation becomes it), or a no_counterpart finding in the constitution's alignment list. Who
    decided and when stay in the proposal's own record."""
    import yaml
    f = _constitution(proj)
    if f is None:
        return f, None, "the project declares no constitution: add one under engineering_context (kind: constitution) in conjecture.yaml, then apply this"
    from conjecture_behaviour_runner import alignment
    _, problems = alignment.validate(proj, pl)
    if problems:
        return f, None, "; ".join(problems)
    text = f.read_text(encoding="utf-8")
    lines = text.split("\n")
    if pl.get("relation") == alignment.NO_COUNTERPART:
        item = _flow_map({"to": pl["target"], "finding": alignment.NO_COUNTERPART, "proposal": pid})
        for k, ln in enumerate(lines):
            m = re.match(r"^alignment:\s*(\[\s*\])?\s*$", ln)
            if m:
                j = k + 1
                while j < len(lines) and (not lines[j].strip() or lines[j].startswith((" ", "\t"))):
                    j += 1
                while j > k + 1 and not lines[j - 1].strip():
                    j -= 1
                lines[k] = "alignment:"
                lines.insert(j, "  - " + item)
                return f, "\n".join(lines), None
            if ln.startswith("alignment:"):
                return f, None, "the constitution's alignment list is not a block list; edit it by hand"
        return f, text.rstrip("\n") + "\n\n# Obligations assessed and found to have no project rule: they apply directly.\nalignment:\n  - " + item + "\n", None
    it = _item(lines, str(pl["rule"]))
    if it is None:
        return f, None, f"cannot find {pl['rule']!r} in {f.name}"
    i, j, ind = it
    rel = {"type": pl["relation"], "to": pl["target"], "status": "accepted", "proposal": pid, **({"extent": "partial"} if pl.get("extent") else {})}
    for k in range(i, j):
        m = re.match(r"^(\s*)relations:\s*(.*)$", lines[k])
        if not (m and m.group(1) == ind):
            continue
        val = m.group(2).strip()
        if not val:
            return f, None, "relations is a block list here; edit it by hand"
        try:
            have = yaml.safe_load(val)
        except yaml.YAMLError:
            return f, None, "relations cannot be read here; edit it by hand"
        if not isinstance(have, list):
            return f, None, "relations is not a list here; edit it by hand"
        have = [x for x in have if not (isinstance(x, dict) and x.get("type") == rel["type"] and str(x.get("to")) == rel["to"])]
        lines[k] = f"{ind}relations: [" + ", ".join(_flow_map(x) if isinstance(x, dict) else str(x) for x in [*have, rel]) + "]"
        return f, "\n".join(lines), None
    end = j
    while end > i + 1 and not lines[end - 1].strip():
        end -= 1
    lines.insert(end, f"{ind}relations: [{_flow_map(rel)}]")
    return f, "\n".join(lines), None


def classification_target(proj, pl: dict[str, Any]) -> tuple[Optional[Path], list[str]]:
    """The one file a classification proposal changes, and why it cannot be filed. Its entries are the
    project's own rules, or entries of one of its own registry files; each domain is one the project
    knows, or cross_domain."""
    from conjecture_behaviour_runner.registry import CROSS_DOMAIN
    items = pl.get("entries") if isinstance(pl, dict) else None
    if not isinstance(items, list) or not items:
        return None, ["entries must list the entries classified: {id, primary_domain, related_domains, reason}"]
    known = {c["key"] for c in proj.categories if c["kind"] == "domain"}
    rules = {r["key"] for r in proj.rules}
    local = {m["key"]: m for m in [*proj.modes, *proj.knowledge] if m.get("provenance") == "local"}
    files, problems = set(), []
    for e in items:
        k = str((e or {}).get("id") or "")
        if k in rules:
            files.add(_constitution(proj))
        elif k in local:
            files.add(proj.root / local[k]["source"])
        else:
            problems.append(f"{k or '(no id)'} is not a rule or an entry of the project's own registries")
        for d in [e.get("primary_domain"), *(e.get("related_domains") or [])]:
            if d not in known and d != CROSS_DOMAIN:
                problems.append(f"{k}: {d!r} is not one of the project's domains ({', '.join(sorted(known))}) or cross_domain")
        if not str(e.get("reason") or "").strip():
            problems.append(f"{k}: say why it belongs there (reason)")
    if len(files) > 1:
        problems.append("one classification proposal changes one file: file one per file, in one change set")
    return (next(iter(files)) if len(files) == 1 else None), problems


def _classification_edit(proj, pl: dict[str, Any], pid: str) -> tuple[Optional[Path], Optional[str], Optional[str]]:
    """Each entry's primary domain and related domains, set in place, with a placement record that
    cites the Review decision (proposal), as an accepted relation does."""
    f, problems = classification_target(proj, pl)
    if problems or f is None:
        return f, None, "; ".join(problems) or "nothing to classify"
    lines = f.read_text(encoding="utf-8").split("\n")
    rules = {r["key"] for r in proj.rules}
    for e in pl["entries"]:
        k = str(e["id"])
        it = _item(lines, k)
        if it is None:
            return f, None, f"cannot find {k!r} in {f.name}"
        i, j, ind = it
        names = ("domain",) if k in rules else ("primary_domain", "dimension", "domain")
        def put(field_names, value, after):
            """(lines added, whether the value changed). A trailing comment on the line is kept."""
            for n in range(i + 1, j):
                if any(lines[n].startswith(ind + fn + ":") for fn in field_names):
                    name, rest = lines[n][len(ind):].split(":", 1)
                    old, hash_, comment = rest.partition("#")
                    if old.strip() == _yaml_scalar(value):
                        return 0, False
                    lines[n] = f"{ind}{name}: {_yaml_scalar(value)}" + (f"        #{comment}" if hash_ else "")
                    return 0, True
            lines.insert(after, f"{ind}{field_names[0]}: {_yaml_scalar(value)}")
            return 1, True
        added, dom_changed = put(names, e["primary_domain"], i + 1)
        j += added
        rel = [str(x) for x in e.get("related_domains") or []]
        rel_changed = False
        if rel:
            added, rel_changed = put(("related_domains",), rel, i + 1)  # right after the id: never inside a nested block
            j += added
        rec = "{proposal: " + pid + "}"
        # A field this decision leaves as it was keeps the record of whoever decided it.
        decided = (["primary_domain"] if dom_changed else []) + (["related_domains"] if rel_changed else [])
        if not decided:
            continue
        pl_line = next((n for n in range(i + 1, j) if lines[n].startswith(ind + "placement:")), None)
        if pl_line is None:
            lines.insert(j, f"{ind}placement: {{" + ", ".join(f"{d}: {rec}" for d in decided) + "}")
        elif lines[pl_line].rstrip().endswith("placement:"):
            sub = ind + "  "
            end = pl_line + 1
            while end < j and lines[end].startswith(sub):
                end += 1
            keep = [ln for ln in lines[pl_line + 1:end] if not any(ln.startswith(sub + d + ":") for d in decided)]
            lines[pl_line + 1:end] = keep + [f"{sub}{d}: {rec}" for d in decided]
        else:
            return f, None, f"{k}: its placement is written inline; classify it by hand"
    return f, "\n".join(lines), None


def _edit(proj, kind: str, pl: dict[str, Any], pid: str = "") -> tuple[Optional[Path], Optional[str], Optional[str]]:
    """(file, new_text, refusal)."""
    if kind == "classification":
        return _classification_edit(proj, pl, pid)
    if kind == "alignment":
        return _alignment_edit(proj, pl, pid)
    if kind == "project_file":
        # A revised project file replaces the whole file: the diff shows every line it changes, and an
        # edit that leaves the project with a new problem is undone (``apply_proposal``). A project with
        # no file yet takes a proposed one by being initialized from it, not here.
        content = str(pl.get("content") or "")
        if proj.file is None:
            return None, None, "this repository has no project yet: initialize it from the proposal (Settings → Projects)"
        if not content.strip():
            return proj.file, None, "the proposal holds no project file"
        return proj.file, content, None
    if kind == "guards":
        f = _constitution(proj)
        modes = [str(x) for x in pl.get("failure_modes") or []]
        if f is None:
            return f, None, "the project declares no constitution: add one under engineering_context (kind: constitution) in conjecture.yaml, then apply this"
        if not modes:
            return f, None, "guards names no failure mode"
        return _add_to_item(f, str(pl.get("rule")), "guards", modes)
    if kind == "rule":
        f = _constitution(proj)
        rid = str(pl.get("id") or "")
        # Each refusal names the one thing that is wrong, so a person knows what to do about it.
        if f is None:
            return f, None, "the project declares no constitution: add one under engineering_context (kind: constitution) in conjecture.yaml, then apply this"
        if not _ID.match(rid):
            return f, None, f"the rule's id {rid!r} is not lower_snake_case"
        if not pl.get("principle"):
            return f, None, "the rule states no principle"
        text = f.read_text(encoding="utf-8")
        if _item(text.split("\n"), rid):
            return f, None, f"rule {rid!r} already exists"
        # ``from`` names the document the rule codifies and ``measured_by`` the history measure that
        # evidences a process rule: a rule written without them loses where it came from and its proof.
        order = ("version", "from", "domain", "section", "principle", "applicability", "enforcement", "verification",
                 "enforced_by", "measured_by", "guards", "relations", "source_section")
        # A relation the rule is proposed with is decided with it: accepted, citing this decision.
        rels = [{**{k: v for k, v in r.items() if k in ("type", "to", "extent")}, "status": "accepted", "proposal": pid}
                for r in pl.get("relations") or [] if isinstance(r, dict) and r.get("type") and r.get("to")]
        return f, _append_item(text, rid, [(k, rels if k == "relations" else pl.get(k)) for k in order], "rules"), None
    if kind == "verified_by":
        target, checks = str(pl.get("target") or ""), [str(c) for c in pl.get("checks") or []]
        from conjecture_behaviour_runner.evidence import check_exists
        missing = [c for c in checks if not check_exists(proj.root, c)]  # a case selector names its file
        if not target or not checks or missing:
            return None, None, "verified_by needs a target and checks that exist" + (f" (missing: {', '.join(missing)})" if missing else "")
        if any(r["key"] == target for r in proj.rules):
            return _add_to_item(_constitution(proj), target, "enforced_by", checks)
        mode = next((m for m in [*proj.modes, *getattr(proj, "knowledge", [])] if m["key"] == target), None)
        if mode is None or mode["provenance"] != "local":
            return None, None, f"{target!r} is not a rule or an entry in your own registry"
        # a mode that already lists ``regressions`` keeps its checks there; otherwise ``verified_by``
        pick = lambda block, ind: "regressions" if any(ln.startswith(ind + "regressions:") for ln in block) else "verified_by"  # noqa: E731
        return _add_to_item(proj.root / mode["source"], target, pick, checks)
    if kind == "failure_mode":
        f = _registry_file(proj)
        mid = str(pl.get("id") or "")
        if f is None:
            return f, None, "the project declares no registry of its own: add one under registries in conjecture.yaml, then apply this"
        if not _ID.match(mid):
            return f, None, f"the failure mode's id {mid!r} is not lower_snake_case"
        if not (pl.get("name") or pl.get("failure_mode")):
            return f, None, "the failure mode has no name"
        if any(m["key"] == mid and m["provenance"] == "local" for m in proj.modes):
            return f, None, f"failure mode {mid!r} already exists"
        text = f.read_text(encoding="utf-8")
        # the registry's own key spelling: the long ``failure_mode``/``law`` or the short ``name``/``definition``
        long_keys = bool(re.search(r"^\s+failure_mode:", text, re.M))
        fields = [("failure_mode" if long_keys else "name", pl.get("name") or pl.get("failure_mode")),
                  ("law" if long_keys else "definition", pl.get("definition") or pl.get("law")),
                  ("dimension" if long_keys else "domain", pl.get("domain") or pl.get("dimension")),
                  ("failure_family", pl.get("family") or pl.get("failure_family")),
                  ("requires", pl.get("requires")), ("verified_by", pl.get("verified_by"))]
        return f, _append_item(text, mid, fields, "entries"), None
    if kind == "skill":
        from conjecture_behaviour_runner.skills import _parse, project_skills_dir, render, stages
        name = str(pl.get("name") or "")
        st = [str(x) for x in pl.get("stages") or []]
        known = {s["key"] for s in stages()}
        if not re.fullmatch(r"[a-z][a-z0-9-]*", name) or not pl.get("description") or not pl.get("body") \
                or not st or any(x not in known for x in st):
            return None, None, ("a skill needs a name (lower-case words joined by hyphens), a description, "
                                f"a body and stages from: {', '.join(sorted(known))}")
        d = project_skills_dir(str(proj.file) if proj.file else None)
        if d is None:
            return None, None, "the project has no project file"
        f = d / name / "SKILL.md"
        version = str(pl.get("version") or "1")
        if f.exists() and _parse(f, "local")["version"] == version:
            return f, None, f"skill {name!r} version {version} already exists; propose a new version"
        return f, render(name, str(pl["description"]), st, str(pl["body"]), version, pl.get("draws_on")), None
    return None, None, f"a {kind} proposal is applied by hand: it changes what the project is"


def _apply_campaign(proj, d: Path, id: str, rec: dict[str, Any], *, dry_run: bool, digest: str) -> dict[str, Any]:
    """A campaign is kept in the installation's database, not in a file: applying an accepted proposal
    creates it as a draft, exactly as the console's Create does. Its plan is still confirmed, and it is
    executed, by a person. The preview shows the definition it creates, with a digest like a diff's."""
    import hashlib

    import yaml

    from conjecture_behaviour_runner import campaigns, proposal_store
    from conjecture_behaviour_runner.agent_api import _root
    pl = rec.get("payload") or {}
    if proj.file is None:
        return {"ok": False, "error": "this repository has no project yet: a campaign governs a project"}
    cid = str(pl.get("id") or "")
    problems = campaigns.check_definition(pl)
    if not problems and campaigns.load(proj.file, cid) is not None:
        problems.append(f"a campaign {cid!r} exists already")
    target = f"campaign {cid}"
    text = yaml.safe_dump(pl, sort_keys=False, allow_unicode=True)
    diff = "".join("+" + ln for ln in text.splitlines(True))
    dg = hashlib.sha256((target + "\0" + diff).encode("utf-8")).hexdigest()
    if dry_run:
        return {"ok": True, "dry_run": True, "file": target, "creates": True, "diff": diff, "digest": dg,
                "writable": not problems, **({"problems": problems} if problems else {})}
    if problems:
        return {"ok": False, "error": "; ".join(problems), "file": target}
    if digest and digest != dg:
        return {"ok": False, "error": "the proposal changed since the preview: preview again", "file": target}
    r = campaigns.create(proj.file, pl, standing=getattr(proj, "assessment", None))
    if not r.get("ok"):
        return {"ok": False, "error": r.get("error") or "the campaign was not created", "file": target}
    proposal_store.transition(_root(d), id, "applied", "applied", by=rec.get("decided_by") or "person",
                              detail={"campaign": cid, "digest": dg}, expected_version=rec["version"])
    return {"ok": True, "file": target, "diff": diff, "campaign": r["campaign"],
            "next": "The campaign is a draft. A person confirms its plan in the console (Campaigns), then executes it."}


def _apply_campaign_retirement(proj: Any, d: Any, id: str, rec: dict[str, Any], *, dry_run: bool,
                               digest: str) -> dict[str, Any]:
    """Retire the campaign the accepted proposal names. Its history is kept; nothing is deleted."""
    import hashlib

    from conjecture_behaviour_runner import campaigns, proposal_store
    from conjecture_behaviour_runner.agent_api import _root
    pl = rec.get("payload") or {}
    if proj.file is None:
        return {"ok": False, "error": "this repository has no project yet: a campaign governs a project"}
    cid, why = str(pl.get("campaign") or ""), str(pl.get("reason") or "").strip()
    c = campaigns.load(proj.file, cid)
    problems = [f"no campaign {cid!r}"] if c is None else (
        [f"campaign {cid!r} is retired already"] if c.get("status") == "retired" else [])
    target = f"campaign {cid}"
    diff = f"-status: {(c or {}).get('status', 'draft')}\n+status: retired\n+reason: {why}\n"
    dg = hashlib.sha256((target + "\0" + diff).encode("utf-8")).hexdigest()
    if dry_run:
        return {"ok": True, "dry_run": True, "file": target, "diff": diff, "digest": dg,
                "writable": not problems, **({"problems": problems} if problems else {})}
    if problems:
        return {"ok": False, "error": "; ".join(problems), "file": target}
    if digest and digest != dg:
        return {"ok": False, "error": "the proposal changed since the preview: preview again", "file": target}
    r = campaigns.retire(proj.file, cid, by=rec.get("decided_by") or "person", reason=why, proposal=id)
    if not r.get("ok"):
        return {"ok": False, "error": r.get("error") or "the campaign was not retired", "file": target}
    proposal_store.transition(_root(d), id, "applied", "applied", by=rec.get("decided_by") or "person",
                              detail={"campaign": cid, "digest": dg}, expected_version=rec["version"])
    return {"ok": True, "file": target, "diff": diff, "campaign": r["campaign"],
            "next": "The campaign is retired. Its plans and executions are kept and still shown in the console."}


def apply_proposal(id: str, *, dry_run: bool = False, project: Optional[str] = None,
                   digest: str = "") -> dict[str, Any]:
    """Apply an accepted proposal to the one file it changes. ``dry_run`` (also allowed while the
    proposal waits for a decision) writes nothing and returns
    the file, the diff and its digest; a ``digest`` given at apply must be that preview's (the console
    always gives one, so a person applies exactly the diff they read). The file must be writable under
    ``workspaces.check_write``. Never commits."""
    from conjecture_behaviour_runner import proposal_store
    from conjecture_behaviour_runner.agent_api import _proposal_dir, _read_proposal, _root, waits_for
    from conjecture_behaviour_runner.registry import load_project
    if not re.fullmatch(r"prop_[A-Za-z0-9_]+", id or ""):
        return {"ok": False, "error": "bad proposal id"}
    d = _proposal_dir(project)
    rec = _read_proposal(d, id)
    if rec is None:
        return {"ok": False, "error": f"no proposal {id!r}"}
    # A proposal waiting for a decision may be previewed, so the person decides on the diff itself;
    # only an accepted one is written.
    if rec.get("status") != "accepted" and not (dry_run and rec.get("status") == "proposed"):
        return {"ok": False, "error": f"only an accepted proposal is applied (this one is {rec.get('status')})"}
    # A step of a change set is previewed and written only after the step it follows, so its diff is
    # computed against the file as that step leaves it.
    w = waits_for(d, rec)
    if w:
        return {"ok": False, "error": f"not yet: {w['reason']}", "waits_for": w}
    proj = load_project(Path(project) if project else None)
    if rec.get("kind") == "campaign":
        return _apply_campaign(proj, d, id, rec, dry_run=dry_run, digest=digest)
    if rec.get("kind") == "campaign_retirement":
        return _apply_campaign_retirement(proj, d, id, rec, dry_run=dry_run, digest=digest)
    before = set(proj.problems)
    f, new, why = _edit(proj, rec.get("kind"), rec.get("payload") or {}, id)
    if why or f is None or new is None:
        return {"ok": False, "error": why or "nothing to apply", "payload": rec.get("payload")}
    existed = f.exists()
    old = f.read_text(encoding="utf-8") if existed else ""
    rel = str(f.relative_to(proj.root)) if f.is_relative_to(proj.root) else str(f)
    if old.endswith("\n") and not new.endswith("\n"):
        new += "\n"
    diff = "".join(difflib.unified_diff(old.splitlines(True), new.splitlines(True), fromfile=f"a/{rel}", tofile=f"b/{rel}"))
    import hashlib

    from conjecture_behaviour_runner.workspaces import check_write, write_replace
    dg = hashlib.sha256((rel + "\0" + diff).encode("utf-8")).hexdigest()
    _, refused = check_write(proj.root, rel) if f.is_relative_to(proj.root) else (None, f"{f}: outside the project's repository")
    if dry_run:
        return {"ok": True, "dry_run": True, "file": rel, "creates": not existed, "diff": diff, "digest": dg,
                "writable": refused is None, **({"problems": [refused]} if refused else {})}
    if refused:
        return {"ok": False, "error": refused, "file": rel}
    if digest and digest != dg:
        return {"ok": False, "error": "the file or the proposal changed since the preview: preview again", "file": rel}
    write_replace(proj.root, rel, new)
    try:
        after = load_project(Path(project) if project else None)
        introduced = [p for p in after.problems if p not in before]
    except Exception as e:  # an edit the project cannot even be read with is undone like any other
        introduced = [f"{rel}: the project cannot be read after this edit ({e.__class__.__name__}: {str(e).splitlines()[0][:160]})"]
    if rec.get("kind") == "skill":
        from conjecture_behaviour_runner.skills import _parse
        introduced += _parse(f, "local")["problems"]
    if introduced:
        if existed:
            f.write_text(old, encoding="utf-8")
        else:
            f.unlink()
        return {"ok": False, "error": "the edit would introduce problems; the file is unchanged", "problems": introduced}
    proposal_store.transition(_root(d), id, "applied", "applied", by=rec.get("decided_by") or "person",
                              detail={"file": rel, "digest": dg}, expected_version=rec["version"])
    out = {"ok": True, "file": rel, "diff": diff, "next": "Review the diff and commit it with the rest of your change."}
    if rec.get("kind") == "project_file":
        # Accepting a revised project file IS accepting it as the baseline: one person, one decision.
        # The person who accepted the proposal is named as accepting the baseline it now is.
        out["baseline"] = _accept_as_baseline(after, rec.get("decided_by") or "")
    return out


def _accept_as_baseline(proj, by: str) -> dict[str, Any]:
    """The baseline version an applied project file becomes, or why it did not become one (a project
    file that still has problems, or one identical to the accepted baseline, is not a revision)."""
    from conjecture_behaviour_runner import campaigns
    if not by.strip():
        return {"ok": False, "error": "the proposal names no one who accepted it; accept the baseline in Campaigns"}
    r = campaigns.accept_baseline(proj.file, proj, by)
    return ({"ok": True, "version": r["baseline"]["version"], "accepted_by": by} if r.get("ok") and r.get("baseline")
            else {"ok": bool(r.get("ok")), **{k: v for k, v in r.items() if k != "ok"}})
