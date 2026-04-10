"""
Query Executor Schemas

Pydantic models for query execution requests and responses.
"""

from enum import Enum
from typing import Optional, List, Dict, Any

from pydantic import BaseModel, Field


class QueryType(str, Enum):
    """SQL query types."""
    SELECT = "SELECT"
    INSERT = "INSERT"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    CREATE = "CREATE"
    DROP = "DROP"
    ALTER = "ALTER"
    TRUNCATE = "TRUNCATE"
    UNKNOWN = "UNKNOWN"


class ExecutionStatus(str, Enum):
    """Query execution status."""
    SUCCESS = "success"
    FAILED = "failed"
    PENDING = "pending"
    CANCELLED = "cancelled"


class QueryExecutionRequest(BaseModel):
    """
    Request model for query execution.
    """
    sql_query: str = Field(..., description="SQL query to execute")
    limit: int = Field(100, ge=1, le=1000, description="Maximum rows to return")

    model_config = {
        "json_schema_extra": {
            "example": {
                "sql_query": "SELECT * FROM users LIMIT 10",
                "limit": 100
            }
        }
    }


class QueryExecutionResponse(BaseModel):
    """
    Response model for query execution results.
    """
    success: bool = Field(..., description="Whether execution succeeded")
    query_type: str = Field(..., description="Type of query executed")
    results: List[Dict[str, Any]] = Field(default_factory=list, description="Query results")
    columns: List[str] = Field(default_factory=list, description="Column names")
    row_count: int = Field(..., description="Number of rows returned")
    total_count: int = Field(..., description="Total rows available")
    execution_time_ms: Optional[float] = Field(None, description="Execution time in milliseconds")
    truncated: bool = Field(False, description="Whether results were truncated")
    message: Optional[str] = Field(None, description="Execution message")

    model_config = {
        "json_schema_extra": {
            "example": {
                "success": True,
                "query_type": "SELECT",
                "results": [{"id": 1, "name": "John"}],
                "columns": ["id", "name"],
                "row_count": 1,
                "total_count": 1,
                "execution_time_ms": 45.2,
                "truncated": False,
                "message": "Query executed successfully"
            }
        }
    }


__all__ = [
    'QueryType',
    'ExecutionStatus',
    'QueryExecutionRequest',
    'QueryExecutionResponse',
]
