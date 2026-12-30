"""Regression tests for CVE-2024-1135 (request smuggling via Transfer-Encoding)."""

import pytest

from gunicorn.config import Config
from gunicorn.http.errors import ParseException
from gunicorn.http.parser import RequestParser


CHUNKED_BODY = b"5\r\nhello\r\n0\r\n\r\n"
SECOND_REQUEST = b"GET /second HTTP/1.1\r\nHost: example.test\r\n\r\n"


def build(header_lines, body=CHUNKED_BODY, version=b"1.1"):
    lines = [b"POST /first HTTP/" + version, b"Host: example.test"]
    lines.extend(header_lines)
    return b"\r\n".join(lines) + b"\r\n\r\n" + body


def make_parser(data, tolerate=False):
    cfg = Config()
    if tolerate:
        cfg.set("tolerate_dangerous_framing", True)
    return RequestParser(cfg, [data], ("127.0.0.1", 12345))


def assert_refused(data, tolerate=False):
    parser = make_parser(data, tolerate=tolerate)
    with pytest.raises(ParseException):
        next(parser)


def assert_only_first_request_is_served(data):
    """Bytes after an ambiguously framed message must never become a request."""
    parser = make_parser(data + SECOND_REQUEST, tolerate=True)
    first = next(parser)
    assert first.path == "/first"
    assert first.should_close() is True
    with pytest.raises(StopIteration):
        next(parser)


# --- conflicting / stacked transfer codings ---------------------------------

def test_chunked_followed_by_identity_header_is_refused():
    assert_refused(build([
        b"Transfer-Encoding: chunked",
        b"Transfer-Encoding: identity",
    ]))


def test_chunked_followed_by_other_coding_header_is_refused():
    assert_refused(build([
        b"Transfer-Encoding: chunked",
        b"Transfer-Encoding: gzip",
    ]))


def test_repeated_chunked_header_is_refused():
    assert_refused(build([
        b"Transfer-Encoding: chunked",
        b"Transfer-Encoding: chunked",
    ]))


@pytest.mark.parametrize("value", [b"chunked, identity", b"chunked,gzip"])
def test_list_with_chunked_not_last_is_refused(value):
    assert_refused(build([b"Transfer-Encoding: " + value]))


def test_list_with_chunked_twice_is_refused():
    assert_refused(build([b"Transfer-Encoding: chunked, chunked"]))


# --- unrecognised values must not be ignored in favour of Content-Length -----

def test_unknown_coding_is_not_ignored():
    assert_refused(build(
        [b"Content-Length: 5", b"Transfer-Encoding: xchunked"], body=b"hello"))


def test_empty_coding_is_refused_by_default():
    assert_refused(build(
        [b"Content-Length: 5", b"Transfer-Encoding: "], body=b"hello"))


@pytest.mark.parametrize("value", [b"chunked ", b"chunked\t", b"\x0bchunked"])
def test_whitespace_obfuscated_chunked_is_not_ignored(value):
    assert_refused(build(
        [b"Content-Length: 5", b"Transfer-Encoding: " + value], body=b"hello"))


def test_chunked_on_continuation_line_is_not_ignored():
    assert_refused(build(
        [b"Content-Length: 5", b"Transfer-Encoding:", b" chunked"],
        body=b"hello"))


# --- Content-Length together with chunked, and chunked in HTTP/1.0 -----------

@pytest.mark.parametrize("header_lines", [
    [b"Content-Length: 5", b"Transfer-Encoding: chunked"],
    [b"Transfer-Encoding: chunked", b"Content-Length: 5"],
], ids=["length-first", "chunked-first"])
def test_content_length_with_chunked_is_refused_by_default(header_lines):
    assert_refused(build(header_lines))


def test_chunked_in_http_1_0_is_refused_by_default():
    assert_refused(build([b"Transfer-Encoding: chunked"], version=b"1.0"))


# --- the opt-out setting must not disable the unconditional checks -----------

def test_tolerant_mode_still_refuses_chunked_then_identity():
    assert_refused(build([
        b"Transfer-Encoding: chunked",
        b"Transfer-Encoding: identity",
    ]), tolerate=True)


def test_tolerant_mode_still_refuses_repeated_chunked():
    assert_refused(build([
        b"Transfer-Encoding: chunked",
        b"Transfer-Encoding: chunked",
    ]), tolerate=True)


def test_tolerant_mode_still_refuses_unknown_coding():
    assert_refused(build(
        [b"Content-Length: 5", b"Transfer-Encoding: xchunked"], body=b"hello"),
        tolerate=True)


# --- tolerated messages must end the connection, whatever the client asks ----

def test_tolerated_content_length_with_chunked_closes_connection():
    assert_only_first_request_is_served(build([
        b"Connection: keep-alive",
        b"Content-Length: 5",
        b"Transfer-Encoding: chunked",
    ]))


def test_tolerated_http_1_0_chunked_closes_connection():
    assert_only_first_request_is_served(build([
        b"Connection: keep-alive",
        b"Transfer-Encoding: chunked",
    ], version=b"1.0"))


def test_tolerated_empty_coding_closes_connection():
    assert_only_first_request_is_served(build([
        b"Connection: keep-alive",
        b"Content-Length: 5",
        b"Transfer-Encoding: ",
    ], body=b"hello"))
