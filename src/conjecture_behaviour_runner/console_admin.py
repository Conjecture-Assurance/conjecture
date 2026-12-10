"""Safe admin / environment visibility for the local Conjecture console.

Never returns secret values — only whether they are set, and non-secret
config (base URLs, models, account email, candidates dir, host driver).
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Mapping


def _mask_secret(value: str | None) -> dict[str, Any]:
    raw = (value or "").strip()
    if not raw:
        return {"set": False, "preview": None, "length": 0}
    # last 4 only when long enough
    tail = raw[-4:] if len(raw) >= 8 else "****"
    return {"set": True, "preview": f"…{tail}", "length": len(raw)}


def _env(name: str, default: str = "") -> str:
    return (os.environ.get(name) or default).strip()


# Every setting the console shows, and where its value may come from, in the order it is resolved:
# (label, environment variables, secret, default description, project-file reader or None).
def _project_driver() -> str:
    from conjecture_behaviour_runner.host_adapter import host_config

    return str(host_config().get("driver") or "")


def _project_account(key: str):
    def read() -> str:
        from conjecture_behaviour_runner.host_adapter import host_config
        return str((host_config().get("account") or {}).get(key) or "")
    read.field = f"host.{key}"
    return read


_SETTINGS: tuple[tuple[str, tuple[str, ...], bool, str, Any], ...] = (
    ("Test account email", ("CONJECTURE_HOST_EMAIL",), False, "none (not configured)", _project_account("email")),
    ("Test account password", ("CONJECTURE_HOST_PASSWORD",), True, "none (not configured)", None),
    ("System under test: API base URL", ("CONJECTURE_HOST_BASE_URL",), False, "none (not configured)", _project_account("base_url")),
    ("Request timeout (s)", ("CONJECTURE_HOST_TIMEOUT_S",), False, "120", _project_account("timeout_s")),
    ("Driver", ("CONJECTURE_HOST_RUNNER",), False, "none (no driver)", lambda: _project_driver()),
    ("Candidates folder", ("CONJECTURE_CANDIDATES_DIR",), False, "the project's candidates folder", None),
    ("Findings reviewer", ("CONJECTURE_FINDINGS_REVIEWER",), False, "session", None),
    ("Proposal model endpoint", ("CONJECTURE_INVENT_LLM_BASE_URL", "OPENAI_BASE_URL"), False, "the OpenAI API when a key is set, else none", None),
    ("Proposal model", ("CONJECTURE_INVENT_LLM_MODEL", "OPENAI_MODEL"), False, "gpt-4o when a key is set, else none", None),
    ("Proposal model API key", ("CONJECTURE_INVENT_LLM_API_KEY", "OPENAI_API_KEY"), True, "none (not configured)", None),
    ("Proposal model timeout (s)", ("CONJECTURE_INVENT_LLM_TIMEOUT_S",), False, "120", None),
    ("Proposals per run", ("CONJECTURE_INVENT_MAX_PROPOSALS",), False, "4", None),
    ("Scenarios per run", ("CONJECTURE_INVENT_MAX_SCENARIOS",), False, "4", None),
    ("Proposal prompt", ("CONJECTURE_INVENT_PROMPT_PATH",), False, "the packaged prompt", None),
)


def value_sources() -> list[dict[str, Any]]:
    """Where each setting's value comes from: the environment variable that set it, the project
    file, or the code default. A secret's value is never returned, only whether it is set."""
    rows: list[dict[str, Any]] = []
    for label, names, secret, default, project in _SETTINGS:
        hit = next((n for n in names if (os.environ.get(n) or "").strip()), None)
        if hit:
            raw = os.environ[hit].strip()
            rows.append({"setting": label, "source": "environment", "from": hit,
                         "value": ("set" if secret else raw)})
            continue
        pv = project() if project else ""
        if pv:
            field = getattr(project, "field", "host.driver")
            rows.append({"setting": label, "source": "project file", "from": f"conjecture.yaml ({field})", "value": pv})
            continue
        rows.append({"setting": label, "source": "default", "from": " or ".join(names), "value": default})
    return rows


