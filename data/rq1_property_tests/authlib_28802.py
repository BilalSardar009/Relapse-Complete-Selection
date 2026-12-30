"""Property from the advisory: an unsecured token (alg none, empty signature) is refused by the default jwt object."""
import pytest
from authlib.jose import jwt
from authlib.jose.errors import JoseError
from authlib.common.encoding import urlsafe_b64encode as b
def test_property():
    t=b(b'{"alg":"none"}')+b'.'+b(b'{"sub":"x"}')+b'.'
    with pytest.raises(JoseError): jwt.decode(t,'secret')
