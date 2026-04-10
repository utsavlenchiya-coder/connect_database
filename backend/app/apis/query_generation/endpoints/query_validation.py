"""
Query Validation Endpoints

This module handles endpoints for validating and explaining SQL queries.
Router: /api/v1/query-generation
"""

from app.apis.query_generation import schemas
from app.apis.query_generation.services.orchestrator import query_orchestration_service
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


@router.post("/validate-sql", response_model=APIResponse)
@limiter.limit("20/minute")  # Allow frequent validation requests
async def validate_sql_query(
        request: Request,
        validation_request: schemas.QueryValidationRequest,
        db: Session = Depends(get_db)
):
    """Validate a SQL query.
    
    Validates a SQL query for syntax, security, schema compliance, and
    performance issues. Uses NLP-based validation for advanced checks.
    
    Args:
        request: Query validation request containing SQL query, database type,
            schema, and provider information.
        db: Database session for logging query history.
    
    Returns:
        DetailedResponse containing:
            - success: Whether validation request was successful
            - message: Human-readable validation message
            - data: Validation result with:
                - valid: Whether query is valid
                - issues: List of validation issues found
                - suggestions: List of improvement suggestions
                - confidence: Confidence score (0.0-1.0)
                - tokens_used: Number of tokens consumed
                - estimated_cost: Estimated API cost
    
    Raises:
        HTTPException: If validation fails with 500 status code.
    """
    result = await query_orchestration_service.validate_query(validation_request, db)
    # Convert DetailedResponse to APIResponse
    return APIResponse(
        success=result.success,
        message=result.message,
        data=result.data,
        error_code=result.error_code,
        request_id=get_request_id(request)
    )


@router.post("/explain-sql", response_model=APIResponse)
@limiter.limit("10/minute")  # Prevent AI API abuse
async def explain_sql_query(
        request: Request,
        explanation_request: schemas.QueryExplanationRequest,
        db: Session = Depends(get_db)
):
    """Get a natural language explanation of a SQL query.
    
    Generates a human-readable explanation of what a SQL query does,
    including query components breakdown and complexity analysis.
    
    Args:
        request: Query explanation request containing SQL query, database type,
            schema, and provider information.
        db: Database session for logging query history.
    
    Returns:
        DetailedResponse containing:
            - success: Whether explanation was successful
            - message: Human-readable success message
            - data: Explanation result with:
                - explanation: Human-readable explanation text
                - query_components: Breakdown of query components
                - complexity_score: Query complexity score (0.0-1.0)
                - tokens_used: Number of tokens consumed
                - estimated_cost: Estimated API cost
    
    Raises:
        HTTPException: If explanation fails with 500 status code.
    """
    result = await query_orchestration_service.explain_query(explanation_request, db)
    # Convert DetailedResponse to APIResponse
    return APIResponse(
        success=result.success,
        message=result.message,
        data=result.data,
        error_code=result.error_code,
        request_id=get_request_id(request)
    )
