"""
Unit tests for app.core.cache.redis_cache module.

Tests Redis schema cache functionality.
"""

import json
import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock

from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.core.cache.redis_cache import RedisSchemaCache, RedisError, RedisConnectionError


@pytest.mark.unit
class TestRedisSchemaCache:
    """Unit tests for RedisSchemaCache."""

    def test_init_without_redis(self):
        """Test initialization when Redis is not available."""
        with patch('app.core.cache.redis_cache.REDIS_AVAILABLE', False):
            with patch('app.core.cache.redis_cache.settings') as mock_settings:
                mock_settings.REDIS_ENABLED = True
                mock_settings.REDIS_TTL = 3600

                cache = RedisSchemaCache()

                assert cache.use_redis is False
                assert cache.redis_client is None

    def test_init_redis_disabled(self):
        """Test initialization when Redis is disabled."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = False
            mock_settings.REDIS_TTL = 3600

            cache = RedisSchemaCache()

            assert cache.use_redis is False

    def test_init_redis_enabled_but_unavailable(self):
        """Test initialization when Redis is enabled but library unavailable."""
        with patch('app.core.cache.redis_cache.REDIS_AVAILABLE', False):
            with patch('app.core.cache.redis_cache.settings') as mock_settings:
                mock_settings.REDIS_ENABLED = True
                mock_settings.REDIS_TTL = 3600

                cache = RedisSchemaCache()

                assert cache.use_redis is False

    def test_redis_import_error_fallback(self):
        """Test Redis import error fallback."""
        with patch('app.core.cache.redis_cache.REDIS_AVAILABLE', False):
            with patch('app.core.cache.redis_cache.settings') as mock_settings:
                mock_settings.REDIS_ENABLED = True
                mock_settings.REDIS_TTL = 3600

                cache = RedisSchemaCache()

                assert cache.use_redis is False
                assert cache.is_available() is True

    def test_get_cache_key_postgresql(self):
        """Test cache key generation for PostgreSQL."""
        cache = RedisSchemaCache()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            database="testdb",
            username="user",
            password="pass"
        )

        key = cache._get_cache_key(request)

        assert key.startswith("schema:postgresql:")
        assert len(key) > len("schema:postgresql:")

    def test_get_cache_key_elasticsearch(self):
        """Test cache key generation for Elasticsearch."""
        cache = RedisSchemaCache()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            database="users",
            username="user",
            password="pass"
        )

        key = cache._get_cache_key(request)

        assert key.startswith("schema:elasticsearch:users:")
        assert "users" in key

    def test_get_from_memory_hit(self):
        """Test getting from memory cache with hit."""
        cache = RedisSchemaCache()
        cache_key = "test_key"
        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            database="test",
            username="user",
            password="pass"
        )

        # Set up memory cache
        cache.memory_cache[cache_key] = {"test": "data"}
        cache.memory_timestamps[cache_key] = datetime.now()

        result = cache._get_from_memory(cache_key, conn_request)

        assert result == {"test": "data"}

    def test_get_from_memory_expired(self):
        """Test getting from memory cache with expired entry."""
        cache = RedisSchemaCache()
        cache_key = "test_key"
        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            database="test",
            username="user",
            password="pass"
        )

        # Set up expired memory cache
        cache.memory_cache[cache_key] = {"test": "data"}
        cache.memory_timestamps[cache_key] = datetime.now() - timedelta(hours=1)

        result = cache._get_from_memory(cache_key, conn_request)

        assert result is None
        assert cache_key not in cache.memory_cache

    def test_get_from_memory_miss(self):
        """Test getting from memory cache with miss."""
        cache = RedisSchemaCache()
        cache_key = "test_key"
        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            database="test",
            username="user",
            password="pass"
        )

        result = cache._get_from_memory(cache_key, conn_request)

        assert result is None

    def test_set_in_memory(self):
        """Test setting in memory cache."""
        cache = RedisSchemaCache()
        cache_key = "test_key"
        schema = {"test": "schema"}
        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            database="test",
            username="user",
            password="pass"
        )

        cache._set_in_memory(cache_key, schema, conn_request)

        assert cache_key in cache.memory_cache
        assert cache_key in cache.memory_timestamps
        assert cache.memory_cache[cache_key] == schema

    def test_clear_single_entry_memory_only(self):
        """Test clearing single entry from memory cache only."""
        cache = RedisSchemaCache()
        cache_key = "test_key"
        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            database="test",
            username="user",
            password="pass"
        )

        # Set up memory cache
        cache.memory_cache[cache_key] = {"test": "data"}
        cache.memory_timestamps[cache_key] = datetime.now()

        cache._clear_single_entry(cache_key, conn_request)

        assert cache_key not in cache.memory_cache
        assert cache_key not in cache.memory_timestamps

    def test_clear_all_entries_memory(self):
        """Test clearing all entries from memory cache."""
        cache = RedisSchemaCache()

        # Set up memory cache
        cache.memory_cache["key1"] = {"test": "data1"}
        cache.memory_timestamps["key1"] = datetime.now()
        cache.memory_cache["key2"] = {"test": "data2"}
        cache.memory_timestamps["key2"] = datetime.now()

        cache._clear_all_entries()

        assert len(cache.memory_cache) == 0
        assert len(cache.memory_timestamps) == 0

    def test_get_memory_stats(self):
        """Test getting memory cache statistics."""
        cache = RedisSchemaCache()

        # Set up some cache entries
        cache.memory_cache["key1"] = {"test": "data1"}
        cache.memory_timestamps["key1"] = datetime.now()
        cache.memory_cache["key2"] = {"test": "data2"}
        cache.memory_timestamps["key2"] = datetime.now() - timedelta(hours=2)  # Expired

        stats = cache._get_memory_stats()

        assert stats["cache_type"] == "memory"
        assert stats["total_entries"] == 2
        assert stats["valid_entries"] == 1
        assert stats["expired_entries"] == 1
        assert stats["redis_connected"] is False

    def test_is_available_memory_cache(self):
        """Test availability check for memory cache."""
        cache = RedisSchemaCache()

        assert cache.is_available() is True

    def test_close_memory_only(self):
        """Test closing cache with memory only."""
        cache = RedisSchemaCache()

        # Set up memory cache
        cache.memory_cache["key1"] = {"test": "data1"}
        cache.memory_timestamps["key1"] = datetime.now()

        cache.close()

        assert len(cache.memory_cache) == 0
        assert len(cache.memory_timestamps) == 0

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_init_redis_ssl_connection(self, mock_redis):
        """Test Redis initialization with SSL connection."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_SSL = True
            mock_settings.REDIS_HOST = "test.redis.com"
            mock_settings.REDIS_PORT = 6380
            mock_settings.REDIS_DB = 0
            mock_settings.REDIS_USERNAME = "user"
            mock_settings.REDIS_PASSWORD = "pass"
            mock_settings.REDIS_DECODE_RESPONSES = True
            mock_settings.REDIS_SOCKET_TIMEOUT = 5
            mock_settings.REDIS_SOCKET_CONNECT_TIMEOUT = 5
            mock_settings.REDIS_MAX_CONNECTIONS = 10
            mock_settings.REDIS_RETRY_ON_TIMEOUT = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.ping.return_value = True
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()

            assert cache.use_redis is True
            mock_redis.Redis.assert_called_once()

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_init_redis_non_ssl_connection(self, mock_redis):
        """Test Redis initialization with non-SSL connection."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_SSL = False
            mock_settings.REDIS_HOST = "localhost"
            mock_settings.REDIS_PORT = 6379
            mock_settings.REDIS_DB = 0
            mock_settings.REDIS_PASSWORD = "pass"
            mock_settings.REDIS_USERNAME = "user"
            mock_settings.REDIS_TTL = 3600
            mock_settings.REDIS_MAX_CONNECTIONS = 10

            mock_client = Mock()
            mock_client.ping.return_value = True
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()

            assert cache.use_redis is True

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_get_from_redis_hit(self, mock_redis):
        """Test getting from Redis cache with hit."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.get.return_value = '{"test": "data"}'
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            conn_request = DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                database="test",
                username="user",
                password="pass"
            )

            result = cache._get_from_redis("test_key", conn_request)

            assert result == {"test": "data"}

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_get_from_redis_miss(self, mock_redis):
        """Test getting from Redis cache with miss."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.get.return_value = None
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            conn_request = DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                database="test",
                username="user",
                password="pass"
            )

            result = cache._get_from_redis("test_key", conn_request)

            assert result is None

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_get_from_redis_error_fallback(self, mock_redis):
        """Test Redis get error with fallback to memory."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.get.side_effect = RedisError("Redis error")
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            conn_request = DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                database="test",
                username="user",
                password="pass"
            )

            result = cache._get_from_redis("test_key", conn_request)

            assert result is None  # Fallback to memory returns None

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_set_in_redis(self, mock_redis):
        """Test setting in Redis cache."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            conn_request = DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                database="test",
                username="user",
                password="pass"
            )
            schema = {"test": "schema"}

            cache._set_in_redis("test_key", schema, conn_request)

            mock_client.setex.assert_called_once_with("test_key", 3600, json.dumps(schema))

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_set_in_redis_error_fallback(self, mock_redis):
        """Test Redis set error with fallback to memory."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.setex.side_effect = RedisError("Redis error")
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            conn_request = DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                database="test",
                username="user",
                password="pass"
            )
            schema = {"test": "schema"}

            cache._set_in_redis("test_key", schema, conn_request)

            # Should fallback to memory cache
            assert "test_key" in cache.memory_cache

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_clear_single_entry_redis(self, mock_redis):
        """Test clearing single entry from Redis."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            conn_request = DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                database="test",
                username="user",
                password="pass"
            )

            cache._clear_single_entry("test_key", conn_request)

            mock_client.delete.assert_called_once_with("test_key")

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_clear_all_entries_redis(self, mock_redis):
        """Test clearing all entries from Redis."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.keys.return_value = ["key1", "key2"]
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            cache._clear_all_entries()

            # Should call delete for each pattern
            assert mock_client.delete.call_count > 0

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_get_redis_stats(self, mock_redis):
        """Test getting Redis cache statistics."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_HOST = "localhost"
            mock_settings.REDIS_PORT = 6379
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.info.return_value = {"total_commands_processed": 100, "used_memory_human": "1MB"}
            mock_client.keys.return_value = ["key1", "key2"]
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client  # Set the redis_client

            stats = cache._get_redis_stats()

            assert stats["cache_type"] == "redis"
            assert stats["redis_connected"] is True
            assert "total_entries" in stats

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_is_available_redis_ping_success(self, mock_redis):
        """Test availability check when Redis ping succeeds."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.ping.return_value = True
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            assert cache.is_available() is True

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_is_available_redis_ping_failure(self, mock_redis):
        """Test availability check when Redis ping fails."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.ping.side_effect = RedisError("Connection failed")
            mock_redis.Redis.return_value = mock_client

            with patch.object(RedisSchemaCache, '_initialize_redis'):
                cache = RedisSchemaCache(fallback_to_memory=False)
                cache.use_redis = True
                cache.redis_client = mock_client

                assert cache.is_available() is False

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_close_redis_connection(self, mock_redis):
        """Test closing Redis connection."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_pool = Mock()
            mock_redis.Redis.return_value = Mock()

            cache = RedisSchemaCache()
            cache.connection_pool = mock_pool
            cache.use_redis = True

            cache.close()

            mock_pool.disconnect.assert_called_once()

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_init_redis_connection_failure_fallback(self, mock_redis):
        """Test Redis initialization connection failure with fallback."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_HOST = "localhost"
            mock_settings.REDIS_PORT = 6379
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.ping.side_effect = Exception("Ping failed")  # Connection test fails
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()

            assert cache.use_redis is False

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_redis_connection_test_failure(self, mock_redis):
        """Test Redis connection test failure."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.ping.side_effect = Exception("Ping failed")
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.redis_client = mock_client

            result = cache._test_connection()

            assert result is False

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_init_redis_initialization_error_no_fallback(self, mock_redis):
        """Test Redis initialization error without fallback."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_HOST = "localhost"
            mock_settings.REDIS_PORT = 6379
            mock_settings.REDIS_TTL = 3600

            mock_redis.Redis.side_effect = Exception("Init error")

            with pytest.raises(Exception):
                RedisSchemaCache(fallback_to_memory=False)

    def test_get_memory_fallback(self):
        """Test get method falling back to memory."""
        cache = RedisSchemaCache()
        cache.use_redis = False  # Force memory

        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            database="test",
            username="user",
            password="pass"
        )

        result = cache.get(conn_request)

        assert result is None  # Memory cache is empty

    def test_set_memory_fallback(self):
        """Test set method falling back to memory."""
        cache = RedisSchemaCache()
        cache.use_redis = False  # Force memory

        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            database="test",
            username="user",
            password="pass"
        )
        schema = {"test": "schema"}

        cache.set(conn_request, schema)

        # Should be in memory cache
        cache_key = cache._get_cache_key(conn_request)
        assert cache_key in cache.memory_cache

    def test_clear_all_entries(self):
        """Test clearing all cache entries."""
        cache = RedisSchemaCache()

        # Set up memory cache
        cache.memory_cache["key1"] = {"test": "data1"}
        cache.memory_timestamps["key1"] = datetime.now()

        cache.clear()

        assert len(cache.memory_cache) == 0

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_clear_single_entry_redis_error(self, mock_redis):
        """Test clearing single entry with Redis error."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.delete.side_effect = RedisError("Delete failed")
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            conn_request = DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                database="test",
                username="user",
                password="pass"
            )

            cache._clear_single_entry("test_key", conn_request)

            # Should still clear memory
            assert "test_key" not in cache.memory_cache

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_clear_all_entries_redis_with_keys(self, mock_redis):
        """Test clearing all entries from Redis with keys found."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.keys.return_value = ["key1", "key2"]
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            cache._clear_all_entries()

            mock_client.delete.assert_called()

    def test_get_stats_memory_fallback(self):
        """Test getting stats with memory fallback."""
        cache = RedisSchemaCache()
        cache.use_redis = False

        stats = cache.get_stats()

        assert stats["cache_type"] == "memory"

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_get_redis_stats_error_fallback(self, mock_redis):
        """Test Redis stats error with fallback to memory."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.info.side_effect = RedisError("Stats failed")
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            stats = cache._get_redis_stats()

            assert stats["cache_type"] == "memory"

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_get_redis_stats_elasticsearch_index_extraction(self, mock_redis):
        """Test Redis stats with Elasticsearch index extraction."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_HOST = "localhost"
            mock_settings.REDIS_PORT = 6379
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.info.return_value = {"total_commands_processed": 100, "used_memory_human": "1MB"}
            mock_client.keys.side_effect = lambda pattern: {
                "schema:elasticsearch:*": [b"schema:elasticsearch:users:abc123", b"schema:elasticsearch:posts:def456"],
                "schema:postgresql:*": [],
                "schema:mysql:*": [],
                "schema:sqlite:*": [],
                "schema:neo4j:*": []
            }.get(pattern, [])
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            stats = cache._get_redis_stats()

            assert stats["elasticsearch_indices"] == 2

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_redis_stats_elasticsearch_index_count(self, mock_redis):
        """Test Redis stats Elasticsearch index count."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_HOST = "localhost"
            mock_settings.REDIS_PORT = 6379
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.info.return_value = {}
            mock_client.keys.side_effect = lambda pattern: [
                "schema:elasticsearch:index1:abc",
                "schema:elasticsearch:index2:def",
            ] if "elasticsearch" in pattern else []
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            stats = cache._get_redis_stats()

            assert stats["elasticsearch_indices"] == 2

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_is_available_redis_ping_failure_with_fallback(self, mock_redis):
        """Test availability when Redis ping fails but fallback enabled."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.ping.side_effect = RedisError("Ping failed")
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            assert cache.is_available() is True  # Fallback to memory

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_close_redis_connection_error(self, mock_redis):
        """Test closing Redis connection with error."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_pool = Mock()
            mock_pool.disconnect.side_effect = Exception("Disconnect error")
            mock_redis.Redis.return_value = Mock()

            cache = RedisSchemaCache()
            cache.connection_pool = mock_pool
            cache.use_redis = True

            cache.close()

            # Should not raise exception

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_close_redis_pool_disconnect_error(self, mock_redis):
        """Test closing Redis pool disconnect error."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_pool = Mock()
            mock_pool.disconnect.side_effect = Exception("Disconnect failed")
            mock_redis.Redis.return_value = Mock()

            cache = RedisSchemaCache()
            cache.connection_pool = mock_pool
            cache.use_redis = True

            # Should not raise
            cache.close()

    @patch('app.core.cache.redis_cache.settings')
    def test_build_redis_url_password_only(self, mock_settings):
        """Test building Redis URL with password-only authentication."""
        mock_settings.REDIS_ENABLED = True
        mock_settings.REDIS_SSL = True
        mock_settings.REDIS_HOST = "test.redis.com"
        mock_settings.REDIS_PORT = 6380
        mock_settings.REDIS_DB = 0
        mock_settings.REDIS_USERNAME = None
        mock_settings.REDIS_PASSWORD = "secretpass"
        mock_settings.REDIS_TTL = 3600

        cache = RedisSchemaCache()

        url = cache._build_redis_url()

        expected_url = "rediss://:secretpass@test.redis.com:6380/0"
        assert url == expected_url

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_test_connection_exception(self, mock_redis):
        """Test _test_connection handles exceptions."""
        mock_client = Mock()
        mock_client.ping.side_effect = Exception("Ping error")
        mock_redis.Redis.return_value = mock_client

        cache = RedisSchemaCache()
        cache.redis_client = mock_client

        with patch.object(cache.logger, 'warning') as mock_warning:
            result = cache._test_connection()

            assert result is False
            mock_warning.assert_called_once_with("Redis connection test failed: Ping error")

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_handle_connection_failure_no_fallback(self, mock_redis):
        """Test _handle_connection_failure without fallback raises error."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_HOST = "localhost"
            mock_settings.REDIS_PORT = 6379
            mock_settings.REDIS_TTL = 3600
            mock_settings.REDIS_SSL = False
            mock_settings.REDIS_USERNAME = None
            mock_settings.REDIS_PASSWORD = None
            mock_settings.REDIS_SOCKET_TIMEOUT = 5
            mock_settings.REDIS_SOCKET_CONNECT_TIMEOUT = 5
            mock_settings.REDIS_MAX_CONNECTIONS = 10
            mock_settings.REDIS_RETRY_ON_TIMEOUT = True
            mock_settings.REDIS_DECODE_RESPONSES = True

            with patch.object(RedisSchemaCache, '_initialize_redis'):
                cache = RedisSchemaCache(fallback_to_memory=False)
                cache.use_redis = True

                with pytest.raises(RedisConnectionError):
                    cache._handle_connection_failure()


    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_get_with_redis_enabled(self, mock_redis):
        """Test get method when Redis is enabled."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.get.return_value = '{"test": "data"}'
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            conn_request = DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                database="test",
                username="user",
                password="pass"
            )

            with patch.object(cache, '_get_from_redis') as mock_get_redis:
                mock_get_redis.return_value = {"test": "data"}
                result = cache.get(conn_request)

                mock_get_redis.assert_called_once()

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_set_with_redis_enabled(self, mock_redis):
        """Test set method when Redis is enabled."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            conn_request = DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                database="test",
                username="user",
                password="pass"
            )
            schema = {"test": "schema"}

            with patch.object(cache, '_set_in_redis') as mock_set_redis:
                cache.set(conn_request, schema)

                mock_set_redis.assert_called_once_with(cache._get_cache_key(conn_request), schema, conn_request)

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_clear_all_entries_with_keys_logging(self, mock_redis):
        """Test _clear_all_entries logs when keys are found."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.keys.return_value = ["key1", "key2"]
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            with patch.object(cache.logger, 'info') as mock_info:
                cache._clear_all_entries()

                # Check that logging happened for the keys
                mock_info.assert_any_call("🗑️ [REDIS] Cleared 2 cache entries from schema:postgresql:*")
                # Check total logging
                mock_info.assert_any_call("🗑️ [REDIS] Total cleared: 10 cache entries")

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_get_stats_with_redis_enabled(self, mock_redis):
        """Test get_stats when Redis is enabled."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_HOST = "localhost"
            mock_settings.REDIS_PORT = 6379
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.info.return_value = {"total_commands_processed": 100, "used_memory_human": "1MB"}
            mock_client.keys.return_value = []
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            with patch.object(cache, '_get_redis_stats') as mock_get_stats:
                mock_get_stats.return_value = {"cache_type": "redis"}
                result = cache.get_stats()

                mock_get_stats.assert_called_once()

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_initialize_redis_connection_failure_calls_handle(self, mock_redis):
        """Test _initialize_redis calls _handle_connection_failure on failure."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_SSL = False
            mock_settings.REDIS_HOST = "localhost"
            mock_settings.REDIS_PORT = 6379
            mock_settings.REDIS_DB = 0
            mock_settings.REDIS_PASSWORD = None
            mock_settings.REDIS_USERNAME = None
            mock_settings.REDIS_TTL = 3600
            mock_settings.REDIS_SOCKET_TIMEOUT = 5
            mock_settings.REDIS_SOCKET_CONNECT_TIMEOUT = 5
            mock_settings.REDIS_MAX_CONNECTIONS = 10
            mock_settings.REDIS_RETRY_ON_TIMEOUT = True
            mock_settings.REDIS_DECODE_RESPONSES = True

            mock_client = Mock()
            mock_client.ping.side_effect = Exception("Ping failed")  # Connection test fails
            mock_redis.Redis.return_value = mock_client

            with patch.object(RedisSchemaCache, '_handle_connection_failure') as mock_handle:
                cache = RedisSchemaCache()

                mock_handle.assert_called_once()

    @patch('app.core.cache.redis_cache.settings')
    def test_handle_connection_failure_with_fallback(self, mock_settings):
        """Test _handle_connection_failure with fallback enabled."""
        mock_settings.REDIS_HOST = "localhost"
        mock_settings.REDIS_PORT = 6379
        mock_settings.REDIS_TTL = 3600

        cache = RedisSchemaCache(fallback_to_memory=True)

        with patch.object(cache.logger, 'error') as mock_error:
            with patch.object(cache.logger, 'info') as mock_info:
                cache._handle_connection_failure()

                mock_error.assert_called_once_with(
                    "Failed to connect to Redis at localhost:6379"
                )
                mock_info.assert_called_once_with("⚠️ Falling back to in-memory cache")
                assert cache.use_redis is False

    @patch('app.core.cache.redis_cache.redis')
    @patch('app.core.cache.redis_cache.REDIS_AVAILABLE', True)
    def test_clear_all_entries_redis_keys_error(self, mock_redis):
        """Test _clear_all_entries when Redis keys fails."""
        with patch('app.core.cache.redis_cache.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_TTL = 3600

            mock_client = Mock()
            mock_client.keys.side_effect = RedisError("Keys failed")
            mock_redis.Redis.return_value = mock_client

            cache = RedisSchemaCache()
            cache.use_redis = True
            cache.redis_client = mock_client

            with patch.object(cache.logger, 'warning') as mock_warning:
                cache._clear_all_entries()

                mock_warning.assert_called_once_with("Redis clear failed: Keys failed")


@pytest.mark.unit
class TestRedisSchemaCacheGlobal:
    """Unit tests for global redis_schema_cache instance."""

    def test_global_instance(self):
        """Test that global instance is created."""
        from app.core.cache.redis_cache import redis_schema_cache

        assert isinstance(redis_schema_cache, RedisSchemaCache)