def console_admin_status() -> dict[str, Any]:
    """JSON for GET /api/admin/status — environment + host account visibility."""
    from conjecture_behaviour_runner.candidate_author.invent_config import (
        load_invent_config,
    )
    from conjecture_behaviour_runner.candidate_run import host_runner_status
    from conjecture_behaviour_runner.candidates_ui import resolve_candidates_dir
    from conjecture_behaviour_runner.host_env import host_connection_status

    invent = load_invent_config()
    cdir = resolve_candidates_dir()
    host = host_runner_status()
    account = host_connection_status()

    from conjecture_behaviour_runner.model_endpoints import resolve

    invent_key = invent.llm_api_key or ""
    # The findings author's model, resolved as it will be called (it falls back to the inventor's).
    fe = resolve("findings")
    findings_base = fe["base_url"] or ""
    findings_model = fe["model"] or ""
    findings_key = _env(fe["api_key_env"]) if fe["api_key_env"] else ""

    # Portable harness title prefixes only — host monorepo may extend via driver
    title_prefixes: list[str] = ["cbr-", "conjecture-e2e", "conjecture"]
    from conjecture_behaviour_runner.host_adapter import driver_attr
    host_prefixes = driver_attr("CONJECTURE_TITLE_PREFIXES")
    if host_prefixes:
        title_prefixes = list(host_prefixes)

    return {
        "ok": True,
        "account": account,
        "host_driver": host,
        "candidates": {
            "dir": str(cdir) if cdir else None,
            "env": _env("CONJECTURE_CANDIDATES_DIR") or None,
            "resolved": bool(cdir),
        },
        "invent_llm": {
            "configured": invent.llm_configured,
            "base_url": invent.llm_base_url,
            "model": invent.llm_model,
            "api_key": _mask_secret(invent_key),
            "timeout_s": invent.llm_timeout_s,
            "max_proposals": invent.max_proposals,
            "max_scenarios": invent.max_scenarios,
            "prompt_path": invent.prompt_path
            or str(
                Path(__file__).resolve().parent
                / "candidate_author"
                / "prompts"
                / "geometry_propose.md"
            ),
            "env_keys": [
                "CONJECTURE_INVENT_LLM_BASE_URL",
                "CONJECTURE_INVENT_LLM_MODEL",
                "CONJECTURE_INVENT_LLM_API_KEY",
                "OPENAI_API_KEY (fallback)",
            ],
        },
        "findings_reviewer": _findings_reviewer_status(),
        "findings_llm": _findings_llm_status(
            invent_base=invent.llm_base_url or "",
            invent_model=invent.llm_model or "",
            invent_key=invent_key or "",
            findings_base=findings_base,
            findings_model=findings_model,
            findings_key=findings_key,
        ),
        "cleanup": {
            "title_prefixes": title_prefixes,
            "api": "POST /api/cleanup-conversations",
            "product_action": "DELETE /api/conversations/{id} (archive)",
            "account": account.get("email"),
            "account_set": bool(account.get("email_set")),
        },
        # Portable abuse-control notes (+ optional host profile overlay).
        # The package stays product-agnostic; host parameter names come from the host driver.
        "host_abuse_controls": _host_abuse_controls_status(host),
        # Back-compat alias for older console JS
        "product_limits_note": _product_limits_note_compat(host),
        "console": {
            "cwd": str(Path.cwd()),
            "python": os.environ.get("VIRTUAL_ENV") or None,
        },
        "warnings": _warnings(invent.llm_configured, host, invent_key),
        "value_sources": value_sources(),
    }


def _findings_reviewer_status() -> dict[str, Any]:
    """Primary post-run path — default is session agent + Backlog handoff."""
    from conjecture_behaviour_runner.review_backlog import (
        findings_reviewer_mode,
        resolve_backlog_dir,
    )

    mode = findings_reviewer_mode()
    from conjecture_behaviour_runner.review_backlog import session_agent_label

    label = session_agent_label()
    notes = {
        "session": (
            f"Active: {label} reviews each run (monorepo + conversation ids). "
            "Code writes a thin findings skeleton, then enqueues Backlog. "
            "Commands: review conjecture backlog → fix."
        ),
        "openai": (
            "Active: remote findings LLM "
            "(CONJECTURE_FINDINGS_LLM_* or invent-compatible endpoint)."
        ),
        "deterministic": (
            "Active: code-owned tables only — no session handoff, no remote findings LLM."
        ),
    }
    delivery = {
        "session": "session handoff (Verdict queue / backlog)",
        "openai": "remote findings LLM",
        "deterministic": "code tables only",
    }
    return {
        "mode": mode,
        "default": "session",
        "active": True,
        "session_agent_label": label,
        "delivery": delivery.get(mode, delivery["session"]),
        "uses_openai_findings": mode == "openai",  # API compat; UI no longer leads with this
        "uses_backlog_handoff": mode == "session",
        "command_review": "review conjecture backlog",
        "command_fix": "fix",
        "note": notes.get(mode, notes["session"]),
        "backlog_dir": str(resolve_backlog_dir()),
        "env": "CONJECTURE_FINDINGS_REVIEWER (default: session)",
        "env_label": "CONJECTURE_SESSION_AGENT_LABEL (optional display name)",
        "modes_available": "session · deterministic · openai (optional remote)",
    }


