"""The package ships no account email, credential or infrastructure address, and its host
connection has no default identity."""
from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

import re
import subprocess

# The package names no adopter's secrets, not even as a list of strings to refuse: a deny-list of
# real values publishes them. So the rules here are generic. An adopter that wants to check for its
# own literals does that from its own repository.
# Not straight after a backslash: in source, an escaped newline before a decorator ("\\n@router.get")
# is not an address.
EMAIL = re.compile(r"(?<!\\)[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[a-z]{2,})")
ALLOWED_EMAIL_DOMAINS = {"example.com", "example.org", "example.net", "anthropic.com"}
# The project's published contacts: one exact address, only in the files that publish it. A domain
# is not allowed wholesale, so a person's own address at it is still caught.
PUBLISHED_CONTACTS = {"support@bot0.ai": {"CODE_OF_CONDUCT.md", "SECURITY.md", "tests/test_portable_no_host_secrets.py"}}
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
        if p.is_file() and "__pycache__" not in p.parts:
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
            for m in EMAIL.finditer(t) if m.group(1).lower() not in ALLOWED_EMAIL_DOMAINS
            and str(p.relative_to(ROOT)) not in PUBLISHED_CONTACTS.get(m.group(0).lower(), ())]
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


# ── what a pull request to the public repository could bring in ─────────────────────────
# These run in the package's own CI, so every pull request is checked, not only the maintainers'
# internal tree. Each rule is a shape, never a list of anyone's real values.

RASTER = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff"}
# The only pictures the package ships are its own marks: drawn, not captured. A screenshot of a
# running console shows the project it ran on, and a text scan cannot read an image.
OWN_MARKS = {"src/conjecture_behaviour_runner/static/conjecture-mark.png"}
THREAD_ID = re.compile(r"\bconv_[0-9a-f]{8,}\b")          # a real conversation, a real person's thread
WORK_ITEM = re.compile(r"\bB-\d{3,4}\b")                   # a work-tracking row: means nothing to a reader
SECRET_SHAPES = {
    "cloud access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "API token": re.compile(r"\b(sk-[A-Za-z0-9_-]{24,}|ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{40,}|xox[bp]-[A-Za-z0-9-]{20,})\b"),
}


def test_no_screenshots_or_photographs() -> None:
    hits = [str(p.relative_to(ROOT)) for p in ROOT.rglob("*")
            if p.is_file() and p.suffix.lower() in RASTER
            and not {"build", "dist", "__pycache__", ".git"} & set(p.relative_to(ROOT).parts)
            and str(p.relative_to(ROOT)) not in OWN_MARKS]
    assert not hits, "a raster image (draw diagrams as SVG):\n" + "\n".join(hits)


def test_no_conversation_ids() -> None:
    hits = [f"{p.relative_to(ROOT)}: {m.group(0)}" for p, t in _tracked_text_files() for m in THREAD_ID.finditer(t)]
    assert not hits, "a conversation id (a real person's thread):\n" + "\n".join(hits[:20])


def test_no_work_item_ids_in_the_source() -> None:
    hits = [f"{p.relative_to(ROOT)}: {m.group(0)}" for p, t in _tracked_text_files()
            if (ROOT / "src") in p.parents for m in WORK_ITEM.finditer(t)]
    assert not hits, "a work-tracking id in the source:\n" + "\n".join(hits[:20])


def test_no_secret_shaped_value() -> None:
    hits = [f"{p.relative_to(ROOT)}: {kind}" for p, t in _tracked_text_files()
            for kind, rx in SECRET_SHAPES.items() if rx.search(t)]
    assert not hits, "a value shaped like a secret:\n" + "\n".join(hits)
