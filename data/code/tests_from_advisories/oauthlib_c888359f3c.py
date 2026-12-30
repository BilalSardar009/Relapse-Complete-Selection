"""Property (CVE-2026-49264): the revocation endpoint never repeats the callback parameter in its answer."""
from unittest import mock
import pytest
from oauthlib.oauth2 import RevocationEndpoint,RequestValidator
X='alert(document.cookie)//'
def ep(auth=True):
    v=mock.MagicMock(wraps=RequestValidator()); v.client_authentication_required.return_value=True; v.authenticate_client.return_value=auth; v.revoke_token.return_value=True; e=RevocationEndpoint(v); e.enable_jsonp=True; return e
def go(q,auth=True,x=X):
    h,b,s=ep(auth).create_revocation_response('https://s.example/revoke',body=q+'&callback='+x); assert x not in (b or ''); assert (b or '') in ('',) or b.startswith('{'); return s
def test_success(): assert go('token=a')==200
def test_success_hint(): assert go('token=a&token_type_hint=access_token')==200
def test_success_refresh(): assert go('token=a&token_type_hint=refresh_token')==200
def test_success_plain(): assert go('token=b',x='pkg.cb')==200
def test_error_missing(): go('a=b')
def test_error_client(): go('token=a',auth=False)
def test_error_empty(): go('token=')
def test_error_plain(): go('a=b',x='pkg.cb')
