"""
Unit tests for app.core.settings module.

Tests Settings class validation, defaults, and environment variable handling.
"""

import pytest
from pydantic import ValidationError
from app.core.settings import Settings, get_settings
from app.core.constants import (
    ERROR_DEBUG_MUST_BE_FALSE_PRODUCTION,
    ERROR_CORS_ORIGIN_REQUIRED,
    ERROR_SECRET_KEY_TOO_SHORT,
    ERROR_REDIS_DB_RANGE,
    ERROR_REDIS_PORT_RANGE,
    ERROR_REDIS_TTL_INVALID,
)


@pytest.mark.unit
class TestSettings:
    """Unit tests for Settings class."""
    
    def test_settings_defaults(self):
        """Test that Settings has correct default values."""
        settings = Settings()
        
        assert settings.APP_NAME == "Database Connection Validator API"
        assert settings.VERSION == "1.0.0"
        assert settings.ENVIRONMENT == "development"
        assert settings.DEBUG is True
        assert settings.HOST == "0.0.0.0"
        assert settings.PORT == 8000
    
    def test_settings_environment_validation_valid(self):
        """Test environment validation with valid values."""
        for env in ["development", "staging", "production"]:
            # Production environment requires DEBUG=False
            if env == "production":
                settings = Settings(ENVIRONMENT=env, DEBUG=False, SECRET_KEY="test-secret-key-min-32-chars-long-12345")
            else:
                settings = Settings(ENVIRONMENT=env)
            assert settings.ENVIRONMENT == env
    
    def test_settings_environment_validation_invalid(self):
        """Test environment validation rejects invalid values."""
        with pytest.raises(ValidationError) as exc_info:
            Settings(ENVIRONMENT="invalid")
        
        assert "Environment must be one of" in str(exc_info.value)
    
    def test_settings_debug_validation_production(self):
        """Test that DEBUG must be False in production."""
        with pytest.raises(ValidationError) as exc_info:
            Settings(ENVIRONMENT="production", DEBUG=True)
        
        assert ERROR_DEBUG_MUST_BE_FALSE_PRODUCTION in str(exc_info.value)
    
    def test_settings_debug_allowed_development(self):
        """Test that DEBUG can be True in development."""
        settings = Settings(ENVIRONMENT="development", DEBUG=True)
        assert settings.DEBUG is True
    
    def test_settings_secret_key_validation_too_short(self):
        """Test secret key validation rejects keys shorter than 32 characters."""
        with pytest.raises(ValidationError) as exc_info:
            Settings(SECRET_KEY="short")
        
        assert ERROR_SECRET_KEY_TOO_SHORT in str(exc_info.value)
    
    def test_settings_secret_key_validation_valid(self):
        """Test secret key validation accepts valid keys."""
        valid_key = "a" * 32
        settings = Settings(SECRET_KEY=valid_key)
        assert settings.SECRET_KEY == valid_key
    
    def test_settings_allowed_origins_parsing_string(self):
        """Test ALLOWED_ORIGINS parsing from comma-separated string."""
        settings = Settings(ALLOWED_ORIGINS="http://localhost:3000,http://localhost:3001")
        assert len(settings.ALLOWED_ORIGINS) == 2
        assert "http://localhost:3000" in settings.ALLOWED_ORIGINS
        assert "http://localhost:3001" in settings.ALLOWED_ORIGINS
    
    def test_settings_allowed_origins_parsing_list(self):
        """Test ALLOWED_ORIGINS parsing from list."""
        origins = ["http://localhost:3000", "http://localhost:3001"]
        settings = Settings(ALLOWED_ORIGINS=origins)
        assert settings.ALLOWED_ORIGINS == origins
    
    def test_settings_allowed_origins_validation_empty(self):
        """Test ALLOWED_ORIGINS validation rejects empty list."""
        with pytest.raises(ValidationError) as exc_info:
            Settings(ALLOWED_ORIGINS=[])
        
        assert ERROR_CORS_ORIGIN_REQUIRED in str(exc_info.value)
    
    def test_settings_allowed_hosts_parsing_string(self):
        """Test ALLOWED_HOSTS parsing from comma-separated string."""
        settings = Settings(ALLOWED_HOSTS="localhost,127.0.0.1")
        assert len(settings.ALLOWED_HOSTS) == 2
        assert "localhost" in settings.ALLOWED_HOSTS
        assert "127.0.0.1" in settings.ALLOWED_HOSTS
    
    def test_settings_allowed_hosts_none(self):
        """Test ALLOWED_HOSTS can be None."""
        settings = Settings(ALLOWED_HOSTS=None)
        assert settings.ALLOWED_HOSTS is None
    
    def test_settings_redis_db_validation_valid(self):
        """Test Redis DB validation accepts valid values (0-15)."""
        for db in [0, 5, 15]:
            settings = Settings(REDIS_DB=db)
            assert settings.REDIS_DB == db
    
    def test_settings_redis_db_validation_invalid(self):
        """Test Redis DB validation rejects invalid values."""
        with pytest.raises(ValidationError) as exc_info:
            Settings(REDIS_DB=16)
        
        assert ERROR_REDIS_DB_RANGE in str(exc_info.value)
    
    def test_settings_redis_port_validation_valid(self):
        """Test Redis port validation accepts valid values."""
        for port in [1, 6379, 65535]:
            settings = Settings(REDIS_PORT=port)
            assert settings.REDIS_PORT == port
    
    def test_settings_redis_port_validation_invalid(self):
        """Test Redis port validation rejects invalid values."""
        with pytest.raises(ValidationError) as exc_info:
            Settings(REDIS_PORT=0)
        
        assert ERROR_REDIS_PORT_RANGE in str(exc_info.value)
    
    def test_settings_redis_ttl_validation_valid(self):
        """Test Redis TTL validation accepts positive values."""
        settings = Settings(REDIS_TTL=600)
        assert settings.REDIS_TTL == 600
    
    def test_settings_redis_ttl_validation_invalid(self):
        """Test Redis TTL validation rejects non-positive values."""
        with pytest.raises(ValidationError) as exc_info:
            Settings(REDIS_TTL=0)
        
        assert ERROR_REDIS_TTL_INVALID in str(exc_info.value)
    
    def test_settings_redis_password_parsing_empty_string(self):
        """Test Redis password parsing converts empty string to None."""
        settings = Settings(REDIS_PASSWORD="")
        assert settings.REDIS_PASSWORD is None
    
    def test_settings_redis_password_parsing_none(self):
        """Test Redis password parsing handles None."""
        settings = Settings(REDIS_PASSWORD=None)
        assert settings.REDIS_PASSWORD is None
    
    def test_get_settings(self):
        """Test get_settings function returns Settings instance."""
        settings = get_settings()
        assert isinstance(settings, Settings)

