"""The console's ES modules (ADR 0001, stage B): every view the classic scripts hand to a module is
one main.js registers, and every module the page imports is shipped."""
from __future__ import annotations

import re
from pathlib import Path

CONSOLE = Path(__file__).resolve().parents[1] / "src" / "conjecture_behaviour_runner" / "static" / "console"


def test_the_bridge_names_exactly_the_views_main_registers():
    boot = (CONSOLE / "js" / "boot.js").read_text(encoding="utf-8")
    names = set(re.findall(r"'([a-z-]+)'", re.search(r"names: \[([^\]]*)\]", boot).group(1)))
    main = (CONSOLE / "js" / "main.js").read_text(encoding="utf-8")
    registered = re.search(r"const views = \{([^}]*)\}", main).group(1)
    keys = {k.strip().split(":")[0].strip().strip("'") for k in registered.split(",") if k.strip()}
    assert names == keys


def test_every_relative_import_resolves_to_a_shipped_file():
    for f in (CONSOLE / "js").rglob("*.js"):
        for target in re.findall(r"^import .* from '(\.[^']+)';", f.read_text(encoding="utf-8"), re.M):
            assert (f.parent / target).resolve().is_file(), f"{f.name} imports {target}, which is missing"


def test_modules_add_no_window_globals_beyond_the_bridge():
    for f in [*(CONSOLE / "js" / "lib").rglob("*.js"), *(CONSOLE / "js" / "views").rglob("*.js")]:
        assert not re.search(r"\bwindow\.\w+\s*=", f.read_text(encoding="utf-8")), f
