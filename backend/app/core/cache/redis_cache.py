"""
Redis Schema Cache Service

Provides Redis-based caching for database schemas with automatic fallback
to in-memory caching if Redis is unavailable.

Features:
- Connection pooling for better performance
- Automatic fallback to in-memory cache
- JSON serialization for complex objects
- Health check mechanism
- Exponential backoff retry logic
- Support for both local and remote Redis
"""

import json
import hashlib
import logging
from typing import Dict, Optional, Any
from datetime import datetime, timedelta
from threading import Lock

try:
    import redis
    from redis.connection import ConnectionPool
    from redis.exceptions import (
        RedisError,
        ConnectionError as RedisConnectionError,
        TimeoutError as RedisTimeoutError,
    )

    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    redis = None
    ConnectionPool = None
    RedisError = Exception
    RedisConnectionError = Exception
    RedisTimeoutError = Exception

from app.apis.connection.schemas import DatabaseConnectionRequest
from app.core.settings import settings
from app.core.constants import (
    LOG_REDIS_CACHE_INITIALIZED,
    LOG_REDIS_HIT_TEMPLATE,
    LOG_REDIS_MISS_TEMPLATE,
    LOG_MEMORY_HIT_TEMPLATE,
    LOG_MEMORY_EXPIRED_TEMPLATE,
    LOG_MEMORY_MISS_TEMPLATE,
    ERROR_REDIS_INITIALIZATION_FAILED,
    ERROR_REDIS_CONNECTION_FAILED,
    WARNING_REDIS_CLOSE_ERROR,
)

logger = logging.getLogger(__name__)


