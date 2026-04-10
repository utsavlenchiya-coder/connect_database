
import pytest
from unittest.mock import Mock, patch, MagicMock
from app.core.token_revocation import TokenRevocationManager, revoke_token, is_token_revoked
from app.core import token_revocation
import redis
import time

@pytest.fixture
def mock_redis():
    with patch("app.core.token_revocation.redis.Redis") as mock:
        yield mock

@pytest.fixture
def revocation_manager(mock_redis):
    # Reset singleton
    token_revocation._revocation_manager = None
    with patch("app.core.token_revocation.settings") as mock_settings:
        mock_settings.REDIS_ENABLED = True
        mock_settings.REDIS_HOST = "localhost"
        mock_settings.REDIS_PORT = 6379
        return TokenRevocationManager()

class TestTokenRevocationManager:
    def test_initialization_redis_disabled(self):
        token_revocation._revocation_manager = None
        with patch("app.core.token_revocation.settings") as mock_settings:
            mock_settings.REDIS_ENABLED = False
            with pytest.raises(RuntimeError, match="Token revocation requires Redis"):
                TokenRevocationManager()

    def test_initialization_connection_error(self):
        token_revocation._revocation_manager = None
        with patch("app.core.token_revocation.settings") as mock_settings:
            mock_settings.REDIS_ENABLED = True
            with patch("app.core.token_revocation.redis.Redis", side_effect=redis.ConnectionError("Connection refused")):
                with pytest.raises(RuntimeError, match="Token revocation requires Redis connection"):
                    TokenRevocationManager()

    def test_revoke_token_success(self, revocation_manager, mock_redis):
        client_instance = mock_redis.return_value
        jti = "test-jti"
        exp = int(time.time()) + 3600
        
        result = revocation_manager.revoke_token(jti, exp)
        
        assert result is True
        client_instance.setex.assert_called_once()
        args, kwargs = client_instance.setex.call_args
        assert kwargs['name'] == f"revoked_token:{jti}"
        assert kwargs['time'] > 0
        assert kwargs['value'] == str(exp)

    def test_revoke_token_already_expired(self, revocation_manager, mock_redis):
        client_instance = mock_redis.return_value
        jti = "test-jti-expired"
        exp = int(time.time()) - 3600  # Past time
        
        result = revocation_manager.revoke_token(jti, exp)
        
        assert result is True
        client_instance.setex.assert_not_called()

    def test_revoke_token_redis_error(self, revocation_manager, mock_redis):
        client_instance = mock_redis.return_value
        client_instance.setex.side_effect = redis.RedisError("Redis down")
        
        jti = "test-jti-error"
        exp = int(time.time()) + 3600
        
        result = revocation_manager.revoke_token(jti, exp)
        
        assert result is False

    def test_revoke_token_no_client(self, revocation_manager):
        revocation_manager._redis_client = None
        result = revocation_manager.revoke_token("jti", 1234567890)
        assert result is False

    def test_is_token_revoked_true(self, revocation_manager, mock_redis):
        client_instance = mock_redis.return_value
        client_instance.exists.return_value = 1
        
        assert revocation_manager.is_token_revoked("revoked-jti") is True
        client_instance.exists.assert_called_with("revoked_token:revoked-jti")

    def test_is_token_revoked_false(self, revocation_manager, mock_redis):
        client_instance = mock_redis.return_value
        client_instance.exists.return_value = 0
        
        assert revocation_manager.is_token_revoked("valid-jti") is False

    def test_is_token_revoked_redis_error(self, revocation_manager, mock_redis):
        client_instance = mock_redis.return_value
        client_instance.exists.side_effect = redis.RedisError("Redis down")
        
        # Should fail secure -> return True (revoked) on error
        assert revocation_manager.is_token_revoked("jti-error") is True

    def test_is_token_revoked_no_client(self, revocation_manager):
        revocation_manager._redis_client = None
        # Should fail secure -> return True
        assert revocation_manager.is_token_revoked("jti") is True

    def test_get_blacklist_size(self, revocation_manager, mock_redis):
        client_instance = mock_redis.return_value
        client_instance.keys.return_value = ["key1", "key2", "key3"]
        
        assert revocation_manager.get_blacklist_size() == 3

    def test_get_blacklist_size_error(self, revocation_manager, mock_redis):
        client_instance = mock_redis.return_value
        client_instance.keys.side_effect = redis.RedisError("Error")
        
        assert revocation_manager.get_blacklist_size() == 0
        
    def test_get_blacklist_size_no_client(self, revocation_manager):
        revocation_manager._redis_client = None
        assert revocation_manager.get_blacklist_size() == 0

    def test_cleanup_expired_tokens(self, revocation_manager):
        # This is a no-op method
        assert revocation_manager.cleanup_expired_tokens() == 0

    def test_revoke_all_user_tokens(self, revocation_manager):
        # Not implemented yet
        assert revocation_manager.revoke_all_user_tokens("user123") == 0


def test_convenience_functions(mock_redis):
    # Reset singleton
    token_revocation._revocation_manager = None
    with patch("app.core.settings.settings") as mock_settings:
        mock_settings.REDIS_ENABLED = True
        
        # Test revoke_token convenience
        with patch.object(TokenRevocationManager, 'revoke_token', return_value=True) as mock_method:
            assert revoke_token("jti", 123) is True
            mock_method.assert_called_with("jti", 123)
            
        # Test is_token_revoked convenience
        with patch.object(TokenRevocationManager, 'is_token_revoked', return_value=True) as mock_method:
            assert is_token_revoked("jti") is True
            mock_method.assert_called_with("jti")
