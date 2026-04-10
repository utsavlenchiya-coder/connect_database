"""
Token Revocation & Blacklist Management

This module handles JWT token revocation using Redis as a blacklist store.
Revoked tokens are stored with TTL matching their expiration time to automatically
clean up expired entries.

Features:
- Redis-based token blacklist
- Automatic TTL management
- Batch revocation support
- Token usage tracking
"""

from datetime import datetime, timezone
from typing import Optional, List
import redis
from app.core.settings import settings
from app.core.logger import get_logger

logger = get_logger(__name__)


class TokenRevocationManager:
    """
    Manages token revocation using Redis as a blacklist store.
    
    Tokens are stored with their JWT ID (jti) as the key and expiration time as TTL.
    This ensures automatic cleanup of expired tokens from the blacklist.
    """
    
    def __init__(self):
        """Initialize Redis connection for token blacklist."""
        self._redis_client: Optional[redis.Redis] = None
        self._initialize_redis()
    
    def _initialize_redis(self) -> None:
        """
        Initialize Redis connection if enabled.
        
        Raises:
            RuntimeError: If Redis is not enabled (required for token revocation)
        """
        if not settings.REDIS_ENABLED:
            logger.error("Token revocation requires Redis to be enabled")
            raise RuntimeError(
                "Token revocation requires Redis. Set REDIS_ENABLED=true in .env"
            )
        
        try:
            # Create Redis connection with settings
            self._redis_client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                username=settings.REDIS_USERNAME,
                password=settings.REDIS_PASSWORD,
                db=settings.REDIS_DB,
                ssl=settings.REDIS_SSL,
                socket_timeout=settings.REDIS_SOCKET_TIMEOUT,
                socket_connect_timeout=settings.REDIS_SOCKET_CONNECT_TIMEOUT,
                decode_responses=True,
                max_connections=settings.REDIS_MAX_CONNECTIONS,
                retry_on_timeout=settings.REDIS_RETRY_ON_TIMEOUT,
            )
            
            # Test connection
            self._redis_client.ping()
            logger.info("Token revocation Redis connection established")
            
        except redis.ConnectionError as e:
            logger.error(f"Failed to connect to Redis for token revocation: {str(e)}")
            raise RuntimeError(
                f"Token revocation requires Redis connection. Error: {str(e)}"
            )
    
    def revoke_token(self, jti: str, exp: int) -> bool:
        """
        Add a token to the blacklist.
        
        Args:
            jti (str): JWT ID (unique token identifier)
            exp (int): Token expiration timestamp (Unix timestamp)
            
        Returns:
            bool: True if token was successfully revoked, False otherwise
            
        Example:
            >>> manager = TokenRevocationManager()
            >>> manager.revoke_token("unique-jti-123", 1704198600)
            True
        """
        if not self._redis_client:
            logger.error("Redis client not initialized for token revocation")
            return False
        
        try:
            # Calculate TTL (time until token expires)
            now = int(datetime.now(timezone.utc).timestamp())
            ttl = max(exp - now, 0)
            
            if ttl == 0:
                logger.warning(f"Token {jti} is already expired, not adding to blacklist")
                return True
            
            # Store token in blacklist with TTL
            key = f"revoked_token:{jti}"
            self._redis_client.setex(
                name=key,
                time=ttl,
                value=str(exp)  # Store expiration time for debugging
            )
            
            logger.info(f"Token {jti} revoked successfully (TTL: {ttl}s)")
            return True
            
        except redis.RedisError as e:
            logger.error(f"Failed to revoke token {jti}: {str(e)}")
            return False
    
    def is_token_revoked(self, jti: str) -> bool:
        """
        Check if a token is in the blacklist.
        
        Args:
            jti (str): JWT ID to check
            
        Returns:
            bool: True if token is revoked, False otherwise
            
        Example:
            >>> manager = TokenRevocationManager()
            >>> manager.is_token_revoked("unique-jti-123")
            True
        """
        if not self._redis_client:
            logger.error("Redis client not initialized for token revocation check")
            # Fail secure: if Redis is down, reject all tokens
            return True
        
        try:
            key = f"revoked_token:{jti}"
            exists = self._redis_client.exists(key)
            
            if exists:
                logger.debug(f"Token {jti} found in blacklist")
            
            return bool(exists)
            
        except redis.RedisError as e:
            logger.error(f"Failed to check token revocation status for {jti}: {str(e)}")
            # Fail secure: if Redis error, reject token
            return True
    
    def revoke_all_user_tokens(self, user_id: str) -> int:
        """
        Revoke all tokens for a specific user (batch revocation).
        
        This is useful for logout-all-devices functionality.
        
        Args:
            user_id (str): User identifier
            
        Returns:
            int: Number of tokens revoked
            
        Note:
            This requires storing user_id in token claims and maintaining
            a user->tokens mapping in Redis. Currently not implemented.
        """
        # TODO: Implement user token tracking
        logger.warning("Batch user token revocation not yet implemented")
        return 0
    
    def get_blacklist_size(self) -> int:
        """
        Get the current number of revoked tokens in the blacklist.
        
        Returns:
            int: Number of tokens in blacklist
        """
        if not self._redis_client:
            return 0
        
        try:
            # Count all keys matching the pattern
            keys = self._redis_client.keys("revoked_token:*")
            return len(keys)
        except redis.RedisError as e:
            logger.error(f"Failed to get blacklist size: {str(e)}")
            return 0
    
    def cleanup_expired_tokens(self) -> int:
        """
        Manually cleanup expired tokens from blacklist.
        
        Note: This is normally handled automatically by Redis TTL,
        but can be called manually for maintenance.
        
        Returns:
            int: Number of expired tokens removed
        """
        # Redis TTL handles this automatically, so this is a no-op
        logger.info("Expired tokens are automatically cleaned up by Redis TTL")
        return 0


# Global singleton instance
_revocation_manager: Optional[TokenRevocationManager] = None


def get_revocation_manager() -> TokenRevocationManager:
    """
    Get the global token revocation manager instance.
    
    Returns:
        TokenRevocationManager: Singleton instance
    """
    global _revocation_manager
    
    if _revocation_manager is None:
        _revocation_manager = TokenRevocationManager()
    
    return _revocation_manager


# Convenience functions for easy import
def revoke_token(jti: str, exp: int) -> bool:
    """
    Revoke a token by adding it to the blacklist.
    
    Args:
        jti (str): JWT ID
        exp (int): Token expiration timestamp
        
    Returns:
        bool: True if successful
    """
    return get_revocation_manager().revoke_token(jti, exp)


def is_token_revoked(jti: str) -> bool:
    """
    Check if a token is revoked.
    
    Args:
        jti (str): JWT ID
        
    Returns:
        bool: True if revoked
    """
    return get_revocation_manager().is_token_revoked(jti)
