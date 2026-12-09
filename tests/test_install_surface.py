"""What a bare install can run, and what needs an extra.

12-04: on a bare install (`pip install conjecture-behaviour-runner`, no extras) four of five
platform commands — `registry check`, `gate`, `ontology check`, `skill list` — died with
`ModuleNotFoundError: yaml`, because PyYAML was only in the `[scenarios]` and `[platform]`
extras while the project file, registries, packs, vocabulary, criteria and skills are all YAML.
A release gate in CI should not need PostgreSQL drivers to read a JUnit file.

The rule this file holds: a third-party import outside an extra's home is a base dependency;
an extra's home imports only base dependencies and that extra's own. And a command that needs
an absent extra says which one, instead of a traceback.
"""
from __future__ import annotations

import ast
import re
import sys
import tomllib
from pathlib import Path

import pytest

PKG_ROOT = Path(__file__).resolve().parents[1]
SRC = PKG_ROOT / "src" / "conjecture_behaviour_runner"

# Import name -> distribution name (normalised). A new third-party import must be added here,
# which is the moment to decide whether it is a base dependency or an extra's.
DISTRIBUTION = {
    "yaml": "pyyaml",
    "pydantic": "pydantic",
    "sqlalchemy": "sqlalchemy",
    "alembic": "alembic",
    "psycopg2": "psycopg2-binary",
    "deepeval": "deepeval",
    "conversation_control_plane": "conversation-control-plane",
}

# Where each extra's code lives. Everything else must run on the base install.
EXTRA_HOMES = {
    "store/": "platform",
    "contrib/control_plane.py": "control-plane",
    "contrib/deepeval_judge.py": "deepeval",
    "experimental/": "scenarios",
}


def _dist(req: str) -> str:
    return re.split(r"[<>=!~\[; ]", req, maxsplit=1)[0].strip().lower().replace("_", "-")


def _declared() -> tuple[set[str], dict[str, set[str]]]:
    project = tomllib.loads((PKG_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    base = {_dist(r) for r in project["dependencies"]}
    extras = {k: {_dist(r) for r in v} for k, v in project.get("optional-dependencies", {}).items()}
    return base, extras


def _third_party_imports(path: Path) -> set[str]:
    out = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names = [node.module]
        else:
            continue
        for name in names:
            top = name.split(".")[0]
            if top not in sys.stdlib_module_names and top != "conjecture_behaviour_runner":
                out.add(top)
    return out


def _home(rel: str) -> str | None:
    return next((extra for prefix, extra in EXTRA_HOMES.items() if rel.startswith(prefix)), None)


def test_every_third_party_import_is_declared_where_it_is_needed():
    base, extras = _declared()
    for extra in set(EXTRA_HOMES.values()):
        assert extra in extras, f"EXTRA_HOMES names [{extra}], which pyproject does not declare"
    wrong = []
    for path in sorted(SRC.rglob("*.py")):
        rel = path.relative_to(SRC).as_posix()
        home = _home(rel)
        for name in sorted(_third_party_imports(path)):
            dist = DISTRIBUTION.get(name)
            if dist is None:
                wrong.append(f"{rel}: imports {name!r}, which is not registered in DISTRIBUTION")
            elif dist not in base and (home is None or dist not in extras[home]):
                where = "the base install" if home is None else f"base or [{home}]"
                wrong.append(f"{rel}: imports {name} ({dist}), which {where} does not provide")
    assert not wrong, "\n".join(wrong)


@pytest.mark.parametrize("argv, missing, purge", [
    (["db", "upgrade"], "psycopg2", ()),
    (["registry", "sync"], "psycopg2", ("conjecture_behaviour_runner.store.sync",)),
])
def test_a_store_command_without_the_extra_says_how_to_install_it(tmp_path, monkeypatch, capsys,
                                                                   argv, missing, purge):
    """SQLite needs nothing extra; PostgreSQL needs its driver, and the command says how to get it."""
    from conjecture_behaviour_runner import cli

    (tmp_path / "conjecture.yaml").write_text("project: demo\nsystem: Demo\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CONJECTURE_DATABASE_URL", "postgresql+psycopg2://u:p@127.0.0.1:1/x")
    monkeypatch.setitem(sys.modules, missing, None)      # `import <missing>` now raises
    for mod in purge:
        monkeypatch.delitem(sys.modules, mod, raising=False)
    code = cli.main(argv)
    err = capsys.readouterr().err
    assert code == 2
    assert "[platform]" in err and missing in err


def test_naming_the_installation_writes_nothing_when_the_database_is_configured(tmp_path, monkeypatch):
    # A container whose database is a URL may have no writable home (bot0-conjecture: HOME=/).
    from conjecture_behaviour_runner import installation

    monkeypatch.setenv("CONJECTURE_HOME", str(tmp_path / "not-created"))
    monkeypatch.setenv("CONJECTURE_DATABASE_URL", "postgresql+psycopg2://" + "db:5432/conjecture")
    d = installation.describe()
    assert d["engine"] == "postgresql"
    assert not (tmp_path / "not-created").exists()
