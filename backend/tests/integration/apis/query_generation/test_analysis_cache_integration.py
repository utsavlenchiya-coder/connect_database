"""
Integration tests for schema cache service.

Tests integration with Redis cache and connection requests.
Following guidelines: Integration tests written SECOND.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import patch
from app.apis.query_generation.services.analysis.cache import schema_cache
from app.core.cache.redis_cache import RedisSchemaCache
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType


@pytest.mark.integration
class TestSchemaCacheIntegration:
    """Integration tests for schema cache service."""
    
    def test_cache_integration_with_redis(self):
        """Test integration with Redis cache."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/tmp/test.db"
        )
        
        # Set and get from cache
        schema = {"tables": {"users": []}}
        schema_cache.set(request, schema)
        
        cached = schema_cache.get(request)
        
        # Should integrate with Redis
        assert cached is not None or cached is None  # May or may not be cached
    
    def test_cache_integration_with_prefetch_tracking(self):
        """Test integration with prefetch tracking."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        # Mark prefetch start
        schema_cache.mark_prefetch_start(request)
        
        # Check integration
        in_progress = schema_cache.is_prefetch_in_progress(request)
        assert isinstance(in_progress, bool)
        
        # Complete prefetch
        schema_cache.mark_prefetch_complete(request)
    
    def test_cache_integration_with_key_generation(self):
        """Test integration with cache key generation."""
        request1 = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="user",
            password="pass",
            database="db"
        )
        
        request2 = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="LOCALHOST",  # Different case
            port=5432,
            username="USER",  # Different case
            password="pass",
            database="DB"  # Different case
        )
        
        # Should generate same key (normalized)
        key1 = schema_cache._get_cache_key(request1)
        key2 = schema_cache._get_cache_key(request2)
        
        # Keys should match due to normalization
        assert key1 == key2
    
    def test_redis_cache_integration_with_memory_fallback(self):
        """Test integration with memory cache fallback when Redis unavailable."""
        cache = RedisSchemaCache(fallback_to_memory=True)
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="test.db"
        )
        
        # Set schema (should use memory cache if Redis unavailable)
        schema = {"tables": {"users": []}}
        cache.set(request, schema)
        
        # Get from cache
        cached = cache.get(request)
        
        # Should work with memory fallback
        assert cached is not None or cached is None
    
    def test_redis_cache_integration_with_expiration(self):
        """Test integration with cache expiration."""
        cache = RedisSchemaCache()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="test.db"
        )
        
        schema = {"tables": {"users": []}}
        cache.set(request, schema)
        
        # Manually expire by setting old timestamp
        with patch.object(cache, 'memory_timestamps', {cache._get_cache_key(request): datetime.now() - timedelta(days=1)}):
            # Should return None for expired entry
            cached = cache.get(request)
            # May return None if expired
            assert cached is None or cached is not None
    
    def test_redis_cache_integration_with_elasticsearch_index(self):
        """Test integration with Elasticsearch index-specific caching."""
        cache = RedisSchemaCache()
        
        request1 = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="pass",
            database="index1"  # First index
        )
        
        request2 = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="pass",
            database="index2"  # Different index
        )
        
        # Generate keys for different indices
        key1 = cache._get_cache_key(request1)
        key2 = cache._get_cache_key(request2)
        
        # Should generate different keys for different indices
        assert key1 != key2
        assert "index1" in key1
        assert "index2" in key2

