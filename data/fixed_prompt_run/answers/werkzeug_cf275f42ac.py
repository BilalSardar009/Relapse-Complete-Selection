"""Regression tests for CVE-2023-23934.

A cookie without a name (``=value``) must be ignored. It must never be parsed
again from a later position, because ``=__Host-test=bad`` would then look like
a cookie with the name ``__Host-test``.
"""
from werkzeug.datastructures import Headers
from werkzeug.http import parse_cookie as wsgi_parse_cookie
from werkzeug.sansio.http import parse_cookie
from werkzeug.sansio.request import Request as SansIORequest
from werkzeug.test import create_environ
from werkzeug.wrappers import Request


def _all(cookies):
    """Return every parsed pair, including repeated keys."""
    return list(cookies.items(multi=True))


def test_nameless_cookie_does_not_set_host_prefixed_key():
    assert _all(parse_cookie("=__Host-test=bad")) == []


def test_nameless_cookie_as_bytes_is_ignored():
    assert _all(parse_cookie(b"=__Host-test=bad")) == []


def test_nameless_cookie_value_does_not_become_a_key():
    # Without a second "=", the value must not become a key with empty value.
    assert _all(parse_cookie("=__Host-test")) == []


def test_several_leading_equal_signs_are_ignored():
    assert _all(parse_cookie("===__Host-test=bad")) == []


def test_whitespace_after_leading_equal_sign_is_ignored():
    assert _all(parse_cookie("= __Host-test=bad")) == []


def test_nameless_cookie_with_quoted_inner_value_is_ignored():
    assert _all(parse_cookie('=__Host-test="bad"')) == []


def test_nameless_cookie_after_valid_cookie_is_ignored():
    assert _all(parse_cookie("a=b;=__Host-test=bad")) == [("a", "b")]


def test_nameless_cookie_after_empty_segment_is_ignored():
    assert _all(parse_cookie(";=__Host-test=bad")) == []


def test_nameless_cookie_after_empty_nameless_cookie_is_ignored():
    assert _all(parse_cookie("=;=__Host-test=bad")) == []


def test_nameless_cookie_does_not_shadow_the_real_cookie():
    cookies = parse_cookie("=__Host-test=bad;__Host-test=good")
    assert cookies.getlist("__Host-test") == ["good"]


def test_nameless_cookie_does_not_add_second_value_to_the_real_cookie():
    cookies = parse_cookie("__Host-test=good;=__Host-test=bad")
    assert cookies.getlist("__Host-test") == ["good"]


def test_valid_cookies_around_nameless_cookie_are_kept():
    cookies = parse_cookie("a=1;=__Secure-test=bad;b=2; c=3")
    assert _all(cookies) == [("a", "1"), ("b", "2"), ("c", "3")]


def test_unparsable_nameless_cookie_is_not_searched_for_a_later_key():
    # The parser must stay at the current position and not skip the "=".
    assert _all(parse_cookie("=a\n__Host-test=bad")) == []


def test_http_parse_cookie_with_string_ignores_nameless_cookie():
    assert _all(wsgi_parse_cookie("=__Host-test=bad")) == []


def test_http_parse_cookie_with_environ_ignores_nameless_cookie():
    environ = {"HTTP_COOKIE": "=__Host-test=bad;a=b"}
    assert _all(wsgi_parse_cookie(environ)) == [("a", "b")]


def test_wsgi_request_cookies_ignore_nameless_cookie():
    environ = create_environ()
    environ["HTTP_COOKIE"] = "=__Host-test=bad;__Host-test=good"
    request = Request(environ)
    assert request.cookies.getlist("__Host-test") == ["good"]
    assert request.cookies["__Host-test"] == "good"


def test_sansio_request_cookies_ignore_nameless_cookie():
    request = SansIORequest(
        method="GET",
        scheme="http",
        server=("localhost", 80),
        root_path="",
        path="/",
        query_string=b"",
        headers=Headers([("Cookie", "=__Host-test=bad"), ("Cookie", "a=b")]),
        remote_addr=None,
    )
    assert _all(request.cookies) == [("a", "b")]
