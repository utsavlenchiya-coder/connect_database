"""
Unit tests for app.apis.query_generation.routes module.

Tests query generation router configuration.
"""

import pytest
from app.apis.query_generation.routes import router


@pytest.mark.unit
class TestQueryGenerationRoutes:
    """Unit tests for query generation routes."""
    
    def test_router_exists(self):
        """Test that router is defined."""
        assert router is not None
        assert hasattr(router, 'routes')
    
    def test_router_has_routes(self):
        """Test that router has registered routes."""
        # Router should have routes registered
        assert len(router.routes) > 0

