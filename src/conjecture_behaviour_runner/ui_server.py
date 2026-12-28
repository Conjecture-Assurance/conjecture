"""Local browser UI for the Conjecture console (stdlib only — no Flask/FastAPI).

  conjecture ui
  # open http://127.0.0.1:8765

Shows the path-faithful sole-continue story, run results, planted-bug proof,
and host-authored **candidate Scenarios** (precursor to Scripts) when a
candidates directory is discoverable.

For contributors who want a visual before reading the SPEC.
"""
from __future__ import annotations

import json
import os
import threading
import webbrowser
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Optional
from urllib.parse import parse_qs, unquote, urlparse


def _campaign_target(slug: str) -> tuple[Any, Any, bool]:
    """The project a campaign request is about, how its campaigns are found, and whether it is the
    console's own project. Campaigns are kept in the installation's database: the console's own
    project is named by its project file, another project it knows by its name. A project it does
    not know (or whose project file is gone) is ``(None, None, False)``: never the home project, whose
    campaigns would otherwise be shown, and changed, as if they were that project's."""
    from conjecture_behaviour_runner.project_init import known_projects
    from conjecture_behaviour_runner.registry import load_project
    home = load_project()
    kp = known_projects() if slug else {}
    if not slug or (slug == home.project and slug not in kp):
        return home, home.file or Path.cwd() / ".conjecture" / "conjecture.yaml", True
    if slug not in kp or not Path(kp[slug]).is_file():
        return None, None, False
    proj = load_project(Path(kp[slug]))
    if home.file is not None and proj.file == home.file:
        return home, home.file, True
    return proj, slug, False


def _proposal_project(slug: str) -> tuple[bool, Optional[str]]:
    """The project file whose proposals a request is about: ``(True, None)`` for the console's own
    project, ``(True, path)`` for another project the console knows, ``(False, None)`` for a project it
    does not know. Never the home project in place of an unknown one: its proposals would be decided
    as if they were that project's."""
    from conjecture_behaviour_runner.project_init import known_projects
    from conjecture_behaviour_runner.registry import load_project

    if not slug:
        return True, None
    home = load_project()
    kp = known_projects()
    if slug not in kp:
        return (True, None) if slug == home.project else (False, None)
    f = Path(kp[slug])
    if not f.is_file():
        return False, None
    if home.file is not None and f.resolve() == Path(home.file).resolve():
        return True, None
    return True, str(f)


def _json_response(handler: BaseHTTPRequestHandler, code: int, payload: Any) -> None:
    body = json.dumps(payload).encode("utf-8")
    handler.send_response(code)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(body)


def _read_json_body(handler: BaseHTTPRequestHandler) -> dict[str, Any]:
    raw_len = handler.headers.get("Content-Length") or "0"
    try:
        n = max(0, min(int(raw_len), 2_000_000))
    except ValueError:
        n = 0
    if n <= 0:
        return {}
    raw = handler.rfile.read(n)
    try:
        data = json.loads(raw.decode("utf-8") or "{}")
    except Exception:  # noqa: BLE001
        return {}
    return data if isinstance(data, dict) else {}


def _console_dir() -> Path:
    """The console's front end: HTML, CSS and JavaScript, packaged as static files
    (docs/adr/0001-console-frontend-architecture.md)."""
    return Path(__file__).resolve().parent / "static" / "console"


def _html_page() -> bytes:
    """The console's page shell. Nothing is substituted into it: what only the server knows comes
    from ``/api/console/bootstrap``."""
    return (_console_dir() / "index.html").read_bytes()


def console_bootstrap() -> dict[str, str]:
    """The values the page needs from the server, for ``[data-boot]`` slots and ``bootValue``."""
    try:
        from conjecture_behaviour_runner.review_backlog import session_agent_label

        label = session_agent_label()
    except Exception:  # noqa: BLE001
        label = (os.environ.get("CONJECTURE_SESSION_AGENT_LABEL") or "").strip() or "session coding agent"
    from conjecture_behaviour_runner.host_adapter import host_command, host_config

    return {
        "session_agent_label": label,
        "host_quality": host_config()["extensions"].get("quality") or "<quality extension>",
        "host_cmd_security_scan": host_command("security_scan") or "host.extensions.security_scan not declared",
    }


_CONSOLE_TYPES = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
                  ".svg": "image/svg+xml", ".png": "image/png"}


def _serve_console_asset(handler: BaseHTTPRequestHandler, rel: str) -> bool:
    """A file under static/console/, by its path there. Anything outside that folder, or of a type
    the console does not ship, is not served."""
    base = _console_dir().resolve()
    path = (base / rel).resolve()
    ctype = _CONSOLE_TYPES.get(path.suffix)
    if ctype is None or base not in path.parents or not path.is_file():
        return False
    body = path.read_bytes()
    handler.send_response(200)
    handler.send_header("Content-Type", ctype)
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-cache")  # revalidate: a new version shows on reload
    handler.end_headers()
    handler.wfile.write(body)
    return True


def _static_dir() -> Path:
    return Path(__file__).resolve().parent / "static"


def _serve_static_file(
    handler: BaseHTTPRequestHandler, *, rel: str, content_type: str
) -> bool:
    """Serve a file from package static/. Returns True if handled."""
    base = _static_dir()
    # Allow only basename paths under static/
    name = Path(rel).name
    path = base / name
    if not path.is_file():
        # Prefer monorepo frontend favicon when package static missing
        mono = Path.cwd() / "frontend" / "public" / name
        if mono.is_file():
            path = mono
        else:
            return False
    try:
        body = path.read_bytes()
    except OSError:
        return False
    handler.send_response(200)
    handler.send_header("Content-Type", content_type)
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "public, max-age=3600")
    handler.end_headers()
    handler.wfile.write(body)
    return True


def _surface_map_path() -> Path | None:
    """The host's surface×agent×FM heat map (``host.reports.surface_map``), if present."""
    from conjecture_behaviour_runner.host_adapter import host_report
    p = host_report("surface_map")
    try:
        return p if p is not None and p.is_file() else None
    except OSError:
        return None


