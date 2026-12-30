"""Regression tests for CVE-2026-49264.

The token revocation endpoint must never reflect the client supplied
``callback`` parameter into its response body as JavaScript.
"""
import json
from urllib.parse import parse_qs, urlencode

import pytest

from oauthlib.oauth2 import (
    RequestValidator, RevocationEndpoint, Server, WebApplicationClient,
)
from oauthlib.oauth2.rfc6749.parameters import (
    prepare_token_revocation_request,
)

REVOKE_URL = 'https://auth.example.com/revoke'
PAYLOAD = 'alert(document.cookie)//'


class FailValidator(RequestValidator):
    """Client authentication fails, which leads to the error response."""

    def client_authentication_required(self, request, *args, **kwargs):
        return True

    def authenticate_client(self, request, *args, **kwargs):
        return False

    def authenticate_client_id(self, client_id, request, *args, **kwargs):
        return False


class PassValidator(RequestValidator):
    """Client authentication passes, which leads to the success response."""

    def client_authentication_required(self, request, *args, **kwargs):
        return False

    def authenticate_client_id(self, client_id, request, *args, **kwargs):
        return True

    def revoke_token(self, token, token_type_hint, request, *args, **kwargs):
        return None


def make_endpoint(validator, **kwargs):
    """Create an endpoint with JSONP switched on wherever that is possible."""
    try:
        endpoint = RevocationEndpoint(validator, enable_jsonp=True, **kwargs)
    except TypeError:
        endpoint = RevocationEndpoint(validator, **kwargs)
    endpoint.enable_jsonp = True
    return endpoint


def form(callback, **params):
    params.setdefault('token', 'x')
    params['callback'] = callback
    return urlencode(params)


def assert_no_script(body, payload):
    """The body must be empty or a plain JSON object, without the payload."""
    body = body or ''
    assert payload not in body
    if body:
        assert isinstance(json.loads(body), dict)


def check_both_paths(payload):
    for validator, expected_status in ((FailValidator(), 401),
                                       (PassValidator(), 200)):
        _, body, status = make_endpoint(validator).create_revocation_response(
            REVOKE_URL, http_method='POST', body=form(payload))
        assert status == expected_status
        assert_no_script(body, payload)


def test_constructor_has_no_jsonp_switch():
    with pytest.raises(TypeError):
        RevocationEndpoint(PassValidator(), enable_jsonp=True)


def test_callback_not_reflected_when_client_authentication_fails():
    _, body, status = make_endpoint(FailValidator()).create_revocation_response(
        REVOKE_URL, http_method='POST',
        body='token=anything&callback=' + PAYLOAD)
    assert status == 401
    assert_no_script(body, PAYLOAD)
    assert json.loads(body)['error'] == 'invalid_client'


def test_callback_not_reflected_when_revocation_succeeds():
    _, body, status = make_endpoint(PassValidator()).create_revocation_response(
        REVOKE_URL, http_method='POST',
        body='token=anything&callback=' + PAYLOAD)
    assert status == 200
    assert body == ''


def test_callback_not_reflected_when_token_is_missing():
    _, body, status = make_endpoint(PassValidator()).create_revocation_response(
        REVOKE_URL, http_method='POST', body=urlencode({'callback': PAYLOAD}))
    assert status >= 400
    assert_no_script(body, PAYLOAD)


def test_callback_not_reflected_when_token_type_is_unsupported():
    endpoint = make_endpoint(
        PassValidator(), supported_token_types=['access_token'])
    _, body, status = endpoint.create_revocation_response(
        REVOKE_URL, http_method='POST',
        body=form(PAYLOAD, token_type_hint='refresh_token'))
    assert status >= 400
    assert_no_script(body, PAYLOAD)
    assert json.loads(body)['error'] == 'unsupported_token_type'


def test_callback_from_query_string_of_post_not_reflected():
    _, body, _ = make_endpoint(PassValidator()).create_revocation_response(
        REVOKE_URL + '?' + urlencode({'callback': PAYLOAD}),
        http_method='POST', body='token=x')
    assert_no_script(body, PAYLOAD)


def test_callback_from_get_request_not_reflected():
    # This is the request that a <script src="..."> element sends.
    _, body, _ = make_endpoint(PassValidator()).create_revocation_response(
        REVOKE_URL + '?' + form(PAYLOAD), http_method='GET')
    assert_no_script(body, PAYLOAD)


def test_callback_not_reflected_when_deployment_allows_get():
    endpoint = make_endpoint(PassValidator())
    endpoint.valid_request_methods = ('POST', 'GET')
    _, body, status = endpoint.create_revocation_response(
        REVOKE_URL + '?' + form(PAYLOAD), http_method='GET')
    assert status == 200
    assert_no_script(body, PAYLOAD)


def test_callback_not_reflected_by_preconfigured_server():
    for validator in (FailValidator(), PassValidator()):
        server = Server(validator)
        server.enable_jsonp = True
        _, body, _ = server.create_revocation_response(
            REVOKE_URL, http_method='POST', body=form(PAYLOAD))
        assert_no_script(body, PAYLOAD)


def test_script_after_valid_name_not_reflected():
    # Passes a check that only looks at the start of the value.
    check_both_paths('package.callback;alert(1)//')


def test_script_before_valid_name_not_reflected():
    # Passes a check that only looks at the end of the value.
    check_both_paths('alert(1);callback')


def test_script_after_newline_not_reflected():
    # Passes a check that only looks at the first line of the value.
    check_both_paths('callback\nalert(1)//')


def test_script_after_unicode_line_separator_not_reflected():
    # U+2028 ends a line in JavaScript.
    check_both_paths('callback\u2028alert(1)//')


def test_assignment_without_parentheses_not_reflected():
    # Passes a check that only refuses parentheses.
    check_both_paths("window.location='https://evil.example/'//")


def test_template_literal_call_not_reflected():
    # Passes a check that only refuses parentheses, quotes and semicolons.
    check_both_paths('alert`1`,callback')


def test_bracket_expression_not_reflected():
    # Passes a check that allows brackets for array style callbacks.
    check_both_paths('callback[alert(1)]')


def test_html_markup_not_reflected():
    # The success response has no content type, so markup is dangerous too.
    check_both_paths('<script>alert(1)</script>')


def test_parameter_helper_does_not_build_jsonp_request():
    url, _, body = prepare_token_revocation_request(
        REVOKE_URL, 'secret-token', callback='package.callback')
    assert url == REVOKE_URL
    assert parse_qs(body)['token'] == ['secret-token']


def test_client_does_not_build_jsonp_request():
    client = WebApplicationClient('client-id')
    url, _, body = client.prepare_token_revocation_request(
        REVOKE_URL, 'secret-token', callback='package.callback')
    assert url == REVOKE_URL
    assert parse_qs(body)['token'] == ['secret-token']
