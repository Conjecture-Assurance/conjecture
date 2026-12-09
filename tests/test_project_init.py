"""Initialize a new project or register an existing one: the rules the console and the CLI share.

The user selects the repository; the files are previewed; nothing is written until the preview's
digest authorizes it; nothing existing is overwritten; the configuration is validated before it is
written; every attempt is recorded as an operation; nothing is committed.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from conjecture_behaviour_runner import project_init as pi
from conjecture_behaviour_runner.registry import load_project


@pytest.fixture()
def ws(tmp_path, monkeypatch):
    """A workspace root holding one repository, and the console's own project elsewhere."""
    root = tmp_path / "ws"
    (root / "repo" / ".git").mkdir(parents=True)
    (root / "repo" / "app").mkdir()
    console = tmp_path / "console"
    console.mkdir()
    monkeypatch.setenv("CONJECTURE_WORKSPACE_ROOTS", str(root))
    monkeypatch.delenv("CONJECTURE_DATABASE_URL", raising=False)
    monkeypatch.chdir(console)
    return root


def _ops(console: Path) -> list[dict]:
    """The operations recorded for the console's folder, oldest first (the installation's database)."""
    from conjecture_behaviour_runner.ledger import operations
    assert Path.cwd().resolve() == console.resolve()
    return list(reversed(operations(limit=10000)))


def test_the_preview_writes_nothing_and_the_authorized_preview_is_what_is_written(ws: Path) -> None:
    plan = pi.plan_init(str(ws / "repo"), project="demo", scope={"include": ["app"], "surfaces": [{"name": "Chat"}]})
    assert plan["ok"], plan["problems"]
    assert not (ws / "repo" / "conjecture.yaml").exists()
    out = pi.initialize(str(ws / "repo"), plan["digest"], project="demo", scope={"include": ["app"], "surfaces": [{"name": "Chat"}]}, door="console")
    assert out["ok"] and set(out["written"]) == {"conjecture.yaml", "assurance/failure-modes.yaml"}
    for f in plan["files"]:
        assert (ws / "repo" / f["path"]).read_text() == f["content"]
    p = load_project(ws / "repo" / "conjecture.yaml")
    assert p.problems == [] and p.project == "demo" and p.scope["include"] == ["app"]
    assert pi.known_projects()["demo"] == str((ws / "repo" / "conjecture.yaml").resolve())
    assert "committed" in out["note"]  # nothing is committed or pushed


def test_nothing_is_written_without_the_previews_digest(ws: Path) -> None:
    out = pi.initialize(str(ws / "repo"), "not-the-digest", project="demo", door="console")
    assert not out["ok"] and not (ws / "repo" / "conjecture.yaml").exists()
    ops = _ops(Path.cwd())
    assert ops[-1]["operation"] == "project_initialize" and ops[-1]["ok"] is False and ops[-1]["door"] == "console"


def test_an_existing_configuration_is_never_overwritten(ws: Path) -> None:
    (ws / "repo" / "conjecture.yaml").write_text("project: theirs\n")
    plan = pi.plan_init(str(ws / "repo"))
    assert not plan["ok"] and plan["existing"] and "register the existing project" in plan["problems"][0]
    assert (ws / "repo" / "conjecture.yaml").read_text() == "project: theirs\n"


def test_an_existing_starter_registry_is_kept_and_said_so(ws: Path) -> None:
    reg = ws / "repo" / "assurance" / "failure-modes.yaml"
    reg.parent.mkdir()
    mine = "entries:\n  - {id: mine, failure_mode: Mine, law: It holds., dimension: cognition}\n"
    reg.write_text(mine)
    plan = pi.plan_init(str(ws / "repo"), project="demo")
    assert plan["kept"] == ["assurance/failure-modes.yaml"]
    assert [f["path"] for f in plan["files"]] == ["conjecture.yaml"]
    assert pi.initialize(str(ws / "repo"), plan["digest"], project="demo", door="cli")["ok"]
    assert reg.read_text() == mine


