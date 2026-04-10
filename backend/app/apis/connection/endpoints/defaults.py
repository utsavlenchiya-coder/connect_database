"""
Configuration Endpoints

This module handles endpoints for retrieving default database connection parameters.
Router: /api/v1/connection
"""

import logging

from app.apis.connection.utils import get_default_connection_params_for_frontend
from app.core.constants import (
    SUCCESS_DEFAULT_CREDENTIALS_RETRIEVED,
    ERROR_NO_DEFAULT_CREDENTIALS,
    ERROR_RETRIEVING_DEFAULT_CREDENTIALS,
)
from app.core.response_helpers import get_request_id
from app.core.schemas import APIResponse
from fastapi import APIRouter, HTTPException, status, Request

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/defaults", response_model=APIResponse)
async def get_default_credentials(request: Request):
    """
    Get default database connection parameters for all supported database types.
    
    **No authentication required.**
    
    **Returns:**
    - Default connection parameters for PostgreSQL, MySQL, Elasticsearch, and Neo4j
    - Parameters are loaded from environment variables
    """
    try:
        # Get default connection parameters for all database types
        defaults = {
            "postgresql": get_default_connection_params_for_frontend("postgresql"),
            "mysql": get_default_connection_params_for_frontend("mysql"),
            "elasticsearch": get_default_connection_params_for_frontend("elasticsearch"),
            "neo4j": get_default_connection_params_for_frontend("neo4j"),
            "sqlite": get_default_connection_params_for_frontend("sqlite")
        }

        # Check if any credentials are configured
        has_credentials = any(
            any(params.values()) for params in defaults.values()
            if isinstance(params, dict)
        )

        message = SUCCESS_DEFAULT_CREDENTIALS_RETRIEVED if has_credentials else ERROR_NO_DEFAULT_CREDENTIALS

        return APIResponse(
            success=True,
            message=message,
            data={
                "defaults": defaults,
                "has_credentials": has_credentials,
                "database_type": "postgresql" if has_credentials else None
            },
            request_id=get_request_id(request)
        )
    except Exception as e:
        logger.error(ERROR_RETRIEVING_DEFAULT_CREDENTIALS.format(error=str(e)))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
