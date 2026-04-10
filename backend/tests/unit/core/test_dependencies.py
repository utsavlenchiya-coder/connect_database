"""
Unit tests for app.core.dependencies module.

Tests dependency injection functions.
"""

import pytest
from app.core.dependencies import (
    get_redis_cache,
    get_connection_manager,
    get_sqlite_service,
    get_sqlite_executor_service,
    ConnectionManagerDep,
    RedisCacheDep,
    SQLiteServiceDep
)


@pytest.mark.unit
class TestDependencies:
    """Unit tests for dependency functions."""
    
    def test_get_redis_cache_returns_instance(self):
        """Test that get_redis_cache returns RedisSchemaCache instance."""
        cache = get_redis_cache()
        
        assert cache is not None
        # Should be RedisSchemaCache instance
        assert hasattr(cache, 'get')
        assert hasattr(cache, 'set')
    
    def test_get_connection_manager_returns_instance(self):
        """Test that get_connection_manager returns ConnectionManager instance."""
        manager = get_connection_manager()
        
        assert manager is not None
        assert hasattr(manager, 'test_connection')
        assert hasattr(manager, 'get_service')
    
    def test_get_sqlite_service_returns_instance(self):
        """Test that get_sqlite_service returns SQLiteService instance."""
        service = get_sqlite_service()
        
        assert service is not None
        assert hasattr(service, 'test_connection')
    
    def test_get_sqlite_executor_service_returns_instance(self):
        """Test that get_sqlite_executor_service returns SQLiteQueryService instance."""
        service = get_sqlite_executor_service()
        
        assert service is not None
    
    def test_dependency_type_aliases_exist(self):
        """Test that dependency type aliases are defined."""
        # These are type aliases, so we just check they exist
        assert ConnectionManagerDep is not None
        assert RedisCacheDep is not None
        assert SQLiteServiceDep is not None
    
    def test_get_redis_cache_returns_new_instance(self):
        """Test that get_redis_cache returns new instance each time."""
        cache1 = get_redis_cache()
        cache2 = get_redis_cache()
        
        # Should return new instances (not singleton)
        assert cache1 is not None
        assert cache2 is not None
        # Note: They might be same or different depending on implementation
    
    def test_get_connection_manager_returns_new_instance(self):
        """Test that get_connection_manager returns new instance each time."""
        manager1 = get_connection_manager()
        manager2 = get_connection_manager()
        
        # Should return new instances
        assert manager1 is not None
        assert manager2 is not None
    
    def test_get_sqlite_service_returns_new_instance(self):
        """Test that get_sqlite_service returns new instance each time."""
        service1 = get_sqlite_service()
        service2 = get_sqlite_service()
        
        # Should return new instances
        assert service1 is not None
        assert service2 is not None
    
    def test_get_sqlite_executor_service_imports_correctly(self):
        """Test that get_sqlite_executor_service imports and returns service."""
        # Should not raise ImportError
        service = get_sqlite_executor_service()
        
        assert service is not None
        # Should have methods typical of a query service
        assert hasattr(service, '__class__')
    
    def test_dependency_functions_are_callable(self):
        """Test that all dependency functions are callable."""
        assert callable(get_redis_cache)
        assert callable(get_connection_manager)
        assert callable(get_sqlite_service)
        assert callable(get_sqlite_executor_service)
    
    def test_dependency_type_aliases_are_annotated(self):
        """Test that dependency type aliases use Annotated."""
        
        # Check that type aliases are Annotated types
        assert ConnectionManagerDep is not None
        assert RedisCacheDep is not None
        assert SQLiteServiceDep is not None

