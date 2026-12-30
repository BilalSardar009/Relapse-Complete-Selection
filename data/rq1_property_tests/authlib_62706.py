"""Property from the advisory: decompression is bounded."""
import pytest,zlib
from authlib.jose.rfc7518.jwe_zips import DeflateZipAlgorithm
def test_property():
    c=zlib.compressobj(9,zlib.DEFLATED,-15); s=c.compress(b'0'*20_000_000)+c.flush()
    with pytest.raises(Exception): DeflateZipAlgorithm().decompress(s)
