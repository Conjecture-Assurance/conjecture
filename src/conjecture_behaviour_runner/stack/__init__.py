"""The system's technology stack, inventoried from the files that define it.

``scan`` reads a repository's own manifests — Python requirements and pyproject files, npm
package files, Dockerfiles, Docker Compose files and Terraform — and writes a CycloneDX 1.5
inventory.

Packages can instead come from cdxgen (``packages="cdxgen"``, or ``stack: {packages: cdxgen}`` in
conjecture.yaml), which resolves lockfiles and so names every installed package, direct or not;
Conjecture's own readers then keep only what cdxgen does not do — container images, deployment
units, cloud resources — and add the role each known component plays. The package readers here
stay as the fallback for a machine without Node, and are not extended: package resolution is
cdxgen's job. It reads identifiers (package names, image names, resource types), never prose, and
records a fingerprint of every file it read. ``load`` reads any CycloneDX JSON inventory, ours or
one written by syft or cdxgen, and ``freshness`` compares the recorded fingerprints with the files
as they are now: an inventory is current exactly when nothing it was read from has changed and no
new manifest has appeared. Nothing has to run on a schedule to know that.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
import uuid
from pathlib import Path
from typing import Any, Optional

ROLES = ("web_framework", "app_server", "ui_framework", "orm", "database_driver", "migrations", "vector_store",
         "llm_sdk", "agent_framework", "agent_protocol", "rpc", "task_queue", "cloud_sdk", "observability",
         "evaluation", "auth", "crypto", "test_framework", "runtime", "database", "cache", "model_server",
         "compute", "storage", "registry", "network", "identity", "secrets", "messaging", "cloud")
# How the console groups a stack: each layer holds roles, in reading order.
LAYERS = (
    ("runtime", "Runtimes and images", ("runtime", "model_server")),
    ("application", "Frameworks and servers", ("web_framework", "app_server", "ui_framework", "rpc", "task_queue")),
    ("ai", "Models and agents", ("llm_sdk", "agent_framework", "agent_protocol", "evaluation")),
    ("data", "Data", ("orm", "database_driver", "migrations", "vector_store", "database", "cache", "storage")),
    ("security", "Identity and secrets", ("auth", "crypto", "identity", "secrets")),
    ("observability", "Observability", ("observability",)),
    ("cloud", "Cloud and network", ("compute", "network", "registry", "messaging", "cloud", "cloud_sdk")),
    ("test", "Testing", ("test_framework",)),
)
MANIFEST_KINDS = ("python_requirements", "pyproject", "npm_package", "dockerfile", "compose", "terraform")
# Read by cdxgen, not by Conjecture: recorded so a change to one makes the inventory stale.
LOCKFILE_KINDS = ("python_lock", "npm_lock")
_LOCKFILES = {"uv.lock": "python_lock", "poetry.lock": "python_lock", "Pipfile.lock": "python_lock",
              "package-lock.json": "npm_lock", "yarn.lock": "npm_lock", "pnpm-lock.yaml": "npm_lock"}
_PACKAGE_KINDS = ("python_requirements", "pyproject", "npm_package")
_SKIP_DIRS = {"node_modules", "__pycache__", "venv", "env", "build", "dist", "site-packages", "vendor"}
_FRAMEWORK_ROLES = {"web_framework", "ui_framework", "agent_framework", "orm"}
_MAX_DEPTH = 4


def _known() -> dict[str, Any]:
    import yaml

    d = yaml.safe_load((Path(__file__).parent / "known.yaml").read_text(encoding="utf-8")) or {}
    for k in ("packages", "images", "resources"):
        d.setdefault(k, {})
    return d


def _sha(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _kind(p: Path) -> Optional[str]:
    n = p.name
    if n in _LOCKFILES:
        return _LOCKFILES[n]
    if (n.startswith("requirements") and n.endswith(".txt")) or n == "requirements.in":
        return "python_requirements"
    if n == "pyproject.toml":
        return "pyproject"
    if n == "package.json":
        return "npm_package"
    if n == "Dockerfile" or n.startswith("Dockerfile.") or n.endswith(".Dockerfile"):
        return "dockerfile"
    if re.fullmatch(r"(docker-)?compose(\.[\w.-]+)?\.ya?ml", n):
        return "compose"
    if n.endswith(".tf"):
        return "terraform"
    return None


def manifests(root: Path, exclude: list[str] | None = None, lockfiles: bool = False) -> list[tuple[str, str]]:
    """Every manifest under ``root`` a scan reads, as (relative path, kind), in a stable order.
    Lockfiles are listed only when ``lockfiles`` (packages come from cdxgen, which reads them)."""
    root = Path(root).resolve()
    ex = [e.strip("/") for e in exclude or [] if e.strip("/")]
    # The walk is kept with the timestamp of every folder it read: a file is added, removed or
    # renamed only by changing its folder's timestamp, so checking those few hundred stats answers
    # "has anything changed?" without reading tens of thousands of entries again.
    key = (str(root), tuple(ex), lockfiles)
    kept = _WALKS.get(key)
    if kept is not None and all(_mtime(d) == t for d, t in kept[0]):
        return list(kept[1])
    out: list[tuple[str, str]] = []
    seen_dirs: list[tuple[str, Optional[int]]] = []

    def walk(d: str, prefix: str, depth: int) -> None:
        # os.scandir and plain strings: a pathlib walk spent seconds on path arithmetic over a large repository
        seen_dirs.append((d, _mtime(d)))
        try:
            with os.scandir(d) as it:
                entries = sorted(it, key=lambda e: e.name)
        except OSError:
            return
        for e in entries:
            rel = prefix + e.name
            if any(rel == x or rel.startswith(x + "/") for x in ex):
                continue
            try:
                is_dir, is_file = e.is_dir(), e.is_file()
            except OSError:
                continue
            if is_dir:
                if depth < _MAX_DEPTH and not e.name.startswith(".") and e.name not in _SKIP_DIRS:
                    walk(e.path, rel + "/", depth + 1)
            elif is_file and (k := _kind(Path(e.name))) and (lockfiles or k not in LOCKFILE_KINDS):
                out.append((rel, k))
    walk(str(root), "", 0)
    _WALKS[key] = (seen_dirs, list(out))
    return out


_WALKS: dict[tuple, tuple[list[tuple[str, Optional[int]]], list[tuple[str, str]]]] = {}


def _mtime(d: str) -> Optional[int]:
    try:
        return os.stat(d).st_mtime_ns
    except OSError:
        return None


# ── readers: one per manifest kind, each returning (ecosystem, name, version, extra) ───────────

_REQ_NAME = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)")


def _python_requirements(text: str) -> list[dict[str, Any]]:
    out = []
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        m = _REQ_NAME.match(line)
        if not m:
            continue
        ver = re.search(r"==\s*([^\s;,]+)", line)
        out.append({"eco": "pypi", "name": m.group(1).lower(), "version": ver.group(1) if ver else ""})
    return out


def _pyproject(text: str) -> list[dict[str, Any]]:
    try:
        import tomllib
    except ImportError:  # Python < 3.11
        return []
    try:
        d = tomllib.loads(text)
    except ValueError:
        return []
    return _python_requirements("\n".join((d.get("project") or {}).get("dependencies") or []))


def _npm_package(text: str) -> list[dict[str, Any]]:
    try:
        d = json.loads(text)
    except ValueError:
        return []
    out = []
    for key, dev in (("dependencies", False), ("devDependencies", True)):
        for name, ver in (d.get(key) or {}).items():
            out.append({"eco": "npm", "name": name, "version": str(ver).lstrip("^~"), "dev": dev})
    return out


def _image(ref: str) -> tuple[str, str]:
    ref = ref.split("@", 1)[0]
    name, _, tag = ref.rpartition(":") if ":" in ref.rsplit("/", 1)[-1] else (ref, "", "")
    parts = name.split("/")
    if len(parts) > 1 and ("." in parts[0] or ":" in parts[0] or parts[0] == "localhost"):
        parts = parts[1:]  # drop the registry host
    if parts and parts[0] == "library":
        parts = parts[1:]
    return "/".join(parts), tag


def _dockerfile(text: str) -> list[dict[str, Any]]:
    out, stages = [], set()
    for line in text.splitlines():
        m = re.match(r"\s*FROM\s+(?:--\S+\s+)*(\S+)(?:\s+AS\s+(\S+))?", line, re.IGNORECASE)
        if not m:
            continue
        ref = m.group(1)
        if ref.lower() not in stages and ref != "scratch" and "$" not in ref:
            name, tag = _image(ref)
            out.append({"eco": "docker", "name": name, "version": tag})
        if m.group(2):
            stages.add(m.group(2).lower())
    return out


def _compose(text: str) -> list[dict[str, Any]]:
    import yaml

    try:
        d = yaml.safe_load(text) or {}
    except yaml.YAMLError:
        return []
    out = []
    for svc, cfg in ((d.get("services") or {}) if isinstance(d, dict) else {}).items():
        cfg = cfg if isinstance(cfg, dict) else {}
        if cfg.get("build"):
            # Compose reads `dockerfile` relative to the build context, not to the compose file.
            b = cfg["build"]
            context = (b.get("context") if isinstance(b, dict) else b) or "."
            dockerfile = (b.get("dockerfile") if isinstance(b, dict) else None) or "Dockerfile"
            out.append({"eco": "unit", "name": str(svc), "version": "",
                        "dockerfile": str(Path(str(context)) / dockerfile)})
        elif cfg.get("image") and "$" not in str(cfg["image"]):
            name, tag = _image(str(cfg["image"]))
            out.append({"eco": "docker", "name": name, "version": tag, "service": str(svc)})
    return out


_TF_RESOURCE = re.compile(r'^\s*resource\s+"([a-z][a-z0-9_]*)"\s+"', re.MULTILINE)


def _terraform(text: str) -> list[dict[str, Any]]:
    return [{"eco": "terraform", "name": t, "version": ""} for t in _TF_RESOURCE.findall(text)]


_READERS = {"python_requirements": _python_requirements, "pyproject": _pyproject, "npm_package": _npm_package,
            "dockerfile": _dockerfile, "compose": _compose, "terraform": _terraform}


def _resource_role(name: str, table: dict[str, Any]) -> tuple[Optional[str], Optional[str]]:
    best = max((p for p in table if name.startswith(p)), key=len, default=None)
    return (table[best][0], table[best][1]) if best else (None, None)


def scan(root: Path, system: str = "", exclude: list[str] | None = None, now: Optional[str] = None,
         packages: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """A CycloneDX 1.5 inventory of the stack under ``root``. ``packages`` is a CycloneDX inventory
    written by cdxgen for the same repository: its packages replace the ones read here."""
    from conjecture_behaviour_runner._version import __version__

    root, known = Path(root).resolve(), _known()
    found = manifests(root, exclude, lockfiles=packages is not None)
    comps: dict[tuple[str, str], dict[str, Any]] = {}
    declared: dict[tuple[str, str], dict[str, Any]] = {}
    for rel, kind in found:
        reader = _READERS.get(kind)
        if reader is None:
            continue
        try:
            text = (root / rel).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for item in reader(text):
            if packages is not None and kind in _PACKAGE_KINDS:
                # cdxgen resolves packages; these say which are direct, and keep one it missed
                d = declared.setdefault((item["eco"], item["name"].lower()), {**item, "sources": []})
                d["version"] = d["version"] or item["version"]
                d["dev"] = d.get("dev", True) and bool(item.get("dev"))
                if rel not in d["sources"]:
                    d["sources"].append(rel)
                continue
            if item["eco"] == "unit":  # relative to the compose file's folder -> to the repository
                item = {**item, "dockerfile": os.path.normpath(Path(rel).parent / item["dockerfile"])}
            key = (item["eco"], item["name"])
            c = comps.get(key)
            if c is None:
                c = comps[key] = {**item, "sources": [], "count": 0}
            c["count"] += 1
            if rel not in c["sources"]:
                c["sources"].append(rel)
            c["version"] = c["version"] or item["version"]
            c["dev"] = c.get("dev", True) and bool(item.get("dev"))
    # A Dockerfile no compose service builds is still something the project deploys: a unit of its own.
    built = {c["dockerfile"] for (eco, _), c in comps.items() if eco == "unit"}
    for rel, kind in found:
        if kind == "dockerfile" and rel not in built:
            n = Path(rel).name
            unit = n.split(".", 1)[1] if n.startswith("Dockerfile.") else n[: -len(".Dockerfile")] if n.endswith(".Dockerfile") else (Path(rel).parent.name or root.name)
            comps.setdefault(("unit", unit), {"eco": "unit", "name": unit, "version": "", "dockerfile": rel, "sources": [rel], "count": 1})
    out = []
    deps: list[dict[str, Any]] = []
    if packages is not None:
        out, deps = _from_cdxgen(root, packages, exclude or [], known, set(declared))
        resolved = {(c["purl"][4:].split("/", 1)[0], c["name"].lower()) for c in out}
        for key, d in sorted(declared.items()):
            if key in resolved:
                continue
            # Declared, but cdxgen did not resolve it (no lockfile names it, or a stale one):
            # inventoried from the manifest, and said so.
            eco, name = d["eco"], d["name"]
            role = known["packages"].get(name) or known["packages"].get(name.lower())
            comp: dict[str, Any] = {"type": "framework" if role in _FRAMEWORK_ROLES else "library",
                                    "bom-ref": f"{eco}:{name}", "name": name,
                                    "purl": f"pkg:{eco}/{name}" + (f"@{d['version']}" if d["version"] else "")}
            if d["version"]:
                comp["version"] = d["version"]
            if d.get("dev"):
                comp["scope"] = "optional"
            comp["properties"] = ([{"name": "conjecture:source", "value": s} for s in d["sources"]]
                                  + ([{"name": "conjecture:role", "value": role}] if role else [])
                                  + [{"name": "conjecture:direct", "value": "true"},
                                     {"name": "conjecture:unresolved", "value": "true"}])
            out.append(comp)
    for (eco, name), c in sorted(comps.items()):
        role = service = None
        if eco in ("pypi", "npm"):
            role = known["packages"].get(name) or known["packages"].get(name.lower())
        elif eco == "docker":
            role = known["images"].get(name) or known["images"].get(name.rsplit("/", 1)[-1])
        elif eco == "terraform":
            role, service = _resource_role(name, known["resources"])
        ctype = {"docker": "container", "terraform": "platform", "unit": "application"}.get(eco) \
            or ("framework" if role in _FRAMEWORK_ROLES else "library")
        comp: dict[str, Any] = {"type": ctype, "bom-ref": f"{eco}:{name}", "name": name}
        if c["version"]:
            comp["version"] = c["version"]
        if eco in ("pypi", "npm"):
            comp["purl"] = f"pkg:{eco}/{name}" + (f"@{c['version']}" if c["version"] else "")
        elif eco == "docker":
            comp["purl"] = f"pkg:docker/{name}" + (f"@{c['version']}" if c["version"] else "")
        if c.get("dev"):
            comp["scope"] = "optional"
        props = [{"name": "conjecture:source", "value": s} for s in c["sources"]]
        if role:
            props.append({"name": "conjecture:role", "value": role})
        if service:
            props.append({"name": "conjecture:service", "value": service})
        if eco == "terraform":
            props.append({"name": "conjecture:count", "value": str(c["count"])})
        if eco == "unit":
            props.append({"name": "conjecture:dockerfile", "value": c.get("dockerfile") or "Dockerfile"})
        comp["properties"] = props
        out.append(comp)
    record = [{"name": "conjecture:manifest", "value": f"{rel} {_sha(root / rel)}"} for rel, _ in found]
    record += [{"name": "conjecture:exclude", "value": e} for e in exclude or []]
    if packages is not None:
        record.append({"name": "conjecture:packages", "value": "cdxgen"})
    body = {"components": out, "record": record, "dependencies": deps}
    tools = [{"type": "application", "name": "conjecture", "version": __version__}]
    if packages is not None:
        tools += [{"type": "application", "name": t.get("name"), "version": t.get("version")}
                  for t in _tools(packages) if t.get("name") == "cdxgen"]
    bom = {
        "bomFormat": "CycloneDX", "specVersion": "1.5",
        # the same stack yields the same serial number, so a rescan of unchanged files is no change
        "serialNumber": "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, json.dumps(body, sort_keys=True))),
        "version": 1,
        "metadata": {
            "timestamp": now or _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat(),
            "tools": {"components": tools},
            "component": {"type": "application", "bom-ref": "system", "name": system or root.name},
            "properties": record,
        },
        "components": out,
    }
    if deps:
        bom["dependencies"] = deps
    return bom


def _tools(bom: dict[str, Any]) -> list[dict[str, Any]]:
    t = (bom.get("metadata") or {}).get("tools") or {}
    t = t.get("components") if isinstance(t, dict) else t
    return [x for x in t or [] if isinstance(x, dict)]


def _skipped(rel: str, exclude: list[str]) -> bool:
    """A path the inventory leaves out: excluded, or under a hidden or tool folder."""
    parts = rel.split("/")
    if any(rel == e.strip("/") or rel.startswith(e.strip("/") + "/") for e in exclude if e.strip("/")):
        return True
    return any(p.startswith(".") and p != ".github" or p in _SKIP_DIRS for p in parts[:-1])


def _from_cdxgen(root: Path, bom: dict[str, Any], exclude: list[str], known: dict[str, Any],
                 declared: set[tuple[str, str]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The packages of a cdxgen inventory, in Conjecture's shape: each with its role when known,
    the files cdxgen read it from, whether the repository declares it directly, and the dependency
    graph between them. Packages found only under a left-out path are dropped."""
    out: dict[str, dict[str, Any]] = {}
    refs: dict[str, str] = {}
    for c in bom.get("components") or []:
        purl = str(c.get("purl") or "")
        if not purl.startswith("pkg:") or purl.startswith("pkg:docker/") or purl.startswith("pkg:oci/"):
            continue
        eco = purl[4:].split("/", 1)[0]
        name = (f"{c['group']}/{c['name']}" if c.get("group") else str(c.get("name") or ""))
        if eco == "pypi":
            name = name.lower().replace("_", "-")
        sources = []
        for p in c.get("properties") or []:
            if p.get("name") != "SrcFile":
                continue
            v = str(p.get("value") or "")
            rel = Path(v).resolve().relative_to(root).as_posix() if Path(v).is_absolute() and Path(v).resolve().is_relative_to(root) else v
            rel = rel[len(root.name) + 1:] if rel.startswith(root.name + "/") and not (root / rel).exists() else rel
            if not _skipped(rel, exclude) and rel not in sources:
                sources.append(rel)
        srcs = [p for p in c.get("properties") or [] if p.get("name") == "SrcFile"]
        if srcs and not sources:
            continue  # cdxgen found it only in a left-out folder
        ref = purl.split("?", 1)[0].split("#", 1)[0]
        refs[str(c.get("bom-ref") or purl)] = ref
        role = known["packages"].get(name) if eco in ("pypi", "npm") else None
        comp: dict[str, Any] = {"type": "framework" if role in _FRAMEWORK_ROLES else "library", "bom-ref": ref,
                                "name": name}
        if c.get("version"):
            comp["version"] = str(c["version"])
        comp["purl"] = ref
        if c.get("scope") == "optional":
            comp["scope"] = "optional"
        props = [{"name": "conjecture:source", "value": s} for s in sorted(sources)]
        if role:
            props.append({"name": "conjecture:role", "value": role})
        if (eco, name.lower()) in declared:
            props.append({"name": "conjecture:direct", "value": "true"})
        comp["properties"] = props
        out.setdefault(ref, comp)
    deps = []
    for d in bom.get("dependencies") or []:
        r = refs.get(str(d.get("ref")))
        if r in out:
            on = sorted({refs[x] for x in d.get("dependsOn") or [] if refs.get(x) in out} - {r})
            if on:
                deps.append({"ref": r, "dependsOn": on})
    merged: dict[str, set[str]] = {}
    for d in deps:
        merged.setdefault(d["ref"], set()).update(d["dependsOn"])
    return ([out[k] for k in sorted(out)],
            [{"ref": k, "dependsOn": sorted(v)} for k, v in sorted(merged.items())])


