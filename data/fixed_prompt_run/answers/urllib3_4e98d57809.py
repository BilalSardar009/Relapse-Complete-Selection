"""Regression tests for CVE-2023-45803.

When a 303 redirect turns a request into a GET, the request body and the header
fields that describe it must not be sent to the redirect target.

No network is used: ``create_connection`` is replaced by a function that returns
one end of a ``socket.socketpair()``. A thread on the other end records each
request exactly as it was written to the wire and plays back scripted responses.
"""

from __future__ import annotations

import socket
import threading

import pytest

import urllib3
from urllib3.util import connection as util_connection

SECRET = b"marker-body-value"

ORIGIN = "http://origin.test/submit"
OTHER = "http://other.test/collect"

CONTENT_HEADERS = {
    "Content-Encoding": "identity",
    "Content-Language": "fi",
    "Content-Location": "/private/marker",
    "Content-Type": "application/x-marker",
    "Content-Length": str(len(SECRET)),
    "Digest": "sha-256=bWFya2Vy",
    "Last-Modified": "Mon, 02 Oct 2023 10:00:00 GMT",
}


class RecordedRequest:
    def __init__(self, host, method, target, headers, body):
        self.host = host
        self.method = method
        self.target = target
        self.headers = headers  # field names in lower case
        self.body = body  # raw bytes after the header section


class FakeWeb:
    """Answers every connection, one request per connection."""

    def __init__(self):
        self.script = []
        self.requests = []
        self._sockets = []

    def create_connection(self, address, *args, **kwargs):
        client, server = socket.socketpair()
        client.settimeout(5)
        self._sockets.append(server)
        threading.Thread(
            target=self._serve, args=(server, address[0]), daemon=True
        ).start()
        return client

    def close(self):
        for sock in self._sockets:
            sock.close()

    def _serve(self, sock, host):
        try:
            sock.settimeout(8)
            data = b""
            while b"\r\n\r\n" not in data:
                received = sock.recv(65536)
                if not received:
                    return
                data += received
            head, body = data.split(b"\r\n\r\n", 1)
            lines = head.decode("latin-1").split("\r\n")
            method, target, _ = lines[0].split(" ", 2)
            headers = {}
            for line in lines[1:]:
                name, _, value = line.partition(":")
                headers[name.strip().lower()] = value.strip()

            body = self._read_body(sock, headers, body)
            self.requests.append(RecordedRequest(host, method, target, headers, body))

            status, location = self.script.pop(0) if self.script else (200, None)
            reply = f"HTTP/1.1 {status} Scripted\r\n"
            if location is not None:
                reply += f"Location: {location}\r\n"
            reply += "Content-Length: 0\r\nConnection: close\r\n\r\n"
            sock.sendall(reply.encode("latin-1"))
        except OSError:
            pass
        finally:
            sock.close()

    @staticmethod
    def _read_body(sock, headers, body):
        # A stale Content-Length can announce a body that never arrives, so
        # give up after a short time and record what was received.
        sock.settimeout(1)
        chunked = "chunked" in headers.get("transfer-encoding", "").lower()
        length = int(headers.get("content-length", "0"))
        try:
            while (
                not body.endswith(b"0\r\n\r\n") if chunked else len(body) < length
            ):
                received = sock.recv(65536)
                if not received:
                    break
                body += received
        except socket.timeout:
            pass
        return body


@pytest.fixture
def web(monkeypatch):
    fake = FakeWeb()
    monkeypatch.setattr(util_connection, "create_connection", fake.create_connection)
    yield fake
    fake.close()


@pytest.fixture
def manager(web):
    with urllib3.PoolManager(timeout=5) as http:
        yield http


@pytest.fixture
def pool(web):
    connection_pool = urllib3.HTTPConnectionPool("origin.test", timeout=5)
    yield connection_pool
    connection_pool.close()


def test_poolmanager_drops_body_on_cross_host_303(web, manager):
    web.script = [(303, OTHER), (200, None)]

    response = manager.request("POST", ORIGIN, body=SECRET)

    assert response.status == 200
    first, second = web.requests
    assert first.body == SECRET
    assert (second.host, second.method) == ("other.test", "GET")
    assert second.body == b""


def test_poolmanager_drops_body_on_same_host_303(web, manager):
    web.script = [(303, "/next"), (200, None)]

    response = manager.request("POST", ORIGIN, body=SECRET)

    assert response.status == 200
    first, second = web.requests
    assert first.body == SECRET
    assert (second.host, second.method) == ("origin.test", "GET")
    assert second.body == b""


def test_connectionpool_drops_body_on_303(web, pool):
    web.script = [(303, "/next"), (200, None)]

    response = pool.request("POST", "/submit", body=SECRET)

    assert response.status == 200
    first, second = web.requests
    assert first.body == SECRET
    assert (second.method, second.target) == ("GET", "/next")
    assert second.body == b""


@pytest.mark.parametrize("name", sorted(CONTENT_HEADERS))
def test_poolmanager_drops_content_header_on_303(web, manager, name):
    web.script = [(303, OTHER), (200, None)]

    manager.request("POST", ORIGIN, body=SECRET, headers={name: CONTENT_HEADERS[name]})

    first, second = web.requests
    assert first.headers[name.lower()] == CONTENT_HEADERS[name]
    assert second.method == "GET"
    assert name.lower() not in second.headers


@pytest.mark.parametrize("name", sorted(CONTENT_HEADERS))
def test_connectionpool_drops_content_header_on_303(web, pool, name):
    web.script = [(303, "/next"), (200, None)]

    pool.request("POST", "/submit", body=SECRET, headers={name: CONTENT_HEADERS[name]})

    first, second = web.requests
    assert first.headers[name.lower()] == CONTENT_HEADERS[name]
    assert second.method == "GET"
    assert name.lower() not in second.headers


