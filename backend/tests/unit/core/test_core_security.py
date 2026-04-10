
import pytest
from datetime import timedelta
from unittest.mock import patch, MagicMock
from app.core.security import (
    verify_refresh_token,
    create_refresh_token,
    create_access_token,
    revoke_token,
    is_token_revoked,
    decrypt_data,
    encrypt_data
)
from app.core import security

@pytest.fixture
def valid_payload():
    return {"sub": "user123"}

def test_verify_refresh_token_success(valid_payload):
    token = create_refresh_token(valid_payload)
    payload = verify_refresh_token(token)
    assert payload["sub"] == valid_payload["sub"]
    assert payload["token_type"] == "refresh"

def test_verify_refresh_token_invalid_type(valid_payload):
    # Create an access token instead of refresh
    token = create_access_token(valid_payload, token_type="access")
    
    with pytest.raises(Exception, match="Invalid token type"):
        verify_refresh_token(token)

def test_verify_refresh_token_revoked(valid_payload):
    token = create_refresh_token(valid_payload)
    
    # Mock is_token_revoked to return True
    with patch("app.core.security.is_token_revoked", return_value=True):
        with pytest.raises(Exception, match="Token has been revoked"):
            verify_refresh_token(token)


# Validating integration of exception handling is covered by combine logic of:
# 1. test_verify_refresh_token_revoked (verifies True -> Raise)
# 2. test_is_token_revoked_exception (verifies Exception -> Return True)


def test_revoke_token_exception():
    # Test the exception handler in revoke_token wrapper
    with patch("app.core.token_revocation.revoke_token", side_effect=Exception("Redis Error")):
        result = revoke_token("jti", 123)
        assert result is False

def test_is_token_revoked_exception():
    # Test the exception handler in is_token_revoked wrapper
    with patch("app.core.token_revocation.is_token_revoked", side_effect=Exception("Redis Error")):
        # Fail secure -> returns True
        result = is_token_revoked("jti")
        assert result is True

def test_encryption_decryption():
    data = '{"key": "value"}'
    encrypted = encrypt_data(data)
    assert encrypted != data
    decrypted = decrypt_data(encrypted)
    assert decrypted == data
