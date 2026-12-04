"""Every relative link and #anchor in the package's Markdown resolves.

12-04: the README rewrite for the assurance platform broke four anchors in docs/, and SPEC already
had two broken ones. Nothing noticed, because nothing checked. Anchors follow GitHub's heading
slugs: lower case, punctuation dropped, spaces to hyphens, a repeated heading numbered -1, -2, ...
"""
from __future__ import annotations

import re
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parents[1]
SKIP_PARTS = {"node_modules", ".git", "__pycache__", "build", ".pytest_cache"}
FENCE = re.compile(r"```.*?```", re.S)
LINK = re.compile(r"\]\(([^)\s]+)\)")


def _slug(heading: str) -> str:
    heading = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading).replace("`", "").replace("*", "")
    heading = re.sub(r"<[^>]+>", "", heading.strip().lower())
    return "".join(ch for ch in heading if ch.isalnum() or ch in "-_ ").replace(" ", "-")


def _anchors(md: Path) -> set[str]:
    out, seen, in_code = set(), {}, False
    for line in md.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            in_code = not in_code
            continue
        m = None if in_code else re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            s = _slug(m.group(2))
            n = seen.get(s, 0)
            seen[s] = n + 1
            out.add(s if n == 0 else f"{s}-{n}")
    return out


def _markdown_files():
    for md in sorted(PKG_ROOT.rglob("*.md")):
        if not SKIP_PARTS.intersection(md.relative_to(PKG_ROOT).parts):
            yield md


def test_every_relative_link_and_anchor_resolves():
    broken = []
    for md in _markdown_files():
        for m in LINK.finditer(FENCE.sub("", md.read_text(encoding="utf-8"))):
            target = m.group(1)
            if re.match(r"^(https?:|mailto:)", target):
                continue
            path, _, frag = target.partition("#")
            dest = (md.parent / path).resolve() if path else md
            rel = md.relative_to(PKG_ROOT).as_posix()
            if not dest.exists():
                broken.append(f"{rel}: no file at {target}")
            elif frag and dest.suffix == ".md" and frag not in _anchors(dest):
                broken.append(f"{rel}: no heading for {target}")
    assert not broken, "\n".join(broken)
