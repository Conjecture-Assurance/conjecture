"""The package ships no account email, credential or infrastructure address, and its host
connection has no default identity."""
from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

import re
import subprocess

# The package names no adopter's secrets, not even as a list of strings to refuse: a deny-list of
# real values publishes them. So the rules here are generic. An adopter that wants to check for its
# own literals does that from its own repository.
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[a-z]{2,})")
ALLOWED_EMAIL_DOMAINS = {"example.com", "example.org", "example.net", "anthropic.com"}
URL_CREDENTIAL = re.compile(r"://([^/\s:@]+):([^/\s@]{4,})@")
PLACEHOLDER_PASSWORDS = re.compile(r"^(pass|password|\$\{[A-Z_]+(:-[a-z]+)?\}|…|\.\.\.)$")
IPV4 = re.compile(r"\b(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})\b")


def _tracked_text_files():
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        paths = [ROOT / p for p in out.splitlines() if p]
    except (OSError, subprocess.CalledProcessError):
        paths = [p for p in ROOT.rglob("*") if p.is_file()]
    for p in paths:
        if p.is_file() and "__pycache__" not in p.parts and p.name != "MANIFEST.yaml":
            try:
                yield p, p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue


def _private_or_documentation(octets: tuple[int, ...]) -> bool:
    a, b = octets[0], octets[1]
    return (a in (0, 10, 127) or (a == 192 and b == 168) or (a == 172 and 16 <= b <= 31)
            or (a, b) in ((192, 0), (198, 51), (203, 0)) or (a == 169 and b == 254))


def test_no_real_email_address_in_the_tree() -> None:
    hits = [f"{p.relative_to(ROOT)}: {m.group(0)}" for p, t in _tracked_text_files()
            for m in EMAIL.finditer(t) if m.group(1).lower() not in ALLOWED_EMAIL_DOMAINS]
    assert not hits, "an email address outside the example domains:\n" + "\n".join(hits)


def test_no_credential_in_a_url() -> None:
    hits = [f"{p.relative_to(ROOT)}: {m.group(1)}:***@" for p, t in _tracked_text_files()
            for m in URL_CREDENTIAL.finditer(t) if not PLACEHOLDER_PASSWORDS.match(m.group(2))]
    assert not hits, "a URL carries a credential:\n" + "\n".join(hits)


def test_no_public_ip_address() -> None:
    hits = []
    for p, t in _tracked_text_files():
        for m in IPV4.finditer(t):
            octets = tuple(int(x) for x in m.groups())
            if max(octets) <= 255 and not _private_or_documentation(octets) and m.group(0).count(".") == 3:
                hits.append(f"{p.relative_to(ROOT)}: {m.group(0)}")
    assert not hits, "a public IP address:\n" + "\n".join(hits)


def test_host_env_has_no_email_default() -> None:
    import os

    from conjecture_behaviour_runner.host_env import (
        host_base_url,
        host_connection_status,
        host_email,
        host_password,
    )

    # Clear host env so we prove package defaults are empty
    for k in list(os.environ):
        if k.startswith("CONJECTURE_HOST_") or k.startswith("CONJECTURE_BOT0_"):
            if k.endswith(("_EMAIL", "_PASSWORD", "_BASE_URL")):
                os.environ.pop(k, None)

    assert host_email() == ""
    assert host_password() == ""
    assert host_base_url() == ""
    st = host_connection_status()
    assert st["email"] is None
    assert st["email_set"] is False
    assert st["configured"] is False
    assert "admin@" not in (st.get("note") or "")


def test_host_env_reads_only_the_portable_names() -> None:
    """The package names no host, so it reads no host-branded alias: CONJECTURE_HOST_* only."""
    import os

    from conjecture_behaviour_runner.host_env import host_email

    os.environ["CONJECTURE_HOST_EMAIL"] = "tester@example.com"
    assert host_email() == "tester@example.com"
    os.environ.pop("CONJECTURE_HOST_EMAIL", None)
    os.environ["CONJECTURE_PRODUCT_EMAIL"] = "alias@example.com"
    assert host_email() == ""
    os.environ.pop("CONJECTURE_PRODUCT_EMAIL", None)
