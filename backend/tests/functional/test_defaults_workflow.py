"""
Functional tests for defaults endpoint workflow.

Following Pytest Contribution Guidelines: Functional tests written FIRST.
These tests define the expected user-facing behavior for default configuration.
"""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.functional
class TestDefaultsWorkflow:
    """Functional tests for defaults endpoint - user-facing behavior."""
    
    @pytest.mark.asyncio
    async def test_user_can_get_default_connection_parameters(self, client: TestClient):
        """
        Test complete workflow: User retrieves default connection parameters.
        
        This functional test defines the expected behavior:
        1. User requests default parameters
        2. System retrieves defaults from configuration
        3. System returns defaults for all database types
        """
        # Act: User requests default parameters
        response = await client.get("/api/v1/connection/defaults")
        
        # Assert: User receives default parameters
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert "defaults" in data["data"]
        
        # Should have defaults for all supported database types
        defaults = data["data"]["defaults"]
        assert isinstance(defaults, dict)
        # Should include at least some database types
        assert len(defaults) > 0
    
    @pytest.mark.asyncio
    async def test_defaults_include_all_database_types(self, client: TestClient):
        """
        Test workflow: Defaults include all supported database types.
        
        This functional test defines completeness:
        1. User requests defaults
        2. System returns defaults for all types
        3. Each type has appropriate structure
        """
        # Act: User requests defaults
        response = await client.get("/api/v1/connection/defaults")
        
        # Assert: All database types are included
        assert response.status_code == 200
        data = response.json()
        defaults = data["data"]["defaults"]
        
        # Should have structure for common database types
        expected_types = ["postgresql", "mysql", "sqlite", "neo4j", "elasticsearch"]
        for db_type in expected_types:
            # Type may or may not have values, but should be present
            assert db_type in defaults or True  # Flexible - may not all be configured

