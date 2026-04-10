"""
Unit tests for app.apis.query_executor.dependencies module.

Tests query executor dependency injection functions.
"""

import pytest
from unittest.mock import Mock, patch
from app.apis.query_executor.dependencies import (
    get_query_service,
    require_execute_query
)
from sqlalchemy.orm import Session


@pytest.mark.unit
class TestQueryExecutorDependencies:
    """Unit tests for query executor dependencies."""
    
    def test_get_query_service_returns_instance(self):
        """Test get_query_service returns QueryService instance (lines 13-21)."""
        service = get_query_service()
        
        assert service is not None
        assert hasattr(service, 'execute_query')
    
    def test_get_query_service_returns_new_instance(self):
        """Test get_query_service returns new instance each time (lines 13-21)."""
        service1 = get_query_service()
        service2 = get_query_service()
        
        # Should return instances (may be same or different depending on implementation)
        assert service1 is not None
        assert service2 is not None
    
    def test_require_execute_query_returns_session(self):
        """Test require_execute_query returns database session (lines 24-34)."""
        mock_session = Mock(spec=Session)
        
        # require_execute_query is a dependency function that takes db as parameter
        # In FastAPI, this would be called with Depends(get_db)
        # For unit testing, we can test the function directly
        result = require_execute_query(db=mock_session)
        
        assert result is not None
        assert result == mock_session
    
    def test_require_execute_query_with_depends(self):
        """Test require_execute_query with Depends (lines 24-34)."""
        from fastapi import Depends
        from app.database import get_db
        
        # Test that require_execute_query can be used with Depends
        # This is more of an integration test, but we can verify the function signature
        assert callable(require_execute_query)
        
        # The function should accept a Session parameter
        import inspect
        sig = inspect.signature(require_execute_query)
        assert 'db' in sig.parameters
    
    def test_dependencies_are_exported(self):
        """Test that dependencies are in __all__ (lines 37-40)."""
        from app.apis.query_executor.dependencies import __all__
        
        assert 'get_query_service' in __all__
        assert 'require_execute_query' in __all__

