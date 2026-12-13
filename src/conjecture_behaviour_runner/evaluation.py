"""One evaluator for every posture (docs/console-assurance-lifecycle.md §3, §6).

A posture is an evaluation: requirements judged against the evidence on record, for a named software
revision. Requirements come from an accepted declaration, narrowed by a scope and judged by a policy.
Two kinds of posture use the same evaluator and differ only in where their requirements come from:

    standing   the whole accepted baseline, under the project's own policy: where the system stands
               against everything it declares. It belongs to no campaign and has no executions or
               decisions.
    campaign   a campaign's confirmed plan: its scope, knowledge selection and evidence rules.

The standing posture is anchored to the accepted baseline, not to whatever the project file says now.
While the declaration is the accepted one, it is read from the files. Once it changes, the accepted
declaration is read back from Git at the revision the baseline recorded, so unaccepted changes are not
counted. With no baseline accepted, or none that names a committed revision, the evaluation is of the
current declaration and says it is provisional.

Two revisions are named apart: the baseline's configuration revision (what must be assured) and the
target software revision (what is being assured). An accepted declaration can stay the same across
many software commits.
"""
from __future__ import annotations

import hashlib
import io
import os
import shutil
import tarfile
from pathlib import Path
from typing import Any, Callable, Optional

import yaml

from . import campaigns as cp
from . import yaml_io

BASES = ("accepted", "accepted_revision", "provisional")


def target_revision(proj: Any) -> Optional[str]:
    """The software revision being assured: the project's current Git commit."""
    root = getattr(proj, "root", None)
    return cp._git_commit(Path(root)) if root else None


def _materialize(proj: Any, rev: str) -> tuple[Optional[Path], str]:
    """The project file as it was at ``rev``, with every file it named then, extracted from Git into
    the installation's cache (one folder per repository and revision, written once). Nothing is
    copied into the repository; Git is the history."""
    from .installation import home
    from .registry import project_root
    f = Path(proj.file).resolve()
    root = project_root(f)
    top_s = (cp._git(root, "rev-parse", "--show-toplevel") or "").strip()
    if not top_s:
        return None, "the project is not in a Git repository"
    top = Path(top_s).resolve()
    rel_file = f.relative_to(top).as_posix()
    text = cp._git(top, "show", f"{rev}:{rel_file}")
    if text is None:
        return None, f"the project file is not in revision {rev[:12]}"
    try:
        doc = yaml_io.safe_load(text) or {}
    except yaml.YAMLError:
        return None, f"the project file at revision {rev[:12]} cannot be read"
    rel_root = root.resolve().relative_to(top)
    wanted = [rel_file] + [(rel_root / p).as_posix() for p in cp.declared_paths(doc)]
    present = (cp._git(top, "ls-tree", "-r", "--name-only", rev, "--", *wanted) or "").split()
    dest = home(create=True) / "baselines" / hashlib.sha256(str(top).encode()).hexdigest()[:12] / rev
    out = dest / rel_file
    if out.is_file():
        return out, ""
    import subprocess
    try:
        blob = subprocess.run(["git", "-C", str(top), "archive", "--format=tar", rev, "--", *present],
                              capture_output=True, timeout=60, check=True).stdout
    except (OSError, subprocess.SubprocessError):
        return None, f"Git could not read revision {rev[:12]}"
    tmp = dest.with_name(dest.name + f".tmp{os.getpid()}")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(blob)) as t:
        t.extractall(tmp, filter="data")
    if dest.exists():
        shutil.rmtree(tmp, ignore_errors=True)
    else:
        tmp.rename(dest)
    return out, ""


def standing_declaration(where: cp.Where, proj: Any) -> dict[str, Any]:
    """Which declaration the standing posture evaluates, and on what basis: the accepted one read
    from the files, the accepted one read back from Git, or the current one, provisionally."""
    bs = cp.baseline_state(where, proj)
    out = {"baseline_version": bs.get("version"), "config_revision": bs.get("config_revision"),
           "declaration_changed": bool(bs.get("pending")) and bs.get("version") is not None,
           "change": bs.get("change") if bs.get("version") is not None else None, "file": getattr(proj, "file", None)}
    if bs.get("version") is None:
        return {**out, "basis": "provisional", "reason": "No baseline has been accepted: this is the current declaration."}
    if not bs.get("pending"):
        return {**out, "basis": "accepted", "reason": ""}
    rev = bs.get("config_revision")
    if not rev:
        return {**out, "basis": "provisional",
                "reason": f"The declaration changed since Baseline v{bs['version']}, which names no committed revision to read "
                          "it back from: this is the current declaration, not the accepted one."}
    f, why = _materialize(proj, rev)
    if f is None:
        return {**out, "basis": "provisional", "reason": f"Baseline v{bs['version']} cannot be read back ({why}): "
                                                          "this is the current declaration."}
    return {**out, "basis": "accepted_revision", "file": f,
            "reason": f"Evaluated against accepted Baseline v{bs['version']}; unaccepted changes are not included."}


def evaluate(proj: Any, reg: dict[str, Any], assess_fn: Any, *, campaign: Optional[dict[str, Any]] = None,
             requests: Optional[list[dict[str, Any]]] = None,
             assessment: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """The one evaluation: the obligations the requirements name, each judged against the evidence on
    record. ``campaign`` None is the project's own policy and its whole declared scope."""
    a = assessment if assessment is not None else cp.campaign_assessment(proj, campaign, assess_fn)
    return {"assessment": a, "obligations": cp.obligations(reg, a, campaign, requests)}


def standing(where: cp.Where, proj: Any, assess_fn: Any, registry_fn: Callable[[Optional[str]], dict[str, Any]],
             load_fn: Callable[[Path], Any]) -> dict[str, Any]:
    """The standing posture: the accepted baseline, the project's whole scope and its own policy.
    ``registry_fn``/``load_fn`` read a project file's registry and project; the caller supplies them
    so a declaration read back from Git is evaluated exactly as the live one is."""
    d = standing_declaration(where, proj)
    p = proj if d["basis"] != "accepted_revision" else load_fn(Path(d["file"]))
    reg = registry_fn(None if d["basis"] != "accepted_revision" else str(d["file"]))
    ev = evaluate(p, reg, assess_fn)
    ob = ev["obligations"]
    pol = getattr(p, "assessment", None) or {}
    return {"ok": True, "kind": "standing",
            "context": {"basis": d["basis"], "reason": d["reason"], "baseline_version": d["baseline_version"],
                        "config_revision": d["config_revision"], "declaration_changed": d["declaration_changed"],
                        "change": d["change"], "target_revision": target_revision(proj),
                        "policy": {k: pol.get(k) for k in cp.POLICY_FIELDS if pol.get(k) is not None}},
            "evidence": ob["evidence"], "assurance": ob["assurance"],
            "included_items": [{"key": x["key"], "name": x["name"]} for x in ob["included_items"]],
            "checks": ob.get("checks"), "included": ob.get("included")}
