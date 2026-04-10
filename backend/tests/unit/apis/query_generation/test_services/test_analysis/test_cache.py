"""
Unit tests for app.apis.query_generation.services.analysis.cache module.

Tests SchemaCache functionality.
"""

import pytest
import asyncio
from unittest.mock import patch
from app.apis.query_generation.services.analysis.cache import SchemaCache
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType


@pytest.mark.unit
class TestSchemaCache:
    """Unit tests for SchemaCache."""
    
    def test_schema_cache_initialization(self):
        """Test SchemaCache initialization."""
        cache = SchemaCache(ttl_minutes=10)
        
        assert cache is not None
        assert hasattr(cache, 'ttl')
        assert hasattr(cache, 'redis_cache')
        assert hasattr(cache, 'prefetch_in_progress')
        assert hasattr(cache, 'lock')
        assert hasattr(cache, 'logger')
        assert cache.ttl.total_seconds() == 10 * 60
    
    def test_schema_cache_initialization_custom_ttl(self):
        """Test SchemaCache initialization with custom TTL."""
        cache = SchemaCache(ttl_minutes=30)
        
        assert cache is not None
        assert cache.ttl.total_seconds() == 30 * 60
    
    def test_normalize_cache_component_basic(self):
        """Test normalizing basic cache key component."""
        cache = SchemaCache()
        
        normalized = cache._normalize_cache_component("test-value")
        
        assert normalized == "test-value"
    
    def test_normalize_cache_component_none(self):
        """Test normalizing None cache component."""
        cache = SchemaCache()
        
        normalized = cache._normalize_cache_component(None)
        
        assert normalized == ""
    
    def test_normalize_cache_component_with_whitespace(self):
        """Test normalizing component with whitespace."""
        cache = SchemaCache()
        
        normalized = cache._normalize_cache_component("  test-value  ")
        
        assert normalized == "test-value"
    
    def test_normalize_cache_component_host_with_protocol(self):
        """Test normalizing host with protocol."""
        cache = SchemaCache()
        
        normalized = cache._normalize_cache_component("https://localhost:5432", is_host=True)
        
        assert "https://" not in normalized
        assert normalized == "localhost:5432"
    
    def test_normalize_cache_component_host_with_neo4j_protocol(self):
        """Test normalizing host with Neo4j protocol."""
        cache = SchemaCache()
        
        normalized = cache._normalize_cache_component("neo4j+s://localhost:7687", is_host=True)
        
        assert "neo4j+s://" not in normalized
        assert normalized == "localhost:7687"
    
    def test_normalize_cache_component_host_with_trailing_slash(self):
        """Test normalizing host with trailing slash."""
        cache = SchemaCache()
        
        normalized = cache._normalize_cache_component("localhost:5432/", is_host=True)
        
        assert normalized == "localhost:5432"
    
    def test_normalize_cache_component_host_with_path_and_port(self):
        """Test normalizing host with path and port."""
        cache = SchemaCache()
        
        normalized = cache._normalize_cache_component("localhost:5432/path", is_host=True)
        
        assert normalized == "localhost:5432"
    
    def test_normalize_cache_component_host_with_path_no_port(self):
        """Test normalizing host with path but no port."""
        cache = SchemaCache()
        
        normalized = cache._normalize_cache_component("localhost/path", is_host=True)
        
        assert normalized == "localhost"
    
    def test_normalize_cache_component_lowercase(self):
        """Test that normalization converts to lowercase."""
        cache = SchemaCache()
        
        normalized = cache._normalize_cache_component("TEST-VALUE")
        
        assert normalized == "test-value"
    
    def test_get_cache_key_basic(self):
        """Test generating cache key from connection request."""
        cache = SchemaCache()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        cache_key = cache._get_cache_key(request)
        
        assert cache_key is not None
        assert isinstance(cache_key, str)
        assert len(cache_key) == 64  # SHA-256 hex digest length
    
    def test_get_cache_key_with_zero_port(self):
        """Test generating cache key with zero port (SQLite)."""
        cache = SchemaCache()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/tmp/test.db",
            port=0  # SQLite uses port 0
        )
        
        cache_key = cache._get_cache_key(request)
        
        assert cache_key is not None
        assert isinstance(cache_key, str)
    
    def test_get_cache_key_elasticsearch(self):
        """Test generating cache key for Elasticsearch."""
        cache = SchemaCache()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="pass",
            database="my_index"  # Index name
        )
        
        cache_key = cache._get_cache_key(request)
        
        assert cache_key is not None
        assert isinstance(cache_key, str)
    
    def test_get_cache_key_case_insensitive(self):
        """Test that cache keys are case-insensitive."""
        cache = SchemaCache()
        
        request1 = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="LOCALHOST",
            port=5432,
            username="USER",
            password="pass",
            database="DB"
        )
        
        request2 = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="user",
            password="pass",
            database="db"
        )
        
        key1 = cache._get_cache_key(request1)
        key2 = cache._get_cache_key(request2)
        
        # Should generate same key (normalized)
        assert key1 == key2
    
    def test_get_cache_hit(self):
        """Test getting schema from cache (cache hit)."""
        cache = SchemaCache()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        # Mock Redis cache to return schema
        with patch.object(cache.redis_cache, 'get', return_value={"tables": {"users": []}}):
            cached = cache.get(request)
            
            assert cached is not None
            assert "tables" in cached
    
    def test_get_cache_miss(self):
        """Test getting schema from cache (cache miss)."""
        cache = SchemaCache()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        # Mock Redis cache to return None
        with patch.object(cache.redis_cache, 'get', return_value=None):
            cached = cache.get(request)
            
            assert cached is None
    
    def test_set_schema_cache(self):
        """Test setting schema in cache."""
        cache = SchemaCache()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        schema = {"tables": {"users": []}}
        
        # Mock Redis cache
        with patch.object(cache.redis_cache, 'set') as mock_set:
            cache.set(request, schema)
            
            # Should call Redis cache set
            mock_set.assert_called_once_with(request, schema)
    
    def test_set_schema_cache_with_prefetch_in_progress(self):
        """Test setting schema when prefetch is in progress."""
        cache = SchemaCache()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        schema = {"tables": {"users": []}}
        
        # Mark prefetch start
        cache.mark_prefetch_start(request)
        
        # Set schema (should complete prefetch)
        with patch.object(cache.redis_cache, 'set'):
            cache.set(request, schema)
            
            # Prefetch should be completed
            assert not cache.is_prefetch_in_progress(request)
    
    def test_mark_prefetch_start(self):
        """Test marking prefetch start."""
        cache = SchemaCache()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/tmp/test.db"
        )
        
        cache.mark_prefetch_start(request)
        
        assert cache.is_prefetch_in_progress(request) is True
    
    def test_mark_prefetch_complete(self):
        """Test marking prefetch complete."""
        cache = SchemaCache()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/tmp/test.db"
        )
        
        cache.mark_prefetch_start(request)
        cache.mark_prefetch_complete(request)
        
        assert cache.is_prefetch_in_progress(request) is False
    
    def test_mark_prefetch_complete_not_started(self):
        """Test marking prefetch complete when not started."""
        cache = SchemaCache()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/tmp/test.db"
        )
        
        # Should not raise error
        cache.mark_prefetch_complete(request)
        
        assert cache.is_prefetch_in_progress(request) is False
    
    def test_is_prefetch_in_progress_false(self):
        """Test checking prefetch when not in progress."""
        cache = SchemaCache()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/tmp/test.db"
        )
        
        assert cache.is_prefetch_in_progress(request) is False
    
    @pytest.mark.asyncio
    async def test_wait_for_prefetch_not_in_progress(self):
        """Test waiting for prefetch when not in progress."""
        cache = SchemaCache()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/tmp/test.db"
        )
        
        # Mock cache get
        with patch.object(cache, 'get', return_value={"tables": {}}):
            completed = await cache.wait_for_prefetch(request, max_wait_seconds=1.0)
            
            assert completed is True
    
    @pytest.mark.asyncio
    async def test_wait_for_prefetch_timeout(self):
        """Test waiting for prefetch with timeout."""
        cache = SchemaCache()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/tmp/test.db"
        )
        
        # Mark prefetch start
        cache.mark_prefetch_start(request)
        
        # Wait with short timeout
        completed = await cache.wait_for_prefetch(request, max_wait_seconds=0.1)
        
        # Should timeout
        assert completed is False
    
    @pytest.mark.asyncio
    async def test_wait_for_prefetch_completes(self):
        """Test waiting for prefetch that completes."""
        cache = SchemaCache()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/tmp/test.db"
        )
        
        # Mark prefetch start
        cache.mark_prefetch_start(request)
        
        # Complete prefetch in background
        async def complete_prefetch():
            await asyncio.sleep(0.1)
            cache.mark_prefetch_complete(request)
            # Set cache
            with patch.object(cache.redis_cache, 'set'):
                cache.set(request, {"tables": {}})
        
        # Start completion task
        task = asyncio.create_task(complete_prefetch())
        
        # Wait for prefetch
        completed = await cache.wait_for_prefetch(request, max_wait_seconds=1.0)
        
        await task
        
        # Should complete
        assert completed is True
    
    def test_clear_cache_specific(self):
        """Test clearing cache for specific connection."""
        cache = SchemaCache()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        # Mock Redis cache clear
        with patch.object(cache.redis_cache, 'clear') as mock_clear:
            cache.clear(request)
            
            mock_clear.assert_called_once_with(request)
    
    def test_clear_cache_all(self):
        """Test clearing entire cache."""
        cache = SchemaCache()
        
        # Mock Redis cache clear
        with patch.object(cache.redis_cache, 'clear') as mock_clear:
            cache.clear(None)
            
            mock_clear.assert_called_once_with(None)
    
    def test_get_stats(self):
        """Test getting cache statistics."""
        cache = SchemaCache()
        
        # Mock Redis cache stats
        with patch.object(cache.redis_cache, 'get_stats', return_value={"hits": 10, "misses": 5}):
            stats = cache.get_stats()
            
            assert isinstance(stats, dict)
            assert "hits" in stats