def run_cdxgen(root: Path, exclude: list[str] | None = None, timeout: int = 1800) -> dict[str, Any]:
    """Run cdxgen over ``root`` and return its CycloneDX inventory. cdxgen is found as
    ``CONJECTURE_CDXGEN`` or on PATH; it is not a dependency of Conjecture. Hidden folders (other
    than .github), tool folders and the project's exclusions are left out. Raises RuntimeError
    with the reason when it cannot run."""
    import shutil
    import subprocess
    import tempfile

    exe = os.environ.get("CONJECTURE_CDXGEN") or shutil.which("cdxgen")
    if not exe:
        raise RuntimeError("cdxgen is not installed (npm install -g @cyclonedx/cdxgen), "
                           "or set CONJECTURE_CDXGEN to its path")
    root = Path(root).resolve()
    patterns = [f"{e.strip('/')}/**" for e in exclude or [] if e.strip("/")]
    patterns += [f"**/{d}/**" for d in sorted(_SKIP_DIRS)]
    patterns += [f"{p.name}/**" for p in sorted(root.iterdir()) if p.is_dir() and p.name.startswith(".") and p.name != ".github"]
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "bom.json"
        cmd = [exe, "-r", ".", "-o", str(out), "--no-install-deps", "--spec-version", "1.5"]
        for pat in patterns:
            cmd += ["--exclude", pat]
        try:
            r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired as e:
            raise RuntimeError(f"cdxgen did not finish within {timeout}s") from e
        if r.returncode != 0 or not out.is_file():
            raise RuntimeError(f"cdxgen failed ({r.returncode}): {(r.stderr or r.stdout)[-500:]}")
        return json.loads(out.read_text(encoding="utf-8"))


