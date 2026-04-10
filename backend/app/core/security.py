"""
Security Utilities

This module handles:
1. JWT Token generation and verification
2. Symmetric encryption of credentials (locking the JSON payload)
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
import uuid

from cryptography.fernet import Fernet
from jose import jwt
from app.core.settings import settings
from app.core.logger import get_logger

logger = get_logger(__name__)

# --- configuration ---
SECRET_KEY = settings.SECRET_KEY
ALGORITHM = settings.ALGORITHM
ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES

# Derived key for Fernet (Must be 32 url-safe base64-encoded bytes)
# We regenerate this from SECRET_KEY to avoid needing a second env var, 
# ensuring it's deterministic.
import base64
import hashlib

def _get_encryption_key(secret: str) -> bytes:
    """Derive a 32-byte url-safe base64 key from the app secret."""
    # SHA256 gives 32 bytes
    digest = hashlib.sha256(secret.encode()).digest()
    # urlsafe_b64encode makes it Fernet compatible
    return base64.urlsafe_b64encode(digest)

_FERNET_KEY = _get_encryption_key(SECRET_KEY)
_fernet = Fernet(_FERNET_KEY)


def encrypt_data(data: str) -> str:
    """
    Encrypt a string (e.g. JSON dump of credentials).
    Returns url-safe string.
    """
    return _fernet.encrypt(data.encode()).decode()


def decrypt_data(token: str) -> str:
    """
    Decrypt the data.
    """
    return _fernet.decrypt(token.encode()).decode()


def create_access_token(
    data: Dict[str, Any], 
    expires_delta: Optional[timedelta] = None,
    token_type: str = "access",
    audience: str = "database-api"
) -> str:
    """
    Create a JWT access token with enhanced security claims.
    
    Args:
        data (Dict[str, Any]): Token payload data (usually contains 'sub' and 'creds')
        expires_delta (Optional[timedelta]): Token expiration duration
        token_type (str): Type of token ('access' or 'ai')
        audience (str): Intended recipient of the token
        
    Returns:
        str: Encoded JWT token
        
    Security Claims Added:
        - jti: JWT ID (unique identifier for token revocation)
        - iat: Issued At timestamp
        - nbf: Not Before timestamp (prevents clock skew attacks)
        - exp: Expiration timestamp
        - aud: Audience (intended recipient)
        - token_type: Type of token for validation
    """
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    
    # Calculate expiration
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=15)
    
    # Add security claims
    to_encode.update({
        "jti": str(uuid.uuid4()),  # Unique token ID for revocation
        "iat": int(now.timestamp()),  # Issued at timestamp
        "nbf": int(now.timestamp()),  # Not before (valid immediately)
        "exp": int(expire.timestamp()),  # Expiration timestamp
        "aud": audience,  # Intended audience
        "token_type": token_type,  # Token type for validation
    })
    
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    logger.debug(f"Created {token_type} token with jti={to_encode['jti']}")
    return encoded_jwt


def revoke_token(jti: str, exp: int) -> bool:
    """
    Revoke a token by adding it to the blacklist.
    
    Args:
        jti (str): JWT ID (unique token identifier)
        exp (int): Token expiration timestamp
        
    Returns:
        bool: True if token was successfully revoked
        
    Note:
        This requires Redis to be enabled. Revoked tokens are stored
        with TTL matching their expiration time.
    """
    try:
        from app.core.token_revocation import revoke_token as _revoke_token
        return _revoke_token(jti, exp)
    except Exception as e:
        logger.error(f"Failed to revoke token: {str(e)}")
        return False


def is_token_revoked(jti: str) -> bool:
    """
    Check if a token has been revoked.
    
    Args:
        jti (str): JWT ID to check
        
    Returns:
        bool: True if token is revoked, False otherwise
        
    Note:
        If Redis is unavailable, this will return True (fail secure).
    """
    try:
        from app.core.token_revocation import is_token_revoked as _is_revoked
        return _is_revoked(jti)
    except Exception as e:
        logger.error(f"Failed to check token revocation: {str(e)}")
        # Fail secure: if we can't check, assume revoked
        return True


def create_refresh_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None,
    audience: str = "database-api"
) -> str:
    """
    Create a JWT refresh token (long-lived).
    """
    if expires_delta is None:
        expires_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        
    return create_access_token(
        data=data,
        expires_delta=expires_delta,
        token_type="refresh",
        audience=audience
    )


def verify_refresh_token(token: str, audience: str = "database-api") -> Dict[str, Any]:
    """
    Verify a refresh token.
    
    Args:
        token (str): The refresh token string
        audience (str): Expected audience
        
    Returns:
        Dict[str, Any]: The token payload if valid
        
    Raises:
        JWTError: If token is invalid/expired
        Exception: If revocation check fails or token is revoked
    """
    # 1. Decode & Verify Signature (and exp)
    payload = jwt.decode(
        token, 
        SECRET_KEY, 
        algorithms=[ALGORITHM], 
        audience=audience,
        options={"verify_aud": True}
    )
    
    # 2. Verify token type
    if payload.get("token_type") != "refresh":
        raise Exception("Invalid token type")
        
    # 3. Check Revocation
    jti = payload.get("jti")
    if jti and is_token_revoked(jti):
        raise Exception("Token has been revoked")
        
    return payload

