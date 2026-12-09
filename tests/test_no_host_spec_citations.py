"""Package source cites no section of the host's specification.

The package's own specification (docs/SPEC.md) has sections 0 to 8. A citation of a higher section
number points into a document that is not in this package, so a reader of the public tree cannot
follow it. Thirty-one such citations were removed once and five came back in a single change,
because nothing failed when they did.

What this cannot see: a host document cited with a section number of 8 or lower looks, by number,
like a citation of the package's own SPEC. The console's quality-program panels still cite one (a
taxonomy's section 2.4); it goes when those panels stop quoting host doctrine.
"""
from __future__ import annotations

import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
SPEC = Path(__file__).resolve().parents[1] / "docs" / "SPEC.md"
_CITATION = re.compile(r"§\s*(\d+)")
_SUFFIXES = {".py", ".md", ".yaml", ".yml", ".json", ".html", ".js", ".txt"}


def _highest_own_section() -> int:
    numbers = [int(m.group(1)) for m in re.finditer(r"^##\s+(\d+)", SPEC.read_text(encoding="utf-8"), re.M)]
    return max(numbers)


def test_the_package_spec_has_the_sections_this_test_assumes():
    # If the package's own spec grows past section 8, this test must still allow citing it.
    assert _highest_own_section() >= 8


def test_package_source_cites_no_section_outside_the_package():
    own = _highest_own_section()
    # A section cited beside the name of a document the package ships in docs/ is one a reader can
    # open: "console-assurance-lifecycle.md §9".
    shipped = {p.stem for p in (SPEC.parent).glob("*.md")} - {"SPEC"}
    found = []
    for path in sorted(SRC.rglob("*")):
        if not path.is_file() or path.suffix not in _SUFFIXES:
            continue
        for n, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for m in _CITATION.finditer(line):
                if int(m.group(1)) > own and not any(f"{d}.md" in line for d in shipped):
                    found.append(f"{path.relative_to(SRC)}:{n}: {line.strip()[:120]}")
    assert not found, "section citations a public reader cannot open:\n" + "\n".join(found)