def write(path: Path, bom: dict[str, Any]) -> bool:
    """Write ``bom`` unless the file already holds the same stack; True when it wrote."""
    path = Path(path)
    if path.is_file():
        try:
            if json.loads(path.read_text(encoding="utf-8")).get("serialNumber") == bom["serialNumber"]:
                return False
        except ValueError:
            pass
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(bom, indent=2) + "\n", encoding="utf-8")
    return True


def _props(obj: dict[str, Any], name: str) -> list[str]:
    return [str(p.get("value") or "") for p in obj.get("properties") or [] if p.get("name") == name]


def load(path: Path) -> dict[str, Any]:
    """Any CycloneDX JSON inventory, as rows a reader can use. Raises ValueError when it is not one."""
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ValueError(f"{path}: cannot read as JSON ({e.__class__.__name__})") from e
    return load_dict(d, str(path))


def load_dict(d: Any, path: str = "inventory") -> dict[str, Any]:
    """``load`` for an inventory already parsed."""
    if not isinstance(d, dict) or d.get("bomFormat") != "CycloneDX":
        raise ValueError(f"{path}: not a CycloneDX inventory (bomFormat is not CycloneDX)")
    meta = d.get("metadata") or {}
    tools = meta.get("tools") or {}
    tools = tools.get("components") if isinstance(tools, dict) else tools
    rows = []
    for c in d.get("components") or []:
        purl = str(c.get("purl") or "")
        eco = purl[4:].split("/", 1)[0] if purl.startswith("pkg:") else {"platform": "terraform", "application": "unit"}.get(c.get("type"), "")
        role = (_props(c, "conjecture:role") or [None])[0]
        rows.append({"name": c.get("name") or "", "version": c.get("version") or "", "type": c.get("type") or "",
                     "ecosystem": eco, "role": role if role in ROLES else None,
                     "service": (_props(c, "conjecture:service") or [None])[0],
                     "count": int((_props(c, "conjecture:count") or ["1"])[0] or 1),
                     "dockerfile": (_props(c, "conjecture:dockerfile") or [None])[0],
                     "sources": _props(c, "conjecture:source"), "dev": c.get("scope") == "optional",
                     "direct": bool(_props(c, "conjecture:direct")),
                     "unresolved": bool(_props(c, "conjecture:unresolved"))})
    record = {}
    for v in _props(meta, "conjecture:manifest"):
        rel, _, sha = v.rpartition(" ")
        record[rel] = sha
    return {"spec_version": d.get("specVersion"), "generated_at": meta.get("timestamp") or "",
            "generated_by": ", ".join(str(t.get("name") or "") for t in tools or [] if isinstance(t, dict)),
            "system": (meta.get("component") or {}).get("name") or "", "components": rows,
            "record": record, "exclude": _props(meta, "conjecture:exclude"),
            "packages_from": (_props(meta, "conjecture:packages") or ["manifests"])[0]}


