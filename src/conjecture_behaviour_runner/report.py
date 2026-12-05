"""Run reports — JSON and JUnit XML."""
from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Sequence

from conjecture_behaviour_runner.script import RunResult


def results_to_json_report(
    results: Sequence[RunResult],
    *,
    suite_name: str = "conjecture",
    skipped: Sequence[dict[str, str]] = (),
) -> dict[str, Any]:
    passed = sum(1 for r in results if r.passed)
    failed = len(results) - passed
    return {
        "suite": suite_name,
        "total": len(results),
        "passed": passed,
        "failed": failed,
        "results": [r.to_dict() for r in results],
        "skipped": [dict(s) for s in skipped],
    }


def write_json_report(path: str | Path, report: dict[str, Any]) -> None:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")


def _relative(path: str, root: Optional[Path]) -> str:
    """The path a release gate names the check by: relative to the project root, with forward
    slashes. A path outside the root stays as given (it cannot bind, which is honest)."""
    if not path:
        return ""
    p = Path(path)
    if root is not None:
        try:
            return p.resolve().relative_to(Path(root).resolve()).as_posix()
        except ValueError:
            pass
    return p.as_posix()


def _property(parent: ET.Element, name: str, value: str) -> None:
    props = parent.find("properties")
    if props is None:
        props = ET.Element("properties")
        parent.insert(0, props)
    ET.SubElement(props, "property", name=name, value=value)


def results_to_junit_xml(
    results: Sequence[RunResult],
    *,
    suite_name: str = "conjecture",
    root: Optional[str | Path] = None,
    skipped: Sequence[dict[str, str]] = (),
    timestamp: str = "",
) -> str:
    """JUnit a release gate can bind: each script is a test case whose ``file`` is the script's path
    relative to ``root`` (the project root), so a requirement that names the script binds to it.
    The suite states when it ran; each case states the environment its decisions came from. A file
    that was meant to be a script and did not load is reported as an errored case, never dropped."""
    errors = [s for s in skipped if s.get("kind") == "error"]
    starts = [r.started_at for r in results if r.started_at]
    when = timestamp or (min(starts) if starts else datetime.now(timezone.utc).isoformat())
    testsuite = ET.Element(
        "testsuite",
        name=suite_name,
        tests=str(len(results) + len(errors)),
        failures=str(sum(1 for r in results if not r.passed)),
        errors=str(len(errors)),
        timestamp=when,
        time=f"{sum(r.seconds for r in results):.3f}",
    )
    root_path = Path(root) if root is not None else None
    envs = [r.environment for r in results if r.environment]
    if envs:
        from conjecture_behaviour_runner.modes import EVIDENCE_ENVIRONMENTS

        known = [e for e in envs if e in EVIDENCE_ENVIRONMENTS]
        if known:
            _property(testsuite, "conjecture.environment", min(known, key=EVIDENCE_ENVIRONMENTS.index))
    for r in results:
        attrs = {"classname": "conjecture", "name": r.script_id, "time": f"{r.seconds:.3f}"}
        rel = _relative(r.script_path, root_path)
        if rel:
            attrs["file"] = rel
        case = ET.SubElement(testsuite, "testcase", **attrs)
        if r.environment:
            _property(case, "conjecture.environment", r.environment)
        if not r.passed:
            fail = ET.SubElement(case, "failure", message=f"{len(r.failures)} failure(s)")
            fail.text = "\n".join(r.failures)
    for s in errors:
        rel = _relative(s.get("path", ""), root_path)
        case = ET.SubElement(testsuite, "testcase", classname="conjecture", name=Path(rel).stem or rel,
                             file=rel, time="0.000")
        err = ET.SubElement(case, "error", message="the script did not load")
        err.text = s.get("reason", "")
    return ET.tostring(testsuite, encoding="unicode")


def write_junit_report(path: str | Path, results: Sequence[RunResult], *,
                       root: Optional[str | Path] = None, skipped: Sequence[dict[str, str]] = ()) -> None:
    # A fresh checkout has no output directory; the path a person names is created, never assumed.
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(results_to_junit_xml(results, root=root, skipped=skipped), encoding="utf-8")
