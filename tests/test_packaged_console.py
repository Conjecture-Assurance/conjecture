"""The console ships in the distribution: built as a wheel and installed with nothing from the source
tree, the page and every file it loads are there and served (ADR 0001). Slow (it builds a wheel),
so it runs where pip can build without the network."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

PROBE = r"""
import io, json, re, sys
from conjecture_behaviour_runner import ui_server
shell = ui_server._html_page().decode()
referenced = re.findall(r'(?:src|href)="/static/console/([^"]+)"', shell)
d = ui_server._console_dir()
assets = sorted({*referenced, *(p.relative_to(d).as_posix() for p in d.rglob("*") if p.suffix in (".css", ".js"))})
class H:
    def __init__(self): self.wfile, self.code = io.BytesIO(), None
    def send_response(self, c): self.code = c
    def send_header(self, *a): pass
    def end_headers(self): pass
served = {}
for a in assets:
    h = H(); ok = ui_server._serve_console_asset(h, a); served[a] = (ok, h.code, len(h.wfile.getvalue()))
print(json.dumps({"file": ui_server.__file__, "assets": served, "referenced": referenced}))
"""


def test_the_installed_wheel_serves_the_console(tmp_path):
    # Built from a copy: pip leaves build/ beside the source, which must not land in the repository.
    src = tmp_path / "source"
    src.mkdir()
    for name in ("pyproject.toml", "README.md", "LICENSE"):
        shutil.copy(ROOT / name, src / name)
    shutil.copytree(ROOT / "src", src / "src", ignore=shutil.ignore_patterns("*.egg-info", "__pycache__"))
    wheels = tmp_path / "wheels"
    r = subprocess.run([sys.executable, "-m", "pip", "wheel", "--no-deps", "--no-build-isolation", "-q",
                        "-w", str(wheels), str(src)], capture_output=True, text=True)
    if r.returncode != 0:
        pytest.skip(f"cannot build a wheel here: {r.stderr[-300:]}")
    wheel = next(wheels.glob("*.whl"))
    target = tmp_path / "target"
    subprocess.run([sys.executable, "-m", "pip", "install", "--no-deps", "-q", "--target", str(target), str(wheel)],
                   check=True, capture_output=True)
    r = subprocess.run([sys.executable, "-I", "-c", f"import sys; sys.path.insert(0, {str(target)!r})\n" + PROBE],
                       capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode == 0, r.stderr[-1500:]
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert out["file"].startswith(str(target)), out["file"]
    console = ROOT / "src" / "conjecture_behaviour_runner" / "static" / "console"
    shipped = {p.relative_to(console).as_posix() for p in console.rglob("*") if p.suffix in (".css", ".js")}
    assert set(out["referenced"]) <= shipped
    assert "js/main.js" in shipped and "js/views/evidence/verdicts.js" in shipped
    assert set(out["assets"]) == shipped, "every stylesheet and module in the source is in the wheel"
    assert all(ok and code == 200 and size > 0 for ok, code, size in out["assets"].values()), out["assets"]
