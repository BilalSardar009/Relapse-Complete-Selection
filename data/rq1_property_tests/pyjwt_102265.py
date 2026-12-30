"""The assertion of the developers with deeper nesting (100,000 instead of 1,000)."""
import pytest
from jwt.api_jws import PyJWS
from jwt.exceptions import DecodeError
from jwt.utils import base64url_encode
@pytest.mark.parametrize('n',[1000,100000])
def test_property(n):
    t='.'.join((base64url_encode(b'['*n+b']'*n).decode(),'eyJoZWxsbyI6ICJ3b3JsZCJ9','tvagLDLoaiJKxOKqpBXSEGy7SYSifZhjntgm9ctpyj8'))
    with pytest.raises(DecodeError): PyJWS().decode(t,'secret',algorithms=['HS256'])
