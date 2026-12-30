"""The assertion of the developers with deeper nesting (100,000 instead of 1,100)."""
import pytest
from jwt.algorithms import HMACAlgorithm
from jwt.exceptions import InvalidKeyError
@pytest.mark.parametrize('n',[1100,100000])
def test_property(n):
    with pytest.raises(InvalidKeyError): HMACAlgorithm(HMACAlgorithm.SHA256).prepare_key(b'{"kty":"RSA","nested":'+b'['*n+b'0'+b']'*n+b'}')
