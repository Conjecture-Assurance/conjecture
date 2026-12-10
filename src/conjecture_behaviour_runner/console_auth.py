"""Console sign-in: a user name and password, and a session cookie.

Deliberately simple. The people who may sign in live in the installation's database
(``console_users``), so the CLI and every console on this installation share them. Passwords are
stored as scrypt hashes; a session keeps only the SHA-256 of its token.

The first time anyone signs in to an installation that has no users, ``admin`` / ``admin`` is
created. Change it with ``conjecture user password admin``.

Sign-in authenticates the person. It does not widen who can reach the console: the local-only
guards (``local_only``) still apply, and a decision is attributed to the signed-in person.
"""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

# What a person who signs in may decide. Sign-in says who they are; a role says which decisions are
# theirs. A campaign's next step names the role it needs (campaign_state.OWNERS), Review needs a
# reviewer, and an admin manages people and their roles.
ROLES: dict[str, str] = {
    "admin": "Adds people and gives them roles",
    "reviewer": "Decides proposals in Review",
    "assurance_owner": "Accepts the baseline, confirms plans, executes campaigns, asks for verification, records waivers",
    "verifier": "Returns the evidence a verification request asks for",
    "release_authority": "Records release decisions",
}

INITIAL_USERNAME = "admin"
INITIAL_PASSWORD = "admin"
SESSION_COOKIE = "conjecture_session"
SESSION_DAYS = 7

_N, _R, _P = 2**14, 8, 1


def _now() -> datetime:
    return datetime.now(timezone.utc)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=32)
    return f"scrypt${_N}${_R}${_P}${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, n, r, p, salt, dk = stored.split("$")
        if algo != "scrypt":
            return False
        got = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p),
                             dklen=len(bytes.fromhex(dk)))
        return hmac.compare_digest(got.hex(), dk)
    except (ValueError, TypeError):
        return False


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _aware(dt: datetime) -> datetime:
    # SQLite hands back naive datetimes; they were written in UTC.
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _ensure_initial_user(s) -> None:
    from sqlalchemy import func, select

    from conjecture_behaviour_runner.proposal_store import _actor
    from conjecture_behaviour_runner.store.models import ConsoleUser

    if s.scalar(select(func.count()).select_from(ConsoleUser)):
        return
    aid = _actor(s, INITIAL_USERNAME, "person")
    s.add(ConsoleUser(username=INITIAL_USERNAME, actor_id=aid, password_hash=hash_password(INITIAL_PASSWORD),
                      created_at=_now(), password_changed_at=_now(), roles=list(ROLES)))
    s.flush()


def sign_in(username: str, password: str) -> Optional[str]:
    """A new session token for a correct user name and password, else None."""
    from conjecture_behaviour_runner.store.db import operational
    from conjecture_behaviour_runner.store.models import ConsoleSession, ConsoleUser

    username = (username or "").strip()
    with operational() as s, s.begin():
        _ensure_initial_user(s)
        user = s.get(ConsoleUser, username)
        if user is None:
            verify_password(password or "", hash_password("x"))  # same work either way
            return None
        if not verify_password(password or "", user.password_hash):
            return None
        token = secrets.token_urlsafe(32)
        s.add(ConsoleSession(token_hash=_token_hash(token), username=username, created_at=_now(),
                             expires_at=_now() + timedelta(days=SESSION_DAYS)))
        return token


def session_user(token: Optional[str]) -> Optional[str]:
    """The user name a session token belongs to, or None if it is unknown or expired."""
    if not token:
        return None
    from conjecture_behaviour_runner.store.db import operational
    from conjecture_behaviour_runner.store.models import ConsoleSession

    with operational() as s, s.begin():
        row = s.get(ConsoleSession, _token_hash(token))
        if row is None:
            return None
        if _aware(row.expires_at) <= _now():
            s.delete(row)
            return None
        return row.username


