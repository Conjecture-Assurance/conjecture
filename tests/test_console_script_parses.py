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
