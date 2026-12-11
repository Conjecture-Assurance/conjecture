"""View and edit the project file (``conjecture.yaml``) without breaking it.

An edit is checked before it is written, by the same loader the console reads with:

- it must parse as YAML, and the error names the line and column when it does not;
- its top level must be a mapping;
- it must add no problem the file on disk does not already have. A problem that was already
  there does not block a save, so a file can be repaired one step at a time.

A save names the version it edited (``base_digest``). If the file changed on disk since it was
opened, the save is refused rather than overwriting someone else's change. The console never
commits, and Git keeps only what is committed, so every save first copies the version it replaces
into a history folder outside the repository; any of those can be restored through the same checks.

A save is atomic: the new text is written to a temporary file beside the project file and renamed
over it, so a reader sees the old file or the new one, never half of either. Two saves at once are
serialised by a lock, and the second is refused by the version check.

In a container the repository is mounted read-only. Mount the project's ``.conjecture/`` folder
writable and keep ``conjecture.yaml`` in it: a mounted folder shows whatever file is there now, so a
save reaches the live file even after Git or an editor replaced it. Nothing else in the repository
becomes writable. A project that keeps the file at its root can still mount that one file writable
(``CONJECTURE_PROJECT_WRITE_PATH``), but a mounted single file stays bound to the file it was started
on; such a save writes in place, checks first that the writable path still shows the live file, and
checks afterwards that the live file holds what was written.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any, Optional


def _digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()[:16]


def _file() -> Optional[Path]:
    from .registry import find_project_file
    return find_project_file()


def _write_path(f: Path) -> Path:
    """Where a save writes: a separately mounted writable copy of a root-level file, else the file."""
    w = os.getenv("CONJECTURE_PROJECT_WRITE_PATH")
    return Path(w) if w else f


def _history_dir() -> Path:
    d = os.getenv("CONJECTURE_PROJECT_HISTORY_DIR")
    return Path(d).expanduser() if d else Path.home() / ".cache" / "conjecture" / "project-file-history"


HISTORY_KEEP = 50


def _writable(f: Path) -> bool:
    w = _write_path(f)
    if not (w.is_file() and os.access(w, os.W_OK)):
        return False
    # An atomic save creates a file beside the project file, so its folder must be writable too.
    return w != f or os.access(f.parent, os.W_OK)


def _write_atomic(f: Path, data: bytes) -> None:
    """Write ``data`` to a temporary file in ``f``'s folder and rename it over ``f``."""
    import tempfile

    st = f.stat()
    mode = st.st_mode & 0o777
    fd, tmp = tempfile.mkstemp(prefix=f".{f.name}.", suffix=".saving", dir=str(f.parent))
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, mode)
        try:  # keep the owner, so a container running as another user does not take the file over
            os.chown(tmp, st.st_uid, st.st_gid)
        except (OSError, AttributeError):
            pass
        os.replace(tmp, f)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


class _SaveLock:
    """One save at a time for this history folder (and so this project file)."""

    def __enter__(self):
        d = _history_dir()
        d.mkdir(parents=True, exist_ok=True)
        self.fh = open(d / ".save.lock", "a+b")
        try:
            import fcntl
            fcntl.flock(self.fh, fcntl.LOCK_EX)
        except ImportError:  # no flock on this platform: the version check still refuses a lost update
            pass
        return self

    def __exit__(self, *exc):
        self.fh.close()


def read() -> dict[str, Any]:
    """The project file as text, its version, and whether this console may write it."""
    f = _file()
    if f is None:
        return {"ok": False, "error": "No conjecture.yaml was found for this console."}
    raw = f.read_bytes()
    return {"ok": True, "path": str(f), "text": raw.decode("utf-8"), "digest": _digest(raw),
            "writable": _writable(f), "history": history()[:5],
            "problems": _problems(None)}


def _keep_previous(raw: bytes) -> Optional[str]:
    """Copy the version about to be replaced into the history folder; the newest are kept."""
    from datetime import datetime, timezone

    d = _history_dir()
    try:
        d.mkdir(parents=True, exist_ok=True)
        name = f"conjecture.yaml.{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')}.{_digest(raw)}"
        (d / name).write_bytes(raw)
        for old in sorted(d.glob("conjecture.yaml.*"))[:-HISTORY_KEEP]:
            old.unlink()
        return name
    except OSError:
        return None


def history() -> list[dict[str, Any]]:
    """Earlier versions this console replaced, newest first."""
    d = _history_dir()
    if not d.is_dir():
        return []
    out = []
    for p in sorted(d.glob("conjecture.yaml.*"), reverse=True):
        parts = p.name.split(".")
        out.append({"name": p.name, "saved_at": parts[2] if len(parts) > 3 else "", "digest": parts[-1], "bytes": p.stat().st_size})
    return out