def sign_out(token: Optional[str]) -> None:
    if not token:
        return
    from conjecture_behaviour_runner.store.db import operational
    from conjecture_behaviour_runner.store.models import ConsoleSession

    with operational() as s, s.begin():
        row = s.get(ConsoleSession, _token_hash(token))
        if row is not None:
            s.delete(row)


def set_password(username: str, password: str) -> None:
    """Set a user's password, creating the user if needed. Their other sessions end."""
    from sqlalchemy import delete

    from conjecture_behaviour_runner.proposal_store import _actor
    from conjecture_behaviour_runner.store.db import operational
    from conjecture_behaviour_runner.store.models import ConsoleSession, ConsoleUser

    username = (username or "").strip()
    if not username or not password:
        raise ValueError("a user name and a password are both required")
    with operational() as s, s.begin():
        user = s.get(ConsoleUser, username)
        if user is None:
            s.add(ConsoleUser(username=username, actor_id=_actor(s, username, "person"),
                              password_hash=hash_password(password), created_at=_now(), password_changed_at=_now(),
                              roles=[]))
        else:
            user.password_hash = hash_password(password)
            user.password_changed_at = _now()
            s.execute(delete(ConsoleSession).where(ConsoleSession.username == username))


def cookie_token(cookie_header: Optional[str]) -> Optional[str]:
    from http.cookies import CookieError, SimpleCookie

    if not cookie_header:
        return None
    try:
        c = SimpleCookie(cookie_header)
    except CookieError:
        return None
    m = c.get(SESSION_COOKIE)
    return m.value if m else None


def set_cookie_header(token: str) -> str:
    return (f"{SESSION_COOKIE}={token}; Path=/; HttpOnly; SameSite=Strict; "
            f"Max-Age={SESSION_DAYS * 86400}")


def clear_cookie_header() -> str:
    return f"{SESSION_COOKIE}=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0"


def check_password(username: str, password: str) -> bool:
    """Whether ``password`` is ``username``'s: how a person proves who they are outside the console
    (the CLI asks for it before recording their decision)."""
    from conjecture_behaviour_runner.store.db import operational
    from conjecture_behaviour_runner.store.models import ConsoleUser

    with operational() as s, s.begin():
        _ensure_initial_user(s)
        user = s.get(ConsoleUser, (username or "").strip())
        if user is None:
            verify_password(password or "", hash_password("x"))  # same work either way
            return False
        return verify_password(password or "", user.password_hash)


def uses_initial_password(username: str) -> bool:
    """The first user still signs in with the password every installation starts with."""
    return username == INITIAL_USERNAME and check_password(username, INITIAL_PASSWORD)


def users() -> list[str]:
    from sqlalchemy import select

    from conjecture_behaviour_runner.store.db import operational
    from conjecture_behaviour_runner.store.models import ConsoleUser

    with operational() as s, s.begin():
        _ensure_initial_user(s)
        return list(s.scalars(select(ConsoleUser.username).order_by(ConsoleUser.username)))


_NAME = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
MIN_PASSWORD = 8


def roles_of(username: Optional[str]) -> list[str]:
    """The roles a person holds, in ROLES order."""
    if not username:
        return []
    from conjecture_behaviour_runner.store.db import operational
    from conjecture_behaviour_runner.store.models import ConsoleUser

    with operational() as s:
        u = s.get(ConsoleUser, username)
        held = set((u.roles or []) if u is not None else [])
    return [r for r in ROLES if r in held]


def holders(role: str) -> list[str]:
    """Who holds a role, by user name."""
    return [u for u, rs in people() if role in rs]


def people() -> list[tuple[str, list[str]]]:
    """Every person who signs in here, with their roles."""
    return [(u, roles_of(u)) for u in users()]