class RedisSchemaCache:
    """
    Redis-based schema cache with automatic fallback to in-memory cache.

    This class provides a distributed caching solution for database schemas
    with automatic fallback to in-memory caching if Redis is unavailable.

    Attributes:
        redis_client: Redis client instance
        connection_pool: Redis connection pool
        memory_cache: Fallback in-memory cache
        memory_timestamps: Timestamps for memory cache entries
        ttl: Time-to-live for cache entries
        lock: Thread lock for memory cache operations
        use_redis: Flag indicating if Redis is being used
    """

    def __init__(self, fallback_to_memory: bool = True):
        """
        Initialize Redis schema cache.

        Args:
            fallback_to_memory (bool): If True, fallback to in-memory cache
                               when Redis is unavailable
        """
        self.redis_client: Optional[Any] = None
        self.connection_pool: Optional[Any] = None
        self.memory_cache: Dict[str, Dict] = {}
        self.memory_timestamps: Dict[str, datetime] = {}
        self.ttl = timedelta(seconds=settings.REDIS_TTL)
        self.lock = Lock()
        self.use_redis = False
        self.fallback_to_memory = fallback_to_memory
        self.logger = logger

        # Initialize Redis connection if enabled
        if settings.REDIS_ENABLED and REDIS_AVAILABLE:
            self._initialize_redis()
        elif settings.REDIS_ENABLED and not REDIS_AVAILABLE:
            self.logger.warning(
                "Redis is enabled but redis-py is not installed. "
                "Install with: pip install redis"
            )
            self.logger.info("Falling back to in-memory cache")
        else:
            self.logger.info("Redis caching disabled - using in-memory cache only")

    def _initialize_redis(self):
        """
        Initialize Redis connection with connection pooling.
        
        Returns:
            None: This method initializes Redis connection and returns nothing

        Cognitive Complexity: 5
        """
        try:
            # For SSL connections, use URL-based connection which handles SSL better
            if settings.REDIS_SSL:
                redis_url = self._build_redis_url()
                # Pass additional connection parameters
                # For Redis Cloud, use ssl_cert_reqs=None to allow self-signed certificates
                pool_kwargs = {
                    "decode_responses": settings.REDIS_DECODE_RESPONSES,
                    "socket_timeout": settings.REDIS_SOCKET_TIMEOUT,
                    "socket_connect_timeout": settings.REDIS_SOCKET_CONNECT_TIMEOUT,
                    "max_connections": settings.REDIS_MAX_CONNECTIONS,
                    "retry_on_timeout": settings.REDIS_RETRY_ON_TIMEOUT,
                    "ssl_cert_reqs": None,  # Allow Redis Cloud certificates
                }
                self.connection_pool = ConnectionPool.from_url(redis_url, **pool_kwargs)
            else:
                connection_params = self._build_connection_params()
                self.connection_pool = ConnectionPool(**connection_params)
            
            self.redis_client = redis.Redis(connection_pool=self.connection_pool)

            # Test connection
            if self._test_connection():
                self.use_redis = True
                self._log_redis_initialization()
            else:
                self._handle_connection_failure()

        except Exception as e:
            self._handle_initialization_error(e)

    def _build_connection_params(self) -> Dict[str, Any]:
        """
        Build Redis connection parameters from settings.

        Returns:
            Dict[str, Any]: Dictionary containing Redis connection parameters

        Cognitive Complexity: 3
        """
        params = {
            "host": settings.REDIS_HOST,
            "port": settings.REDIS_PORT,
            "db": settings.REDIS_DB,
            "socket_timeout": settings.REDIS_SOCKET_TIMEOUT,
            "socket_connect_timeout": settings.REDIS_SOCKET_CONNECT_TIMEOUT,
            "max_connections": settings.REDIS_MAX_CONNECTIONS,
            "retry_on_timeout": settings.REDIS_RETRY_ON_TIMEOUT,
            "decode_responses": settings.REDIS_DECODE_RESPONSES,
        }

        # Add password if configured (remote Redis)
        if settings.REDIS_PASSWORD:
            params["password"] = settings.REDIS_PASSWORD

        if settings.REDIS_USERNAME:
            params["username"] = settings.REDIS_USERNAME

        # Note: SSL parameters are not added here for ConnectionPool
        # SSL connections use URL-based connection in _initialize_redis()
        return params

    def _build_redis_url(self) -> str:
        """
        Build Redis URL for SSL connections.
        
        Returns:
            str: Redis connection URL with rediss:// protocol for SSL
        """
        import urllib.parse
        
        protocol = "rediss" if settings.REDIS_SSL else "redis"
        
        # Build URL components with proper encoding
        auth_part = ""
        if settings.REDIS_USERNAME and settings.REDIS_PASSWORD:
            # URL encode username and password to handle special characters
            username_encoded = urllib.parse.quote(settings.REDIS_USERNAME, safe='')
            password_encoded = urllib.parse.quote(settings.REDIS_PASSWORD, safe='')
            auth_part = f"{username_encoded}:{password_encoded}@"
        elif settings.REDIS_PASSWORD:
            password_encoded = urllib.parse.quote(settings.REDIS_PASSWORD, safe='')
            auth_part = f":{password_encoded}@"
        
        url = f"{protocol}://{auth_part}{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}"
        
        return url

    def _test_connection(self) -> bool:
        """
        Test Redis connection with ping.

        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            self.redis_client.ping()
            return True
        except Exception as e:
            self.logger.warning(f"Redis connection test failed: {e}")
            return False

    def _log_redis_initialization(self):
        """
        Log successful Redis initialization.
        
        Returns:
            None: This method logs and returns nothing
        """
        connection_type = "remote" if settings.REDIS_PASSWORD else "local"
        self.logger.info(
            LOG_REDIS_CACHE_INITIALIZED +
            f" ({connection_type} - {settings.REDIS_HOST}:{settings.REDIS_PORT})"
        )
        self.logger.info(f"Cache TTL: {settings.REDIS_TTL} seconds")

    def _handle_connection_failure(self):
        """
        Handle Redis connection failure with fallback.
        
        Raises:
            RedisConnectionError: If fallback to memory is disabled and connection fails
        """
        self.logger.error(
            ERROR_REDIS_CONNECTION_FAILED.format(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT
            )
        )
        if self.fallback_to_memory:
            self.logger.info("⚠️ Falling back to in-memory cache")
            self.use_redis = False
        else:
            raise RedisConnectionError("Redis connection failed and fallback disabled")

    def _handle_initialization_error(self, error: Exception):
        """
        Handle Redis initialization errors.

        Args:
            error (Exception): Exception that occurred during initialization
            
        Raises:
            Exception: If fallback to memory is disabled, re-raises the original exception
        """
        self.logger.error(ERROR_REDIS_INITIALIZATION_FAILED.format(error=str(error)))
        if self.fallback_to_memory:
            self.logger.info("⚠️ Falling back to in-memory cache")
            self.use_redis = False
        else:
            raise

    def _get_cache_key(self, conn_request: DatabaseConnectionRequest) -> str:
        """
        Generate cache key from connection parameters.

        Uses SHA-256 hash of normalized connection parameters to create
        a unique, consistent cache key.

        **Elasticsearch-Specific Behavior:**
        For Elasticsearch, the 'database' field contains the index name.
        This ensures each Elasticsearch index has its own cache entry,
        allowing index-specific schema caching and on-demand fetching.

        Args:
            conn_request (DatabaseConnectionRequest): Database connection request

        Returns:
            str: SHA-256 hash of connection parameters with "schema:" prefix
        """
        # Normalize components
        db_type = str(conn_request.database_type).lower().strip()
        host = str(conn_request.host).lower().strip()
        port = str(conn_request.port)
        # For Elasticsearch: 'database' field contains index name (index-specific caching)
        # For other DBs: 'database' field contains database name (standard caching)
        database = str(conn_request.database).lower().strip()
        username = str(conn_request.username).lower().strip()

        # Build key string
        # For Elasticsearch: key includes index name (from 'database' field)
        # This creates index-specific cache entries: {host}:{port}:{index_name}:{username}
        key_str = f"{db_type}:{host}:{port}:{database}:{username}"

        # Generate SHA-256 hash
        cache_key = hashlib.sha256(key_str.encode()).hexdigest()

        # Add prefix for Redis namespace with database type folder organization
        # This creates a hierarchical structure: schema:<db_type>:<hash>
        # Each database type has its own "folder" in Redis for better organization
        # For Elasticsearch: schema:elasticsearch:<index_name>:<hash>
        # For others: schema:<db_type>:<hash>
        if db_type == "elasticsearch":
            # Normalize index name for use in Redis key (remove special chars, lowercase)
            # Keep it readable but safe for Redis keys
            index_folder = database if database else "default"
            # Replace any problematic characters with underscores
            index_folder = "".join(c if c.isalnum() or c in ['_', '-'] else '_' for c in index_folder)
            return f"schema:elasticsearch:{index_folder}:{cache_key}"
        else:
            # Organize by database type: postgresql, mysql, sqlite, neo4j
            # Normalize database type name (should already be lowercase, but ensure it's safe)
            db_type_normalized = "".join(c if c.isalnum() or c in ['_', '-'] else '_' for c in db_type)
            return f"schema:{db_type_normalized}:{cache_key}"

    def get(self, conn_request: DatabaseConnectionRequest) -> Optional[Dict]:
        """
        Get cached schema.

        Args:
            conn_request (DatabaseConnectionRequest): Database connection request

        Returns:
            Optional[Dict]: Cached schema if available, None otherwise
        """
        cache_key = self._get_cache_key(conn_request)

        if self.use_redis:
            return self._get_from_redis(cache_key, conn_request)
        else:
            return self._get_from_memory(cache_key, conn_request)

    def _get_from_redis(
        self, cache_key: str, conn_request: DatabaseConnectionRequest
    ) -> Optional[Dict]:
        """
        Get schema from Redis cache.

        Args:
            cache_key (str): Redis cache key
            conn_request (DatabaseConnectionRequest): Database connection request

        Returns:
            Optional[Dict]: Cached schema or None

        Cognitive Complexity: 8
        """
        try:
            cached_data = self.redis_client.get(cache_key)

            if cached_data:
                schema = json.loads(cached_data)
                cache_key = f"{conn_request.host}/{conn_request.database}"
                self.logger.info(LOG_REDIS_HIT_TEMPLATE.format(key=cache_key))
                return schema
            else:
                cache_key = f"{conn_request.host}/{conn_request.database}"
                self.logger.info(LOG_REDIS_MISS_TEMPLATE.format(key=cache_key))
                return None

        except (RedisError, json.JSONDecodeError) as e:
            self.logger.warning("Redis get failed: %s. Trying memory cache fallback...", e)
            return self._get_from_memory(cache_key, conn_request)

    def _get_from_memory(
        self, cache_key: str, conn_request: DatabaseConnectionRequest
    ) -> Optional[Dict]:
        """
        Get schema from in-memory cache.

        Args:
            cache_key (str): Cache key
            conn_request (DatabaseConnectionRequest): Database connection request

        Returns:
            Optional[Dict]: Cached schema or None

        Cognitive Complexity: 7
        """
        with self.lock:
            if cache_key in self.memory_cache:
                # Check if expired
                if datetime.now() - self.memory_timestamps[cache_key] < self.ttl:
                    cache_key_str = f"{conn_request.host}/{conn_request.database}"
                    self.logger.info(LOG_MEMORY_HIT_TEMPLATE.format(key=cache_key_str))
                    return self.memory_cache[cache_key].copy()
                else:
                    # Expired - remove it
                    del self.memory_cache[cache_key]
                    del self.memory_timestamps[cache_key]
                    cache_key_str = f"{conn_request.host}/{conn_request.database}"
                    self.logger.info(LOG_MEMORY_EXPIRED_TEMPLATE.format(key=cache_key_str))
            else:
                cache_key_str = f"{conn_request.host}/{conn_request.database}"
                self.logger.info(LOG_MEMORY_MISS_TEMPLATE.format(key=cache_key_str))

        return None

    def set(self, conn_request: DatabaseConnectionRequest, schema: Dict):
        """
        Cache schema.

        Args:
            conn_request (DatabaseConnectionRequest): Database connection request
            schema (Dict): Database schema to cache
        """
        cache_key = self._get_cache_key(conn_request)

        if self.use_redis:
            self._set_in_redis(cache_key, schema, conn_request)
        else:
            self._set_in_memory(cache_key, schema, conn_request)

    def _set_in_redis(
        self,
        cache_key: str,
        schema: Dict,
        conn_request: DatabaseConnectionRequest,
    ):
        """
        Set schema in Redis cache.

        Args:
            cache_key (str): Redis cache key
            schema (Dict): Schema to cache
            conn_request (DatabaseConnectionRequest): Database connection request
        """
        try:
            # Serialize schema to JSON
            serialized = json.dumps(schema)

            # Set in Redis with TTL
            self.redis_client.setex(cache_key, settings.REDIS_TTL, serialized)

            self.logger.info(
                "💾 [REDIS SET] Cached schema for %s/%s",
                conn_request.host,
                conn_request.database
            )

        except (RedisError, TypeError) as e:
            self.logger.warning("Redis set failed: %s. Falling back to memory cache...", e)
            self._set_in_memory(cache_key, schema, conn_request)

    def _set_in_memory(
        self,
        cache_key: str,
        schema: Dict,
        conn_request: DatabaseConnectionRequest,
    ):
        """
        Set schema in memory cache.

        Args:
            cache_key (str): Cache key
            schema (Dict): Schema to cache
            conn_request (DatabaseConnectionRequest): Database connection request
        """
        with self.lock:
            self.memory_cache[cache_key] = schema.copy()
            self.memory_timestamps[cache_key] = datetime.now()

            self.logger.info(
                "💾 [MEMORY SET] Cached schema for %s/%s",
                conn_request.host,
                conn_request.database
            )

    def clear(self, conn_request: Optional[DatabaseConnectionRequest] = None):
        """
        Clear cache entries.

        Args:
            conn_request (Optional[DatabaseConnectionRequest]): If provided, clear only this connection's cache.
                                                               If None, clear entire cache.
        """
        if conn_request:
            cache_key = self._get_cache_key(conn_request)
            self._clear_single_entry(cache_key, conn_request)
        else:
            self._clear_all_entries()

    def _clear_single_entry(self, cache_key: str, conn_request: DatabaseConnectionRequest):
        """
        Clear a single cache entry.

        Args:
            cache_key (str): Cache key to clear
            conn_request (DatabaseConnectionRequest): Database connection request
        """
        if self.use_redis:
            try:
                self.redis_client.delete(cache_key)
                self.logger.info(
                    "🗑️ [REDIS] Cleared cache for %s/%s",
                    conn_request.host,
                    conn_request.database
                )
            except RedisError as e:
                self.logger.warning(f"Redis delete failed: {e}")

        # Also clear from memory cache
        with self.lock:
            if cache_key in self.memory_cache:
                del self.memory_cache[cache_key]
                del self.memory_timestamps[cache_key]
                self.logger.info(
                    "🗑️ [MEMORY] Cleared cache for %s/%s",
                    conn_request.host,
                    conn_request.database
                )

    def _clear_all_entries(self):
        """Clear all cache entries."""
        if self.use_redis:
            try:
                # Clear all schema keys organized by database type
                # Patterns: schema:postgresql:*, schema:mysql:*, schema:sqlite:*, 
                #           schema:neo4j:*, schema:elasticsearch:*
                patterns = [
                    "schema:postgresql:*",
                    "schema:mysql:*",
                    "schema:sqlite:*",
                    "schema:neo4j:*",
                    "schema:elasticsearch:*"
                ]
                total_deleted = 0
                for pattern in patterns:
                    keys = self.redis_client.keys(pattern)
                    if keys:
                        self.redis_client.delete(*keys)
                        total_deleted += len(keys)
                        self.logger.info(f"🗑️ [REDIS] Cleared {len(keys)} cache entries from {pattern}")
                if total_deleted > 0:
                    self.logger.info(f"🗑️ [REDIS] Total cleared: {total_deleted} cache entries")
            except RedisError as e:
                self.logger.warning(f"Redis clear failed: {e}")

        # Clear memory cache
        with self.lock:
            count = len(self.memory_cache)
            self.memory_cache.clear()
            self.memory_timestamps.clear()
            self.logger.info(f"🗑️ [MEMORY] Cleared {count} cache entries")

    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.

        Returns:
            Dict[str, Any]: Dictionary containing cache statistics
        """
        if self.use_redis:
            return self._get_redis_stats()
        else:
            return self._get_memory_stats()

    def _get_redis_stats(self) -> Dict[str, Any]:
        """
        Get Redis cache statistics organized by database type.

        Returns:
            Dict[str, Any]: Dictionary with Redis statistics per database type
        """
        try:
            info = self.redis_client.info("stats")
            
            # Database types to check
            db_types = ["postgresql", "mysql", "sqlite", "neo4j", "elasticsearch"]
            db_stats = {}
            total_entries = 0
            
            # Get statistics for each database type
            for db_type in db_types:
                pattern = f"schema:{db_type}:*"
                keys = self.redis_client.keys(pattern)
                key_count = len(keys)
                db_stats[db_type] = key_count
                total_entries += key_count
            
            # Special handling for Elasticsearch (count unique indices)
            elasticsearch_indices = set()
            elasticsearch_keys = self.redis_client.keys("schema:elasticsearch:*")
            for key in elasticsearch_keys:
                key_str = key.decode() if isinstance(key, bytes) else str(key)
                # Extract index name from pattern: schema:elasticsearch:<index_name>:<hash>
                parts = key_str.split(":")
                if len(parts) >= 3 and parts[0] == "schema" and parts[1] == "elasticsearch":
                    index_name = parts[2] if len(parts) > 2 else "unknown"
                    elasticsearch_indices.add(index_name)

            return {
                "cache_type": "redis",
                "total_entries": total_entries,
                "by_database_type": db_stats,
                "elasticsearch_indices": len(elasticsearch_indices),
                "redis_connected": True,
                "redis_host": settings.REDIS_HOST,
                "redis_port": settings.REDIS_PORT,
                "ttl_seconds": settings.REDIS_TTL,
                "total_commands": info.get("total_commands_processed", 0),
                "used_memory_human": info.get("used_memory_human", "N/A"),
            }
        except RedisError as e:
            self.logger.warning(f"Failed to get Redis stats: {e}")
            return self._get_memory_stats()

    def _get_memory_stats(self) -> Dict[str, Any]:
        """
        Get memory cache statistics.

        Returns:
            Dict[str, Any]: Dictionary with memory cache statistics
        """
        with self.lock:
            now = datetime.now()
            expired_count = sum(1 for ts in self.memory_timestamps.values() if now - ts >= self.ttl)

            return {
                "cache_type": "memory",
                "total_entries": len(self.memory_cache),
                "valid_entries": len(self.memory_cache) - expired_count,
                "expired_entries": expired_count,
                "ttl_seconds": self.ttl.total_seconds(),
                "redis_connected": False,
            }

    def is_available(self) -> bool:
        """
        Check if cache is available.

        Returns:
            bool: True if cache is available (Redis or memory)
        """
        if self.use_redis:
            try:
                self.redis_client.ping()
                return True
            except RedisError:
                self.logger.warning("Redis ping failed")
                return self.fallback_to_memory
        else:
            return True  # Memory cache is always available

    def close(self):
        """
        Close Redis connection and cleanup resources.
        
        Returns:
            None: This method performs cleanup and returns nothing
        """
        if self.connection_pool:
            try:
                self.connection_pool.disconnect()
                self.logger.info("Redis connection pool closed")
            except Exception as e:
                self.logger.warning(WARNING_REDIS_CLOSE_ERROR.format(error=e))

        # Clear memory cache
        with self.lock:
            self.memory_cache.clear()
            self.memory_timestamps.clear()


# Global cache instance
redis_schema_cache = RedisSchemaCache(fallback_to_memory=True)

__all__ = ["RedisSchemaCache", "redis_schema_cache"]


