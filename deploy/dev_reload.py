"""Run a command and restart it when a Python file under the watched roots changes.

For a development console whose source is mounted from disk (Bot0's docker-compose): the
static files are read on every request, but the server imports its Python once, so without
this a new route or changed module is invisible until someone restarts the container.

Standard library only (the image carries no watchfiles). Polls modification times; restarts
after the tree has been quiet for DEBOUNCE seconds, so a save of several files is one restart.
A restart ends whatever the console was doing, including a run it started: that is the price
of a live development console, and why the published image does not use this.

    python deploy/dev_reload.py --watch /conjecture/src -- conjecture ui --port 8765
"""
from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time

POLL = 1.0
DEBOUNCE = 2.0


def snapshot(roots: list[str]) -> dict[str, float]:
    seen: dict[str, float] = {}
    for root in roots:
        for d, dirs, files in os.walk(root):
            dirs[:] = [x for x in dirs if x != "__pycache__" and not x.startswith(".")]
            for f in files:
                if f.endswith(".py"):
                    p = os.path.join(d, f)
                    try:
                        seen[p] = os.stat(p).st_mtime
                    except OSError:
                        pass
    return seen


def stop(child: subprocess.Popen) -> None:
    if child.poll() is None:
        child.send_signal(signal.SIGINT)
        try:
            child.wait(timeout=10)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--watch", action="append", required=True, help="a directory to watch (repeatable)")
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd
    if not cmd:
        ap.error("give the command to run after --")

    child = subprocess.Popen(cmd)
    signal.signal(signal.SIGTERM, lambda *_: (stop(child), sys.exit(0)))
    last = snapshot(a.watch)
    changed_at = None
    while True:
        time.sleep(POLL)
        now = snapshot(a.watch)
        if now != last:
            last, changed_at = now, time.monotonic()
        if changed_at is not None and time.monotonic() - changed_at >= DEBOUNCE:
            changed_at = None
            print("dev_reload: Python source changed; restarting the console", flush=True)
            stop(child)
            child = subprocess.Popen(cmd)
        elif child.poll() is not None and changed_at is None:
            # The server exited by itself (a crash or an import error mid-edit): wait for the next save.
            pass


if __name__ == "__main__":
    sys.exit(main())
