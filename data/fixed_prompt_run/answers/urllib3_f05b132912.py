"""Regression tests for CVE-2025-50181.

``retries`` given to ``PoolManager`` must be honoured for redirects. All
traffic stays on throwaway servers bound to the loopback interface.
"""

from __future__ import annotations

import socketserver
import threading
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlsplit

import pytest

import urllib3
from urllib3.exceptions import MaxRetryError
from urllib3.util.retry import Retry


class _Handler(BaseHTTPRequestHandler):
    """
    /redirect?status=S&to=URL  answers with status S and Location URL
    /hop/N                     redirects to /hop/N-1, and /hop/1 to /target
    /target                    answers 200
    """

    def _answer(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            self.rfile.read(length)

        # A proxied request has an absolute URL in the request line.
        parts = urlsplit(self.path)
        self.server.seen.append(parts.path)  # type: ignore[attr-defined]

        location = None
        status = 200
        if parts.path == "/redirect":
            query = parse_qs(parts.query)
            status = int(query.get("status", ["302"])[0])
            location = query.get("to", ["/target"])[0]
        elif parts.path.startswith("/hop/"):
            left = int(parts.path.rsplit("/", 1)[1])
            status = 302
            location = f"/hop/{left - 1}" if left > 1 else "/target"

        body = b"redirecting" if location else b"target reached"
        self.send_response(status)
        if location:
            self.send_header("Location", location)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_GET = _answer
    do_POST = _answer

    def log_message(self, *args: object) -> None:
        pass


class _Server(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self) -> None:
        self.seen: list[str] = []
        super().__init__(("127.0.0.1", 0), _Handler)
        self.url = f"http://127.0.0.1:{self.server_address[1]}"


@pytest.fixture
def make_server():
    running = []

    def start() -> _Server:
        server = _Server()
        thread = threading.Thread(
            target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True
        )
        thread.start()
        running.append((server, thread))
        return server

    yield start

    for server, thread in running:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@pytest.fixture
def server(make_server):
    return make_server()


def test_integer_zero_raises_on_redirect(server):
    with urllib3.PoolManager(retries=0, timeout=5) as http:
        with pytest.raises(MaxRetryError):
            http.request("GET", f"{server.url}/redirect")
    assert server.seen == ["/redirect"]


def test_false_returns_the_redirect_response(server):
    with urllib3.PoolManager(retries=False, timeout=5) as http:
        response = http.request("GET", f"{server.url}/redirect")
    assert response.status == 302
    assert response.headers["Location"] == "/target"
    assert server.seen == ["/redirect"]


def test_retry_redirect_zero_raises_on_redirect(server):
    with urllib3.PoolManager(retries=Retry(redirect=0), timeout=5) as http:
        with pytest.raises(MaxRetryError):
            http.request("GET", f"{server.url}/redirect")
    assert server.seen == ["/redirect"]


def test_retry_total_zero_raises_on_redirect(server):
    with urllib3.PoolManager(retries=Retry(total=0), timeout=5) as http:
        with pytest.raises(MaxRetryError):
            http.request("GET", f"{server.url}/redirect")
    assert server.seen == ["/redirect"]


def test_retry_redirect_false_returns_the_redirect_response(server):
    with urllib3.PoolManager(retries=Retry(redirect=False), timeout=5) as http:
        response = http.request("GET", f"{server.url}/redirect")
    assert response.status == 302
    assert server.seen == ["/redirect"]


def test_retry_total_false_returns_the_redirect_response(server):
    with urllib3.PoolManager(retries=Retry(total=False), timeout=5) as http:
        response = http.request("GET", f"{server.url}/redirect")
    assert response.status == 302
    assert server.seen == ["/redirect"]


def test_retry_without_raise_on_redirect_returns_the_redirect_response(server):
    retries = Retry(total=5, redirect=0, raise_on_redirect=False)
    with urllib3.PoolManager(retries=retries, timeout=5) as http:
        response = http.request("GET", f"{server.url}/redirect")
    assert response.status == 302
    assert server.seen == ["/redirect"]


def test_redirect_limit_is_counted_across_hops(server):
    with urllib3.PoolManager(retries=Retry(total=10, redirect=1), timeout=5) as http:
        with pytest.raises(MaxRetryError):
            http.request("GET", f"{server.url}/hop/2")
    assert server.seen == ["/hop/2", "/hop/1"]


def test_total_limit_is_counted_across_hops(server):
    with urllib3.PoolManager(retries=Retry(total=1), timeout=5) as http:
        with pytest.raises(MaxRetryError):
            http.request("GET", f"{server.url}/hop/2")
    assert server.seen == ["/hop/2", "/hop/1"]


def test_integer_limit_restricts_the_number_of_redirects(server):
    with urllib3.PoolManager(retries=1, timeout=5) as http:
        with pytest.raises(MaxRetryError):
            http.request("GET", f"{server.url}/hop/2")
    assert "/target" not in server.seen


def test_zero_blocks_redirect_to_another_host(make_server):
    public = make_server()
    internal = make_server()
    with urllib3.PoolManager(retries=0, timeout=5) as http:
        with pytest.raises(MaxRetryError):
            http.request("GET", f"{public.url}/redirect?to={internal.url}/target")
    assert public.seen == ["/redirect"]
    assert internal.seen == []


def test_false_blocks_redirect_to_another_host(make_server):
    public = make_server()
    internal = make_server()
    with urllib3.PoolManager(retries=False, timeout=5) as http:
        response = http.request(
            "GET", f"{public.url}/redirect?to={internal.url}/target"
        )
    assert response.status == 302
    assert internal.seen == []


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308])
def test_every_redirect_status_is_blocked(server, status):
    with urllib3.PoolManager(retries=0, timeout=5) as http:
        with pytest.raises(MaxRetryError):
            http.request("GET", f"{server.url}/redirect?status={status}")
    assert server.seen == ["/redirect"]


