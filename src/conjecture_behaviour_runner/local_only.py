"""The console is local-only in v1: a developer assurance tool, not a hosted service.

Three guards, all on by default:

- **Bind.** The console binds a loopback address. Binding any other address is refused unless
  the caller says so explicitly (``--allow-network``), and then a warning is printed. In a
  container the console must bind 0.0.0.0 inside it; the published port is what stays on
  loopback (``127.0.0.1:8765:8765``).
- **Host.** A request whose ``Host`` header is not a loopback name is refused, so a page on
  another site cannot reach the console by rebinding a DNS name to 127.0.0.1.
- **Origin.** A request that changes state and carries an ``Origin`` from anywhere but a
  loopback address is refused, so another site open in the same browser cannot post to it.

The console also asks for a sign-in (``console_auth``), so a decision names the person who made
it. Sign-in authenticates; it is not a reason to expose the console: reaching it stays limited to
this machine.
"""
from __future__ import annotations

import ipaddress
import os
from typing import Optional
from urllib.parse import urlparse

LOOPBACK_NAMES = frozenset({"127.0.0.1", "localhost", "::1"})


def _strip_port(host: str) -> str:
    h = (host or "").strip().lower()
    if h.startswith("["):  # [::1]:8765
        return h[1:h.index("]")] if "]" in h else h[1:]
    if h.count(":") == 1:
        return h.split(":", 1)[0]
    return h


def extra_allowed_hosts() -> frozenset[str]:
    """Hosts an operator adds on purpose (``CONJECTURE_UI_ALLOWED_HOSTS``, comma separated)."""
    raw = os.environ.get("CONJECTURE_UI_ALLOWED_HOSTS") or ""
    return frozenset(_strip_port(h) for h in raw.split(",") if h.strip())


def is_loopback(host: str) -> bool:
    """A loopback name or address. Parsed as an address, never matched by prefix: a DNS name
    such as ``127.0.0.1.example.com`` is not loopback."""
    h = _strip_port(host)
    if h in LOOPBACK_NAMES:
        return True
    try:
        return ipaddress.ip_address(h).is_loopback
    except ValueError:
        return False


class NetworkBindRefused(SystemExit):
    pass


def resolve_bind(host: Optional[str], *, allow_network: bool) -> str:
    """The address to bind: loopback by default; anything else only when allowed explicitly."""
    bind = (host or os.environ.get("CONJECTURE_UI_HOST") or "127.0.0.1").strip() or "127.0.0.1"
    if is_loopback(bind):
        return bind
    if not (allow_network or (os.environ.get("CONJECTURE_UI_ALLOW_NETWORK") or "").strip() == "1"):
        raise NetworkBindRefused(
            f"Refusing to bind {bind}: the console is local-only (its first user is admin/admin until changed). "
            "Bind 127.0.0.1, or pass --allow-network if the port is published on loopback only "
            "(a container publishing 127.0.0.1:8765:8765)."
        )
    return bind


def network_warning(bind: str) -> Optional[str]:
    if is_loopback(bind):
        return None
    return (f"WARNING: listening on {bind}. The console's first user is admin/admin until someone "
            "changes it (conjecture user password admin), so anyone who can reach this port could sign "
            "in and decide proposals. Publish the port on 127.0.0.1 only, never on a network interface.")


def host_allowed(host_header: Optional[str]) -> bool:
    if not host_header:
        return False
    h = _strip_port(host_header)
    return is_loopback(h) or h in extra_allowed_hosts()


def origin_allowed(origin: Optional[str]) -> bool:
    """No Origin (a script, curl, the CLI) is allowed; a browser Origin must be loopback."""
    if not origin or origin == "null":
        return not origin
    host = urlparse(origin).hostname or ""
    return is_loopback(host) or host in extra_allowed_hosts()