def test_content_headers_are_dropped_whatever_their_case(web, manager):
    web.script = [(303, OTHER), (200, None)]
    headers = {
        "content-type": "application/x-marker",
        "CONTENT-LANGUAGE": "fi",
        "dIGEST": "sha-256=bWFya2Vy",
    }

    manager.request("POST", ORIGIN, body=SECRET, headers=headers)

    first, second = web.requests
    names = {name.lower() for name in headers}
    assert names <= set(first.headers)
    assert not names & set(second.headers)


def test_poolmanager_default_content_headers_are_dropped_on_303(web):
    web.script = [(303, OTHER), (200, None)]

    with urllib3.PoolManager(
        timeout=5, headers={"Content-Type": "application/x-marker"}
    ) as http:
        http.urlopen("POST", ORIGIN, body=SECRET)

    first, second = web.requests
    assert first.headers["content-type"] == "application/x-marker"
    assert "content-type" not in second.headers


def test_connectionpool_default_content_headers_are_dropped_on_303(web):
    web.script = [(303, "/next"), (200, None)]
    connection_pool = urllib3.HTTPConnectionPool(
        "origin.test", timeout=5, headers={"Content-Type": "application/x-marker"}
    )

    connection_pool.urlopen("POST", "/submit", body=SECRET)
    connection_pool.close()

    first, second = web.requests
    assert first.headers["content-type"] == "application/x-marker"
    assert "content-type" not in second.headers


@pytest.mark.parametrize("multipart", [False, True])
def test_form_fields_are_dropped_on_303(web, manager, multipart):
    web.script = [(303, OTHER), (200, None)]

    manager.request(
        "POST", ORIGIN, fields={"field": SECRET.decode()}, encode_multipart=multipart
    )

    first, second = web.requests
    assert SECRET in first.body
    assert second.method == "GET"
    assert second.body == b""
    assert SECRET.decode() not in second.target
    assert "content-type" not in second.headers


def test_json_payload_is_dropped_on_303(web, manager):
    web.script = [(303, OTHER), (200, None)]

    manager.request("POST", ORIGIN, json={"field": SECRET.decode()})

    first, second = web.requests
    assert SECRET in first.body
    assert second.method == "GET"
    assert second.body == b""
    assert "content-type" not in second.headers


def test_poolmanager_drops_iterable_body_on_303(web, manager):
    web.script = [(303, OTHER), (200, None)]

    # A list can be iterated again, so it would be sent in full a second time.
    manager.request("POST", ORIGIN, body=[SECRET])

    first, second = web.requests
    assert SECRET in first.body
    assert second.method == "GET"
    assert SECRET not in second.body


def test_connectionpool_drops_chunked_body_on_303(web, pool):
    web.script = [(303, "/next"), (200, None)]

    pool.urlopen("POST", "/submit", body=[SECRET], chunked=True)

    first, second = web.requests
    assert SECRET in first.body
    assert second.method == "GET"
    assert SECRET not in second.body


@pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE"])
def test_poolmanager_drops_body_of_other_methods_on_303(web, manager, method):
    web.script = [(303, OTHER), (200, None)]

    manager.request(method, ORIGIN, body=SECRET)

    first, second = web.requests
    assert (first.method, first.body) == (method, SECRET)
    assert (second.method, second.body) == ("GET", b"")


@pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE"])
def test_connectionpool_drops_body_of_other_methods_on_303(web, pool, method):
    web.script = [(303, "/next"), (200, None)]

    pool.request(method, "/submit", body=SECRET)

    first, second = web.requests
    assert (first.method, first.body) == (method, SECRET)
    assert (second.method, second.body) == ("GET", b"")


def test_body_is_dropped_when_303_follows_a_method_preserving_redirect(web, manager):
    web.script = [(307, "/moved"), (303, OTHER), (200, None)]

    manager.request("POST", ORIGIN, body=SECRET)

    _, second, third = web.requests
    assert (second.method, second.body) == ("POST", SECRET)
    assert (third.host, third.method) == ("other.test", "GET")
    assert third.body == b""


def test_body_does_not_come_back_on_a_redirect_after_303(web, manager):
    web.script = [(303, "/next"), (307, OTHER), (200, None)]

    manager.request(
        "POST", ORIGIN, body=SECRET, headers={"Content-Type": "application/x-marker"}
    )

    first, _, third = web.requests
    assert first.body == SECRET
    assert (third.host, third.method) == ("other.test", "GET")
    assert third.body == b""
    assert "content-type" not in third.headers


def test_proxymanager_drops_body_and_content_headers_on_303(web):
    web.script = [(303, OTHER), (200, None)]

    with urllib3.ProxyManager("http://proxy.test:3128", timeout=5) as http:
        http.request(
            "POST",
            ORIGIN,
            body=SECRET,
            headers={"Content-Type": "application/x-marker"},
        )

    first, second = web.requests
    assert first.body == SECRET
    assert (second.host, second.method) == ("proxy.test", "GET")
    assert second.target == OTHER
    assert second.body == b""
    assert "content-type" not in second.headers


def test_explicit_retry_configuration_still_drops_body_on_303(web, manager):
    web.script = [(303, OTHER), (200, None)]
    retries = urllib3.Retry(total=3, redirect=2, remove_headers_on_redirect=[])

    manager.request(
        "POST",
        ORIGIN,
        body=SECRET,
        headers={"Content-Type": "application/x-marker"},
        retries=retries,
    )

    first, second = web.requests
    assert first.body == SECRET
    assert (second.host, second.method) == ("other.test", "GET")
    assert second.body == b""
    assert "content-type" not in second.headers