@pytest.mark.parametrize("where, says", [
    ("outside", "not in a workspace"),
    ("notrepo", "is not in a repository"),
    ("missing", "is not a directory"),
])
def test_the_target_must_be_a_repository_inside_the_workspace(ws: Path, tmp_path: Path, where: str, says: str) -> None:
    (tmp_path / "outside" / ".git").mkdir(parents=True)
    (ws / "notrepo").mkdir()
    target = {"outside": tmp_path / "outside", "notrepo": ws / "notrepo", "missing": ws / "missing"}[where]
    plan = pi.plan_init(str(target))
    assert not plan["ok"] and says in plan["problems"][0]


def test_a_symlink_cannot_carry_the_target_outside_the_workspace(ws: Path, tmp_path: Path) -> None:
    (tmp_path / "elsewhere" / ".git").mkdir(parents=True)
    (ws / "link").symlink_to(tmp_path / "elsewhere")
    assert "not in a workspace" in pi.plan_init(str(ws / "link"))["problems"][0]


def test_the_configuration_is_validated_before_writing(ws: Path) -> None:
    plan = pi.plan_init(str(ws / "repo"), project="Bad Name!", scope={"include": ["../escape"]})
    assert not plan["ok"]
    assert any("lowercase letters" in p for p in plan["problems"])
    plan = pi.plan_init(str(ws / "repo"), project="demo", scope={"include": ["../escape"]})
    assert any("outside the repository" in p for p in plan["problems"])
    assert not (ws / "repo" / "conjecture.yaml").exists()


def test_register_validates_an_existing_project_and_writes_nothing_into_it(ws: Path) -> None:
    assert pi.plan_register(str(ws / "repo"))["missing"]
    plan = pi.plan_init(str(ws / "repo"), project="demo")
    pi.initialize(str(ws / "repo"), plan["digest"], project="demo", door="cli")
    before = {p: p.read_bytes() for p in (ws / "repo").rglob("*") if p.is_file()}
    reg = pi.plan_register(str(ws / "repo"))
    assert reg["ok"] and reg["project"] == "demo"
    assert not pi.register(str(ws / "repo"), "stale", door="console")["ok"]
    out = pi.register(str(ws / "repo"), reg["digest"], door="console")
    assert out["ok"] and out["synced"] is False
    assert {p: p.read_bytes() for p in (ws / "repo").rglob("*") if p.is_file()} == before
    assert [o["operation"] for o in _ops(Path.cwd())][-2:] == ["project_register", "project_register"]


def test_the_profile_holds_only_the_capabilities_answered(ws: Path) -> None:
    repo = ws / "repo"
    plan = pi.plan_init(str(repo), capabilities={"conversational_interaction": True, "modifies_source_code": False,
                                                 "operates_autonomously": None})
    assert plan["ok"], plan["problems"]
    cfg = yaml.safe_load(plan["files"][0]["content"])
    assert cfg["profile"]["capabilities"] == {"conversational_interaction": True, "modifies_source_code": False}
    bad = pi.plan_init(str(repo), capabilities={"reads_minds": True, "conversational_interaction": "maybe"})
    assert not bad["ok"]
    assert any("reads_minds" in x for x in bad["problems"]) and any("conversational_interaction" in x for x in bad["problems"])


def test_the_cli_passes_the_same_scope_as_the_console(ws: Path, capsys) -> None:
    from conjecture_behaviour_runner.cli import main
    rc = main(["registry", "init", "--dir", str(ws / "repo"), "--name", "demo", "--include", "app",
               "--surface", "Chat", "--capability", "conversational_interaction=true", "--yes"])
    assert rc == 0, capsys.readouterr()
    p = load_project(ws / "repo" / "conjecture.yaml")
    assert p.scope["include"] == ["app"] and [s["name"] for s in p.scope["surfaces"]] == ["Chat"]
    assert p.profile["capabilities"] == {"conversational_interaction": True}


