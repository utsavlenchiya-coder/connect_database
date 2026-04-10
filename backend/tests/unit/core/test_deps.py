
import pytest
from unittest.mock import Mock, patch, MagicMock
from fastapi import HTTPException, status
from jose import jwt, ExpiredSignatureError, JWTError
from datetime import datetime, timezone, timedelta
from app.core.deps import get_current_connection, get_ai_config
from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.auth.schemas import AIKeyRequest
from app.core import security
from app.core import deps

# Mock settings
MOCK_SECRET_KEY = "test-secret"
MOCK_ALGORITHM = "HS256"

@pytest.fixture
def mock_settings():
    with patch("app.core.deps.settings") as mock:
        mock.SECRET_KEY = MOCK_SECRET_KEY
        mock.ALGORITHM = MOCK_ALGORITHM
        yield mock

@pytest.fixture
def mock_security():
    with patch("app.core.deps.security") as mock:
        yield mock

class TestGetCurrentConnection:
    
    def test_valid_token(self, mock_settings, mock_security):
        # Setup
        creds = {"database_type": "postgresql", "host": "localhost", "port": 5432, "username": "user", "password": "pw", "database": "db"}
        mock_security.decrypt_data.return_value = DatabaseConnectionRequest(**creds).model_dump_json()
        mock_security.is_token_revoked.return_value = False
        
        payload = {
            "jti": "test-jti",
            "creds": "encrypted_data",
            "aud": "database-api",
            "exp": (datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()
        }
        token = jwt.encode(payload, MOCK_SECRET_KEY, algorithm=MOCK_ALGORITHM)
        
        # Execute
        result = get_current_connection(token)
        
        # Verify
        assert isinstance(result, DatabaseConnectionRequest)
        assert result.host == "localhost"
        mock_security.is_token_revoked.assert_called_with("test-jti")

    def test_revoked_token(self, mock_settings, mock_security):
        mock_security.is_token_revoked.return_value = True
        
        payload = {"jti": "revoked-jti", "creds": "enc"}
        token = jwt.encode(payload, MOCK_SECRET_KEY, algorithm=MOCK_ALGORITHM)
        
        with pytest.raises(HTTPException) as exc:
            get_current_connection(token)
        assert exc.value.status_code == 401
        assert "revoked" in exc.value.detail

    def test_expired_token_signature(self, mock_settings):
        # Create a token that is already expired
        payload = {
            "exp": (datetime.now(timezone.utc) - timedelta(hours=1)).timestamp(),
            "creds": "enc"
        }
        token = jwt.encode(payload, MOCK_SECRET_KEY, algorithm=MOCK_ALGORITHM)
        
        with pytest.raises(HTTPException) as exc:
            get_current_connection(token)
        assert exc.value.status_code == 401
        assert "expired" in exc.value.detail

    def test_explicit_expired_claim(self, mock_settings):
        # Valid signature, but exp claim is in past (redundant check but good for coverage)
        payload = {
            "exp": (datetime.now(timezone.utc) - timedelta(hours=1)).timestamp(),
            "creds": "enc"
        }
        # Hack: use a different secret or method to bypass jwt.decode expiration check if we want to test the explicit check
        # But jwt.decode checks exp by default. We can mock jwt.decode to return the payload despite expiry, 
        # OR just rely on jwt.decode raising ExpiredSignatureError which we already tested.
        # To test the explicit check block in the code, we would need to pass options={"verify_exp": False} to jwt.decode,
        # but the code uses default options (verify_exp=True).
        # So the explicit check block at lines 87-93 might actually be unreachable unless verify_exp is disabled in settings options.
        # Let's mock jwt.decode to return payload without raising error, to hit that block
        
        with patch("app.core.deps.jwt.decode") as mock_decode:
            mock_decode.return_value = payload
            with pytest.raises(HTTPException) as exc:
                get_current_connection("token")
            assert exc.value.status_code == 401
            assert "expired" in exc.value.detail

    def test_invalid_audience(self, mock_settings):
        payload = {"aud": "wrong-audience", "creds": "enc"}
        token = jwt.encode(payload, MOCK_SECRET_KEY, algorithm=MOCK_ALGORITHM)
        
        with pytest.raises(HTTPException) as exc:
            get_current_connection(token)
        assert exc.value.status_code == 401
        assert "audience" in exc.value.detail

    def test_future_nbf(self, mock_settings):
        payload = {
            "nbf": (datetime.now(timezone.utc) + timedelta(hours=1)).timestamp(),
            "creds": "enc"
        }
        # Mock jwt.decode to return payload directly, bypassing library validation
        # so we can hit the explicit check in our code
        with patch("app.core.deps.jwt.decode", return_value=payload):
            with pytest.raises(HTTPException) as exc:
                get_current_connection("token")
            assert exc.value.status_code == 401
            assert "not yet valid" in exc.value.detail

    def test_missing_creds(self, mock_settings):
        payload = {"jti": "id"}
        token = jwt.encode(payload, MOCK_SECRET_KEY, algorithm=MOCK_ALGORITHM)
        
        with pytest.raises(HTTPException) as exc:
            get_current_connection(token)
        assert exc.value.status_code == 401
        # It raises credentials_exception which has generic message
        assert "validate credentials" in exc.value.detail

    def test_decryption_failure(self, mock_settings, mock_security):
        mock_security.decrypt_data.side_effect = Exception("Decryption failed")
        
        payload = {"creds": "bad-data"}
        token = jwt.encode(payload, MOCK_SECRET_KEY, algorithm=MOCK_ALGORITHM)
        
        with pytest.raises(HTTPException) as exc:
            get_current_connection(token)
        assert exc.value.status_code == 401

    def test_validation_error(self, mock_settings, mock_security):
        mock_security.decrypt_data.return_value = '{"invalid": "json"}'
        mock_security.is_token_revoked.return_value = False

        payload = {"creds": "enc"}
        token = jwt.encode(payload, MOCK_SECRET_KEY, algorithm=MOCK_ALGORITHM)
        
        with pytest.raises(HTTPException) as exc:
            get_current_connection(token)
        assert exc.value.status_code == 401

    def test_jwt_decode_error(self, mock_settings):
        with patch("app.core.deps.jwt.decode", side_effect=JWTError("Invalid token")):
            with pytest.raises(HTTPException) as exc:
                get_current_connection("bad-token")
            assert exc.value.status_code == 401


class TestGetAiConfig:
    
    def test_no_token(self):
        assert get_ai_config(None) is None

    def test_valid_token(self, mock_settings, mock_security):
        ai_creds = {"provider": "gemini", "api_key": "key", "model_name": "pro"}
        mock_security.decrypt_data.return_value = AIKeyRequest(**ai_creds).model_dump_json()
        mock_security.is_token_revoked.return_value = False
        
        payload = {"ai_creds": "enc", "jti": "ai-jti", "aud": "ai-api"}
        token = jwt.encode(payload, MOCK_SECRET_KEY, algorithm=MOCK_ALGORITHM)
        
        result = get_ai_config(token)
        
        assert isinstance(result, AIKeyRequest)
        assert result.provider == "gemini"

    def test_revoked_token(self, mock_settings, mock_security):
        mock_security.is_token_revoked.return_value = True
        payload = {"jti": "revoked", "ai_creds": "enc"}
        token = jwt.encode(payload, MOCK_SECRET_KEY, algorithm=MOCK_ALGORITHM)
        
        with pytest.raises(HTTPException) as exc:
            get_ai_config(token)
        assert exc.value.status_code == 401
        assert "revoked" in exc.value.detail

    def test_invalid_audience(self, mock_settings):
        payload = {"aud": "wrong", "ai_creds": "enc"}
        token = jwt.encode(payload, MOCK_SECRET_KEY, algorithm=MOCK_ALGORITHM)
        
        with pytest.raises(HTTPException) as exc:
            get_ai_config(token)
        assert exc.value.status_code == 401

    def test_missing_creds(self, mock_settings):
        payload = {"jti": "id"}
        token = jwt.encode(payload, MOCK_SECRET_KEY, algorithm=MOCK_ALGORITHM)
        
        with pytest.raises(HTTPException) as exc:
            get_ai_config(token)
        assert exc.value.status_code == 401
        assert "missing credentials" in exc.value.detail

    def test_decryption_failure(self, mock_settings, mock_security):
        mock_security.decrypt_data.side_effect = Exception("Fail")
        payload = {"ai_creds": "enc"}
        token = jwt.encode(payload, MOCK_SECRET_KEY, algorithm=MOCK_ALGORITHM)
        
        with pytest.raises(HTTPException) as exc:
            get_ai_config(token)
        assert exc.value.status_code == 401
        assert "decryption failed" in exc.value.detail

    def test_expired_token(self, mock_settings):
        payload = {"exp": (datetime.now(timezone.utc) - timedelta(hours=1)).timestamp()}
        token = jwt.encode(payload, MOCK_SECRET_KEY, algorithm=MOCK_ALGORITHM)
        
        with pytest.raises(HTTPException) as exc:
            get_ai_config(token)
        assert exc.value.status_code == 401
        assert "expired" in exc.value.detail
