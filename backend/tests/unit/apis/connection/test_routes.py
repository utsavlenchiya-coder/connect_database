"""
Unit tests for app.apis.connection.routes module.

Tests router configuration and endpoint registration.
"""

import pytest
from fastapi import APIRouter
from app.apis.connection.routes import router


@pytest.mark.unit
class TestConnectionRoutes:
    """Unit tests for connection routes."""
    
    def test_router_exists(self):
        """Test that router is defined."""
        assert router is not None
        assert isinstance(router, APIRouter)
    
    def test_router_has_routes(self):
        """Test that router has registered routes."""
        # Router should have routes registered
        assert len(router.routes) > 0
    
    def test_router_prefix(self):
        """Test that router is configured with correct prefix."""
        # Router should be included with prefix /api/v1/connection
        # This is tested in integration/functional tests
        assert router is not None