def freshness(root: Path, inv: dict[str, Any], exclude: list[str] | None = None) -> dict[str, Any]:
    """Whether an inventory still describes the repository: ``current`` when every file it was read
    from is unchanged and no manifest has appeared; ``stale`` with what changed; ``unknown`` when the
    inventory records no files (one written by another tool), so only its age can be said."""
    if not inv["record"]:
        return {"state": "unknown", "changed": [], "added": [], "removed": []}
    root = Path(root).resolve()
    now = dict(manifests(root, exclude if exclude is not None else inv.get("exclude"),
                         lockfiles=inv.get("packages_from") == "cdxgen"))
    changed = [r for r, sha in inv["record"].items() if r in now and _sha(root / r) != sha]
    removed = [r for r in inv["record"] if r not in now]
    added = [r for r in now if r not in inv["record"]]
    return {"state": "stale" if changed or removed or added else "current",
            "changed": changed, "added": added, "removed": removed}


def summary(inv: dict[str, Any]) -> list[dict[str, Any]]:
    """The stack by layer, as a person reads it: each layer's named parts, cloud resources rolled up
    to the service a person knows."""
    out = []
    for key, label, roles in LAYERS:
        items: dict[str, dict[str, Any]] = {}
        for c in inv["components"]:
            if c["role"] not in roles:
                continue
            name = c["service"] or c["name"]
            it = items.setdefault(name, {"name": name, "role": c["role"], "versions": [], "count": 0, "dev": True})
            it["count"] += c["count"]
            it["dev"] = it["dev"] and c["dev"]
            if c["version"] and not c["service"] and c["version"] not in it["versions"]:
                it["versions"].append(c["version"])
        if items:
            out.append({"key": key, "label": label, "items": sorted(items.values(), key=lambda x: (roles.index(x["role"]), x["name"]))})
    units = [c for c in inv["components"] if c["type"] == "application"]
    if units:
        out.append({"key": "units", "label": "Deployment units", "items": [
            {"name": c["name"], "role": None, "versions": [], "count": 1, "dev": False, "dockerfile": c["dockerfile"]} for c in units]})
    return out


