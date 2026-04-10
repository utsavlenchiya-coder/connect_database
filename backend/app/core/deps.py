"""
Auth Dependencies (Request Authentication)
"""
from fastapi import Depends, HTTPException, status, Header
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt, ExpiredSignatureError
from typing import List, Optional, Union
from pydantic import ValidationError
from datetime import datetime, timezone

from app.core import security
from app.core.settings import settings
from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.auth.schemas import AIKeyRequest
from app.core.logger import get_logger

logger = get_logger(__name__)

# This defines where the client should look for the token (Authorization: Bearer <token>)
# tokenUrl refers to the endpoint that issues tokens (relative path)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/token")

def get_current_connection(token: str = Depends(oauth2_scheme)) -> DatabaseConnectionRequest:
    """
    Dependency that:
    1. Extracts the Bearer token.
    2. Decodes the JWT.
    3. Validates JWT claims (jti, iat, nbf, aud, exp).
    4. Checks if token is revoked.
    5. Extracts the encrypted credential blob.
    6. Decrypts it.
    7. Reconstructs the DatabaseConnectionRequest object.
    
    This replaces the 'request: str = Form(...)' in the old endpoints.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # 1 & 2. Decode JWT
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM], options={"verify_aud": False})
        
        # 3. Validate required claims
        jti = payload.get("jti")
        iat = payload.get("iat")
        nbf = payload.get("nbf")
        aud = payload.get("aud")
        exp = payload.get("exp")
        
        # jti is optional for backward compatibility with old tokens
        # Once all old tokens expire, make this required
        if jti:
            # 4. Check if token is revoked (only if jti exists)
            if security.is_token_revoked(jti):
                logger.warning(f"Revoked token used: jti={jti}")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token has been revoked",
                    headers={"WWW-Authenticate": "Bearer"},
                )
        else:
            # Old token without jti - log for monitoring
            logger.info("Token without jti claim (old token format)")
        
        # 5. Validate audience (optional for backward compatibility)
        if aud and aud != "database-api":
            logger.warning(f"Invalid audience: expected 'database-api', got '{aud}'")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token audience",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # 6. Validate not-before claim (optional for backward compatibility)
        if nbf and datetime.now(timezone.utc).timestamp() < nbf:
            logger.warning(f"Token not yet valid: nbf={nbf}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token not yet valid",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # 7. Explicit expiration check (already done by jwt.decode, but explicit for clarity)
        if exp and datetime.now(timezone.utc).timestamp() > exp:
            logger.warning(f"Expired token: exp={exp}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # 8. Extract encrypted creds
        encrypted_creds = payload.get("creds")
        if encrypted_creds is None:
            raise credentials_exception
            
        # 9. Decrypt
        decrypted_json = security.decrypt_data(encrypted_creds)
        
        # 10. Reconstruct Object
        return DatabaseConnectionRequest.model_validate_json(decrypted_json)
        
    except ExpiredSignatureError:
        logger.warning("Expired token signature")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except JWTError as e:
        logger.warning(f"JWT decode error: {str(e)}")
        raise credentials_exception
    except ValidationError as e:
        logger.error(f"Token validation error: {str(e)}")
        raise credentials_exception
    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        # Catch-all for unexpected errors
        logger.exception(f"Unexpected error in get_current_connection: {str(e)}")
        raise credentials_exception



def get_ai_config(x_ai_token: Optional[str] = Header(None, alias="X-AI-Token")) -> Optional[AIKeyRequest]:
    """
    Dependency to extract and decrypt AI configuration from the X-AI-Token header.
    Returns None if no header is present.
    Raises HTTPException if a token is provided but is invalid (JWT, decryption, or validation error).
    """
    if not x_ai_token:
        # No token provided, that's fine (endpoint might have fallbacks)
        return None
        
    try:
        # 1. Decode JWT
        payload = jwt.decode(x_ai_token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM], options={"verify_aud": False})
        
        # 2. Validate required claims (optional for backward compatibility)
        jti = payload.get("jti")
        aud = payload.get("aud")
        
        # jti is optional for backward compatibility with old tokens
        if jti:
            # 3. Check if token is revoked (only if jti exists)
            if security.is_token_revoked(jti):
                logger.warning(f"Revoked AI token used: jti={jti}")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="AI token has been revoked",
                    headers={"WWW-Authenticate": "Bearer"},
                )
        else:
            # Old token without jti - log for monitoring
            logger.info("AI token without jti claim (old token format)")
        
        # 4. Validate audience (optional for backward compatibility)
        if aud and aud != "ai-api":
            logger.warning(f"Invalid AI token audience: expected 'ai-api', got '{aud}'")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid AI token audience",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # 5. Extract encrypted creds
        encrypted_creds = payload.get("ai_creds")
        if not encrypted_creds:
            logger.warning("AI Token provided but 'ai_creds' field missing in payload")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid AI token: missing credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
            
        # 6. Decrypt
        try:
            decrypted_json = security.decrypt_data(encrypted_creds)
        except Exception as e:
            logger.error(f"Failed to decrypt AI credentials: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid AI token: decryption failed",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # 7. Reconstruct Object
        try:
            return AIKeyRequest.model_validate_json(decrypted_json)
        except ValidationError as e:
            logger.error(f"AI Config Validation Failed: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid AI token configuration: {str(e)}",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
    except ExpiredSignatureError:
        logger.warning("Expired AI token signature")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="AI token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except JWTError as e:
        logger.warning(f"AI Token JWT Decode Failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid AI token: JWT decode failed",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except HTTPException:
        raise
    except Exception as e:
        # Catch-all for unexpected errors during extraction
        logger.exception(f"Unexpected error in get_ai_config: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error processing AI token"
        )