def _serve_surface_map(handler: BaseHTTPRequestHandler) -> bool:
    path = _surface_map_path()
    if path is None:
        return False
    try:
        body = path.read_bytes()
    except OSError:
        return False
    handler.send_response(200)
    handler.send_header("Content-Type", "text/html; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
    handler.end_headers()
    handler.wfile.write(body)
    return True


# Reachable before sign-in: the sign-in page and the images it shows.
_OPEN_PATHS = frozenset({"/login", "/favicon.ico", "/favicon.svg", "/static/favicon.svg",
                         "/static/conjecture-mark.png", "/apple-touch-icon.png"})


def _make_handler(sign_in: bool = True) -> type[BaseHTTPRequestHandler]:
    """The console's request handler. ``sign_in=False`` is for tests of other behaviour; the
    console itself (``serve_ui``) always requires it."""

    class Handler(BaseHTTPRequestHandler):
        user: Optional[str] = None

        def _person(self) -> str:
            """Who a decision made on this request is attributed to."""
            return f"person:{self.user}" if self.user else "person"

        def _lacks(self, role: str) -> bool:
            """Refuse a decision the signed-in person holds no role for (console_auth.ROLES); True when
            refused. Without sign-in (tests of other behaviour) nothing is refused here."""
            from conjecture_behaviour_runner import console_auth as ca

            if not sign_in or not self.user or role in ca.roles_of(self.user):
                return False
            who = ca.holders(role)
            _json_response(self, 403, {"ok": False, "role_needed": role, "error":
                f"This needs the {role.replace('_', ' ')} role, which you do not hold. "
                + (f"{', '.join(who)} hold{'s' if len(who) == 1 else ''} it. " if who else "Nobody holds it yet. ")
                + "An admin gives roles on the Account page."})
            return True

        def _html(self, code: int, body: bytes, headers: Optional[dict] = None) -> None:
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _redirect(self, to: str, cookie: Optional[str] = None) -> None:
            self.send_response(303)
            self.send_header("Location", to)
            if cookie:
                self.send_header("Set-Cookie", cookie)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def _signed_in(self, path: str) -> bool:
            """True when the request may go on. Otherwise answers it: a page goes to sign in, an
            API call is told 401."""
            from conjecture_behaviour_runner import console_auth as ca

            if not sign_in or path in _OPEN_PATHS:
                return True
            try:
                self.user = ca.session_user(ca.cookie_token(self.headers.get("Cookie")))
            except Exception as exc:  # noqa: BLE001 — the database is unreachable: say so, never let anyone in
                _json_response(self, 503, {"error": f"sign-in is unavailable: the installation database cannot be read ({type(exc).__name__})"})
                return False
            if self.user:
                return True
            if path.startswith("/api/"):
                _json_response(self, 401, {"error": "sign in first", "sign_in": "/login"})
            else:
                self._redirect("/login")
            return False

        def _auth_routes(self, method: str, path: str) -> bool:
            """/login, /logout and /api/auth/me. True when the request was one of them."""
            from urllib.parse import parse_qs as _pq

            from conjecture_behaviour_runner import console_auth as ca

            if path == "/login" and method == "GET":
                self._html(200, ca.sign_in_page())
                return True
            if path == "/login" and method == "POST":
                n = max(0, min(int(self.headers.get("Content-Length") or 0), 10_000))
                form = _pq(self.rfile.read(n).decode("utf-8", "replace"))
                try:
                    token = ca.sign_in((form.get("username") or [""])[0], (form.get("password") or [""])[0])
                except Exception as exc:  # noqa: BLE001
                    self._html(503, ca.sign_in_page(f"Sign-in is unavailable: the installation database cannot be read ({type(exc).__name__})."))
                    return True
                if token:
                    self._redirect("/", ca.set_cookie_header(token))
                else:
                    self._html(401, ca.sign_in_page("That user name and password do not match."))
                return True
            if path == "/logout" and method == "POST":
                ca.sign_out(ca.cookie_token(self.headers.get("Cookie")))
                self._redirect("/login", ca.clear_cookie_header())
                return True
            if path == "/api/auth/me" and method == "GET":
                _json_response(self, 200, {"username": self.user, "sign_in_required": sign_in,
                                           "roles": ca.roles_of(self.user) if sign_in else list(ca.ROLES),
                                           "initial_password": bool(sign_in and self.user
                                                                    and ca.uses_initial_password(self.user))})
                return True
            if path.startswith("/account") and sign_in and self.user:
                if path == "/account" and method == "GET":
                    self._html(200, ca.account_page(self.user, message="Your password is changed; your other sessions are signed out."
                                                    if "changed=1" in self.path else ""))
                    return True
                if method == "POST" and path in ("/account/password", "/account/people", "/account/roles"):
                    n = max(0, min(int(self.headers.get("Content-Length") or 0), 10_000))
                    form = {k: v[0] for k, v in _pq(self.rfile.read(n).decode("utf-8", "replace")).items()}
                    try:
                        if path == "/account/password":
                            if form.get("new") != form.get("again"):
                                raise ValueError("the two new passwords differ")
                            ca.change_password(self.user, form.get("current", ""), form.get("new", ""))
                            # every session of this person ended with the change, this one too: start a new one
                            token = ca.sign_in(self.user, form.get("new", ""))
                            self._redirect("/account?changed=1", ca.set_cookie_header(token) if token else None)
                            return True
                        if path == "/account/roles":
                            who = form.get("username", "")
                            ca.set_roles(self.user, who, [r for r in ca.ROLES if form.get("role_" + r)])
                            self._html(200, ca.account_page(self.user, message=f"{who}'s roles are saved."))
                            return True
                        if "admin" not in ca.roles_of(self.user):
                            raise ValueError("only an admin adds people")
                        ca.add_user(form.get("username", ""), form.get("password", ""))
                        self._html(200, ca.account_page(self.user, message=f"{form.get('username', '').strip().lower()} may now sign in. "
                                                        "Give them their roles below."))
                    except ValueError as e:
                        self._html(400, ca.account_page(self.user, error=str(e).capitalize() + "."))
                    return True
            return False

        def log_message(self, fmt: str, *args: Any) -> None:  # quieter default
            if "/api/" in (args[0] if args else ""):
                # With how long the request took to answer: a slow page is then named by its call.
                t0 = getattr(self, "_t0", None)
                ms = f" {int((time.monotonic() - t0) * 1000)}ms" if t0 is not None else ""
                super().log_message(fmt + "%s", *args, ms)

        def _refuse_non_local(self, writes: bool) -> bool:
            """Local-only: refuse a non-loopback Host, and a write from a non-loopback Origin."""
            from conjecture_behaviour_runner.local_only import host_allowed, origin_allowed

            if not host_allowed(self.headers.get("Host")):
                _json_response(self, 403, {"error": "the console is local-only: open it at http://127.0.0.1"})
                return True
            if writes and not origin_allowed(self.headers.get("Origin")):
                _json_response(self, 403, {"error": "the console is local-only: writes from another origin are refused"})
                return True
            return False

        def do_GET(self) -> None:  # noqa: N802
            # A read builds each project and registry once (request_scope); a write never does.
            from conjecture_behaviour_runner.request_scope import read_scope

            with read_scope():
                self._get()

        def _get(self) -> None:
            self._t0 = time.monotonic()
            if self._refuse_non_local(False):
                return
            parsed = urlparse(self.path)
            path = parsed.path
            if not self._signed_in(path) or self._auth_routes("GET", path):
                return
            qs = parse_qs(parsed.query or "")
            # Browser tab icon
            if path in ("/favicon.ico", "/favicon.svg", "/static/favicon.svg"):
                if _serve_static_file(
                    self, rel="favicon.svg", content_type="image/svg+xml"
                ):
                    return
            if path == "/static/reference-model.svg":
                if _serve_static_file(self, rel="reference-model.svg", content_type="image/svg+xml"):
                    return
            if path in ("/static/conjecture-mark.png", "/apple-touch-icon.png"):
                if _serve_static_file(
                    self, rel="conjecture-mark.png", content_type="image/png"
                ):
                    return
            if path.startswith("/static/console/"):
                if not _serve_console_asset(self, path[len("/static/console/"):]):
                    _json_response(self, 404, {"error": "not found"})
                return
            if path == "/api/console/bootstrap":
                _json_response(self, 200, console_bootstrap())
                return
            if path in ("/", "/index.html"):
                body = _html_page()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
                self.end_headers()
                self.wfile.write(body)
                return
            # Host surface area heat map (same port as console — no :8766 required)
            if path in (
                "/surface-map",
                "/surface-map.html",
                "/surface_area_map.html",
                "/docs/surface-map",
            ):
                if _serve_surface_map(self):
                    return
                _json_response(
                    self,
                    404,
                    {
                        "error": "surface_map_missing",
                        "hint": (
                            "Declare host.reports.surface_map in conjecture.yaml "
                            "and generate it with the host's tooling."
                        ),
                    },
                )
                return
            if path == "/api/logs":
                from conjecture_behaviour_runner.runner_log import recent_logs

                def _one_log(key: str) -> Optional[str]:
                    vals = qs.get(key) or []
                    return vals[0] if vals else None

                try:
                    lim = int(_one_log("limit") or "80")
                except ValueError:
                    lim = 80
                entries = recent_logs(limit=lim, level=_one_log("level"))
                _json_response(
                    self,
                    200,
                    {
                        "ok": True,
                        "count": len(entries),
                        "level": _one_log("level"),
                        "entries": entries,
                    },
                )
                return
            if path == "/api/host-runner":
                from conjecture_behaviour_runner.candidate_run import host_runner_status

                _json_response(self, 200, host_runner_status())
                return
            # Quality Console: law_seek + snapshot + laws board
            if path == "/api/law-seek":
                from conjecture_behaviour_runner.quality_console_api import get_law_seek

                def _one_ls(key: str) -> Optional[str]:
                    vals = qs.get(key) or []
                    return vals[0] if vals else None

                run = (_one_ls("run") or "") in ("1", "true", "yes")
                live = (_one_ls("live") or "") in ("1", "true", "yes")
                quick_raw = (_one_ls("quick") or "1").lower()
                quick = quick_raw not in ("0", "false", "no")
                try:
                    payload = get_law_seek(run=run, live=live, quick=quick)
                    code = 200 if payload.get("ok") or payload.get("available") else 503
                    _json_response(self, code, payload)
                except Exception as exc:  # noqa: BLE001
                    _json_response(self, 500, {"ok": False, "error": str(exc)})
                return
            if path == "/api/quality-snapshot":
                from conjecture_behaviour_runner.quality_console_api import (
                    get_quality_snapshot,
                )

                def _one_qs(key: str) -> Optional[str]:
                    vals = qs.get(key) or []
                    return vals[0] if vals else None

                rebuild = (_one_qs("rebuild") or "") in ("1", "true", "yes")
                run_seek = (_one_qs("run_seek") or "") in ("1", "true", "yes")
                live = (_one_qs("live") or "") in ("1", "true", "yes")
                quick_raw = (_one_qs("quick") or "1").lower()
                quick = quick_raw not in ("0", "false", "no")
                try:
                    payload = get_quality_snapshot(
                        rebuild=rebuild,
                        run_seek=run_seek,
                        live=live,
                        quick=quick,
                    )
                    code = 200 if payload.get("ok") or payload.get("available") else 503
                    _json_response(self, code, payload)
                except Exception as exc:  # noqa: BLE001
                    _json_response(self, 500, {"ok": False, "error": str(exc)})
                return
            if path == "/api/laws":
                from conjecture_behaviour_runner.quality_console_api import get_laws

                def _one_law(key: str) -> Optional[str]:
                    vals = qs.get(key) or []
                    return vals[0] if vals else None

                try:
                    payload = get_laws(registry_id=_one_law("id") or _one_law("registry_id"))
                    code = 200 if payload.get("ok") else 404
                    _json_response(self, code, payload)
                except Exception as exc:  # noqa: BLE001
                    _json_response(self, 500, {"ok": False, "error": str(exc)})
                return
            # Static security scans (host monorepo reports).
            if path == "/api/process-measures":
                from conjecture_behaviour_runner.quality_console_api import latest_process_measure

                _json_response(self, 200, latest_process_measure())
                return
            if path == "/api/security-scans":
                from conjecture_behaviour_runner.quality_console_api import list_security_scans

                _json_response(self, 200, list_security_scans())
                return
            if path.startswith("/api/security-scans/"):
                from conjecture_behaviour_runner.quality_console_api import get_security_scan

                rep = get_security_scan(path.rsplit("/", 1)[-1])
                if rep is None:
                    _json_response(self, 404, {"ok": False, "error": "scan report not found"})
                else:
                    _json_response(self, 200, rep)
                return
            if path == "/api/architecture-audit":
                from conjecture_behaviour_runner.quality_console_api import (
                    get_architecture_audit,
                )

                def _one_aa(key: str) -> Optional[str]:
                    vals = qs.get(key) or []
                    return vals[0] if vals else None

                try:
                    run = (_one_aa("run") or "") in ("1", "true", "yes")
                    payload = get_architecture_audit(
                        run=run,
                        subject=_one_aa("subject") or "host",
                        concept_id=_one_aa("concept") or _one_aa("concept_id"),
                    )
                    code = 200 if payload.get("ok") or payload.get("available") else 503
                    _json_response(self, code, payload)
                except Exception as exc:  # noqa: BLE001
                    _json_response(self, 500, {"ok": False, "error": str(exc)})
                return
            if path in (
                "/api/architecture-audit/depth-prompt",
                "/api/architecture-audit/prompt",
            ):
                from conjecture_behaviour_runner.quality_console_api import (
                    get_architecture_audit_prompt,
                )

                def _one_ap(key: str) -> Optional[str]:
                    vals = qs.get(key) or []
                    return vals[0] if vals else None

                try:
                    mode = _one_ap("mode") or "audit_review"
                    ver_raw = _one_ap("version")
                    version = int(ver_raw) if ver_raw and str(ver_raw).isdigit() else None
                    payload = get_architecture_audit_prompt(mode=mode, version=version)
                    code = 200 if payload.get("ok") or payload.get("available") else 503
                    _json_response(self, code, payload)
                except Exception as exc:  # noqa: BLE001
                    _json_response(self, 500, {"ok": False, "error": str(exc)})
                return
            if path.startswith("/api/laws/"):
                from conjecture_behaviour_runner.quality_console_api import get_laws

                rid = unquote(path[len("/api/laws/") :].strip("/"))
                try:
                    payload = get_laws(registry_id=rid)
                    code = 200 if payload.get("ok") else 404
                    _json_response(self, code, payload)
                except Exception as exc:  # noqa: BLE001
                    _json_response(self, 500, {"ok": False, "error": str(exc)})
                return
            if path in ("/api/admin/status", "/api/admin/env"):
                from conjecture_behaviour_runner.console_admin import (
                    console_admin_status,
                )

                try:
                    _json_response(self, 200, console_admin_status())
                except Exception as exc:  # noqa: BLE001
                    _json_response(self, 500, {"ok": False, "error": str(exc)})
                return
            if path in ("/api/journeys", "/api/journey", "/api/journey-run", "/api/storage"):
                from conjecture_behaviour_runner import journeys as _jr

                one = lambda k: unquote((qs.get(k) or [""])[0])  # noqa: E731
                if path == "/api/journeys":
                    _json_response(self, 200, _jr.list_journeys())
                elif path == "/api/storage":
                    _json_response(self, 200, _jr.storage())
                elif path == "/api/journey":
                    j = _jr.get_journey(one("id"))
                    _json_response(self, 200 if j else 404, j or {"error": "journey not found"})
                elif one("file"):
                    doc = _jr.get_run_file(one("run"), one("file"))
                    _json_response(self, 200 if doc is not None else 404,
                                   doc if doc is not None else {"error": "file not found"})
                else:
                    r = _jr.get_run(one("run"))
                    _json_response(self, 200 if r else 404, r or {"error": "run not found"})
                return
            if path == "/api/coverage":
                from conjecture_behaviour_runner.coverage import ladder

                _json_response(self, 200, ladder())
                return
            if path == "/api/project-file-schema":
                # The project file's schema, as the agent operation serves it, with the capability keys
                # its profile and surfaces take. Read only.
                from conjecture_behaviour_runner.agent_api import op_project_file_schema
                from conjecture_behaviour_runner.registry import taxonomy

                caps = {k: {f: c.get(f) for f in ("label", "domain", "definition", "status")}
                        for k, c in taxonomy()["capabilities"].items()}
                _json_response(self, 200, {**op_project_file_schema(), "capability_keys": caps})
                return
            if path == "/api/verdicts":
                from conjecture_behaviour_runner.agent_api import op_list_verdicts

                _json_response(self, 200, op_list_verdicts(subject_type=(qs.get("subject_type") or [""])[0]))
                return
            if path == "/api/waiting":
                # What waits for the signed-in person in this project: the count the navigation's
                # Review entry carries, and the verification requests addressed to them.
                from conjecture_behaviour_runner import console_auth as ca
                from conjecture_behaviour_runner import waiting as _wt

                slug = (qs.get("project") or [""])[0]
                known, pf = _proposal_project(slug)
                home, store, _ = _campaign_target(slug)
                roles = ca.roles_of(self.user) if sign_in else list(ca.ROLES)
                _json_response(self, 200, _wt.for_person(pf, store if known else None, self.user or "", roles)
                               if known else {"review": {"count": 0}, "requests": [], "for_you": 0, "roles": roles})
                return
            if path == "/api/ontology":
                from conjecture_behaviour_runner.ontology import ontology, problems

                _json_response(self, 200, {**ontology(), "problems": problems()})
                return
            if path == "/api/method":
                from conjecture_behaviour_runner.skills import method

                _json_response(self, 200, method())
                return
            if path == "/api/skill":
                from conjecture_behaviour_runner.skills import get_skill

                sk = get_skill((qs.get("name") or [""])[0])
                _json_response(self, 200 if sk else 404, sk or {"error": "no such skill"})
                return
            if path == "/api/operations":
                from conjecture_behaviour_runner.ledger import operations

                _json_response(self, 200, {"items": operations(limit=int((qs.get("limit") or ["50"])[0]))})
                return
            if path == "/api/proposals":
                from conjecture_behaviour_runner.agent_api import op_list_proposals

                slug = unquote((qs.get("project") or [""])[0])
                known, pf = _proposal_project(slug)
                if not known:
                    _json_response(self, 404, {"items": [], "error": f"No project {slug!r} is known to this console."})
                    return
                _json_response(self, 200, op_list_proposals(project=pf))
                return
            if path == "/api/posture/standing":
                # The standing posture: the accepted baseline, the whole declared scope, the project's
                # policy, evaluated by the same evaluator as every campaign.
                from conjecture_behaviour_runner import evaluation as _ev
                from conjecture_behaviour_runner.assessment import assess_project
                from conjecture_behaviour_runner.registry import load_project as _load
                from conjecture_behaviour_runner.registry_api import registry as _registry

                slug = unquote((qs.get("project") or [""])[0])
                home, store, is_home = _campaign_target(slug)
                if home is None or home.file is None:
                    _json_response(self, 404, {"ok": False, "error": "No conjecture.yaml was found for this project."})
                    return
                _json_response(self, 200, _ev.standing(store, home, lambda p: assess_project(p, home=is_home),
                                                       lambda f: _registry(f or (slug or None)), _load))
                return
            if path == "/api/governance":
                # Every governance decision about the project's campaigns, for Review's governance class.
                from conjecture_behaviour_runner import governance as _gv

                slug = unquote((qs.get("project") or [""])[0])
                _, store, _ = _campaign_target(slug)
                _json_response(self, 200, {"ok": True, "items": [d for d in _gv.decisions(store) if d.get("campaign")]})
                return
            if path == "/api/status":
                # What is missing before the numbers mean something, and who acts: the agent's status
                # operation, for the selected project, with its campaigns where the console keeps them.
                from conjecture_behaviour_runner.readiness import status as _status

                slug = unquote((qs.get("project") or [""])[0])
                known, pf = _proposal_project(slug)
                if not known:
                    _json_response(self, 404, {"ok": False, "error": f"No project {slug!r} is known to this console."})
                    return
                _, store, _ = _campaign_target(slug)
                _json_response(self, 200, _status(pf, campaigns_store=store))
                return
            if path == "/api/packs":
                from conjecture_behaviour_runner.registry_api import packs

                _json_response(self, 200, packs())
                return
            if path == "/api/projects":
                from conjecture_behaviour_runner import project_init as pi

                from conjecture_behaviour_runner.workspaces import describe as _ws

                _json_response(self, 200, {"roots": [str(r) for r in pi.workspace_roots()], "workspaces": _ws(),
                                           "known": pi.known_projects()})
                return
            if path == "/api/risk-library":
                # Every risk record in full (threat, examples, mitigations, references, sources) with
                # its registry's frameworks: the project's adopted registries, or every installed one
                # when it adopts none, said so by `adopted`.
                from conjecture_behaviour_runner.assessment import installed_risk_registries, project_risks
                from conjecture_behaviour_runner.registry import load_project

                proj = load_project()
                names = list(getattr(proj, "risk_registries", None) or [])
                adopted = bool(names)
                regs, risks, problems = project_risks(names or [r["name"] for r in installed_risk_registries()],
                                                      getattr(proj, "root", None))
                _json_response(self, 200, {"adopted": adopted, "problems": problems, "risks": risks,
                                           "registries": [{k: r.get(k) for k in ("name", "title", "description", "provenance", "frameworks")} for r in regs]})
                return
            if path == "/api/campaigns" or path.startswith("/api/campaigns/"):
                # The project's campaigns; with an id, one campaign: its definition and plan state,
                # its obligations now (under its own policy) and its executions, each compared with
                # the one before. Without an id at /api/campaigns/project, the project's own plan.
                from conjecture_behaviour_runner import campaigns as _cp
                from conjecture_behaviour_runner import campaign_state as _cs
                from conjecture_behaviour_runner import evaluation as _evr
                from conjecture_behaviour_runner import governance as _gv
                from conjecture_behaviour_runner import verification_requests as _vr
                from conjecture_behaviour_runner.assessment import assess_project
                from conjecture_behaviour_runner.registry import load_project
                from conjecture_behaviour_runner.registry_api import registry as _registry

                slug = unquote((qs.get("project") or [""])[0])
                home, store, is_home = _campaign_target(slug)
                if home is None:
                    _json_response(self, 404, {"available": False, "project": slug, "campaigns": [],
                                               "error": f"No project {slug!r} is known to this console."})
                    return
                cid = path[len("/api/campaigns/"):] if path.startswith("/api/campaigns/") else ""
                reg = _registry(slug or None)
                if not cid:
                    # Each campaign read against the current declaration: its references (rule 1) and
                    # whether its plan was confirmed against an earlier baseline (rule 2).
                    _json_response(self, 200, {"available": home.file is not None, "project": home.project,
                                               "baseline": _cp.baseline_state(store, home),
                                               "campaigns": _cp.list_campaigns(store, home, reg),
                                               "rigor": list(_cp.RIGOR), "triggers": list(_cp.TRIGGERS)})
                    return
                if cid == "baseline":
                    _json_response(self, 200, {"ok": True, **_cp.baseline_state(store, home),
                                               "versions": _cp.baseline_versions(store)})
                    return
                if cid == "project":
                    a = _cp.campaign_assessment(home, None, lambda p: assess_project(p, home=is_home))
                    _json_response(self, 200, {"ok": True, "obligations": _cp.obligations(reg, a)})
                    return
                if cid == "scope-preview":
                    # What a new campaign could verify before it exists: the applicable obligations the
                    # chosen packs bring (the project's standing packs when none are named), each with
                    # its domain, kind and source, so a person narrows the knowledge base instead of
                    # ticking entries one by one. Read only; nothing is written.
                    from conjecture_behaviour_runner.registry_api import packs as _installed_packs

                    named = qs.get("packs")
                    chosen = ([x for x in unquote(named[0]).split(",") if x] if named is not None
                              else list(reg.get("standing_packs") or []))
                    installed = [{"name": x.get("name"), "title": x.get("title") or x.get("name"),
                                  "description": x.get("description") or ""}
                                 for x in (_installed_packs().get("installed") or [])]
                    unknown = sorted(set(chosen) - {x["name"] for x in installed})
                    if unknown:
                        _json_response(self, 400, {"ok": False, "error": "No pack is installed with the name "
                                                   + ", ".join(unknown) + "."})
                        return
                    # Each obligation's standing today, under the project's own policy, so the person
                    # sets the acceptance rule against what the evidence already establishes and never
                    # below it unknowingly.
                    a = _cp.campaign_assessment(home, None, lambda p: assess_project(p, home=is_home))
                    ob = _cp.obligations(reg, a, {"packs": chosen})
                    asr = ob.get("assurance") or {}
                    failed, established = set(asr.get("failed_keys") or []), set(ob.get("established_keys") or [])
                    covered = set(ob.get("covered_keys") or [])

                    def standing_of(k: str) -> str:
                        return ("failing" if k in failed else "established" if k in established
                                else "unproven" if k in covered else "no_check")
                    # The checks that bind each obligation, with their lens and state, so the form
                    # shows the selection's posture lens by lens.
                    rows = [c for c in a.get("checks") or [] if not c.get("own_verification")]
                    lens_of = _cp._check_lenses(rows)
                    checks_of: dict[str, list[dict[str, Any]]] = {}
                    for c in rows:
                        for k in _cp._bound_keys(c):
                            checks_of.setdefault(k, []).append({"id": c.get("id"), "state": c.get("state"),
                                                                "lens": lens_of.get(str(c.get("id")))})
                    _json_response(self, 200, {"ok": True, "packs": chosen, "installed": installed,
                                               "standing_packs": list(reg.get("standing_packs") or []),
                                               "items": [{**x, "standing": standing_of(x["key"]),
                                                          "checks": checks_of.get(x["key"], [])}
                                                         for x in ob.get("included_items") or []]})
                    return
                c = _cp.load(store, cid)
                if c is None:
                    _json_response(self, 404, {"ok": False, "error": "No campaign has that id."})
                    return
                ex = _cp.executions(store, cid)
                for k, e in enumerate(ex):
                    e["compared"] = _cp.compare(ex[k + 1], e) if k + 1 < len(ex) else None
                a = _cp.campaign_assessment(home, c, lambda p: assess_project(p, home=is_home))
                from conjecture_behaviour_runner import console_auth as _ca
                from conjecture_behaviour_runner import waiting as _wt
                _ob = _cp.obligations(reg, a, c, _vr.requests(store, cid), scope_options=True)
                # Proposals waiting in Review that would change what this plan uses: shown beside the
                # campaign, and while the plan is unconfirmed deciding them is its next action.
                _bearing = _wt.bearing_on(_proposal_project(slug)[1] if slug else None,
                                          set(_ob.get("included_keys") or []))
                _json_response(self, 200, {"ok": True, "campaign": {**c, **_cp.plan_state(c, _cp.declaration(home)),
                                                                    "problems": _cp.check_definition(c),
                                                                    "reference_problems": _cp.reference_problems(c, reg, home)},
                                           "obligations": _ob,
                                           # The software revision being assured, named as the standing posture names it.
                                           "target_revision": _evr.target_revision(home),
                                           "policy": a.get("policy"), "executions": ex,
                                           # What the campaign has asked others to verify, and what came back.
                                           "verification_requests": _vr.requests(store, cid),
                                           # Its stage, counts, next action and who owes it: decided here, once.
                                           "state": _cs.state(store, cid, home, reg, None, assessment=a,
                                                              obligations=_ob, review_bearing=_bearing),
                                           # Who holds each role a step can need, so "Required from" names people.
                                           "role_holders": {r: _ca.holders(r) for r in _ca.ROLES} if sign_in else {},
                                           "you": {"user": self.user, "roles": _ca.roles_of(self.user) if sign_in else list(_ca.ROLES)},
                                           # Proposals waiting in Review that would change what this plan uses.
                                           "review_bearing": _bearing,
                                           "verification_kinds": [{"key": k, "label": _vr.KIND_LABELS[k]} for k in _vr.KINDS],
                                           # Waivers, risk acceptances, release decisions: recorded beside the
                                           # result, never folded into it.
                                           "governance": _gv.decisions(store, cid),
                                           "governance_kinds": [{"key": k, "label": _gv.KIND_LABELS[k], "authority": _gv.AUTHORITY[k]}
                                                                for k in _gv.KINDS]})
                return
            if path == "/api/assessment":
                # Declared checks against what is on record, and the adopted risks they bear on.
                from pathlib import Path as _P

                from conjecture_behaviour_runner.assessment import assess_project
                from conjecture_behaviour_runner.project_init import known_projects
                from conjecture_behaviour_runner.registry import load_project

                slug = unquote((qs.get("project") or [""])[0])
                kp, home = known_projects(), load_project()
                proj = load_project(_P(kp[slug])) if slug in kp else home
                if proj.file is None or (slug and slug not in kp and slug != proj.project):
                    _json_response(self, 200, {"available": False})
                    return
                cid = unquote((qs.get("campaign") or [""])[0])
                if cid:
                    # A campaign's posture: its policy, and only the checks its plan uses.
                    from conjecture_behaviour_runner import campaigns as _cp
                    _, store, is_home = _campaign_target(slug)
                    c = _cp.load(store, cid) if store is not None else None
                    if c is None:
                        _json_response(self, 404, {"available": False, "error": "No campaign has that id."})
                        return
                    included = None
                    if (c.get("scope") or {}).get("obligations"):
                        from conjecture_behaviour_runner.registry_api import registry as _registry
                        included = set(_cp.obligations(_registry(slug or None), {}, c)["included_keys"])
                    _json_response(self, 200, {"available": True, "project": proj.project, "campaign": cid,
                                               **_cp.campaign_posture_assessment(proj, c, lambda p: assess_project(p, home=is_home),
                                                                                included=included)})
                    return
                _json_response(self, 200, {"available": True, "project": proj.project,
                                           **assess_project(proj, home=proj.file == home.file)})
                return
            if path == "/api/stack":
                # The stack inventory, read from the files now: its freshness is computed on every read.
                from pathlib import Path as _P

                from conjecture_behaviour_runner import stack as _stack
                from conjecture_behaviour_runner.project_init import known_projects
                from conjecture_behaviour_runner.registry import load_project

                slug = unquote((qs.get("project") or [""])[0])
                kp = known_projects()
                proj = load_project(_P(kp[slug])) if slug in kp else load_project()
                if proj.file is None or (slug and slug not in kp and slug != proj.project):
                    _json_response(self, 200, {"available": False})
                    return
                if not proj.stack:
                    _json_response(self, 200, {"available": True, "project": proj.project, "declared": False,
                                               "manifests": [r for r, _ in _stack.manifests(proj.root)]})
                    return
                _json_response(self, 200, {"available": True, "project": proj.project,
                                           **_stack.describe(proj.root, proj.stack["path"], proj.stack["exclude"])})
                return
            if path == "/api/test-eval":
                # How the project's tests are started, whether its engine is running, and each check's
                # latest run (testeval.py). Reading starts nothing.
                from conjecture_behaviour_runner import testeval as _te

                proj, store, _ = _campaign_target(unquote((qs.get("project") or [""])[0]))
                if proj is None or proj.file is None:
                    _json_response(self, 200, {"available": False})
                    return
                _json_response(self, 200, {"available": True, "project": proj.project, **_te.view(store, proj)})
                return
            if path == "/api/regime":
                # The system's own test regime in Conjecture's terms: read from the latest recorded run.
                from pathlib import Path as _P

                from conjecture_behaviour_runner.project_init import known_projects
                from conjecture_behaviour_runner.regime import inventory
                from conjecture_behaviour_runner.registry import load_project

                slug = unquote((qs.get("project") or [""])[0])
                kp = known_projects()
                home = slug not in kp
                proj = load_project(_P(kp[slug])) if not home else load_project()
                if proj.file is None or (slug and home and slug != proj.project):
                    _json_response(self, 200, {"available": False, "reason": "no such project"})
                    return
                _json_response(self, 200, {"project": proj.project, **inventory(proj, home=home)})
                return
            if path == "/api/discovery":
                # The declaration against what a person accepted from discovery: computed, never stated.
                from pathlib import Path as _P

                from conjecture_behaviour_runner.discovery import reconcile
                from conjecture_behaviour_runner.project_init import known_projects
                from conjecture_behaviour_runner.registry import load_project

                slug = unquote((qs.get("project") or [""])[0])
                kp = known_projects()
                proj = load_project(_P(kp[slug])) if slug in kp else load_project()
                if proj.file is None or (slug and slug not in kp and slug != proj.project):
                    _json_response(self, 200, {"available": False})
                    return
                _json_response(self, 200, {"available": True, "project": proj.project, **reconcile(proj)})
                return
            if path == "/api/alignment":
                # How the project's constitution corresponds to the foundation obligations that apply, in
                # both directions. Read only: each correspondence is proposed and decided in Review.
                from pathlib import Path as _P

                from conjecture_behaviour_runner import alignment as _al
                from conjecture_behaviour_runner.project_init import known_projects
                from conjecture_behaviour_runner.registry import load_project

                slug = unquote((qs.get("project") or [""])[0])
                kp = known_projects()
                proj = load_project(_P(kp[slug])) if slug in kp else load_project()
                if proj.file is None or (slug and slug not in kp and slug != proj.project):
                    _json_response(self, 200, {"available": False})
                    return
                _json_response(self, 200, {"available": True, "project": proj.project, **_al.summary(proj)})
                return
            if path in ("/api/discovery/agent", "/api/conjecture-agents"):
                # Conjecture's own agents (Settings), and for one project its discovery agent: the model it
                # would use, the code-sharing policy, whether an agent-assisted run may start, and its runs.
                from conjecture_behaviour_runner import conjecture_agents
                from conjecture_behaviour_runner import discovery_agent as _da

                if path == "/api/conjecture-agents":
                    _json_response(self, 200, conjecture_agents.listing())
                    return
                home, _store, _is_home = _campaign_target(unquote((qs.get("project") or [""])[0]))
                if home is None or home.file is None:
                    _json_response(self, 200, {"available": False})
                    return
                from conjecture_behaviour_runner.model_endpoints import resolve
                _json_response(self, 200, {"available": True, "project": home.project, "modes": _da.MODES,
                                           # Which code it reads, so the panel can say so plainly.
                                           "repository_root": str(home.root),
                                           "scope": {k: (home.scope or {}).get(k) or [] for k in ("include", "exclude")},
                                           "limits": _da.LIMIT_DEFAULTS, "ceilings": _da.LIMIT_CEILINGS,
                                           "stop_reasons": _da.STOP_REASONS, "endpoint": resolve("discovery"),
                                           "policy": _da.policy(home), "can_assist": _da.can_assist(home),
                                           "always_excluded": list(_da.ALWAYS_EXCLUDED), "runs": _da.runs(home, 10)})
                return
            if path == "/api/journey-contract":
                from conjecture_behaviour_runner import journey_agent

                _json_response(self, 200, journey_agent.contract())
                return
            if path == "/api/project-file":
                from conjecture_behaviour_runner import project_file

                _json_response(self, 200, project_file.read())
                return
            if path == "/api/project-file/history":
                from conjecture_behaviour_runner import project_file

                _json_response(self, 200, {"versions": project_file.history()})
                return
            if path == "/api/registry":
                from conjecture_behaviour_runner.registry_api import registry

                _json_response(self, 200, registry(unquote((qs.get("project") or [""])[0]) or None))
                return
            if path in ("/api/catalog/regressions", "/api/catalog/fixtures"):
                from conjecture_behaviour_runner.catalog import inventory

                _json_response(self, 200, inventory(path.rsplit("/", 1)[-1]))
                return
            if path == "/api/catalog/regression-runs":
                from conjecture_behaviour_runner.catalog import regression_runs

                _json_response(self, 200, regression_runs())
                return
            if path.startswith("/api/catalog/regression-runs/"):
                from conjecture_behaviour_runner.catalog import regression_run

                rr = regression_run(unquote(path.rsplit("/", 1)[-1]))
                _json_response(self, 200 if rr else 404, rr or {"error": "run not found"})
                return
            if path == "/api/content-reports":
                from conjecture_behaviour_runner.content_reports import list_reports

                _json_response(self, 200, list_reports())
                return
            if path.startswith("/api/content-reports/"):
                from conjecture_behaviour_runner.content_reports import get_report

                rep = get_report(unquote(path.rsplit("/", 1)[-1]))
                if rep is None:
                    _json_response(self, 404, {"error": "report not found"})
                else:
                    _json_response(self, 200, rep)
                return
            if path == "/api/backlog":
                from conjecture_behaviour_runner.review_backlog import list_backlog

                def _one(key: str) -> Optional[str]:
                    vals = qs.get(key) or []
                    return vals[0] if vals else None

                try:
                    lim = int(_one("limit") or "100")
                except ValueError:
                    lim = 100
                _json_response(
                    self,
                    200,
                    list_backlog(
                        status=_one("status"),
                        classification=_one("classification"),
                        limit=lim,
                    ),
                )
                return
            if path.startswith("/api/backlog/"):
                from conjecture_behaviour_runner.review_backlog import get_backlog_item

                bid = unquote(path[len("/api/backlog/") :].strip("/"))
                payload = get_backlog_item(bid)
                _json_response(self, 200 if payload.get("ok") else 404, payload)
                return
            if path == "/api/candidates":
                from conjecture_behaviour_runner.candidates_ui import list_candidates

                def _one(key: str) -> Optional[str]:
                    vals = qs.get(key) or []
                    return vals[0] if vals else None

                limit_raw = _one("limit") or "200"
                try:
                    limit = int(limit_raw)
                except ValueError:
                    limit = 200
                _json_response(
                    self,
                    200,
                    list_candidates(
                        seal=_one("seal"),
                        priority=_one("priority"),
                        source=_one("source"),
                        q=_one("q"),
                        limit=limit,
                    ),
                )
                return
            if path.startswith("/api/candidates/"):
                rest = unquote(path[len("/api/candidates/") :].strip("/"))
                if rest.endswith("/evidence"):
                    from conjecture_behaviour_runner.candidate_run import list_evidence

                    sid = rest[: -len("/evidence")].strip("/")
                    payload = list_evidence(sid)
                    _json_response(self, 200 if payload.get("ok") else 404, payload)
                    return
                from conjecture_behaviour_runner.candidates_ui import get_candidate

                payload = get_candidate(rest)
                _json_response(self, 200 if payload.get("ok") else 404, payload)
                return
            _json_response(self, 404, {"error": "not_found"})

        def do_POST(self) -> None:  # noqa: N802
            self._t0 = time.monotonic()
            if self._refuse_non_local(True):
                return
            parsed = urlparse(self.path)
            path = parsed.path
            if not self._signed_in(path) or self._auth_routes("POST", path):
                return
            qs = parse_qs(parsed.query or "")
            try:
                if path == "/api/verdicts":
                    # A person's verdict, from the console. Agents propose verdicts; they cannot post here
                    # through the agent doors (there is no record_verdict operation).
                    from conjecture_behaviour_runner.ledger import record_verdict

                    body = _read_json_body(self)
                    out = record_verdict(str(body.get("subject_type") or ""), str(body.get("subject_key") or ""),
                                         str(body.get("disposition") or ""), note=str(body.get("note") or ""),
                                         evidence=body.get("evidence") or [], decided_by=self.user or "person")
                    _json_response(self, 200 if out.get("ok") else 400, out)
                    return
                if path == "/api/mcp":
                    # The MCP inspector: one JSON-RPC message through the real handler (read-only tools only).
                    from conjecture_behaviour_runner.mcp_server import console_exchange

                    body = _read_json_body(self)
                    out = console_exchange(str(body.get("method") or ""), body.get("params") or {})
                    _json_response(self, 200 if out.get("ok") else 400, out)
                    return
                if path in ("/api/projects/preview", "/api/projects/create"):
                    # Initialize a new project or register an existing one: the CLI's service, called
                    # with the console as its door. Preview writes nothing; create needs its digest.
                    from conjecture_behaviour_runner import project_init as pi

                    body = _read_json_body(self)
                    mode, d = str(body.get("mode") or ""), str(body.get("directory") or "")
                    name, system = str(body.get("project") or ""), str(body.get("system") or "")
                    scope = body.get("scope") if isinstance(body.get("scope"), dict) else None
                    caps = body.get("capabilities") if isinstance(body.get("capabilities"), dict) else None
                    if mode not in ("init", "register", "rename", "delete"):
                        _json_response(self, 400, {"ok": False, "problems": ["mode must be init, register, rename or delete"]})
                        return
                    if mode == "delete":
                        # Irreversible: an admin's decision. The preview is open to anyone signed in.
                        if path.endswith("create") and self._lacks("admin"):
                            return
                        out = (pi.plan_delete(name) if path.endswith("preview")
                               else pi.delete(name, str(body.get("digest") or ""), door="console"))
                        _json_response(self, 200, out)
                        return
                    if mode == "rename":
                        to = str(body.get("to") or "")
                        out = (pi.plan_rename(name, to) if path.endswith("preview")
                               else pi.rename(name, to, str(body.get("digest") or ""), door="console"))
                        _json_response(self, 200, out)
                        return
                    proposal = str(body.get("proposal") or "")
                    if path.endswith("preview"):
                        out = pi.plan_init(d, name, system, scope, caps, proposal=proposal) if mode == "init" else pi.plan_register(d)
                    elif mode == "init":
                        out = pi.initialize(d, str(body.get("digest") or ""), name, system, scope, caps, door="console",
                                            proposal=proposal, decided_by=str(body.get("decided_by") or self.user or ""))
                    else:
                        out = pi.register(d, str(body.get("digest") or ""), door="console")
                    _json_response(self, 200, out)
                    return
                if path == "/api/proposals/apply":
                    # Apply an accepted proposal: the CLI's service. A preview (dry_run) names the file
                    # and shows the diff; the apply must carry that preview's digest.
                    from conjecture_behaviour_runner.apply import apply_proposal

                    body = _read_json_body(self)
                    known, pf = _proposal_project(str(body.get("project") or ""))
                    out = (apply_proposal(str(body.get("id") or ""), dry_run=bool(body.get("dry_run")),
                                          digest=str(body.get("digest") or ""), project=pf)
                           if known else {"ok": False, "error": f"No project {body.get('project')!r} is known to this console."})
                    _json_response(self, 200 if out.get("ok") else 400, out)
                    return
                if path in ("/api/skills/install/preview", "/api/skills/install"):
                    # Install the shipped skills for a coding agent: the CLI's service, previewed first.
                    from conjecture_behaviour_runner import skills as _sk

                    body = _read_json_body(self)
                    d = str(body.get("directory") or "")
                    names = [str(n) for n in body.get("names") or []] or None
                    out = (_sk.plan_install(d, names) if path.endswith("preview")
                           else _sk.install(d, names, digest=str(body.get("digest") or ""), door="console"))
                    _json_response(self, 200, out)
                    return
                if path in ("/api/proposals/decide_set", "/api/proposals/decide", "/api/proposals/apply") and self._lacks("reviewer"):
                    return
                if path == "/api/proposals/decide_set":
                    # A person decides a whole change set: each step in order, at the version they read.
                    from conjecture_behaviour_runner.agent_api import decide_change_set

                    body = _read_json_body(self)
                    known, pf = _proposal_project(str(body.get("project") or ""))
                    vs = body.get("versions") if isinstance(body.get("versions"), dict) else {}
                    out = (decide_change_set(str(body.get("change_set") or ""), str(body.get("decision") or ""),
                                             str(body.get("note") or ""), project=pf, decided_by=self._person(), versions=vs)
                           if known else {"ok": False, "error": f"No project {body.get('project')!r} is known to this console."})
                    _json_response(self, 200 if out.get("ok") else 400, out)
                    return
                if path == "/api/proposals/decide":
                    from conjecture_behaviour_runner.agent_api import decide_proposal

                    body = _read_json_body(self)
                    known, pf = _proposal_project(str(body.get("project") or ""))
                    out = (decide_proposal(str(body.get("id") or ""), str(body.get("decision") or ""),
                                           str(body.get("note") or ""), project=pf, decided_by=self._person(),
                                           version=body.get("version") if isinstance(body.get("version"), int) else None)
                           if known else {"ok": False, "error": f"No project {body.get('project')!r} is known to this console."})
                    _json_response(self, 200 if out.get("ok") else 400, out)
                    return
                if path in ("/api/discovery/run", "/api/discovery/cancel", "/api/discovery/policy"):
                    # A person starts or cancels Conjecture's discovery agent, or authorises or revokes the
                    # project's code-sharing policy. Attributed to the signed-in person.
                    from conjecture_behaviour_runner import discovery_agent as _da

                    body = _read_json_body(self)
                    if path == "/api/discovery/cancel":
                        out = _da.cancel(str(body.get("run_id") or ""), by=self._person())
                    else:
                        home, _store, _is_home = _campaign_target(str(body.get("project") or ""))
                        if home is None or home.file is None:
                            _json_response(self, 404, {"ok": False, "error": "No conjecture.yaml was found for this project."})
                            return
                        if path == "/api/discovery/run":
                            lim = body.get("limits") if isinstance(body.get("limits"), dict) else None
                            out = _da.start(home, mode=str(body.get("mode") or ""), by=self._person(), limits=lim)
                        elif str(body.get("action") or "") == "revoke":
                            out = _da.revoke(home, by=self._person())
                        else:
                            out = _da.authorise(home, by=self._person(), provider=str(body.get("provider") or ""),
                                                model=str(body.get("model") or ""),
                                                excerpts_may_leave=bool(body.get("excerpts_may_leave")),
                                                permitted=body.get("permitted") or None, exclude=body.get("exclude") or None)
                    _json_response(self, 200 if out.get("ok") else 400, out)
                    return
                if path == "/api/model-endpoints":
                    # The model one of Conjecture's agents uses: endpoint, model, timeout and the NAME of the
                    # environment variable holding its key. The key itself is never sent or stored.
                    from conjecture_behaviour_runner import model_endpoints

                    body = _read_json_body(self)
                    out = model_endpoints.save(str(body.get("agent") or ""), body)
                    _json_response(self, 200 if out.get("ok") else 400, out)
                    return
                if path == "/api/journey-check":
                    from conjecture_behaviour_runner import journey_agent

                    _json_response(self, 200, journey_agent.validate(str(_read_json_body(self).get("text") or "")))
                    return
                if path in ("/api/campaigns/create", "/api/campaigns/save", "/api/campaigns/confirm-plan", "/api/campaigns/execute",
                            "/api/campaigns/baseline/accept", "/api/campaigns/verification-request",
                            "/api/campaigns/verification-request/return", "/api/campaigns/verification-request/close",
                            "/api/campaigns/governance", "/api/campaigns/governance/revoke"):
                    # Campaigns are files beside the project file: a definition per campaign, its
                    # confirmed plan versions, and one record per execution. Nothing else is written.
                    from conjecture_behaviour_runner import campaigns as _cp
                    from conjecture_behaviour_runner.assessment import assess_project
                    from conjecture_behaviour_runner.registry_api import registry as _registry

                    body = _read_json_body(self)
                    slug = str(body.get("project") or "")
                    home, store, is_home = _campaign_target(slug)
                    if home is None or home.file is None:
                        _json_response(self, 404, {"ok": False, "error": "No conjecture.yaml was found for this project."})
                        return
                    body = {k: v for k, v in body.items() if k != "project"}
                    cid = str(body.get("id") or "")
                    # Each campaign decision is a role's (campaign_state.OWNERS); the signed-in person
                    # is who made it, never a name typed beside the button.
                    need = {"/api/campaigns/verification-request/return": "verifier",
                            "/api/campaigns/governance": "release_authority" if body.get("kind") == "release_decision" else "assurance_owner",
                            }.get(path, "assurance_owner")
                    if self._lacks(need):
                        return
                    if sign_in and self.user:
                        body["by"] = self.user
                    if path == "/api/campaigns/create":
                        r = _cp.create(store, body, standing=getattr(home, "assessment", None), standing_packs=getattr(home, "standing_packs", None))
                    elif path == "/api/campaigns/save":
                        c = _cp.load(store, cid)
                        if c is None:
                            r = {"ok": False, "error": "No campaign has that id."}
                        else:
                            editable = ("name", "purpose", "objectives", "status", "scope", "knowledge", "policy", "verification",
                                        "evidence_requirements", "acceptance", "schedule", "packs")
                            r = _cp.save(store, {**c, **{k: body[k] for k in editable if k in body}})
                    elif path == "/api/campaigns/confirm-plan":
                        r = _cp.confirm_plan(store, cid, str(body.get("by") or ""), proj=home, reg=_registry(slug or None))
                    elif path == "/api/campaigns/baseline/accept":
                        # A named person accepts the declaration as the next baseline version.
                        r = _cp.accept_baseline(store, home, str(body.get("by") or ""))
                    elif path == "/api/campaigns/verification-request":
                        # Ask for evidence the campaign does not produce itself: by default, every
                        # obligation it includes that is not established yet.
                        from conjecture_behaviour_runner import verification_requests as _vr
                        lst = lambda k: [str(x) for x in body.get(k) or []] or None  # noqa: E731
                        r = _vr.create(store, cid, home, _registry(slug or None), lambda p: assess_project(p, home=is_home),
                                       kind=str(body.get("kind") or ""), by=str(body.get("by") or ""),
                                       keys=lst("obligations"), checks=lst("checks"),
                                       assignee=str(body.get("assignee") or ""), due=str(body.get("due") or ""),
                                       note=str(body.get("note") or ""))
                    elif path == "/api/campaigns/verification-request/return":
                        # Evidence returned under a request's correlation id, with its provenance.
                        from conjecture_behaviour_runner import verification_requests as _vr
                        prov = body.get("provenance") if isinstance(body.get("provenance"), dict) else {}
                        res = body.get("results") if isinstance(body.get("results"), list) else []
                        r = _vr.return_evidence(str(body.get("request_id") or ""), provenance=prov, results=res,
                                                commit=str(body.get("commit") or "") or None, where=store)
                    elif path == "/api/campaigns/verification-request/close":
                        from conjecture_behaviour_runner import verification_requests as _vr
                        r = _vr.close(str(body.get("request_id") or ""), str(body.get("by") or ""),
                                      cancel=bool(body.get("cancel")), reason=str(body.get("reason") or ""), where=store)
                    elif path == "/api/campaigns/governance":
                        # A waiver, risk acceptance or release decision, naming who had the authority.
                        # Recorded, never applied to the assurance result (§8).
                        from conjecture_behaviour_runner import governance as _gv
                        auth = body.get("authority") if isinstance(body.get("authority"), dict) else {}
                        r = _gv.record(store, cid, home, _registry(slug or None), lambda p: assess_project(p, home=is_home),
                                       kind=str(body.get("kind") or ""), by=str(body.get("by") or ""), authority=auth,
                                       about=[str(x) for x in body.get("about") or []], decision=str(body.get("decision") or ""),
                                       reason=str(body.get("reason") or ""), reference=str(body.get("reference") or ""),
                                       expires=str(body.get("expires") or ""), conditions=str(body.get("conditions") or ""))
                    elif path == "/api/campaigns/governance/revoke":
                        from conjecture_behaviour_runner import governance as _gv
                        r = _gv.revoke(str(body.get("decision_id") or ""), str(body.get("by") or ""),
                                       str(body.get("reason") or ""), where=store)
                    else:
                        r = _cp.execute(store, cid, home, _registry(slug or None), lambda p: assess_project(p, home=is_home))
                    _json_response(self, 200 if r.get("ok") else 400, r)
                    return
                if path in ("/api/test-eval/accept", "/api/test-eval/run", "/api/test-eval/stop"):
                    # The console runs nothing: it records a person's acceptance of how tests are
                    # started, or files a request the project's own engine takes (testeval.py).
                    from conjecture_behaviour_runner import testeval as _te

                    body = _read_json_body(self)
                    proj, store, _ = _campaign_target(str(body.get("project") or ""))
                    if proj is None or proj.file is None:
                        _json_response(self, 404, {"ok": False, "error": "No conjecture.yaml was found for this project."})
                        return
                    if self._lacks("assurance_owner"):
                        return
                    by = self.user or "person"
                    if path.endswith("/accept"):
                        r = _te.accept(store, proj, str(body.get("entry") or ""), str(body.get("digest") or ""), by)
                    elif path.endswith("/run"):
                        r = _te.request(store, proj, str(body.get("check") or ""), by)
                    else:
                        r = _te.stop(store, str(body.get("request") or ""), by)
                    _json_response(self, 200 if r.get("ok") else 400, r)
                    return
                if path == "/api/project-file/foundation-exclusion":
                    # Leave a foundation entry out of assurance, or take it back in: the edit is made to
                    # the project file as text, checked like any edit, and saved only when the console
                    # may write the file. Otherwise the edited file comes back to copy into an editor.
                    import re as _re

                    from conjecture_behaviour_runner import project_file

                    body = _read_json_body(self)
                    key = str(body.get("id") or "")
                    if not _re.match(r"^[a-z][a-z0-9_]*$", key):
                        _json_response(self, 400, {"ok": False, "error": "Not an entry id."})
                        return
                    cur = project_file.read()
                    if not cur.get("ok"):
                        _json_response(self, 404, cur)
                        return
                    reason = body.get("reason")
                    edit = project_file.with_foundation_exclusion(cur["text"], key, None if body.get("include") else str(reason or ""))
                    if not edit.get("ok"):
                        _json_response(self, 400, edit)
                        return
                    verdict = project_file.check(edit["text"])
                    if not verdict.get("ok"):
                        _json_response(self, 400, {**verdict, "error": "Not saved: the edit would add a problem to the project file."})
                        return
                    if not cur.get("writable"):
                        import difflib as _difflib

                        change = [ln for ln in _difflib.unified_diff(cur["text"].splitlines(), edit["text"].splitlines(), lineterm="", n=2)
                                  if not ln.startswith(("---", "+++"))]
                        _json_response(self, 200, {"ok": False, "read_only": True, "text": edit["text"], "change": change, "path": cur["path"],
                                                   "error": "This console cannot write conjecture.yaml here. Make this change in your editor (lines marked + are added, − removed); the whole edited file is below it."})
                        return
                    out = project_file.save(edit["text"], cur["digest"])
                    if out.get("ok"):
                        from conjecture_behaviour_runner.registry_api import sync

                        out["sync"] = sync()
                    _json_response(self, 200 if out.get("ok") else 409, out)
                    return
                if path == "/api/project-file/pack":
                    # Adopt an installed pack, or stop adopting it: the same text edit, check and save as a
                    # foundation exclusion. A read-only file returns the edit to make in an editor.
                    import re as _re

                    from conjecture_behaviour_runner import project_file
                    from conjecture_behaviour_runner.registry_api import packs as _packs

                    body = _read_json_body(self)
                    name = str(body.get("name") or "")
                    if not _re.match(r"^[a-z][a-z0-9_]*$", name) or name not in {str(x.get("name")) for x in (_packs().get("installed") or [])}:
                        _json_response(self, 400, {"ok": False, "error": "Not an installed pack."})
                        return
                    cur = project_file.read()
                    if not cur.get("ok"):
                        _json_response(self, 404, cur)
                        return
                    edit = project_file.with_pack(cur["text"], name, not body.get("drop"))
                    if not edit.get("ok"):
                        _json_response(self, 400, edit)
                        return
                    verdict = project_file.check(edit["text"])
                    if not verdict.get("ok"):
                        _json_response(self, 400, {**verdict, "error": "Not saved: adopting this pack would add a problem to the project file."})
                        return
                    if not cur.get("writable"):
                        import difflib as _difflib

                        change = [ln for ln in _difflib.unified_diff(cur["text"].splitlines(), edit["text"].splitlines(), lineterm="", n=2)
                                  if not ln.startswith(("---", "+++"))]
                        _json_response(self, 200, {"ok": False, "read_only": True, "text": edit["text"], "change": change, "path": cur["path"],
                                                   "error": "This console cannot write conjecture.yaml here. Make this change in your editor (lines marked + are added, − removed)."})
                        return
                    out = project_file.save(edit["text"], cur["digest"])
                    if out.get("ok"):
                        from conjecture_behaviour_runner.registry_api import sync

                        out["sync"] = sync()
                    _json_response(self, 200 if out.get("ok") else 409, out)
                    return
                if path == "/api/project-file/restore":
                    from conjecture_behaviour_runner import project_file

                    body = _read_json_body(self)
                    out = project_file.restore(str(body.get("name") or ""), str(body.get("base_digest") or ""))
                    if out.get("ok"):
                        from conjecture_behaviour_runner.registry_api import sync

                        out["sync"] = sync()
                    _json_response(self, 200 if out.get("ok") else (409 if out.get("conflict") else 400), out)
                    return
                if path in ("/api/project-file/check", "/api/project-file/save"):
                    from conjecture_behaviour_runner import project_file

                    body = _read_json_body(self)
                    text = str(body.get("text") or "")
                    if path.endswith("/check"):
                        _json_response(self, 200, project_file.check(text))
                        return
                    out = project_file.save(text, str(body.get("base_digest") or ""))
                    if out.get("ok"):
                        from conjecture_behaviour_runner.registry_api import sync

                        out["sync"] = sync()
                    _json_response(self, 200 if out.get("ok") else (409 if out.get("conflict") else 400), out)
                    return
                if path == "/api/registry/sync":
                    from conjecture_behaviour_runner.registry_api import sync

                    _json_response(self, 200, sync())
                    return
                if path == "/api/storage/cleanup":
                    from conjecture_behaviour_runner.journeys import cleanup

                    body = _read_json_body(self)
                    num = lambda k: (float(body[k]) if body.get(k) not in (None, "") else None)  # noqa: E731
                    keep = num("keep_last")
                    _json_response(self, 200, cleanup(
                        keep_last=int(keep) if keep is not None else None,
                        older_than_days=num("older_than_days"),
                        everything=bool(body.get("everything")),
                        include_reports=bool(body.get("include_reports", True)),
                        dry_run=bool(body.get("dry_run", True)),
                    ))
                    return
                if path == "/api/law-seek/stop":
                    from conjecture_behaviour_runner.quality_console_api import (
                        request_law_seek_stop,
                    )

                    _read_json_body(self)  # consume body if any
                    _json_response(self, 200, request_law_seek_stop())
                    return
                if path in ("/api/law-seek/run", "/api/law-seek"):
                    from conjecture_behaviour_runner.quality_console_api import (
                        get_law_seek,
                    )

                    body = _read_json_body(self)
                    live = bool(body.get("live"))
                    if "live" not in body:
                        live = (qs.get("live") or [""])[0] in ("1", "true", "yes")
                    quick = body.get("quick")
                    if quick is None:
                        quick_raw = (qs.get("quick") or ["1"])[0].lower()
                        quick = quick_raw not in ("0", "false", "no")
                    else:
                        quick = bool(quick)
                    skip_scripts = bool(body.get("skip_scripts"))
                    try:
                        payload = get_law_seek(
                            run=True,
                            live=live,
                            quick=bool(quick),
                            skip_scripts=skip_scripts,
                        )
                        code = 200 if payload.get("ok") else 500
                        _json_response(self, code, payload)
                    except Exception as exc:  # noqa: BLE001
                        _json_response(self, 500, {"ok": False, "error": str(exc)})
                    return
                if path == "/api/security-scan/run":
                    from conjecture_behaviour_runner.quality_console_api import start_security_scan

                    payload = start_security_scan()
                    _json_response(self, 200 if payload.get("ok") else 503, payload)
                    return
                if path in ("/api/architecture-audit/run", "/api/architecture-audit"):
                    from conjecture_behaviour_runner.quality_console_api import (
                        get_architecture_audit,
                    )

                    body = _read_json_body(self)
                    subject = str(body.get("subject") or "host")
                    concept_id = body.get("concept_id") or body.get("concept")
                    try:
                        payload = get_architecture_audit(
                            run=True,
                            subject=subject,
                            concept_id=str(concept_id) if concept_id else None,
                        )
                        code = 200 if payload.get("ok") else 500
                        _json_response(self, code, payload)
                    except Exception as exc:  # noqa: BLE001
                        _json_response(self, 500, {"ok": False, "error": str(exc)})
                    return
                if path == "/api/quality-snapshot":
                    from conjecture_behaviour_runner.quality_console_api import (
                        get_quality_snapshot,
                    )

                    body = _read_json_body(self)
                    try:
                        payload = get_quality_snapshot(
                            rebuild=bool(body.get("rebuild", True)),
                            run_seek=bool(body.get("run_seek")),
                            live=bool(body.get("live")),
                            quick=bool(body.get("quick", True)),
                        )
                        code = 200 if payload.get("ok") else 503
                        _json_response(self, code, payload)
                    except Exception as exc:  # noqa: BLE001
                        _json_response(self, 500, {"ok": False, "error": str(exc)})
                    return
                if path.startswith("/api/backlog/") and path.rstrip("/").endswith(
                    "/update"
                ):
                    from conjecture_behaviour_runner.review_backlog import (
                        update_backlog_item,
                    )

                    mid = path[len("/api/backlog/") :].strip("/")
                    if mid.endswith("/update"):
                        mid = mid[: -len("/update")].strip("/")
                    bid = unquote(mid)
                    body = _read_json_body(self)
                    payload = update_backlog_item(
                        bid,
                        classification=body.get("classification"),
                        status=body.get("status"),
                        analysis=body.get("analysis"),
                        suggested_fixes=body.get("suggested_fixes"),
                        fix_notes=body.get("fix_notes"),
                        related_item_ids=body.get("related_item_ids"),
                        findings=body.get("findings"),
                        reviewer=body.get("reviewer") or "session_agent",
                    )
                    _json_response(
                        self, 200 if payload.get("ok") else 400, payload
                    )
                    return
                # Session "fix" command: close open item(s) + document patch
                if path == "/api/backlog/close" or path.rstrip("/").endswith(
                    "/api/backlog/close"
                ):
                    from conjecture_behaviour_runner.review_backlog import (
                        close_open_with_patch,
                        close_with_patch,
                    )

                    body = _read_json_body(self)
                    reviewer = body.get("reviewer") or "session_agent"
                    patch = body.get("patch")
                    if patch is None and body.get("summary"):
                        patch = {
                            "summary": body.get("summary"),
                            "files": body.get("files") or [],
                            "commits": body.get("commits") or [],
                            "tests": body.get("tests") or [],
                            "seal": body.get("seal") or "",
                            "notes": body.get("fix_notes") or body.get("notes") or "",
                        }
                    item_id = body.get("item_id") or body.get("id")
                    item_ids = body.get("item_ids")
                    if item_id and not item_ids:
                        payload = close_with_patch(
                            str(item_id),
                            patch=patch,
                            fix_notes=body.get("fix_notes"),
                            related_item_ids=body.get("related_item_ids"),
                            findings=body.get("findings"),
                            analysis=body.get("analysis"),
                            reviewer=reviewer,
                        )
                    else:
                        if not patch:
                            payload = {
                                "ok": False,
                                "error": "patch_required",
                                "hint": "Body needs patch or summary (+ optional files/commits/tests)",
                            }
                        else:
                            payload = close_open_with_patch(
                                patch=patch,
                                item_ids=[str(x) for x in item_ids]
                                if isinstance(item_ids, list)
                                else None,
                                fix_notes=body.get("fix_notes"),
                                reviewer=reviewer,
                            )
                    _json_response(
                        self, 200 if payload.get("ok") else 400, payload
                    )
                    return
                if path.startswith("/api/backlog/") and path.rstrip("/").endswith(
                    "/close"
                ):
                    from conjecture_behaviour_runner.review_backlog import (
                        close_with_patch,
                    )

                    mid = path[len("/api/backlog/") :].strip("/")
                    if mid.endswith("/close"):
                        mid = mid[: -len("/close")].strip("/")
                    bid = unquote(mid)
                    body = _read_json_body(self)
                    patch = body.get("patch")
                    if patch is None and (
                        body.get("summary") or body.get("fix_notes")
                    ):
                        patch = {
                            "summary": body.get("summary") or body.get("fix_notes"),
                            "files": body.get("files") or [],
                            "commits": body.get("commits") or [],
                            "tests": body.get("tests") or [],
                            "seal": body.get("seal") or "",
                            "notes": body.get("fix_notes") or body.get("notes") or "",
                        }
                    payload = close_with_patch(
                        bid,
                        patch=patch,
                        fix_notes=body.get("fix_notes"),
                        related_item_ids=body.get("related_item_ids"),
                        findings=body.get("findings"),
                        analysis=body.get("analysis"),
                        reviewer=body.get("reviewer") or "session_agent",
                    )
                    _json_response(
                        self, 200 if payload.get("ok") else 400, payload
                    )
                    return
                if path == "/api/cleanup-conversations":
                    body = _read_json_body(self)
                    dry_run = body.get("dry_run")
                    if dry_run is None:
                        dry_run = True
                    empty_only = bool(body.get("empty_only"))
                    try:
                        max_del = int(body.get("max_delete") or 200)
                    except (TypeError, ValueError):
                        max_del = 200
                    # The declared host driver (product APIs only)
                    try:
                        from conjecture_behaviour_runner.host_adapter import driver_attr

                        cleanup_conjecture_conversations = driver_attr("cleanup_conjecture_conversations")
                        if cleanup_conjecture_conversations is None:
                            raise ImportError("host.driver declares no cleanup_conjecture_conversations")
                    except Exception as imp_exc:  # noqa: BLE001
                        _json_response(
                            self,
                            400,
                            {
                                "ok": False,
                                "error": (
                                    "cleanup_unavailable: host driver not importable "
                                    f"({type(imp_exc).__name__}: {imp_exc})"
                                ),
                            },
                        )
                        return
                    try:
                        payload = cleanup_conjecture_conversations(
                            dry_run=bool(dry_run),
                            empty_only=empty_only,
                            max_delete=max_del,
                        )
                    except Exception as exc:  # noqa: BLE001
                        _json_response(
                            self,
                            500,
                            {"ok": False, "error": str(exc)},
                        )
                        return
                    code = 200 if payload.get("ok") is not False else 400
                    _json_response(self, code, payload)
                    return
                if path == "/api/candidates/run-batch":
                    from conjecture_behaviour_runner.candidate_run import (
                        run_candidate_batch,
                    )

                    body = _read_json_body(self)
                    selection = str(body.get("selection") or "ids")
                    adapter = str(body.get("adapter") or "geometry")
                    steal = bool(body.get("steal"))
                    ids_raw = body.get("ids") or []
                    ids = [str(x) for x in ids_raw if str(x).strip()] if isinstance(
                        ids_raw, list
                    ) else []
                    filters = body.get("filters") if isinstance(body.get("filters"), dict) else {}
                    try:
                        max_sc = int(body.get("max_scenarios") or 50)
                    except (TypeError, ValueError):
                        max_sc = 50
                    payload = run_candidate_batch(
                        selection=selection,
                        ids=ids,
                        adapter=adapter,
                        steal=steal,
                        filters=filters,
                        max_scenarios=max_sc,
                        write=True,
                    )
                    code = 200
                    if payload.get("ok") is False and not payload.get("results"):
                        code = 400
                    _json_response(self, code, payload)
                    return
                if path.startswith("/api/candidates/") and path.rstrip("/").endswith(
                    "/run"
                ):
                    from conjecture_behaviour_runner.candidate_run import run_candidate

                    mid = path[len("/api/candidates/") :].strip("/")
                    if mid.endswith("/run"):
                        mid = mid[: -len("/run")].strip("/")
                    sid = unquote(mid)
                    steal = (qs.get("steal") or [""])[0] in ("1", "true", "yes")
                    payload = run_candidate(sid, steal=steal, write=True)
                    _json_response(
                        self, 200 if payload.get("ok") is not False else 400, payload
                    )
                    return
                if path.startswith("/api/candidates/") and path.rstrip("/").endswith(
                    "/findings"
                ):
                    from conjecture_behaviour_runner.candidate_run import list_evidence
                    from conjecture_behaviour_runner.candidates_ui import get_candidate
                    from conjecture_behaviour_runner.findings_author import (
                        attach_findings_to_evidence,
                    )

                    mid = path[len("/api/candidates/") :].strip("/")
                    if mid.endswith("/findings"):
                        mid = mid[: -len("/findings")].strip("/")
                    sid = unquote(mid)
                    body = _read_json_body(self)
                    use_llm = body.get("use_llm")
                    if use_llm is None:
                        use_llm = True
                    cand = get_candidate(sid)
                    scenario = cand.get("scenario") if cand.get("ok") else {}
                    evlist = list_evidence(sid)
                    evidence = None
                    if evlist.get("runs"):
                        evidence = dict(evlist["runs"][0])
                    if not evidence:
                        # Minimal empty evidence shell from scenario alone
                        evidence = {
                            "ok": True,
                            "scenario_id": sid,
                            "run": {"passed": None, "failures": [], "turns": []},
                            "what_actually_happened": {
                                "turns": (scenario or {}).get("incident_turns") or [],
                            },
                        }
                    attach_findings_to_evidence(
                        evidence,
                        scenario=scenario if isinstance(scenario, dict) else {},
                        use_llm=bool(use_llm),
                    )
                    # Persist latest with findings
                    try:
                        from pathlib import Path
                        from conjecture_behaviour_runner.candidates_ui import (
                            resolve_candidates_dir,
                        )

                        cdir = resolve_candidates_dir()
                        if cdir is not None:
                            ed = Path(cdir) / "evidence" / sid
                            ed.mkdir(parents=True, exist_ok=True)
                            (ed / "latest.json").write_text(
                                json.dumps(evidence, indent=2) + "\n",
                                encoding="utf-8",
                            )
                            evidence["latest_path"] = str(ed / "latest.json")
                    except Exception:  # noqa: BLE001
                        pass
                    _json_response(
                        self,
                        200,
                        {
                            "ok": True,
                            "scenario_id": sid,
                            "findings": evidence.get("findings"),
                            "evidence": evidence,
                        },
                    )
                    return
            except Exception as exc:  # noqa: BLE001
                _json_response(self, 500, {"error": str(exc)})
                return
            _json_response(self, 404, {"error": "not_found"})

    return Handler


def _default_ui_host() -> str:
    """Bind host for the console: loopback unless CONJECTURE_UI_HOST says otherwise (local_only)."""
    return (os.environ.get("CONJECTURE_UI_HOST") or "").strip() or "127.0.0.1"


def _guess_lan_ips() -> list[str]:
    """Best-effort non-loopback IPv4s for WSL/Windows open hints."""
    ips: list[str] = []
    try:
        import socket

        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if ip and not ip.startswith("127.") and ip not in ips:
                ips.append(ip)
    except Exception:  # noqa: BLE001
        pass
    # /proc net route heuristic (WSL eth0)
    try:
        import subprocess

        out = subprocess.check_output(
            ["hostname", "-I"], text=True, stderr=subprocess.DEVNULL, timeout=2,
        )
        for tok in out.split():
            if tok and not tok.startswith("127.") and tok not in ips:
                ips.append(tok)
    except Exception:  # noqa: BLE001
        pass
    return ips[:4]


def serve_ui(
    *,
    host: str | None = None,
    port: int = 8765,
    open_browser: bool = True,
    allow_network: bool = False,
) -> None:
    """Block and serve the local console. Loopback only unless ``allow_network`` (local_only)."""
    from conjecture_behaviour_runner.local_only import network_warning, resolve_bind

    bind_host = resolve_bind(host, allow_network=allow_network)
    handler = _make_handler()

    class _ReuseHTTPServer(ThreadingHTTPServer):
        allow_reuse_address = True

    try:
        httpd = _ReuseHTTPServer((bind_host, port), handler)
    except OSError as exc:
        print(
            f"ERROR: cannot bind {bind_host}:{port} ({exc}).\n"
            f"  Is another console already running?\n"
            f"  Check: ss -ltnp | grep {port}\n"
            f"  Stop:  scripts/quality-console.sh stop",
            flush=True,
        )
        raise SystemExit(1) from exc

    open_url = f"http://127.0.0.1:{port}/"
    print(
        "Conjecture · Agentic Engineering Assurance  (console)",
        flush=True,
    )
    print(f"  Listening on {bind_host}:{port}  ·  single port for all quality UI", flush=True)
    print(f"  Open → {open_url}", flush=True)
    print(
        f"         {open_url}#/system-map  ·  #/laws  ·  #/program/purity_scoreboard  ·  #/seek",
        flush=True,
    )
    print(
        f"  Surface map (same port, no http.server) → {open_url}surface-map",
        flush=True,
    )
    warn = network_warning(bind_host)
    if warn:
        print("  " + warn, flush=True)
    if bind_host in ("0.0.0.0", "::", "[::]"):
        for ip in _guess_lan_ips():
            print(
                f"  WSL/LAN (if localhost fails from Windows) → "
                f"http://{ip}:{port}/",
                flush=True,
            )
    print(
        "  Programs: Authority · State and context · Interaction and delivery · Cognitive responsibility · Construction integrity · Seal integrity · Coverage verification",
        flush=True,
    )
    print(
        "  Proof tools: Coverage battery · Author · Runner · Verdict | Ops: Admin · Help",
        flush=True,
    )
    print("  APIs: /api/quality-snapshot · /api/law-seek · /api/laws", flush=True)
    print(
        "  Port policy: do not spin extra ports for quality artifacts "
        f"(no python -m http.server). Use this :{port} only.",
        flush=True,
    )
    print("Ctrl+C to stop.", flush=True)
    if open_browser:
        threading.Timer(0.4, lambda: webbrowser.open(open_url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.", flush=True)
    finally:
        httpd.server_close()


def main(argv: Optional[list[str]] = None) -> int:
    import argparse

    p = argparse.ArgumentParser(prog="conjecture ui")
    p.add_argument(
        "--host",
        default=None,
        help="Bind address (default: CONJECTURE_UI_HOST or 127.0.0.1)",
    )
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--no-browser", action="store_true")
    p.add_argument("--allow-network", action="store_true", help="Allow a non-loopback bind (a container publishing on 127.0.0.1 only)")
    args = p.parse_args(argv)
    serve_ui(host=args.host, port=args.port, open_browser=not args.no_browser, allow_network=args.allow_network)
    return 0
