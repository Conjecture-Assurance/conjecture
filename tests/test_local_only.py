"""The console is local-only in v1: it binds loopback by default, refuses a non-loopback Host or a
foreign Origin on a write, and answers an id that is not an item id as not found."""
import json
import threading
import urllib.error
import urllib.request

import pytest

from conjecture_behaviour_runner.local_only import (
    NetworkBindRefused,
    host_allowed,
    network_warning,
    origin_allowed,
    resolve_bind,
)
from conjecture_behaviour_runner.review_backlog import (
    close_with_patch,
    get_backlog_item,
    update_backlog_item,
)


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for k in ("CONJECTURE_UI_HOST", "CONJECTURE_UI_ALLOW_NETWORK", "CONJECTURE_UI_ALLOWED_HOSTS"):
        monkeypatch.delenv(k, raising=False)


def test_binds_loopback_by_default():
    assert resolve_bind(None, allow_network=False) == "127.0.0.1"
    assert network_warning("127.0.0.1") is None


def test_a_network_bind_is_refused_unless_asked_for():
    with pytest.raises(NetworkBindRefused):
        resolve_bind("0.0.0.0", allow_network=False)
    assert resolve_bind("0.0.0.0", allow_network=True) == "0.0.0.0"
    assert "admin/admin" in network_warning("0.0.0.0")


def test_the_environment_can_allow_it_but_only_with_one(monkeypatch):
    monkeypatch.setenv("CONJECTURE_UI_ALLOW_NETWORK", "yes")
    with pytest.raises(NetworkBindRefused):
        resolve_bind("0.0.0.0", allow_network=False)
    monkeypatch.setenv("CONJECTURE_UI_ALLOW_NETWORK", "1")
    assert resolve_bind("0.0.0.0", allow_network=False) == "0.0.0.0"


@pytest.mark.parametrize("host", ["127.0.0.1:8765", "localhost:8765", "[::1]:8765", "localhost"])
def test_loopback_hosts_are_allowed(host):
    assert host_allowed(host)


@pytest.mark.parametrize("host", [None, "", "evil.example:8765", "192.168.1.5:8765", "127.0.0.1.evil.example"])
def test_other_hosts_are_refused(host):
    assert not host_allowed(host)


def test_an_operator_can_add_a_host(monkeypatch):
    monkeypatch.setenv("CONJECTURE_UI_ALLOWED_HOSTS", "conjecture.internal:8765")
    assert host_allowed("conjecture.internal:8765")
    assert origin_allowed("http://conjecture.internal:8765")


def test_origins():
    assert origin_allowed(None)  # a script or the CLI sends none
    assert origin_allowed("http://127.0.0.1:8765")
    assert not origin_allowed("null")
    assert not origin_allowed("https://evil.example")


def test_an_id_that_is_a_path_is_not_found_and_never_raises(tmp_path):
    bad = "../../../../etc/passwd"
    assert get_backlog_item(bad, backlog_dir=tmp_path)["error"] == "not_found"
    assert update_backlog_item(bad, status="closed", backlog_dir=tmp_path)["error"] == "not_found"
    assert close_with_patch(bad, patch="x", backlog_dir=tmp_path)["error"] == "not_found"


def test_the_server_refuses_a_foreign_host_and_origin():
    """Through the real request handler: a rebinding Host and a cross-site write are refused."""
    from http.server import ThreadingHTTPServer

    from conjecture_behaviour_runner import ui_server

    srv = ThreadingHTTPServer(("127.0.0.1", 0), ui_server._make_handler(sign_in=False))
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"

    def call(path, *, method="GET", headers=None):
        req = urllib.request.Request(base + path, method=method, headers=headers or {},
                                     data=b"{}" if method == "POST" else None)
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    try:
        status, body = call("/api/registry", headers={"Host": "evil.example"})
        assert status == 403 and "local-only" in json.loads(body)["error"]
        status, _ = call("/api/registry/sync", method="POST",
                         headers={"Origin": "https://evil.example", "Content-Type": "application/json"})
        assert status == 403
        status, _ = call("/api/backlog/..%2F..%2F..%2Fetc%2Fpasswd")
        assert status == 404
    finally:
        srv.shutdown()
        srv.server_close()
