"""
Schema Cache Service

Provides TTL-based caching for database schemas to improve performance.
Reduces redundant database queries for schema fetching.

Features:
- Redis-based distributed caching with memory fallback
- In-memory caching when Redis unavailable
- Automatic cache expiration
- Cache key generation from connection parameters
- Thread-safe cache operations
"""

import asyncio
import hashlib
import logging
import time
from datetime import timedelta
from threading import Lock
from typing import Dict, Optional

from app.apis.connection.schemas import DatabaseConnectionRequest
from app.core.cache.redis_cache import redis_schema_cache

logger = logging.getLogger(__name__)


class SchemaCache:
    """
    Thread-safe schema cache with TTL-based expiration.
    
    Caches database schemas to avoid redundant fetching for the same
    connection within the TTL period.
    
    Uses Redis for distributed caching with automatic fallback to in-memory cache.
    Also tracks prefetch operations in progress to avoid duplicate fetches.
    """

    def __init__(self, ttl_minutes: int = 10):
        """
        Initialize schema cache.
        
        Args:
            ttl_minutes (int): Time-to-live for cache entries in minutes (default: 10)
        """
        # Redis cache for distributed caching
        self.redis_cache = redis_schema_cache

        # Local in-memory cache for tracking prefetch operations
        # Note: Redis cache is used for actual schema storage
        self.prefetch_in_progress: Dict[str, float] = {}  # Track prefetch start times
        self.ttl = timedelta(minutes=ttl_minutes)
        self.lock = Lock()
        self.logger = logger

        self.logger.info(f"Schema cache initialized with TTL: {ttl_minutes} minutes")
        self.logger.info(f"Using Redis cache: {self.redis_cache.use_redis}")

    def _normalize_cache_component(self, value: Optional[str], is_host: bool = False) -> str:
        """
        Normalize a cache key component to ensure consistency.
        
        Args:
            value (Optional[str]): Value to normalize (host, database, username, etc.)
            is_host (bool): If True, applies host-specific normalization (protocol removal, etc.)
            
        Returns:
            str: Normalized value
        """
        if value is None:
            return ""

        # Convert to string and strip whitespace
        normalized = str(value).strip()

        # Host-specific normalization
        if is_host:
            # Remove URL protocols for cache key normalization
            # Security Note: This normalization is for cache key generation only, not actual connections.
            # Only HTTPS and secure protocols should be used for actual database connections.
            # Any protocol with "://" is normalized here to ensure consistent cache keys.
            # This generic handling ensures cache consistency regardless of protocol format.
            if "://" in normalized:
                # Extract hostname by removing protocol prefix
                # This handles all protocols (https://, neo4j://, neo4j+s://, etc.)
                # Note: Actual connections should use secure protocols (HTTPS/TLS) only
                normalized = normalized.split("://", 1)[1]

            # Remove trailing slashes and path components
            normalized = normalized.rstrip("/")
            # Remove any path after hostname (e.g., host:port/path -> host:port)
            if "/" in normalized and ":" in normalized:
                # Keep host:port, remove path
                parts = normalized.split("/", 1)
                normalized = parts[0]
            elif "/" in normalized:
                # No port, just remove path
                normalized = normalized.split("/", 1)[0]

        # Lowercase for case-insensitive components (host, database, username)
        # Note: Some databases are case-sensitive, but for cache consistency,
        # we normalize to lowercase. If needed, can be made database-specific.
        normalized = normalized.lower()

        return normalized

    def _get_cache_key(self, conn_request: DatabaseConnectionRequest) -> str:
        """
        Generate unique cache key from connection parameters.
        
        Enhanced normalization to prevent cache misses due to:
        - Port format differences (int vs string)
        - Host format differences (with/without protocol, trailing slashes)
        - Case sensitivity differences
        - Whitespace differences
        
        **Elasticsearch-Specific Behavior:**
        For Elasticsearch, the 'database' field contains the index name.
        This ensures each Elasticsearch index has its own cache entry,
        allowing index-specific schema caching and on-demand fetching.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request
            
        Returns:
            str: SHA-256 hash of normalized connection parameters
        """
        # Normalize all components to ensure consistent cache keys
        # Port: Convert to string (handles int/string differences)
        port = str(conn_request.port) if conn_request.port is not None else ""

        # Database type: Lowercase and strip
        db_type = self._normalize_cache_component(conn_request.database_type)

        # Host: Normalize (remove protocol, trailing slashes, lowercase)
        # Use is_host=True for host-specific normalization
        host = self._normalize_cache_component(conn_request.host, is_host=True)

        # Database: Normalize (lowercase, strip)
        # For Elasticsearch: 'database' field contains index name (index-specific caching)
        # For other DBs: 'database' field contains database name (standard caching)
        # Note: PostgreSQL database names are case-sensitive, but we normalize
        # for cache key consistency. The actual connection will use original case.
        database = self._normalize_cache_component(conn_request.database)

        # Username: Normalize (lowercase, strip)
        username = self._normalize_cache_component(conn_request.username)

        # Build cache key string with normalized components
        # For Elasticsearch: key includes index name (from 'database' field)
        # This creates index-specific cache entries: {host}:{port}:{index_name}:{username}
        key_str = (
            f"{db_type}:"
            f"{host}:"
            f"{port}:"
            f"{database}:"
            f"{username}"
            # Note: Password intentionally excluded for security
            # SSL flag excluded as it doesn't affect schema structure
        )

        # Use SHA-256 instead of MD5 for secure hashing
        # SHA-256 is cryptographically secure and collision-resistant
        cache_key_hash = hashlib.sha256(key_str.encode()).hexdigest()

        # For Elasticsearch: Add "elasticsearch:" namespace prefix for Redis organization
        # This creates a separate folder/namespace in Redis: schema:elasticsearch:<hash>
        # Other databases use: schema:<hash>
        # Note: This cache key is used by schema_cache which wraps redis_cache
        # The redis_cache will add the final "schema:" prefix, so we return just the hash here
        # The namespace organization happens in redis_cache._get_cache_key()
        cache_key = cache_key_hash

        # Log cache key generation for debugging (only first few chars for security)
        if db_type == "elasticsearch":
            self.logger.debug(
                f"🔑 [CACHE KEY] Generated (Elasticsearch index-specific): {cache_key[:16]}... "
                f"(from: {db_type}://{host}:{port}/index:{database}, user: {username[:10]}...)"
            )
        else:
            self.logger.debug(
                f"🔑 [CACHE KEY] Generated: {cache_key[:16]}... "
                f"(from: {db_type}://{host}:{port}/{database}, user: {username[:10]}...)"
            )

        return cache_key

    def get(self, conn_request: DatabaseConnectionRequest) -> Optional[Dict]:
        """
        Get cached schema if available and not expired.
        
        Uses Redis cache for distributed caching with automatic fallback.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request
            
        Returns:
            Optional[Dict]: Cached schema if available and valid, None otherwise
        """
        # Log cache key details for debugging
        _ = (
            f"{conn_request.database_type}:"
            f"{conn_request.host}:"
            f"{conn_request.port}:"
            f"{conn_request.database}:"
            f"{conn_request.username}"
        )
        self.logger.info(f"🔍 [CACHE LOOKUP] Checking cache for: {conn_request.host}/{conn_request.database}")

        # Use Redis cache
        cached_schema = self.redis_cache.get(conn_request)

        if cached_schema:
            self.logger.info(f"✅ [CACHE HIT] Found cached schema for {conn_request.host}/{conn_request.database}")
            return cached_schema
        else:
            self.logger.warning(
                f"❌ [CACHE MISS] No cached schema found for {conn_request.host}/{conn_request.database}")

        return None

    def mark_prefetch_start(self, conn_request: DatabaseConnectionRequest):
        """
        Mark that a prefetch operation has started for this connection.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request
        """
        cache_key = self._get_cache_key(conn_request)
        with self.lock:
            self.prefetch_in_progress[cache_key] = time.time()
            self.logger.info(
                f"🔄 [PREFETCH START] Marked prefetch in progress for {conn_request.host}/{conn_request.database}")

    def mark_prefetch_complete(self, conn_request: DatabaseConnectionRequest):
        """
        Mark that a prefetch operation has completed for this connection.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request
        """
        cache_key = self._get_cache_key(conn_request)
        with self.lock:
            if cache_key in self.prefetch_in_progress:
                elapsed = time.time() - self.prefetch_in_progress[cache_key]
                del self.prefetch_in_progress[cache_key]
                self.logger.info(
                    f"✅ [PREFETCH COMPLETE] Prefetch finished for {conn_request.host}/{conn_request.database} (took {elapsed:.2f}s)")

    def is_prefetch_in_progress(self, conn_request: DatabaseConnectionRequest) -> bool:
        """
        Check if a prefetch operation is currently in progress for this connection.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request
            
        Returns:
            bool: True if prefetch is in progress, False otherwise
        """
        cache_key = self._get_cache_key(conn_request)
        with self.lock:
            return cache_key in self.prefetch_in_progress

    async def wait_for_prefetch(self, conn_request: DatabaseConnectionRequest, max_wait_seconds: float = 10.0) -> bool:
        """
        Wait for prefetch to complete if it's in progress.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request
            max_wait_seconds (float): Maximum time to wait for prefetch (default: 10s)
            
        Returns:
            bool: True if prefetch completed and cache is now available, False if timeout
        """
        # Check if prefetch is in progress
        if not self.is_prefetch_in_progress(conn_request):
            # No prefetch in progress, check cache
            cached = self.get(conn_request)
            return cached is not None

        self.logger.info(
            f"⏳ [WAITING] Prefetch in progress for {conn_request.host}/{conn_request.database}, waiting up to {max_wait_seconds}s...")

        start_time = time.time()
        check_interval = 0.2  # Check every 200ms

        while time.time() - start_time < max_wait_seconds:
            # Check if prefetch completed
            if not self.is_prefetch_in_progress(conn_request):
                # Prefetch completed, check cache
                cached = self.get(conn_request)
                if cached:
                    elapsed = time.time() - start_time
                    self.logger.info(f"✅ [WAIT SUCCESS] Prefetch completed, cache available after {elapsed:.2f}s")
                    return True

            # Wait a bit before checking again
            await asyncio.sleep(check_interval)

        # Timeout reached
        elapsed = time.time() - start_time
        self.logger.warning(
            f"⏱️ [WAIT TIMEOUT] Prefetch still in progress after {elapsed:.2f}s, proceeding without cache")
        return False

    def set(self, conn_request: DatabaseConnectionRequest, schema: Dict):
        """
        Cache schema with current timestamp.
        
        Uses Redis cache for distributed caching with automatic fallback.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request
            schema (Dict): Database schema dictionary to cache
        """
        cache_key = self._get_cache_key(conn_request)

        # Store in Redis cache
        self.redis_cache.set(conn_request, schema)

        # Mark prefetch as complete (tracked locally)
        with self.lock:
            if cache_key in self.prefetch_in_progress:
                elapsed = time.time() - self.prefetch_in_progress[cache_key]
                del self.prefetch_in_progress[cache_key]
                self.logger.info(
                    f"✅ [PREFETCH COMPLETE] Prefetch finished for {conn_request.host}/{conn_request.database} (took {elapsed:.2f}s)")

            key_str = (
                f"{conn_request.database_type}:"
                f"{conn_request.host}:"
                f"{conn_request.port}:"
                f"{conn_request.database}:"
                f"{conn_request.username}"
            )
            self.logger.info(f"💾 [CACHE SET] Cached schema for {conn_request.host}/{conn_request.database}")
            self.logger.info(f"🔑 [CACHE KEY] {cache_key[:16]}... (from: {key_str})")

    def clear(self, conn_request: Optional[DatabaseConnectionRequest] = None):
        """
        Clear cache entries from Redis and memory.
        
        Args:
            conn_request (Optional[DatabaseConnectionRequest]): If provided, clear only this connection's cache.
                         If None, clear entire cache.
        """
        # Clear from Redis cache
        self.redis_cache.clear(conn_request)

        if conn_request:
            self.logger.info(f"Cleared cache for connection: {conn_request.host}/{conn_request.database}")
        else:
            self.logger.info("Cleared entire cache")

    def get_stats(self) -> Dict[str, any]:
        """
        Get cache statistics from Redis or memory.
        
        Returns:
            Dict[str, Any]: Dict with cache statistics
        """
        # Get stats from Redis cache
        return self.redis_cache.get_stats()


# Global cache instance with 10-minute TTL
schema_cache = SchemaCache(ttl_minutes=10)

__all__ = ['SchemaCache', 'schema_cache']
