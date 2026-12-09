"""The stack inventory: read from a repository's own manifests, written as CycloneDX, and current
exactly when nothing it was read from has changed and no manifest has appeared."""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from conjecture_behaviour_runner import project_init as pi
from conjecture_behaviour_runner import stack
from conjecture_behaviour_runner.registry import load_project


def _w(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _repo(root: Path) -> Path:
    _w(root / "requirements.txt", "# api\nfastapi==0.110.0\nsqlalchemy>=2  # orm\n-r other.txt\nnot-a-known-lib==1.0\n")
    _w(root / "web" / "package.json", json.dumps({"dependencies": {"next": "^15.0.0", "react": "19.0.0"},
                                                    "devDependencies": {"typescript": "5.5.0"}}))
    _w(root / "Dockerfile", "FROM python:3.12-slim AS base\nFROM base AS runtime\nRUN true\n")
    _w(root / "Dockerfile.web", "FROM node:22-alpine\n")
    _w(root / "docker-compose.yml", yaml.safe_dump({"services": {
        "api": {"build": {"context": ".", "dockerfile": "Dockerfile"}},
        "db": {"image": "docker.io/library/postgres:16"}}}))
    _w(root / "infra" / "main.tf", 'provider "aws" {}\nresource "aws_ecs_service" "a" {}\nresource "aws_db_instance" "b" {}\n'
                                   'resource "aws_ecs_task_definition" "c" {}\n')
    _w(root / "node_modules" / "x" / "package.json", json.dumps({"dependencies": {"left-pad": "1"}}))
    return root


def test_a_scan_reads_every_kind_of_manifest_and_names_each_part_by_its_role(tmp_path):
    inv = stack.load_dict(stack.scan(_repo(tmp_path), "Demo"))
    by = {(c["ecosystem"], c["name"]): c for c in inv["components"]}
    assert by[("pypi", "fastapi")]["role"] == "web_framework" and by[("pypi", "fastapi")]["version"] == "0.110.0"
    assert by[("pypi", "sqlalchemy")]["role"] == "orm"
    assert by[("pypi", "not-a-known-lib")]["role"] is None          # inventoried, with no role
    assert by[("npm", "typescript")]["dev"] and not by[("npm", "next")]["dev"]
    assert ("docker", "base") not in by and by[("docker", "python")]["version"] == "3.12-slim"
    assert by[("docker", "postgres")]["role"] == "database"         # registry and library/ dropped
    assert by[("terraform", "aws_ecs_service")]["service"] == "AWS ECS"
    assert not any(n == "left-pad" for _, n in by)                  # node_modules is never read
    units = {c["name"]: c["dockerfile"] for c in inv["components"] if c["type"] == "application"}
    assert units == {"api": "Dockerfile", "web": "Dockerfile.web"}  # a Dockerfile no service builds is a unit
    layers = {L["key"]: [i["name"] for i in L["items"]] for L in stack.summary(inv)}
    assert layers["cloud"] == ["AWS ECS"] and "AWS RDS" in layers["data"]  # resources roll up to the service


def test_an_inventory_is_current_until_a_manifest_changes_appears_or_goes(tmp_path):
    root = _repo(tmp_path)
    assert stack.write(root / "assurance/stack.cdx.json", stack.scan(root))
    assert not stack.write(root / "assurance/stack.cdx.json", stack.scan(root))  # same stack: no rewrite
    inv = stack.load(root / "assurance/stack.cdx.json")
    assert stack.freshness(root, inv)["state"] == "current"
    _w(root / "requirements.txt", "fastapi==0.111.0\n")
    _w(root / "worker" / "Dockerfile", "FROM python:3.12-slim\n")
    (root / "Dockerfile.web").unlink()
    f = stack.freshness(root, inv)
    assert f == {"state": "stale", "changed": ["requirements.txt"], "added": ["worker/Dockerfile"], "removed": ["Dockerfile.web"]}


def test_an_inventory_from_another_tool_is_read_but_its_freshness_cannot_be_checked(tmp_path):
    _w(tmp_path / "sbom.json", json.dumps({"bomFormat": "CycloneDX", "specVersion": "1.6",
                                            "metadata": {"timestamp": "2026-01-01T00:00:00Z", "tools": {"components": [{"name": "syft"}]}},
                                            "components": [{"type": "library", "name": "flask", "purl": "pkg:pypi/flask@3.0.0"}]}))
    d = stack.describe(tmp_path, "sbom.json")
    assert d["components"] == 1 and d["generated_by"] == "syft" and d["freshness"]["state"] == "unknown"
    _w(tmp_path / "bad.json", json.dumps({"spdxVersion": "SPDX-2.3"}))
    assert "not a CycloneDX inventory" in stack.describe(tmp_path, "bad.json")["problem"]


def test_a_project_declares_its_inventory_and_a_missing_one_is_a_problem(tmp_path):
    _w(tmp_path / "conjecture.yaml", "system: s\nstack: {path: assurance/stack.cdx.json, exclude: [vendor]}\n")
    p = load_project(tmp_path / "conjecture.yaml")
    assert p.stack == {"path": "assurance/stack.cdx.json", "exclude": ["vendor"]}
    assert any("stack assurance/stack.cdx.json: file not found" in x for x in p.problems)


def test_initialization_writes_the_stack_with_the_project_and_the_preview_authorizes_it(tmp_path, monkeypatch):
    ws = tmp_path / "ws"
    _repo(ws / "repo")
    (ws / "repo" / ".git").mkdir()
    (tmp_path / "console").mkdir()
    monkeypatch.setenv("CONJECTURE_WORKSPACE_ROOTS", str(ws))
    monkeypatch.delenv("CONJECTURE_DATABASE_URL", raising=False)
    monkeypatch.chdir(tmp_path / "console")
    plan = pi.plan_init(str(ws / "repo"), project="demo")
    assert plan["ok"], plan["problems"]
    assert plan["digest"] == pi.plan_init(str(ws / "repo"), project="demo")["digest"]  # the time it was read is not signed
    assert {f["path"] for f in plan["files"]} >= {"conjecture.yaml", "assurance/stack.cdx.json"}
    out = pi.initialize(str(ws / "repo"), plan["digest"], project="demo", door="console")
    assert out["ok"] and "assurance/stack.cdx.json" in out["written"]
    p = load_project(ws / "repo" / "conjecture.yaml")
    assert p.problems == [] and p.stack["path"] == "assurance/stack.cdx.json"
    assert stack.describe(p.root, p.stack["path"])["freshness"]["state"] == "current"


def test_a_compose_file_in_a_subfolder_builds_its_dockerfile_from_the_build_context(tmp_path):
    # deploy/docker-compose.yml with context: .. and dockerfile: deploy/Dockerfile builds
    # <repo>/deploy/Dockerfile: one unit, not a second one named after the folder.
    _w(tmp_path / "deploy" / "Dockerfile", "FROM python:3.12-slim\n")
    _w(tmp_path / "deploy" / "docker-compose.yml", yaml.safe_dump({"services": {
        "conjecture": {"build": {"context": "..", "dockerfile": "deploy/Dockerfile"}}}}))
    _w(tmp_path / "tools" / "docker-compose.yml", yaml.safe_dump({"services": {"tool": {"build": "."}}}))
    _w(tmp_path / "tools" / "Dockerfile", "FROM alpine:3\n")
    inv = stack.load_dict(stack.scan(tmp_path, "Demo"))
    units = {c["name"]: c["dockerfile"] for c in inv["components"] if c["type"] == "application"}
    assert units == {"conjecture": "deploy/Dockerfile", "tool": "tools/Dockerfile"}
