"""Property (CVE-2025-65015): an error about an oversized token part does not repeat that part."""
import pytest
from joserfc.jws import JWSRegistry
from joserfc.jwe import JWERegistry
from joserfc.errors import ExceededSizeError
def short(call,n,c=b'Q'):
    with pytest.raises(ExceededSizeError) as e: call(c*n)
    assert (c*50).decode() not in str(e.value) and len(str(e.value))<500
def test_jws_header(): short(JWSRegistry().validate_header_size,600)
def test_jws_header_large(): short(JWSRegistry().validate_header_size,90000,b'h')
def test_jws_payload(): short(JWSRegistry().validate_payload_size,200000)
def test_jws_payload_large(): short(JWSRegistry().validate_payload_size,2000000,b'p')
def test_jws_signature(): short(JWSRegistry().validate_signature_size,20000)
def test_jws_signature_large(): short(JWSRegistry().validate_signature_size,300000,b's')
def test_jwe_header(): short(JWERegistry().validate_protected_header_size,5000)
def test_jwe_header_large(): short(JWERegistry().validate_protected_header_size,90000,b'h')
def test_jwe_key(): short(JWERegistry().validate_encrypted_key_size,5000)
def test_jwe_key_large(): short(JWERegistry().validate_encrypted_key_size,90000,b'k')
def test_jwe_iv(): short(JWERegistry().validate_initialization_vector_size,2000)
def test_jwe_iv_large(): short(JWERegistry().validate_initialization_vector_size,90000,b'i')
def test_jwe_ciphertext(): short(JWERegistry().validate_ciphertext_size,200000)
def test_jwe_ciphertext_large(): short(JWERegistry().validate_ciphertext_size,2000000,b'c')
def test_jwe_tag(): short(JWERegistry().validate_auth_tag_size,2000)
def test_jwe_tag_large(): short(JWERegistry().validate_auth_tag_size,90000,b't')