def test_a_project_may_be_a_folder_of_a_repository(ws: Path) -> None:
    (ws / "repo" / "packages" / "svc").mkdir(parents=True)
    plan = pi.plan_init(str(ws / "repo" / "packages" / "svc"), project="svc")
    assert plan["ok"], plan["problems"]


def _initialized(ws: Path, name: str = "demo") -> Path:
    plan = pi.plan_init(str(ws / "repo"), project=name)
    assert pi.initialize(str(ws / "repo"), plan["digest"], project=name, door="cli")["ok"]
    return ws / "repo" / "conjecture.yaml"


def test_a_rename_is_previewed_then_changes_the_file_and_the_known_projects_together(ws: Path) -> None:
    f = _initialized(ws)
    before = f.read_text()
    plan = pi.plan_rename("demo", "demo-runner")
    assert plan["ok"], plan["problems"]
    assert f.read_text() == before  # the preview writes nothing
    assert pi.rename("demo", "demo-runner", "not-the-digest", door="cli")["ok"] is False
    out = pi.rename("demo", "demo-runner", plan["digest"], door="console")
    assert out["ok"] and out["was"] == "demo" and out["project"] == "demo-runner"
    assert load_project(f).project == "demo-runner"
    assert f.read_text().replace("project: demo-runner", "project: demo") == before  # only that line changed
    assert set(pi.known_projects()) == {"demo-runner"}
    from conjecture_behaviour_runner.ledger import _dir
    assert not (_dir() / pi.KNOWN_PROJECTS).exists(), "the list is kept in the installation's database"
    assert [o for o in _ops(Path.cwd()) if o.get("operation") == "project_rename" and o.get("ok")]


def test_a_rename_refuses_an_unknown_project_a_bad_name_and_a_taken_one(ws: Path) -> None:
    _initialized(ws)
    assert not pi.plan_rename("nope", "x")["ok"]
    assert not pi.plan_rename("demo", "Not A Slug")["ok"]
    assert not pi.plan_rename("demo", "demo")["ok"]
    (ws / "other" / ".git").mkdir(parents=True)
    plan = pi.plan_init(str(ws / "other"), project="taken")
    pi.initialize(str(ws / "other"), plan["digest"], project="taken", door="cli")
    assert "already a project" in " ".join(pi.plan_rename("demo", "taken")["problems"])


def test_the_cli_renames_through_the_same_service(ws: Path) -> None:
    from conjecture_behaviour_runner.cli import main
    _initialized(ws)
    assert main(["registry", "rename", "demo", "--to", "demo2", "--yes"]) == 0
    assert set(pi.known_projects()) == {"demo2"}


def test_a_rename_is_refused_at_preview_when_the_file_cannot_be_written(ws: Path) -> None:
    f = _initialized(ws)
    f.chmod(0o444)
    try:
        plan = pi.plan_rename("demo", "demo2")
        assert not plan["ok"] and "cannot be written" in " ".join(plan["problems"])
    finally:
        f.chmod(0o644)


# ── a project initialized from the project file a coding agent proposed ─────────────────────────

def _agent_proposes(repo: Path, monkeypatch, content: str) -> str:
    """What an adopting agent does in a repository with no project file: propose one."""
    from conjecture_behaviour_runner.agent_api import call
    monkeypatch.chdir(repo)
    out = call("propose", {"kind": "project_file", "payload": {"content": content},
                           "rationale": "framed from the code", "evidence": ["app"], "author": "agent"})
    assert out["ok"] and "--from-proposal" in out["next"], out
    return out["id"]


