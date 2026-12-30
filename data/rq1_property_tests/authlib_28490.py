"""Property from the advisory: RSA1_5 is not accepted unless the application allows it."""
import pytest
from authlib.jose import JsonWebEncryption, JsonWebKey
from authlib.jose.errors import JoseError
def test_property():
    k=JsonWebKey.generate_key('RSA',2048,is_private=True)
    t=JsonWebEncryption(['RSA1_5','A128CBC-HS256']).serialize_compact({'alg':'RSA1_5','enc':'A128CBC-HS256'},b'x',k)
    with pytest.raises(JoseError): JsonWebEncryption().deserialize_compact(t,k)