def set_roles(by: str, username: str, roles: list[str]) -> None:
    """An admin gives a person their roles. The last admin cannot give the role up: someone must
    always be able to add people."""
    from conjecture_behaviour_runner.store.db import operational
    from conjecture_behaviour_runner.store.models import ConsoleUser

    if "admin" not in roles_of(by):
        raise ValueError("only an admin gives roles")
    bad = [r for r in roles if r not in ROLES]
    if bad:
        raise ValueError(f"no role {bad[0]!r}; roles are {', '.join(ROLES)}")
    if "admin" not in roles and holders("admin") == [username]:
        raise ValueError(f"{username} is the only admin; give someone else the admin role first")
    with operational() as s, s.begin():
        u = s.get(ConsoleUser, username)
        if u is None:
            raise ValueError(f"{username!r} does not sign in here")
        u.roles = [r for r in ROLES if r in roles]


def add_user(username: str, password: str) -> None:
    """Add a person who may sign in. Refuses a name already taken: changing someone's password is
    theirs to do, or the CLI's (conjecture user)."""
    username = (username or "").strip().lower()
    if not _NAME.match(username):
        raise ValueError("a user name is lowercase letters, digits, '.', '-' and '_', up to 64 characters")
    if len(password or "") < MIN_PASSWORD:
        raise ValueError(f"a password has at least {MIN_PASSWORD} characters")
    if username in users():
        raise ValueError(f"{username!r} already signs in here")
    set_password(username, password)


def change_password(username: str, current: str, new: str) -> None:
    """A person changes their own password, proving the current one. Their other sessions end."""
    if not check_password(username, current):
        raise ValueError("the current password is not right")
    if len(new or "") < MIN_PASSWORD:
        raise ValueError(f"a password has at least {MIN_PASSWORD} characters")
    if new == INITIAL_PASSWORD or new == current:
        raise ValueError("choose a password other than the current or the initial one")
    set_password(username, new)


_STYLE = """
  *{box-sizing:border-box}
  body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#fafafa;
       font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;color:#18181b}
  .wrap{width:100%;max-width:24rem;padding:1rem}
  .brand{text-align:center;margin-bottom:2rem}
  .brand img{width:40px;height:40px;display:block;margin:0 auto .75rem}
  .brand h1{font-size:20px;font-weight:600;margin:0}
  .brand p{font-size:14px;color:#71717a;margin:.25rem 0 0}
  .card{background:#fff;border:1px solid #e4e4e7;border-radius:8px;padding:1.5rem;box-shadow:0 1px 2px rgba(0,0,0,.05);margin-bottom:1rem}
  h2{font-size:16px;font-weight:500;margin:0 0 1rem}
  label{display:block;font-size:13px;color:#52525b;margin:0 0 .25rem}
  input{width:100%;border:1px solid #e4e4e7;border-radius:6px;padding:.5rem .75rem;font-size:14px;color:#18181b;margin-bottom:.75rem}
  input:focus{outline:none;border-color:#3b82f6;box-shadow:0 0 0 1px #3b82f6}
  button{width:100%;border:0;border-radius:6px;background:#18181b;color:#fff;padding:.55rem;font-size:14px;font-weight:500;cursor:pointer}
  button:hover{background:#27272a}
  .err{border:1px solid #fde68a;background:#fffbeb;color:#92400e;border-radius:6px;padding:.6rem .75rem;font-size:13px;margin-bottom:1rem}
  .ok{border:1px solid #bbf7d0;background:#f0fdf4;color:#166534;border-radius:6px;padding:.6rem .75rem;font-size:13px;margin-bottom:1rem}
  .muted{font-size:13px;color:#71717a;margin:0 0 1rem}
  a{color:#18181b}
"""


