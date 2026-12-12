"""Console sign-in: the first sign-in creates admin/admin, pages and API calls need a session,
and a decision is attributed to the person signed in."""
from __future__ import annotations

import http.client
import threading
import urllib.parse
from http.server import ThreadingHTTPServer

import pytest

from conjecture_behaviour_runner import console_auth as ca
from conjecture_behaviour_runner.ui_server import _make_handler


@pytest.fixture()
def console():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler())
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        yield httpd.server_address[1]
    finally:
        httpd.shutdown()
        httpd.server_close()


def _req(port, method, path, body=None, headers=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    h = {"Host": f"127.0.0.1:{port}", **(headers or {})}
    if method == "POST":
        h.setdefault("Origin", f"http://127.0.0.1:{port}")
    c.request(method, path, body=body, headers=h)
    r = c.getresponse()
    return r.status, dict(r.getheaders()), r.read()


def _sign_in(port, user="admin", pw="admin"):
    form = urllib.parse.urlencode({"username": user, "password": pw})
    return _req(port, "POST", "/login", form, {"Content-Type": "application/x-www-form-urlencoded"})


def _cookie(headers):
    return headers["Set-Cookie"].split(";", 1)[0]


def test_passwords_are_hashed_and_checked():
    h = ca.hash_password("s3cret")
    assert "s3cret" not in h and h.startswith("scrypt$")
    assert ca.verify_password("s3cret", h)
    assert not ca.verify_password("wrong", h)
    assert not ca.verify_password("s3cret", "garbage")


def test_signed_out_page_goes_to_sign_in_and_api_says_401(console):
    st, h, _ = _req(console, "GET", "/")
    assert st == 303 and h["Location"] == "/login"
    st, _, body = _req(console, "GET", "/api/proposals")
    assert st == 401 and b"sign in first" in body
    st, _, body = _req(console, "GET", "/login")
    assert st == 200 and b"Sign in" in body
    st, _, _ = _req(console, "GET", "/static/conjecture-mark.png")
    assert st != 401 and st != 303


def test_first_sign_in_is_admin_admin_and_a_wrong_password_is_refused(console):
    st, _, body = _sign_in(console, "admin", "nope")
    assert st == 401 and b"do not match" in body
    st, h, _ = _sign_in(console)
    assert st == 303 and h["Location"] == "/"
    assert "HttpOnly" in h["Set-Cookie"] and "SameSite=Strict" in h["Set-Cookie"]
    cookie = _cookie(h)
    st, _, body = _req(console, "GET", "/api/auth/me", headers={"Cookie": cookie})
    assert st == 200 and b'"admin"' in body
    st, _, _ = _req(console, "GET", "/", headers={"Cookie": cookie})
    assert st == 200


def test_sign_out_ends_the_session(console):
    cookie = _cookie(_sign_in(console)[1])
    st, h, _ = _req(console, "POST", "/logout", headers={"Cookie": cookie})
    assert st == 303 and h["Location"] == "/login"
    st, _, _ = _req(console, "GET", "/api/auth/me", headers={"Cookie": cookie})
    assert st == 401


def test_changing_the_password_signs_the_old_sessions_out(console):
    cookie = _cookie(_sign_in(console)[1])
    ca.set_password("admin", "better-one")
    assert _req(console, "GET", "/api/auth/me", headers={"Cookie": cookie})[0] == 401
    assert _sign_in(console)[0] == 401
    assert _sign_in(console, "admin", "better-one")[0] == 303


def test_the_session_token_is_not_stored(console):
    from sqlalchemy import select

    from conjecture_behaviour_runner.store.db import operational
    from conjecture_behaviour_runner.store.models import ConsoleSession

    token = _cookie(_sign_in(console)[1]).split("=", 1)[1]
    with operational() as s:
        stored = [r.token_hash for r in s.scalars(select(ConsoleSession))]
    assert stored and token not in stored


def test_an_expired_session_is_refused():
    from datetime import timedelta

    from conjecture_behaviour_runner.store.db import operational
    from conjecture_behaviour_runner.store.models import ConsoleSession

    token = ca.sign_in("admin", "admin")
    assert ca.session_user(token) == "admin"
    with operational() as s, s.begin():
        row = s.get(ConsoleSession, ca._token_hash(token))
        row.expires_at = ca._now() - timedelta(seconds=1)
    assert ca.session_user(token) is None


def _form(port, path, cookie, **fields):
    return _req(port, "POST", path, urllib.parse.urlencode(fields),
                {"Content-Type": "application/x-www-form-urlencoded", "Cookie": cookie})


def test_the_initial_password_is_flagged_until_it_is_changed(console):
    import json
    _, h, _ = _sign_in(console)
    old = _cookie(h)
    _, _, body = _req(console, "GET", "/api/auth/me", headers={"Cookie": old})
    assert json.loads(body)["initial_password"] is True
    st, _, body = _req(console, "GET", "/account", headers={"Cookie": old})
    assert st == 200 and b"initial password" in body
    st, _, body = _form(console, "/account/password", old, current="wrong", new="a-good-pass", again="a-good-pass")
    assert st == 400 and b"current password is not right" in body
    st, _, body = _form(console, "/account/password", old, current="admin", new="short", again="short")
    assert st == 400 and b"at least 8" in body
    st, h, _ = _form(console, "/account/password", old, current="admin", new="a-good-pass", again="a-good-pass")
    assert st == 303 and h["Location"].startswith("/account")
    new = _cookie(h)
    assert _req(console, "GET", "/api/auth/me", headers={"Cookie": old})[0] == 401, "the old session ended"
    _, _, body = _req(console, "GET", "/api/auth/me", headers={"Cookie": new})
    assert json.loads(body) == {"username": "admin", "sign_in_required": True, "initial_password": False,
                                "roles": list(ca.ROLES)}
    assert _sign_in(console, "admin", "admin")[0] == 401


def test_a_signed_in_person_adds_another_who_then_decides_under_their_own_name(console):
    _, h, _ = _sign_in(console)
    me = _cookie(h)
    st, _, body = _form(console, "/account/people", me, username="Ana", password="ana-password")
    assert st == 200 and b"ana may now sign in" in body
    st, _, body = _form(console, "/account/people", me, username="ana", password="another-pass")
    assert st == 400 and b"already signs in" in body
    assert _sign_in(console, "ana", "ana-password")[0] == 303
    assert ca.users() == ["admin", "ana"]


def test_the_account_page_needs_a_session(console):
    st, h, _ = _req(console, "GET", "/account")
    assert st == 303 and h["Location"] == "/login"
    st, _, _ = _req(console, "POST", "/account/people", urllib.parse.urlencode({"username": "x", "password": "12345678"}),
                    {"Content-Type": "application/x-www-form-urlencoded"})
    assert st in (303, 401) and ca.users() == ["admin"]


def test_a_person_decides_only_what_their_roles_cover(console):
    """Sign-in says who someone is; a role says which decisions are theirs. A person without the
    reviewer role is refused in Review and told who holds it; the last admin cannot give the role up."""
    import json
    _, h, _ = _sign_in(console)
    admin = _cookie(h)
    _form(console, "/account/people", admin, username="ana", password="ana-password")
    assert ca.roles_of("ana") == [] and ca.roles_of("admin") == list(ca.ROLES)
    _, h, _ = _sign_in(console, "ana", "ana-password")
    ana = _cookie(h)
    st, _, body = _req(console, "POST", "/api/proposals/decide", json.dumps({"id": "prop_x", "decision": "accepted"}),
                       {"Cookie": ana, "Content-Type": "application/json"})
    out = json.loads(body)
    assert st == 403 and out["role_needed"] == "reviewer" and "admin holds it" in out["error"]
    st, _, body = _form(console, "/account/roles", ana, username="ana", role_reviewer="on")
    assert st == 400 and b"Only an admin gives roles" in body
    st, _, _ = _form(console, "/account/roles", admin, username="ana", role_reviewer="on")
    assert st == 200 and ca.roles_of("ana") == ["reviewer"]
    st, _, body = _req(console, "POST", "/api/proposals/decide", json.dumps({"id": "prop_x", "decision": "accepted"}),
                       {"Cookie": ana, "Content-Type": "application/json"})
    assert st != 403, body
    st, _, body = _form(console, "/account/roles", admin, username="admin", role_reviewer="on")
    assert st == 400 and b"only admin" in body
    _, _, body = _req(console, "GET", "/api/auth/me", headers={"Cookie": ana})
    assert json.loads(body)["roles"] == ["reviewer"]


def test_only_an_admin_deletes_a_project(console):
    """A delete is irreversible, so it is an admin's decision; anyone signed in may preview one."""
    import json
    _, h, _ = _sign_in(console)
    _form(console, "/account/people", _cookie(h), username="ana", password="ana-password")
    _, h, _ = _sign_in(console, "ana", "ana-password")
    ana = {"Cookie": _cookie(h), "Content-Type": "application/json"}
    st, _, body = _req(console, "POST", "/api/projects/preview", json.dumps({"mode": "delete", "project": "nope"}), ana)
    assert st == 200 and json.loads(body)["ok"] is False
    st, _, body = _req(console, "POST", "/api/projects/create",
                       json.dumps({"mode": "delete", "project": "nope", "digest": "x"}), ana)
    out = json.loads(body)
    assert st == 403 and out["role_needed"] == "admin"