def restore(name: str, base_digest: str) -> dict[str, Any]:
    """Put an earlier version back, through every check a save goes through."""
    import re

    if not re.fullmatch(r"conjecture\.yaml\.\d{8}T\d{6}\d*Z\.[0-9a-f]{16}", name or ""):
        return {"ok": False, "error": "Not a version this console kept."}
    p = _history_dir() / name
    if not p.is_file():
        return {"ok": False, "error": "That earlier version is no longer kept."}
    return save(p.read_text(encoding="utf-8"), base_digest)


def _problems(text: Optional[str]) -> list[str]:
    from .registry import load_project
    return list(load_project(text=text).problems)


def check(text: str) -> dict[str, Any]:
    """What saving ``text`` would do: refused with its reasons, or accepted with the problems it
    keeps and the ones it removes."""
    from .registry import _yaml
    try:
        doc = _yaml().safe_load(text)
    except Exception as e:  # noqa: BLE001 -- every YAML error is reported, with its position
        mark = getattr(e, "problem_mark", None)
        where = f" at line {mark.line + 1}, column {mark.column + 1}" if mark is not None else ""
        reason = getattr(e, "problem", None) or str(e).splitlines()[0]
        return {"ok": False, "yaml_error": f"Not valid YAML{where}: {reason}",
                "line": (mark.line + 1) if mark is not None else None}
    if not isinstance(doc, dict):
        return {"ok": False, "yaml_error": "The file must be a mapping of keys (project, system, packs, …) at its top level."}
    before = _problems(None)
    after = _problems(text)
    new = [p for p in after if p not in before]
    return {"ok": not new, "new_problems": new,
            "kept_problems": [p for p in after if p in before],
            "fixed_problems": [p for p in before if p not in after]}


def save(text: str, base_digest: str) -> dict[str, Any]:
    """Write ``text`` when it passes ``check`` and the file is still the version that was edited."""
    f = _file()
    if f is None:
        return {"ok": False, "error": "No conjecture.yaml was found for this console."}
    w = _write_path(f)
    if not _writable(f):
        return {"ok": False, "read_only": True,
                "error": "This console can read conjecture.yaml but not write it (the repository is mounted read-only). Edit the file in your editor; this page checks an edit before you save it there."}
    verdict = check(text)
    if not verdict.get("ok"):
        return {**verdict, "error": "Not saved: the edit would break the project file."}
    data = text.encode("utf-8")
    with _SaveLock():
        current = f.read_bytes()
        if _digest(current) != (base_digest or ""):
            return {"ok": False, "conflict": True,
                    "error": "conjecture.yaml changed since you opened it. Reload to see the current file; your edit was not saved."}
        if w != f and _digest(w.read_bytes()) != _digest(current):
            return {"ok": False, "stale_mount": True, "error": _STALE}
        kept = _keep_previous(current)
        if kept is None:
            return {"ok": False, "error": "Not saved: the version it would replace could not be kept, so the save could not be undone."}
        if w == f:
            _write_atomic(f, data)
        else:
            with open(w, "r+b") as fh:  # a separately mounted single file must keep its inode
                fh.seek(0)
                fh.write(data)
                fh.truncate()
        if _digest(f.read_bytes()) != _digest(data):
            return {"ok": False, "stale_mount": True, "previous": kept,
                    "error": "The write did not reach the live conjecture.yaml; the file you had is unchanged. " + _MOUNT_HINT}
    return {"ok": True, "digest": _digest(data), "previous": kept,
            **{k: verdict[k] for k in ("kept_problems", "fixed_problems")}}


_MOUNT_HINT = ("A single mounted file stays bound to the file it was started on; keep conjecture.yaml in the "
               "project's .conjecture/ folder and mount that folder writable instead.")
_STALE = ("Not saved: the console's writable copy of conjecture.yaml no longer shows the live file (it was "
          "replaced, for example by a Git checkout). " + _MOUNT_HINT)


def _excluded(doc: Any) -> list[dict[str, Any]]:
    found = (doc or {}).get("foundation") if isinstance(doc, dict) else None
    items = (found or {}).get("exclude") if isinstance(found, dict) else None
    return [x for x in (items or []) if isinstance(x, dict)]


