"""The console's JavaScript parses. One unterminated string in the assurance script blanks every
page (12-04: the ladder's lead line did), and a page harness sees that only as a timeout on
whichever step comes first. Skipped where node is not installed."""
from __future__ import annotations

import shutil
import subprocess

import pytest

from conjecture_behaviour_runner import assurance_console as ac


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
@pytest.mark.parametrize("name", ["SCRIPT", "HEAD_SCRIPT"])
def test_console_script_parses(tmp_path, name):
    src = getattr(ac, name)
    body = src.split(">", 1)[1].rsplit("</script>", 1)[0] if "<script" in src else src
    f = tmp_path / f"{name}.js"
    f.write_text(body, encoding="utf-8")
    r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-800:]


def _page_parts():
    import re

    from conjecture_behaviour_runner.ui_server import _html_page

    html = _html_page().decode("utf-8")
    scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, flags=re.S)
    markup = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.S)
    return scripts, markup


def test_no_function_is_declared_twice_on_the_page():
    """Every <script> on the page shares one global scope, so a second top-level
    `function f` silently replaces the first. 12-04: two features each declared
    `runCleanup`; Journeys' Preview ran the conversation-archive preview, its Delete was
    never enabled, and Configuration's Preview had no handler. A second `healthBadge`
    had shadowed the first since 08-01."""
    import re
    from collections import Counter

    scripts, _ = _page_parts()
    names = Counter(n for s in scripts
                    for n in re.findall(r"(?m)^(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(", s))
    assert not {n: c for n, c in names.items() if c > 1}


def test_no_element_id_is_used_twice_on_the_page():
    """`getElementById` returns the first match, so a repeated id wires a handler to
    the wrong control (the same 12-04 defect: two `btnCleanupPreview` buttons)."""
    import re
    from collections import Counter

    _, markup = _page_parts()
    ids = Counter(re.findall(r'\bid="([^"$+]+)"', markup))
    assert not {i: c for i, c in ids.items() if c > 1}


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_every_script_on_the_served_page_parses(tmp_path):
    """The parse test above covers the assurance scripts only; the page also carries the
    runner-era console script (about 190 KB), which nothing parsed."""
    import re

    from conjecture_behaviour_runner.ui_server import _html_page

    html = _html_page().decode("utf-8")
    bodies = [b for a, b in re.findall(r"<script([^>]*)>(.*?)</script>", html, flags=re.S)
              if "src=" not in a and b.strip()]
    assert len(bodies) >= 2
    for i, body in enumerate(bodies):
        f = tmp_path / f"page_{i}.js"
        f.write_text(body, encoding="utf-8")
        r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
        assert r.returncode == 0, f"script {i}: {r.stderr[-800:]}"
