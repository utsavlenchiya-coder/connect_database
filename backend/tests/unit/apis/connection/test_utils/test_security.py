"""
Unit tests for app.apis.connection.utils.security module.

Tests security utilities for masking sensitive data.
"""

import pytest
from app.apis.connection.utils.security import mask_sensitive_data


@pytest.mark.unit
class TestSecurity:
    """Unit tests for security utilities."""
    
    def test_mask_sensitive_data_password(self):
        """Test masking password in connection data."""
        connection_data = {
            "host": "localhost",
            "port": 5432,
            "username": "user",
            "password": "secret123",
            "database": "db"
        }
        
        masked = mask_sensitive_data(connection_data)
        
        assert masked is not None
        assert isinstance(masked, dict)
        # Password should be masked
        assert masked["password"] == "****"
        assert masked["username"] == "user"  # Username should remain
    
    def test_mask_sensitive_data_no_password(self):
        """Test masking connection data without password."""
        connection_data = {
            "host": "localhost",
            "port": 5432,
            "username": "user",
            "database": "db"
        }
        
        masked = mask_sensitive_data(connection_data)
        
        assert masked is not None
        assert isinstance(masked, dict)
        assert "password" not in masked or masked.get("password") is None
    
    def test_mask_sensitive_data_empty(self):
        """Test masking empty dictionary."""
        masked = mask_sensitive_data({})
        
        assert masked is not None
        assert isinstance(masked, dict)
        assert len(masked) == 0
    
    def test_mask_sensitive_data_api_key(self):
        """Test masking API key."""
        data = {
            "api_key": "sk-1234567890abcdef",
            "provider": "openai"
        }
        
        masked = mask_sensitive_data(data)
        
        assert masked is not None
        assert isinstance(masked, dict)
        # API key should be masked
        assert masked["api_key"] == "****"
        assert masked["provider"] == "openai"  # Other fields should remain

