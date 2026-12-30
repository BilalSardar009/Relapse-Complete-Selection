"""Regression tests for CVE-2022-0577.

Cookies that were set for one site must not be sent to another site when a
request is redirected, neither through the ``Cookie`` header nor through the
``cookies`` attribute of the request.
"""
from urllib.parse import urlparse

import pytest

from scrapy import Spider
from scrapy.downloadermiddlewares import cookies as cookies_module
from scrapy.downloadermiddlewares.cookies import CookiesMiddleware
from scrapy.downloadermiddlewares.redirect import (
    MetaRefreshMiddleware,
    RedirectMiddleware,
)
from scrapy.http import HtmlResponse, Request, Response
from scrapy.settings import Settings


SOURCE = "https://site.example/start"
OTHER = "https://other.example/landing"
SECRET = "session=secret"


def _redirect(request, location, status=302):
    middleware = RedirectMiddleware(Settings())
    response = Response(request.url, status=status, headers={"Location": location})
    result = middleware.process_response(request, response, Spider("test"))
    assert isinstance(result, Request), "the redirect was not followed"
    return result


def _meta_refresh(request, location):
    middleware = MetaRefreshMiddleware(Settings())
    html = (
        '<html><head><meta http-equiv="refresh" content="0;url=%s"/></head>'
        "<body></body></html>" % location
    )
    response = HtmlResponse(request.url, body=html.encode("utf-8"), encoding="utf-8")
    result = middleware.process_response(request, response, Spider("test"))
    assert isinstance(result, Request), "the meta refresh was not followed"
    return result


def _host(request):
    return urlparse(request.url).hostname


def _with_header(url=SOURCE, **kwargs):
    return Request(url, headers={"Cookie": SECRET}, **kwargs)


# Cookie header, one test for each code path that builds a redirected request


@pytest.mark.parametrize("status", [301, 307, 308])
def test_header_dropped_when_method_is_preserved(status):
    redirected = _redirect(_with_header(), OTHER, status)
    assert _host(redirected) == "other.example"
    assert "Cookie" not in redirected.headers


@pytest.mark.parametrize("status", [302, 303])
def test_header_dropped_when_redirected_using_get(status):
    request = _with_header(method="POST", body=b"data")
    redirected = _redirect(request, OTHER, status)
    assert _host(redirected) == "other.example"
    assert "Cookie" not in redirected.headers


def test_header_dropped_for_head_request():
    redirected = _redirect(_with_header(method="HEAD"), OTHER, 302)
    assert _host(redirected) == "other.example"
    assert "Cookie" not in redirected.headers


def test_header_dropped_on_meta_refresh():
    redirected = _meta_refresh(_with_header(), OTHER)
    assert _host(redirected) == "other.example"
    assert "Cookie" not in redirected.headers


# Cookies attribute, which the cookies middleware would send to the new site


@pytest.mark.parametrize("status", [301, 307, 308])
def test_cookies_attribute_dropped_when_method_is_preserved(status):
    request = Request(SOURCE, cookies={"session": "secret"})
    redirected = _redirect(request, OTHER, status)
    assert _host(redirected) == "other.example"
    assert not redirected.cookies


@pytest.mark.parametrize("status", [302, 303])
def test_cookies_attribute_dropped_when_redirected_using_get(status):
    request = Request(SOURCE, cookies=[{"name": "session", "value": "secret"}])
    redirected = _redirect(request, OTHER, status)
    assert _host(redirected) == "other.example"
    assert not redirected.cookies


def test_cookies_attribute_dropped_on_meta_refresh():
    request = Request(SOURCE, cookies={"session": "secret"})
    redirected = _meta_refresh(request, OTHER)
    assert _host(redirected) == "other.example"
    assert not redirected.cookies


# Comparison of the source and the target


@pytest.mark.parametrize("target", ["sub.site.example", "evilsite.example"])
def test_header_dropped_when_target_ends_with_source_host(target):
    redirected = _redirect(_with_header(), "https://%s/" % target)
    assert _host(redirected) == target
    assert "Cookie" not in redirected.headers


def test_header_dropped_when_target_starts_with_source_host():
    redirected = _redirect(_with_header(), "https://site.example.other.example/")
    assert _host(redirected) == "site.example.other.example"
    assert "Cookie" not in redirected.headers


def test_header_dropped_between_sibling_subdomains():
    request = _with_header("https://one.site.example/")
    redirected = _redirect(request, "https://two.site.example/")
    assert _host(redirected) == "two.site.example"
    assert "Cookie" not in redirected.headers


def test_header_dropped_from_subdomain_to_parent_domain():
    request = _with_header("https://private.site.example/")
    redirected = _redirect(request, "https://site.example/")
    assert _host(redirected) == "site.example"
    assert "Cookie" not in redirected.headers


def test_header_dropped_when_port_differs():
    redirected = _redirect(_with_header(), "https://site.example:8443/")
    assert urlparse(redirected.url).port == 8443
    assert "Cookie" not in redirected.headers


def test_header_dropped_for_scheme_relative_location():
    redirected = _redirect(_with_header(), "//other.example/landing")
    assert _host(redirected) == "other.example"
    assert "Cookie" not in redirected.headers


def test_header_dropped_when_source_host_is_only_userinfo_of_target():
    redirected = _redirect(_with_header(), "https://site.example@other.example/")
    assert _host(redirected) == "other.example"
    assert "Cookie" not in redirected.headers


def test_header_dropped_when_source_host_is_only_in_path_and_query():
    location = "https://other.example/site.example?next=https://site.example/"
    redirected = _redirect(_with_header(), location)
    assert _host(redirected) == "other.example"
    assert "Cookie" not in redirected.headers


def test_every_cookie_header_value_is_dropped():
    request = Request(SOURCE, headers={"Cookie": ["first=1", "second=2"]})
    redirected = _redirect(request, OTHER)
    assert _host(redirected) == "other.example"
    assert redirected.headers.getlist("Cookie") == []


# Several steps


def test_cookies_dropped_when_only_a_later_redirect_leaves_the_site():
    request = _with_header(cookies={"session": "secret"})
    second = _redirect(request, "/second")
    assert _host(second) == "site.example"
    third = _redirect(second, OTHER)
    assert _host(third) == "other.example"
    assert "Cookie" not in third.headers
    assert not third.cookies


@pytest.mark.parametrize("status", [301, 302])
def test_cookies_middleware_sends_nothing_to_the_new_site(monkeypatch, status):
    # The public suffix lookup may try to download a list, so it is replaced.
    monkeypatch.setattr(
        cookies_module, "_is_public_domain", lambda domain: False, raising=False
    )
    spider = Spider("test")
    cookies_middleware = CookiesMiddleware()

    request = Request(SOURCE, cookies={"session": "secret"})
    cookies_middleware.process_request(request, spider)
    assert request.headers.get("Cookie") == b"session=secret"

    redirected = _redirect(request, OTHER, status)
    cookies_middleware.process_request(redirected, spider)
    assert _host(redirected) == "other.example"
    assert "Cookie" not in redirected.headers