def with_foundation_exclusion(text: str, key: str, reason: Optional[str]) -> dict[str, Any]:
    """``text`` with one foundation entry left out (``reason`` given) or taken back in (``reason``
    None). Only the ``foundation.exclude`` list is touched, as text, so every comment and every
    other line stays as written. The result is parsed again and refused unless the list changed
    exactly as asked; a file whose foundation block is written another way is left to the editor."""
    import json
    import re
    from .registry import _yaml
    doc = _yaml().safe_load(text) or {}
    before = [str(x.get("id")) for x in _excluded(doc)]
    lines = text.splitlines(keepends=True)
    head = next((i for i, ln in enumerate(lines) if re.match(r"^foundation:\s*(#.*)?$", ln)), None)
    if reason is not None:
        reason = " ".join(reason.split())
        if not reason:
            return {"ok": False, "error": "Say why this entry is left out; an exclusion without a reason is not recorded."}
        if key in before:
            return {"ok": False, "error": f"{key} is already left out."}
        item = "    - {id: %s, reason: %s}\n" % (key, json.dumps(reason, ensure_ascii=False))
        if head is None:
            if "foundation" in doc:
                return {"ok": False, "error": "The foundation block is written in a form this page does not edit; change it in your editor."}
            sep = "" if not text or text.endswith("\n") else "\n"
            new = text + sep + "\n# Foundation entries this project leaves out of assurance, each with its reason.\nfoundation:\n  exclude:\n" + item
        else:
            sub = next((i for i in range(head + 1, len(lines)) if re.match(r"^  exclude:\s*(#.*)?$", lines[i])), None)
            if sub is None or any(re.match(r"^\S", ln) for ln in lines[head + 1:sub]):
                return {"ok": False, "error": "The foundation block is written in a form this page does not edit; change it in your editor."}
            end = sub + 1
            while end < len(lines) and (lines[end].startswith("    ") or not lines[end].strip()):
                end += 1
            while end > sub + 1 and not lines[end - 1].strip():
                end -= 1
            new = "".join(lines[:end]) + item + "".join(lines[end:])
    else:
        if key not in before:
            return {"ok": False, "error": f"{key} is not left out."}
        hits = [i for i, ln in enumerate(lines) if re.match(r"^    - \{id: %s[,}]" % re.escape(key), ln)]
        if len(hits) != 1:
            return {"ok": False, "error": "The exclusion is written in a form this page does not edit; change it in your editor."}
        new = "".join(lines[:hits[0]] + lines[hits[0] + 1:])
    after = [str(x.get("id")) for x in _excluded(_yaml().safe_load(new) or {})]
    expected = before + [key] if reason is not None else [k for k in before if k != key]
    if after != expected:
        return {"ok": False, "error": "The edit did not come out as intended, so nothing was changed; edit the file in your editor."}
    return {"ok": True, "text": new}


def _adopted(doc: Any) -> list[str]:
    items = (doc or {}).get("packs") if isinstance(doc, dict) else None
    out = []
    for x in items or []:
        name = x.get("name") if isinstance(x, dict) else x
        if name:
            out.append(str(name))
    return out


def with_pack(text: str, name: str, adopt: bool) -> dict[str, Any]:
    """``text`` with one installed pack adopted (added to ``packs:``) or no longer adopted. Only that
    list is touched, as text, so comments and every other line stay as written. A pack with its own
    exclusions is not dropped here: its reasons would be lost, so that is left to the editor. The
    result is parsed again and refused unless the list changed exactly as asked."""
    import re
    from .registry import _yaml
    doc = _yaml().safe_load(text) or {}
    before = _adopted(doc)
    lines = text.splitlines(keepends=True)
    head = next((i for i, ln in enumerate(lines) if re.match(r"^packs:\s*(#.*)?$", ln)), None)
    other = "The packs list is written in a form this page does not edit; change it in your editor."
    if adopt:
        if name in before:
            return {"ok": False, "error": f"{name} is already adopted."}
        item = "  - name: %s\n" % name
        if head is None:
            if "packs" in doc:
                return {"ok": False, "error": other}
            sep = "" if not text or text.endswith("\n") else "\n"
            new = text + sep + "\n# Knowledge packs this project adopts.\npacks:\n" + item
        else:
            end = head + 1
            while end < len(lines) and (lines[end].startswith("  ") or not lines[end].strip()):
                end += 1
            while end > head + 1 and not lines[end - 1].strip():
                end -= 1
            new = "".join(lines[:end]) + item + "".join(lines[end:])
    else:
        if name not in before:
            return {"ok": False, "error": f"{name} is not adopted."}
        hits = [i for i, ln in enumerate(lines) if re.match(r"^  - (name: )?%s\s*(#.*)?$" % re.escape(name), ln)]
        if len(hits) != 1:
            return {"ok": False, "error": other}
        nxt = lines[hits[0] + 1] if hits[0] + 1 < len(lines) else ""
        if nxt.startswith("    "):
            return {"ok": False, "error": f"{name} carries its own settings (exclusions or overrides) in conjecture.yaml; remove it in your editor so their reasons are not lost."}
        new = "".join(lines[:hits[0]] + lines[hits[0] + 1:])
    after = _adopted(_yaml().safe_load(new) or {})
    expected = before + [name] if adopt else [k for k in before if k != name]
    if after != expected:
        return {"ok": False, "error": "The edit did not come out as intended, so nothing was changed; edit the file in your editor."}
    return {"ok": True, "text": new}
