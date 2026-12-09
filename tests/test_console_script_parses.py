"""The console's front end is sound as files: every script parses, no function is declared twice
across the page's scripts, no element id is used twice, and the page loads only files that exist.
One unterminated string in a script blanks every page (12-04), and a page harness sees that only
as a timeout. Parsing needs node and is skipped without it."""
from __future__ import annotations

import re
import shutil
import subprocess
from collections import Counter

import pytest

from conjecture_behaviour_runner.ui_server import _console_dir

CONSOLE = _console_dir()
SHELL = (CONSOLE / "index.html").read_text(encoding="utf-8")
SCRIPTS = re.findall(r'<script src="/static/console/(js/[^"]+)"></script>', SHELL)


def test_the_shell_loads_its_scripts_and_styles_and_nothing_inline():
    assert SCRIPTS == ["js/boot.js", "js/shell.js", "js/legacy.js", "js/assurance.js"]
    assert all((CONSOLE / s).is_file() for s in SCRIPTS)
    assert '<link rel="stylesheet" href="/static/console/console.css" />' in SHELL
    assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", SHELL), "an inline script in the shell"
    assert "<style" not in SHELL
    assert not re.search(r"__[A-Z_]{4,}__", SHELL), "a server placeholder in the shell"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
@pytest.mark.parametrize("script", SCRIPTS)
def test_every_script_parses(script):
    r = subprocess.run(["node", "--check", str(CONSOLE / script)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-800:]


def test_no_function_is_declared_twice_on_the_page():
    """Every script on the page shares one global scope, so a second top-level `function f`
    silently replaces the first. 12-04: two features each declared `runCleanup`; Journeys'
    Preview ran the conversation-archive preview."""
    names = Counter(n for s in SCRIPTS
                    for n in re.findall(r"(?m)^(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(",
                                        (CONSOLE / s).read_text(encoding="utf-8")))
    assert not {n: c for n, c in names.items() if c > 1}


def test_no_element_id_is_used_twice_on_the_page():
    """`getElementById` returns the first match, so a repeated id wires a handler to the wrong
    control (12-04: two `btnCleanupPreview` buttons)."""
    ids = Counter(re.findall(r'\bid="([^"$+]+)"', SHELL))
    assert not {i: c for i, c in ids.items() if c > 1}


def test_only_files_inside_the_console_folder_are_served():
    import io

    from conjecture_behaviour_runner.ui_server import _serve_console_asset

    class H:
        def __init__(self):
            self.wfile = io.BytesIO()

        def send_response(self, code):
            self.code = code

        def send_header(self, *a):
            pass

        def end_headers(self):
            pass

    assert _serve_console_asset(H(), "js/boot.js")
    for rel in ("../../ui_server.py", "../favicon.svg", "/etc/passwd", "index.html", "js/../../../ui_server.py"):
        assert not _serve_console_asset(H(), rel), rel
