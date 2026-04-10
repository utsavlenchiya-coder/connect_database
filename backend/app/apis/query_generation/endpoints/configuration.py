"""
Configuration Endpoints

This module handles endpoints for model configuration validation.
Router: /api/v1/query-generation
"""

import logging

from app.apis.query_generation import schemas, utils as qg_utils
from app.core.constants import (
    ERROR_VALIDATION_FAILED,
    ERROR_MODEL_CONFIG_VALIDATION_ERROR,
)
from app.core.response_helpers import get_request_id
from app.core.schemas import APIResponse
from app.core import security
from app.core.settings import settings
from app.apis.auth.schemas import AIKeyRequest
from app.database import get_db
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from jose import jwt, JWTError

logger = logging.getLogger(__name__)

# Rate Limiting
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

router = APIRouter()


@router.post("/validate-model-config", response_model=APIResponse)
@limiter.limit("10/minute")  # Prevent configuration validation spam
async def validate_model_config(
        request: Request,
        validation_request: schemas.ModelConfigValidationRequest,
        db: Session = Depends(get_db)
):
    """Validate API key and model name without sending any prompts or consuming tokens.
    
    This endpoint validates user-provided API keys and model names by sending a POST
    request with an empty body {}. This method consumes 0 tokens because no actual
    completion is generated - the API returns an error before the model runs.
    
    How it works:
    - Sends POST request with empty JSON body {} to provider API
    - Interprets HTTP status codes:
      - 401 = Invalid API key
      - 400 = Valid API key, model exists (missing model field error)
      - 404 = Wrong endpoint or invalid model
      - 403 = Key exists but insufficient permissions
    
    Args:
        request: Model configuration validation request.
        db: Database session for logging.
    
    Returns:
        DetailedResponse containing:
            - success: Whether the validation request was successful
            - valid: Whether the API key and model are valid
            - message: Human-readable validation message
            - details: Additional validation details (status_code, reason, etc.)
    
    Raises:
        HTTPException: If validation fails with 500 status code.
    """
    try:
        logger.info(f"Validating model config for provider: {validation_request.provider}, model: {validation_request.model_name}")

        # Call validation function
        
        real_api_key = validation_request.api_key
        # Check if api_key is a token (starts with ey)
        if real_api_key and real_api_key.startswith("ey"):
            try:
                # 1. Decode JWT
                payload = jwt.decode(real_api_key, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
                
                # 2. Extract encrypted creds
                encrypted_creds = payload.get("ai_creds")
                
                if encrypted_creds:
                    # 3. Decrypt
                    decrypted_json = security.decrypt_data(encrypted_creds)
                    
                    # 4. Parse to get raw key
                    ai_config = AIKeyRequest.model_validate_json(decrypted_json)
                    real_api_key = ai_config.api_key
                    logger.info("Successfully decoded AI token for validation")
            except Exception as e:
                logger.warning(f"Failed to decode potential AI token for validation: {str(e)}")
                # Continue with original key (validation will likely fail)

        validation_result = await qg_utils.validate_model_config(
            provider=validation_request.provider,
            model_name=validation_request.model_name,
            api_key=real_api_key
        )

        return APIResponse(
            success=True,
            message=validation_result.get("message", "Validation completed"),
            data={
                "valid": validation_result.get("valid", False),
                "message": validation_result.get("message", ""),
                "details": validation_result.get("details", {})
            },
            request_id=get_request_id(request)
        )
    except Exception as e:
        logger.error(ERROR_MODEL_CONFIG_VALIDATION_ERROR.format(error=str(e)), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ERROR_VALIDATION_FAILED.format(error=str(e))
        )