def describe(root: Path, rel: str, exclude: list[str] | None = None) -> dict[str, Any]:
    """Everything a reader needs about a project's declared inventory, or the reason it has none."""
    p = Path(root) / rel
    if not p.is_file():
        return {"declared": True, "path": rel, "present": False, "problem": f"{rel}: file not found"}
    try:
        inv = load(p)
    except ValueError as e:
        return {"declared": True, "path": rel, "present": True, "problem": str(e)}
    fresh = freshness(Path(root), inv, exclude)
    by_eco: dict[str, int] = {}
    for c in inv["components"]:
        by_eco[c["ecosystem"] or "other"] = by_eco.get(c["ecosystem"] or "other", 0) + 1
    return {"declared": True, "path": rel, "present": True, "problem": None, "generated_at": inv["generated_at"],
            "generated_by": inv["generated_by"], "spec_version": inv["spec_version"],
            "packages_from": inv["packages_from"],
            "components": len(inv["components"]), "by_ecosystem": by_eco,
            "unresolved": sum(1 for c in inv["components"] if c["unresolved"]),
            "unrecognised": sum(1 for c in inv["components"] if not c["role"] and c["type"] != "application"),
            "manifests": sorted(inv["record"]), "freshness": fresh, "layers": summary(inv),
            "rows": inv["components"]}