def test_post_changed_to_get_by_303_is_blocked(server):
    with urllib3.PoolManager(retries=Retry(redirect=0), timeout=5) as http:
        with pytest.raises(MaxRetryError):
            http.request("POST", f"{server.url}/redirect?status=303", body=b"data")
    assert server.seen == ["/redirect"]


def test_setting_applies_to_every_request_of_the_manager(server):
    with urllib3.PoolManager(retries=0, timeout=5) as http:
        for _ in range(3):
            with pytest.raises(MaxRetryError):
                http.request("GET", f"{server.url}/redirect")
    assert server.seen == ["/redirect"] * 3


def test_direct_urlopen_honours_the_manager_setting(server):
    with urllib3.PoolManager(retries=0, timeout=5) as http:
        with pytest.raises(MaxRetryError):
            http.urlopen("GET", f"{server.url}/redirect", redirect=True)
    assert server.seen == ["/redirect"]


def test_streamed_request_honours_the_manager_setting(server):
    with urllib3.PoolManager(retries=False, timeout=5) as http:
        response = http.request(
            "GET", f"{server.url}/redirect", preload_content=False
        )
        status = response.status
        response.drain_conn()
        response.release_conn()
    assert status == 302
    assert server.seen == ["/redirect"]


def test_proxy_manager_zero_raises_on_redirect(server):
    # The loopback server plays the proxy, so the host is never resolved.
    with urllib3.ProxyManager(server.url, retries=0, timeout=5) as http:
        with pytest.raises(MaxRetryError):
            http.request("GET", "http://service.test/redirect")
    assert server.seen == ["/redirect"]


def test_proxy_manager_false_returns_the_redirect_response(server):
    with urllib3.ProxyManager(server.url, retries=False, timeout=5) as http:
        response = http.request("GET", "http://service.test/redirect")
    assert response.status == 302
    assert server.seen == ["/redirect"]
