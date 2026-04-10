"""
Query Execution Endpoints

This module handles endpoints for manually executing queries (INSERT, UPDATE).
Router: /api/v1/query-generation
"""

from app.apis.query_generation import schemas
from app.apis.query_generation.services.orchestrator import query_orchestration_service
from app.apis.connection.schemas import DatabaseConnectionRequest
from app.core.deps import get_current_connection
from app.core.response_helpers import get_request_id
from app.core.schemas import APIResponse
from app.database import get_db
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

# Rate Limiting
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

router = APIRouter()


@router.post("/execute-insert", response_model=APIResponse)
@limiter.limit("30/minute")  # Allow frequent database writes
async def execute_insert_query(
        request: Request,
        exec_request: schemas.ManualExecuteQueryRequest,
        conn_request: DatabaseConnectionRequest = Depends(get_current_connection),
        db: Session = Depends(get_db)
):
    """Manual execution endpoint for INSERT queries.
    
    This endpoint executes INSERT queries that were previously blocked for safety.
    Supports both PostgreSQL and Elasticsearch databases.
    
    Authentication:
    - Connection details: Provided via JWT token in Authorization header
    - SQL query: Provided in request body for security and to avoid URL length limits
    
    Safety Restrictions:
    - Only INSERT queries are allowed
    - Works with PostgreSQL and Elasticsearch databases
    - All other query types will be rejected
    
    Args:
        request: Manual execute request containing sql_query in body.
        conn_request: Connection details from JWT token.
        http_request: FastAPI request object.
        db: Database session for logging.
    
    Returns:
        APIResponse containing:
            - execution_result: Success/failure status and details
            - rows_affected: Number of rows inserted
            - generated_query: The executed query
    """
    result = await query_orchestration_service.execute_insert(
        conn_request, 
        exec_request.sql_query,  # Get SQL query from request body
        db
    )
    # Convert DetailedResponse to APIResponse
    return APIResponse(
        success=result.success,
        message=result.message,
        data=result.data,
        error_code=result.error_code,
        request_id=get_request_id(request)
    )


@router.post("/execute-update", response_model=APIResponse)
@limiter.limit("30/minute")  # Allow frequent database writes
async def execute_update_query(
        request: Request,
        exec_request: schemas.ManualExecuteQueryRequest,
        conn_request: DatabaseConnectionRequest = Depends(get_current_connection),
        db: Session = Depends(get_db)
):
    """Manual execution endpoint for UPDATE queries.
    
    This endpoint executes UPDATE queries that were previously blocked for safety.
    Only UPDATE queries for PostgreSQL databases are allowed.
    
    Authentication:
    - Connection details: Provided via JWT token in Authorization header
    - SQL query: Provided in request body for security and to avoid URL length limits
    
    Safety Restrictions:
    - Only UPDATE queries are allowed
    - Only works with PostgreSQL databases
    - All other query types will be rejected
    
    Args:
        request: Manual execute request containing sql_query in body.
        conn_request: Connection details from JWT token.
        http_request: FastAPI request object.
        db: Database session for logging.
    
    Returns:
        APIResponse containing:
            - execution_result: Success/failure status and details
            - rows_affected: Number of rows updated
            - generated_query: The executed query
    """
    result = await query_orchestration_service.execute_update(
        conn_request, 
        exec_request.sql_query,  # Get SQL query from request body
        db
    )
    # Convert DetailedResponse to APIResponse
    return APIResponse(
        success=result.success,
        message=result.message,
        data=result.data,
        error_code=result.error_code,
        request_id=get_request_id(request)
    )
