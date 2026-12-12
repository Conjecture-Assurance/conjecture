"""What one console read builds once.

A page asks the console for several things, and each of them reads the project: the status, the
campaigns and the registry each loaded it again, and one ``/api/status`` loaded it seventeen times
and parsed YAML 731 times. Inside one read nothing changes on disk, so a read opens a scope and each
named thing is built once in it; the next read starts from the files again, so an edit is always
seen. A write never opens a scope: it must read what it just wrote.

Each caller gets its own copy, so a caller that changes what it was given cannot change what the
next caller reads.
"""
from __future__ import annotations

import copy
import pickle
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Callable, Hashable, Iterator, Optional

_SCOPE: ContextVar[Optional[dict[Hashable, Any]]] = ContextVar("conjecture_read_scope", default=None)


@contextmanager
def read_scope() -> Iterator[None]:
    """Build each named thing once until this read ends."""
    token = _SCOPE.set({})
    try:
        yield
    finally:
        _SCOPE.reset(token)


def once(key: Hashable, build: Callable[[], Any]) -> Any:
    """``build()``, or a copy of what it gave earlier in this read. Outside a read: ``build()``."""
    scope = _SCOPE.get()
    if scope is None:
        return build()
    if key not in scope:
        value = build()
        try:  # kept pickled: unpickling a copy is several times cheaper than copying the tree
            scope[key] = (True, pickle.dumps(value, protocol=pickle.HIGHEST_PROTOCOL))
        except Exception:  # noqa: BLE001 -- something that will not pickle is copied instead
            scope[key] = (False, value)
    pickled, kept = scope[key]
    return pickle.loads(kept) if pickled else copy.deepcopy(kept)


def in_read() -> bool:
    """True inside a console read (a write path builds afresh, to read what it just wrote)."""
    return _SCOPE.get() is not None


# What a build looked at: each file it read or looked for, and how it was then (None: missing).
_PROBES: ContextVar[Optional[dict[str, Optional[tuple]]]] = ContextVar("conjecture_build_probes", default=None)


def stat_signature(path: Any) -> Optional[tuple]:
    """A file or folder as it is now: modified and changed times in nanoseconds, and size; None when
    it is not there. A folder's times move when an entry is added, removed or renamed."""
    import os
    try:
        st = os.stat(path)
    except OSError:
        return None
    return (st.st_mtime_ns, st.st_ctime_ns, st.st_size)


def seen(path: Any, signature: Any = ...) -> None:
    """Record, for the build under way, a file it reads or looks for, as it is at that moment."""
    probes = _PROBES.get()
    if probes is not None and str(path) not in probes:
        probes[str(path)] = stat_signature(path) if signature is ... else signature


@contextmanager
def recording() -> Iterator[dict[str, Optional[tuple]]]:
    """Collect what a build looks at."""
    probes: dict[str, Optional[tuple]] = {}
    token = _PROBES.set(probes)
    try:
        yield probes
    finally:
        _PROBES.reset(token)
