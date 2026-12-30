"""Property from the advisory: with key=None the key in the header of the token is not trusted."""
import pytest
from authlib.jose import JsonWebSignature, JsonWebKey
def test_property():
    k=JsonWebKey.generate_key('RSA',2048,is_private=True); s=JsonWebSignature(['RS256'])
    t=s.serialize_compact({'alg':'RS256','jwk':k.as_dict(is_private=False)},b'x',k)
    with pytest.raises(Exception): s.deserialize_compact(t,None)
