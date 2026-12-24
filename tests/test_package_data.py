"""Every data file in the package is shipped by the release.

0.1.8 was built without knowledge/library/: package-data said "knowledge/*", which
does not reach a subdirectory, so an installed Conjecture loaded no library failure
modes while an editable install read them from the source tree and hid the gap.
"""
from __future__ import annotations

import fnmatch
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"


def _shipped(rel: Path, package_data: dict[str, list[str]]) -> bool:
    for package, globs in package_data.items():
        try:
            inside = rel.relative_to(Path(*package.split(".")))
        except ValueError:
            continue
        text = inside.as_posix()
        # A setuptools glob's * stays inside one directory, so the depth must match too.
        if any(fnmatch.fnmatch(text, g) and text.count("/") == g.count("/") for g in globs):
            return True
    return False


def test_every_data_file_is_in_package_data() -> None:
    package_data = tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["setuptools"]["package-data"]
    unshipped = [
        f.relative_to(SRC).as_posix()
        for f in (SRC / "conjecture_behaviour_runner").rglob("*")
        if f.is_file() and f.suffix not in {".py", ".pyc"} and "__pycache__" not in f.parts
        and not _shipped(f.relative_to(SRC), package_data)
    ]
    assert unshipped == [], f"not shipped by the release: {unshipped}"