def _findings_llm_status(
    *,
    invent_base: str,
    invent_model: str,
    invent_key: str,
    findings_base: str,
    findings_model: str,
    findings_key: str,
) -> dict[str, Any]:
    """Optional OpenAI findings path — only active when mode=openai."""
    from conjecture_behaviour_runner.findings_author import (
        _findings_llm_configured,
        findings_enabled,
    )
    from conjecture_behaviour_runner.model_endpoints import resolve
    from conjecture_behaviour_runner.review_backlog import findings_reviewer_mode

    mode = findings_reviewer_mode()
    # Resolve effective endpoints the openai path would use (invent fallback)
    base = findings_base or invent_base or ""
    model = findings_model or invent_model or ""
    key = findings_key or invent_key or ""
    # Prefer env-aware check; also treat invent-resolved triple as configured
    env_ok = _findings_llm_configured()
    resolved_ok = bool(base and model and key)
    configured = env_ok or resolved_ok
    in_use = mode == "openai"

    return {
        # "enabled" historically meant findings_enabled() (always true in session).
        # That misled Admin into "Findings LLM on". Now: openai path active only.
        "enabled": in_use,
        "in_use": in_use,
        "mode_required": "openai",
        "current_reviewer_mode": mode,
        "configured": configured,
        "base_url": base or "—",
        "model": model or "—",
        "api_key": _mask_secret(key),
        "falls_back_to_invent": str(resolve("findings")["base_url_from"] or "").startswith("invent:"),
        "env_flag": _env("CONJECTURE_FINDINGS_LLM") or "(only when mode=openai)",
        "env_keys": [
            "CONJECTURE_FINDINGS_LLM",
            "CONJECTURE_FINDINGS_LLM_BASE_URL",
            "CONJECTURE_FINDINGS_LLM_MODEL",
            "CONJECTURE_FINDINGS_LLM_API_KEY",
        ],
        "prompt_path": _env("CONJECTURE_FINDINGS_PROMPT_PATH")
        or str(
            Path(__file__).resolve().parent / "prompts" / "findings_author.md"
        ),
        "note": (
            "Idle — session mode is the active reviewer. "
            "This card only applies when CONJECTURE_FINDINGS_REVIEWER=openai. "
            "Invent LLM (scenario invent) is separate and may still be configured."
            if not in_use
            else (
                "In use for post-run findings tables. "
                + ("Ready." if configured else "Incomplete — set base + model + API key.")
            )
        ),
        # Keep for callers that still check findings_enabled() semantics
        "post_run_skeleton_enabled": findings_enabled(),
    }


def _host_abuse_controls_status(
    host: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Admin card: portable categories ⊕ optional host SPI fill-in.

    See :mod:`conjecture_behaviour_runner.host_limits`.
    """
    from conjecture_behaviour_runner.host_limits import resolve_host_limits_catalog

    return resolve_host_limits_catalog(host)


def _product_limits_note_compat(
    host: Mapping[str, Any] | None = None,
) -> dict[str, str]:
    """Flat key→detail map for older UI; prefer host_abuse_controls.rows."""
    ctrl = _host_abuse_controls_status(host)
    flat: dict[str, str] = {
        "title": str(ctrl.get("title") or ""),
        "lead": str(ctrl.get("lead") or ""),
        "tune_hint": str(ctrl.get("tune_hint") or ""),
        "host_profile": str(ctrl.get("host_profile") or "generic"),
        "source": str(ctrl.get("source") or "portable"),
    }
    for row in ctrl.get("rows") or []:
        if isinstance(row, Mapping) and row.get("key"):
            k = str(row["key"])
            detail = str(row.get("detail") or "")
            knob = row.get("host_knob")
            if knob and knob not in detail:
                detail = f"{knob}: {detail}" if detail else str(knob)
            flat[k] = detail
            # legacy aliases some UIs used
            if k == "thread_create":
                flat["conversation_create"] = detail
    return flat


def _warnings(
    invent_ok: bool,
    host: dict[str, Any],
    invent_key: str | None,
) -> list[str]:
    out: list[str] = []
    if not invent_ok:
        out.append(
            "Invent LLM not fully configured — geometry invent proposals need "
            "CONJECTURE_INVENT_LLM_BASE_URL + MODEL + API_KEY."
        )
    if not host.get("available"):
        out.append(
            "Host HTTP driver not available — set CONJECTURE_HOST_RUNNER=module:callable "
            "or install a host monorepo adapter."
        )
    elif not host.get("password_set"):
        out.append(
            "CONJECTURE_HOST_PASSWORD is not set — "
            "host runs / cleanup will fail."
        )
    if host.get("available") and not host.get("account"):
        out.append(
            "CONJECTURE_HOST_EMAIL is not set — host E2E has no product account identity."
        )
    if host.get("available") and not host.get("base_url"):
        out.append(
            "CONJECTURE_HOST_BASE_URL is not set — host E2E has no product API base."
        )
    if invent_key and invent_key.startswith("sk-") is False and len(invent_key) < 8:
        out.append("Invent API key looks unusually short.")
    try:
        from conjecture_behaviour_runner.findings_author import _findings_llm_configured
        from conjecture_behaviour_runner.review_backlog import findings_reviewer_mode

        if findings_reviewer_mode() == "openai" and not _findings_llm_configured():
            out.append(
                "Findings reviewer mode is openai but Findings LLM is incomplete — "
                "set CONJECTURE_FINDINGS_LLM_* or invent LLM fallback."
            )
    except Exception:  # noqa: BLE001
        pass
    return out


__all__ = ["console_admin_status"]
