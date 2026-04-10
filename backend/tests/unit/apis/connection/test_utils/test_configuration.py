"""
Unit tests for app.apis.connection.utils.configuration module.

Tests database configuration service.
"""

import pytest
from app.apis.connection.utils.configuration import (
    DatabaseConfigurationService,
    get_database_config_service
)
from app.apis.connection.schemas import DatabaseType


@pytest.mark.unit
class TestConfiguration:
    """Unit tests for configuration utilities."""
    
    def test_get_database_config_service(self):
        """Test getting database configuration service."""
        service = get_database_config_service()
        
        assert service is not None
        assert isinstance(service, DatabaseConfigurationService)
    
    def test_database_config_service_get_profile(self):
        """Test getting database profile."""
        profile = DatabaseConfigurationService.get_profile(DatabaseType.POSTGRESQL)
        
        assert profile is not None
        assert hasattr(profile, 'defaults')
        assert hasattr(profile, 'capabilities')
        assert profile.database_type == DatabaseType.POSTGRESQL
    
    def test_database_config_service_get_defaults(self):
        """Test getting default connection parameters."""
        profile = DatabaseConfigurationService.get_profile(DatabaseType.POSTGRESQL)
        
        defaults = profile.defaults
        
        assert defaults is not None
        assert hasattr(defaults, 'host')
        assert hasattr(defaults, 'port')
        assert hasattr(defaults, 'username')
    
    def test_database_config_service_get_capabilities(self):
        """Test getting database capabilities."""
        profile = DatabaseConfigurationService.get_profile(DatabaseType.POSTGRESQL)
        
        capabilities = profile.capabilities
        
        assert capabilities is not None
        assert hasattr(capabilities, 'default_port')
        assert capabilities.default_port == 5432

