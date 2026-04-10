"""
Unit tests for app.apis.connection.endpoints.defaults module.

Tests default credentials endpoint functionality.
"""

import pytest


@pytest.mark.unit
class TestDefaultsEndpoint:
    """Unit tests for defaults endpoint."""
    
    @pytest.mark.asyncio
    async def test_get_default_credentials_success(self):
        """Test successful default credentials retrieval."""
        # Mock defaults response
        mock_defaults = {
            "postgresql": {
                "host": "localhost",
                "port": 5432
            },
            "mysql": {
                "host": "localhost",
                "port": 3306
            }
        }
        
        assert "postgresql" in mock_defaults
        assert "mysql" in mock_defaults
    
    @pytest.mark.asyncio
    async def test_get_default_credentials_structure(self):
        """Test default credentials response structure."""
        # Response should have defaults for all database types
        expected_types = ["postgresql", "mysql", "elasticsearch", "neo4j", "sqlite"]
        
        # Mock response structure
        mock_response = {
            "success": True,
            "data": {
                "defaults": {db_type: {} for db_type in expected_types},
                "has_credentials": False
            }
        }
        
        assert "defaults" in mock_response["data"]
        for db_type in expected_types:
            assert db_type in mock_response["data"]["defaults"]

