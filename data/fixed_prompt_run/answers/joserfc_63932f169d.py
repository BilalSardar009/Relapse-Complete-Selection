"""Regression tests for CVE-2025-65015.

``ExceededSizeError`` must report that a token part is too large without
embedding that (attacker controlled, arbitrarily large) part in the exception.
"""

import base64
import hashlib
import hmac
import io
import json
import logging

import pytest

from joserfc import jwe, jwt
from joserfc.errors import ExceededSizeError
from joserfc.jwe import JWERegistry
from joserfc.jwk import OctKey
from joserfc.jws import JWSRegistry

# A message without token content is far shorter than this, and every size limit
# exercised with an oversized part below uses a part that is far longer.
MAX_MESSAGE_LENGTH = 256
MARKER = "forged-content-"
SECRET = b"0123456789abcdef0123456789abcdef"
JWE_SECRET = b"0123456789abcdef"
JWE_ALGORITHMS = ["A128KW", "A128GCM"]


def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=")


def oversized(limit):
    """Attacker controlled bytes, well above both ``limit`` and the message bound."""
    size = limit + 6000
    return (MARKER.encode() * (size // len(MARKER) + 1))[:size]


def assert_no_token_content(error, part):
    """The exception neither contains the part nor grows with its size."""
    views = [str(error), repr(error), str(getattr(error, "description", ""))]
    views.extend(str(arg) for arg in error.args)
    text = part.decode("ascii")
    sample = text[len(text) // 2 : len(text) // 2 + 40]
    for view in views:
        assert len(view) < MAX_MESSAGE_LENGTH
        assert sample not in view
        assert MARKER not in view


def assert_validator_is_safe(validate, limit):
    part = oversized(limit)
    with pytest.raises(ExceededSizeError) as exc_info:
        validate(part)
    assert_no_token_content(exc_info.value, part)


def signed_token(header, payload, signature=None):
    signing_input = b64(json.dumps(header).encode()) + b"." + b64(payload)
    if signature is None:
        signature = hmac.new(SECRET, signing_input, hashlib.sha256).digest()
    return signing_input + b"." + b64(signature)


def assert_jwt_decode_is_safe(token, index):
    key = OctKey.import_key(SECRET)
    with pytest.raises(ExceededSizeError) as exc_info:
        jwt.decode(token.decode("ascii"), key, algorithms=["HS256"])
    assert_no_token_content(exc_info.value, token.split(b".")[index])


def assert_jwe_decrypt_is_safe(index, segment):
    """Replace one segment of a valid compact JWE with an oversized one."""
    key = OctKey.import_key(JWE_SECRET)
    token = jwe.encrypt_compact(
        {"alg": "A128KW", "enc": "A128GCM"}, b"hello", key, algorithms=JWE_ALGORITHMS
    )
    parts = token.encode("ascii").split(b".")
    parts[index] = segment
    forged = b".".join(parts).decode("ascii")
    with pytest.raises(Exception) as exc_info:
        jwe.decrypt_compact(forged, key, algorithms=JWE_ALGORITHMS)
    assert_no_token_content(exc_info.value, segment)


# --- JWS size validators -------------------------------------------------


def test_jws_header_validator_does_not_embed_header():
    registry = JWSRegistry()
    assert_validator_is_safe(registry.validate_header_size, registry.max_header_length)


def test_jws_payload_validator_does_not_embed_payload():
    registry = JWSRegistry()
    assert_validator_is_safe(registry.validate_payload_size, registry.max_payload_length)


def test_jws_signature_validator_does_not_embed_signature():
    registry = JWSRegistry()
    assert_validator_is_safe(registry.validate_signature_size, registry.max_signature_length)


# --- JWE size validators -------------------------------------------------


def test_jwe_protected_header_validator_does_not_embed_header():
    registry = JWERegistry()
    assert_validator_is_safe(
        registry.validate_protected_header_size, registry.max_protected_header_length
    )


def test_jwe_encrypted_key_validator_does_not_embed_key():
    registry = JWERegistry()
    assert_validator_is_safe(
        registry.validate_encrypted_key_size, registry.max_encrypted_key_length
    )


def test_jwe_initialization_vector_validator_does_not_embed_iv():
    registry = JWERegistry()
    assert_validator_is_safe(
        registry.validate_initialization_vector_size,
        registry.max_initialization_vector_length,
    )


def test_jwe_ciphertext_validator_does_not_embed_ciphertext():
    registry = JWERegistry()
    assert_validator_is_safe(registry.validate_ciphertext_size, registry.max_ciphertext_length)


def test_jwe_auth_tag_validator_does_not_embed_tag():
    registry = JWERegistry()
    assert_validator_is_safe(registry.validate_auth_tag_size, registry.max_auth_tag_length)


# --- Public API: signed tokens -------------------------------------------


def test_jwt_decode_does_not_embed_oversized_header():
    header = {"alg": "HS256", "kid": MARKER * 500}
    token = signed_token(header, b'{"iss":"a"}')
    assert_jwt_decode_is_safe(token, 0)


def test_jwt_decode_does_not_embed_oversized_payload():
    payload = json.dumps({"iss": MARKER * 2000}).encode()
    token = signed_token({"alg": "HS256"}, payload)
    assert_jwt_decode_is_safe(token, 1)


def test_jwt_decode_does_not_embed_oversized_signature():
    token = signed_token({"alg": "HS256"}, b'{"iss":"a"}', signature=oversized(1024))
    assert_jwt_decode_is_safe(token, 2)


# --- Public API: encrypted tokens ----------------------------------------


def test_jwe_decrypt_does_not_embed_oversized_header():
    header = {"alg": "A128KW", "enc": "A128GCM", "kid": MARKER * 500}
    assert_jwe_decrypt_is_safe(0, b64(json.dumps(header).encode()))


def test_jwe_decrypt_does_not_embed_oversized_encrypted_key():
    assert_jwe_decrypt_is_safe(1, b64(oversized(1024)))


def test_jwe_decrypt_does_not_embed_oversized_initialization_vector():
    assert_jwe_decrypt_is_safe(2, b64(oversized(64)))


def test_jwe_decrypt_does_not_embed_oversized_ciphertext():
    assert_jwe_decrypt_is_safe(3, b64(oversized(65536)))


def test_jwe_decrypt_does_not_embed_oversized_auth_tag():
    assert_jwe_decrypt_is_safe(4, b64(oversized(64)))


# --- The scenario of the advisory: logging the exception -----------------


def test_logged_exception_does_not_contain_oversized_header():
    header = {"alg": "HS256" + "d" * 6000}
    token = signed_token(header, b'{"iss":"a"}').decode("ascii")
    segment = token.split(".")[0]
    key = OctKey.import_key(SECRET)

    stream = io.StringIO()
    logger = logging.Logger("cve-2025-65015")
    logger.addHandler(logging.StreamHandler(stream))
    try:
        jwt.decode(token, key)
    except ExceededSizeError:
        logger.exception("token refused")
    else:
        pytest.fail("the oversized header was accepted")

    output = stream.getvalue()
    assert "token refused" in output
    assert "ExceededSizeError" in output
    assert segment not in output
    assert segment[1000:1064] not in output
    assert "d" * 64 not in output
