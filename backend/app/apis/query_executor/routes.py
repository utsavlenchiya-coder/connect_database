"""
Query Executor Routes

This module defines all query execution-related API endpoints including:
- SQL query execution
- Query result retrieval
- Query validation and safety checks

Router: /api/v1/query-executor
"""

import logging
import re

from app.apis.connection import schemas as conn_schemas
from app.apis.query_executor import utils as qe_utils
from app.apis.query_executor.services.query_service import query_executor
from app.core.constants import (
    DEFAULT_QUERY_EXECUTION_LIMIT,
    MAX_QUERY_EXECUTION_LIMIT,
    MIN_QUERY_EXECUTION_LIMIT,
    DEFAULT_PAGE_NUMBER,
    REGEX_OFFSET_PATTERN,
    WARNING_QUERY_EXECUTION_WARNINGS,
    WARNING_DELETE_PREVIEW,
    ERROR_QUERY_EXECUTION_ERROR_GENERIC
)
from app.core.deps import get_current_connection
from app.core.response_helpers import get_request_id
from app.core.schemas import APIResponse
from app.database import get_db
from fastapi import APIRouter, Depends, HTTPException, status, Query as QueryParam, Request
from sqlalchemy.orm import Session

# Rate Limiting
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/execute", response_model=APIResponse)
@limiter.limit("30/minute")  # Allow frequent query execution
async def execute_query(
    request: Request,
    conn_request: conn_schemas.DatabaseConnectionRequest = Depends(get_current_connection),
    sql_query: str = QueryParam(..., description="SQL query to execute"),
    limit: int = QueryParam(DEFAULT_QUERY_EXECUTION_LIMIT, ge=MIN_QUERY_EXECUTION_LIMIT,
                            le=MAX_QUERY_EXECUTION_LIMIT, description="Maximum number of rows to return"),
    bypass_safety_checks: bool = QueryParam(False, description="Bypass safety checks for manual execution"),
    dry_run: bool = QueryParam(False, description="Execute in sandbox mode without committing changes"),
    db: Session = Depends(get_db)
):
    """
    Execute a SQL query on the specified database.
    
    **No authentication required.**
    
    **Safety Restrictions:**
    - DELETE queries: Display-only mode (not executed)
    - UPDATE queries: Display-only mode (not executed)
    - INSERT queries: Only allowed for PostgreSQL
    - SELECT queries: Allowed for all databases
    
    **Parameters:**
    - **sql_query**: SQL query to execute
    - **limit**: Maximum rows to return (default: 100, max: 1000)
    
    **Returns:**
    - Query results
    - Column names
    - Row count
    - Execution time
    """
    try:
        logger.info(f"Executing query on {conn_request.database_type}")
        logger.debug(f"Query: {sql_query[:100]}...")

        # Check if this is a delete query for Elasticsearch
        is_delete_query, warnings = (False, [])
        if conn_request.database_type == "elasticsearch":
            is_delete_query, warnings = qe_utils.detect_elasticsearch_delete_preview(sql_query)

        # Execute query (now async - runs in thread pool to prevent blocking)
        rows, columns, total_count = await query_executor.execute_query(
            request=conn_request,
            sql_query=sql_query,
            limit=limit,
            bypass_safety_checks=bypass_safety_checks,
            dry_run=dry_run
        )

        # Format results
        formatted_results = qe_utils.format_query_results(rows, columns)

        # Check if results contain warnings (for Neo4j operations)
        has_warning = any(
            isinstance(row, dict) and row.get('status') == 'warning'
            for row in rows
        )

        # Extract graph_data from rows if present (for Neo4j queries)
        graph_data = None
        if rows:
            # Check if rows have _graph_data attribute (could be a RowsWithGraphData instance)
            if hasattr(rows, '_graph_data'):
                graph_data = getattr(rows, '_graph_data', None)
            elif hasattr(rows, '__dict__') and '_graph_data' in rows.__dict__:
                graph_data = rows.__dict__.get('_graph_data')

        # Calculate pagination metadata
        # Extract page number from OFFSET in query if present
        page = DEFAULT_PAGE_NUMBER
        offset_match = re.search(REGEX_OFFSET_PATTERN, sql_query, re.IGNORECASE)
        if offset_match:
            offset = int(offset_match.group(1))
            page = (offset // limit) + 1

        total_pages = (total_count + limit - 1) // limit if total_count > 0 else 1
        has_next = page < total_pages
        has_previous = page > 1

        # Build response data
        response_data = {
            "results": formatted_results,
            "columns": columns,
            "row_count": len(rows),
            "total_count": total_count,
            "limit": limit,
            "page": page,
            "total_pages": total_pages,
            "has_next": has_next,
            "has_previous": has_previous,
            "truncated": total_count > limit,
            "dry_run": dry_run,
            "sandbox_mode": dry_run
        }

        # Add graph_data to response if present (for Neo4j)
        if graph_data:
            response_data["graph_data"] = graph_data

        # Add warnings if delete query
        if warnings:
            response_data["warnings"] = warnings

        # Custom message based on query type and warnings
        if has_warning:
            # Extract warning message from results
            warning_row = next(
                (row for row in rows if isinstance(row, dict) and row.get('status') == 'warning'),
                None
            )
            if warning_row and 'message' in warning_row:
                message = warning_row['message']
            else:
                message = WARNING_QUERY_EXECUTION_WARNINGS
        elif is_delete_query:
            message = WARNING_DELETE_PREVIEW.format(count=len(rows))
        elif dry_run:
            message = "Sandbox preview completed successfully. No changes were committed."
        else:
            message = f"Query executed successfully. Retrieved {len(rows)} rows."

        return APIResponse(
            success=True,
            message=message,
            data=response_data,
            request_id=get_request_id(request)
        )
    except Exception as e:
        logger.error(ERROR_QUERY_EXECUTION_ERROR_GENERIC.format(error=str(e)))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


__all__ = ['router']
