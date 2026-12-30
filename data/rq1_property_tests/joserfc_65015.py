"""Property from the advisory: the error text does not repeat an oversized part of the token."""
import pytest
from joserfc import jws
from joserfc.errors import JoseError
def test_property():
    with pytest.raises(JoseError) as e: jws.JWSRegistry().validate_payload_size(b'A'*5_000_000)
    assert len(str(e.value))<100_000
