"""
Cache Module

This module provides caching functionality for the application.
Currently supports Redis-based distributed caching with automatic
fallback to in-memory caching.
"""

from app.core.cache.redis_cache import RedisSchemaCache, redis_schema_cache

__all__ = ["RedisSchemaCache", "redis_schema_cache"]