def _page(title: str, body: str) -> bytes:
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · Conjecture</title><link rel="icon" href="/favicon.svg">
<style>{_STYLE}</style></head>
<body><div class="wrap">
  <div class="brand"><img src="/static/conjecture-mark.png" alt=""><h1>Conjecture</h1>
    <p>Agentic engineering assurance</p></div>
{body}
</div></body></html>""".encode()


def sign_in_page(error: str = "") -> bytes:
    """The sign-in page: the mark, the name, a user name, a password, one button."""
    import html

    err = (f'<div class="err">{html.escape(error)}</div>' if error else "")
    return _page("Sign in", f"""  <div class="card"><h2>Sign in</h2>{err}
    <form method="post" action="/login">
      <label for="u">User name</label><input id="u" name="username" autocomplete="username" autofocus required>
      <label for="p">Password</label><input id="p" name="password" type="password" autocomplete="current-password" required>
      <button type="submit">Sign in</button>
    </form></div>""")


def account_page(username: str, message: str = "", error: str = "") -> bytes:
    """Your password, and the people who may sign in."""
    import html

    note = (f'<div class="err">{html.escape(error)}</div>' if error else
            f'<div class="ok">{html.escape(message)}</div>' if message else "")
    initial = ('<div class="err">You are signing in with the initial password. Change it before anyone else can '
               'reach this console.</div>' if uses_initial_password(username) else "")
    mine = roles_of(username)
    admin = "admin" in mine
    rows = []
    for u, rs in people():
        boxes = "".join(f'<label style="display:inline-flex;gap:.3rem;align-items:center;margin:0 .8rem .3rem 0;font-size:13px">'
                        f'<input type="checkbox" name="role_{r}" style="width:auto;margin:0"{" checked" if r in rs else ""}'
                        f'{"" if admin else " disabled"}>{html.escape(r.replace("_", " "))}</label>' for r in ROLES)
        rows.append(f'<form method="post" action="/account/roles" style="border-top:1px solid #f4f4f5;padding:.6rem 0">'
                    f'<input type="hidden" name="username" value="{html.escape(u)}"><strong style="font-size:14px">{html.escape(u)}</strong>'
                    f'<div style="margin-top:.35rem">{boxes}</div>'
                    + ('<button type="submit" style="width:auto;padding:.3rem .8rem;font-size:13px">Save roles</button>' if admin else "")
                    + "</form>")
    add = ("" if not admin else '<div class="card"><h2>Add a person</h2><form method="post" action="/account/people">'
           '<label for="un">User name</label><input id="un" name="username" autocomplete="off" required>'
           '<label for="pw">Their first password</label><input id="pw" name="password" type="password" '
           f'autocomplete="new-password" minlength="{MIN_PASSWORD}" required><button type="submit">Add</button></form></div>')
    only = "" if admin else "Only an admin changes roles."
    legend = "".join(f"<li><strong>{html.escape(r.replace('_', ' '))}</strong>: {html.escape(d)}</li>" for r, d in ROLES.items())
    return _page("Account", f"""  {note}{initial}
  <div class="card"><h2>Your password</h2>
    <p class="muted">Signed in as <strong>{html.escape(username)}</strong>. Decisions you make are recorded under this name.
    Your roles: {html.escape(", ".join(r.replace("_", " ") for r in mine) or "none yet")}.</p>
    <form method="post" action="/account/password">
      <label for="cur">Current password</label><input id="cur" name="current" type="password" autocomplete="current-password" required>
      <label for="new">New password</label><input id="new" name="new" type="password" autocomplete="new-password" minlength="{MIN_PASSWORD}" required>
      <label for="again">New password again</label><input id="again" name="again" type="password" autocomplete="new-password" required>
      <button type="submit">Change password</button>
    </form></div>
  <div class="card" data-testid="people-roles"><h2>People and roles</h2>
    <p class="muted">Each person decides under their own name, and only what their roles cover; agents only propose.
    {only}</p>
    <ul class="muted" style="padding-left:1.1rem">{legend}</ul>
    {"".join(rows)}</div>
  {add}
  <p class="muted" style="text-align:center"><a href="/">Back to the console</a></p>""")