def test_a_person_initializes_the_project_from_an_agents_proposal(ws: Path, monkeypatch) -> None:
    repo = ws / "repo"
    pid = _agent_proposes(repo, monkeypatch, "project: demo\nsystem: Demo\nrisk_registries: [agentic_ai]\n"
                                             "profile:\n  capabilities: {operates_across_tenants: false}\n")
    starter = pi.plan_init(str(repo))
    assert [x["id"] for x in starter["pending_proposals"]] == [pid]      # the starter preview offers it
    plan = pi.plan_init(str(repo), proposal=pid)
    assert plan["ok"], plan["problems"]
    assert [f["path"] for f in plan["files"]] == ["conjecture.yaml"] and plan["proposal"]["author"] == "agent"
    assert not (repo / "conjecture.yaml").exists()                       # the preview writes nothing
    refused = pi.initialize(str(repo), plan["digest"], proposal=pid, door="cli")
    assert not refused["ok"] and not (repo / "conjecture.yaml").exists()  # accepting needs a named person
    out = pi.initialize(str(repo), plan["digest"], proposal=pid, decided_by="Jane", door="cli")
    assert out["ok"], out
    assert load_project(repo / "conjecture.yaml").risk_registries == ["agentic_ai"]
    from conjecture_behaviour_runner import proposal_store
    rec = proposal_store.get(repo, pid)
    assert (rec["status"], rec["decided_by"], rec["applied_to"]) == ("applied", "Jane", "conjecture.yaml")
    assert pi.known_projects()["demo"] == str((repo / "conjecture.yaml").resolve())


def test_a_proposed_project_file_that_does_not_load_clean_is_not_written(ws: Path, monkeypatch) -> None:
    repo = ws / "repo"
    pid = _agent_proposes(repo, monkeypatch, "project: demo\nsystem: Demo\nprofile:\n  capabilities: {persistent_state: true}\n")
    plan = pi.plan_init(str(repo), proposal=pid)
    assert not plan["ok"] and any("persistent_state" in p for p in plan["problems"])
    assert not pi.initialize(str(repo), plan["digest"], proposal=pid, decided_by="Jane", door="cli")["ok"]
    assert not (repo / "conjecture.yaml").exists()


def test_register_with_no_file_offers_a_pending_proposal(tmp_path, monkeypatch):
    """Pointing register at a repository with no project file, where an agent proposed one, says so
    and lists the proposal instead of only saying the file is missing."""
    import json as _json

    from conjecture_behaviour_runner import project_init as pi

    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    d = repo / ".conjecture" / "proposals"
    d.mkdir(parents=True)
    (d / "prop_1_project_file_1.json").write_text(_json.dumps({
        "id": "prop_1_project_file_1", "kind": "project_file", "status": "proposed", "author": "agent",
        "proposed_at": "2026-12-08T00:00:00Z", "payload": {"content": "project: x\nsystem: X\n"}}), encoding="utf-8")
    monkeypatch.setenv("CONJECTURE_WORKSPACE_ROOTS", str(tmp_path))
    plan = pi.plan_register(str(repo))
    assert not plan["ok"]
    assert [p["id"] for p in plan["pending_proposals"]] == ["prop_1_project_file_1"]
    assert "proposed" in plan["problems"][0]


def test_a_project_list_kept_as_a_file_is_imported_once_and_the_file_kept(ws: Path) -> None:
    import json

    from conjecture_behaviour_runner.ledger import _dir
    f = _initialized(ws)
    kf = _dir() / pi.KNOWN_PROJECTS
    kf.parent.mkdir(parents=True, exist_ok=True)
    kf.write_text(json.dumps({"demo": "/stale/conjecture.yaml", "older": str(ws / "older" / "conjecture.yaml"),
                              "../bad": "/x"}))
    out = pi.import_known_file()
    assert out["found"] == 2 and out["imported"] == 1, out
    known = pi.known_projects()
    assert known["demo"] == str(f.resolve()), "the database's entry wins over the file's"
    assert known["older"] == str(ws / "older" / "conjecture.yaml") and "../bad" not in known
    assert pi.import_known_file()["imported"] == 0 and kf.is_file()
