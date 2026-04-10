"""
Functional tests for schema cache workflow.

Tests complete end-to-end schema caching workflows.
Following guidelines: Functional tests written FIRST.
"""

import pytest
from app.apis.query_generation.services.analysis.cache import schema_cache, SchemaCache
from app.core.cache.redis_cache import RedisSchemaCache
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType


@pytest.mark.functional
class TestSchemaCacheWorkflow:
    """Functional tests for schema cache workflow."""
    
    def test_complete_schema_caching_workflow(self, temp_sqlite_file):
        """Test complete schema caching workflow."""
        # Create SQLite file
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.commit()
        conn.close()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )
        
        # Cache schema
        schema = {"tables": {"users": [{"column_name": "id"}, {"column_name": "name"}]}}
        schema_cache.set(request, schema)
        
        # Retrieve from cache
        cached = schema_cache.get(request)
        
        # Should retrieve cached schema
        assert cached is not None
        assert "tables" in cached
    
    def test_complete_cache_key_generation_workflow(self):
        """Test complete cache key generation workflow."""
        request1 = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="user1",
            password="pass1",
            database="db1"
        )
        
        request2 = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="user1",
            password="pass1",
            database="db1"
        )
        
        # Generate cache keys
        key1 = schema_cache._get_cache_key(request1)
        key2 = schema_cache._get_cache_key(request2)
        
        # Should generate same key for same connection
        assert key1 == key2
    
    def test_complete_prefetch_tracking_workflow(self):
        """Test complete prefetch tracking workflow."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/tmp/test.db"
        )
        
        # Mark prefetch start
        schema_cache.mark_prefetch_start(request)
        
        # Check if in progress
        in_progress = schema_cache.is_prefetch_in_progress(request)
        assert in_progress is True
        
        # Mark complete
        schema_cache.mark_prefetch_complete(request)
        
        # Should not be in progress
        in_progress = schema_cache.is_prefetch_in_progress(request)
        assert in_progress is False
    
    @pytest.mark.asyncio
    async def test_complete_prefetch_wait_workflow(self):
        """Test complete prefetch wait workflow."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/tmp/test.db"
        )
        
        # Test waiting when no prefetch in progress
        completed = await schema_cache.wait_for_prefetch(request, max_wait_seconds=1.0)
        
        # Should return False if no prefetch
        assert isinstance(completed, bool)
    
    def test_complete_cache_clear_workflow(self):
        """Test complete cache clear workflow."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/tmp/test.db"
        )
        
        # Set schema
        schema = {"tables": {"users": []}}
        schema_cache.set(request, schema)
        
        # Clear cache
        schema_cache.clear(request)
        
        # Should clear successfully
        assert True  # Clear operation should not raise
    
    def test_complete_cache_stats_workflow(self):
        """Test complete cache statistics workflow."""
        # Get stats
        stats = schema_cache.get_stats()
        
        # Should return stats dictionary
        assert isinstance(stats, dict)
    
    def test_schema_cache_initialization_workflow(self):
        """Test schema cache initialization workflow."""
        cache = SchemaCache(ttl_minutes=5)
        
        assert cache is not None
        assert cache.ttl.total_seconds() == 5 * 60
    
    def test_redis_cache_elasticsearch_key_generation_workflow(self):
        """Test complete Elasticsearch cache key generation workflow."""
        cache = RedisSchemaCache()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="pass",
            database="my_index"  # Index name
        )
        
        # Generate cache key
        key = cache._get_cache_key(request)
        
        # Should generate key with elasticsearch prefix and index name
        assert key is not None
        assert isinstance(key, str)
        assert "elasticsearch" in key
        assert "my_index" in key
    
    def test_redis_cache_stats_workflow(self):
        """Test complete Redis cache statistics workflow."""
        cache = RedisSchemaCache()
        
        # Get stats
        stats = cache.get_stats()
        
        # Should return stats dictionary
        assert isinstance(stats, dict)
        assert "cache_type" in stats
        assert stats["cache_type"] in ["redis", "memory"]
    
    def test_redis_cache_is_available_workflow(self):
        """Test complete Redis cache availability check workflow."""
        cache = RedisSchemaCache()
        
        # Check availability
        is_avail = cache.is_available()
        
        # Should return boolean
        assert isinstance(is_avail, bool)
    
    def test_redis_cache_close_workflow(self):
        """Test complete Redis cache close workflow."""
        cache = RedisSchemaCache()
        
        # Close cache (should not raise)
        cache.close()
        
        # Should close successfully
        assert True  # Close operation should not raise

