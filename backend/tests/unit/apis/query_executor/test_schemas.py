
"""
Unit tests for app.apis.query_executor.schemas module.

Tests QueryType, ExecutionStatus, QueryExecutionRequest, and QueryExecutionResponse.
"""

import pytest
from pydantic import ValidationError
from app.apis.query_executor.schemas import (
    QueryType,
    ExecutionStatus,
    QueryExecutionRequest,
    QueryExecutionResponse
)


@pytest.mark.unit
class TestQueryType:
    """Unit tests for QueryType enum."""
    
    def test_query_type_values(self):
        """Test all QueryType enum values."""
        assert QueryType.SELECT == "SELECT"
        assert QueryType.INSERT == "INSERT"
        assert QueryType.UPDATE == "UPDATE"
        assert QueryType.DELETE == "DELETE"
        assert QueryType.CREATE == "CREATE"
        assert QueryType.DROP == "DROP"
        assert QueryType.ALTER == "ALTER"
        assert QueryType.TRUNCATE == "TRUNCATE"
        assert QueryType.UNKNOWN == "UNKNOWN"
    
    def test_query_type_iteration(self):
        """Test iterating over QueryType values."""
        types = list(QueryType)
        assert len(types) == 9
        assert QueryType.SELECT in types
        assert QueryType.DELETE in types


@pytest.mark.unit
class TestExecutionStatus:
    """Unit tests for ExecutionStatus enum."""
    
    def test_execution_status_values(self):
        """Test all ExecutionStatus enum values."""
        assert ExecutionStatus.SUCCESS == "success"
        assert ExecutionStatus.FAILED == "failed"
        assert ExecutionStatus.PENDING == "pending"
        assert ExecutionStatus.CANCELLED == "cancelled"
    
    def test_execution_status_iteration(self):
        """Test iterating over ExecutionStatus values."""
        statuses = list(ExecutionStatus)
        assert len(statuses) == 4
        assert ExecutionStatus.SUCCESS in statuses
        assert ExecutionStatus.FAILED in statuses


@pytest.mark.unit
class TestQueryExecutionRequest:
    """Unit tests for QueryExecutionRequest schema."""
    
    def test_query_execution_request_initialization(self):
        """Test QueryExecutionRequest initialization."""
        request = QueryExecutionRequest(
            sql_query="SELECT * FROM users",
            limit=50
        )
        
        assert request.sql_query == "SELECT * FROM users"
        assert request.limit == 50
    
    def test_query_execution_request_default_limit(self):
        """Test QueryExecutionRequest default limit."""
        request = QueryExecutionRequest(
            sql_query="SELECT * FROM users"
        )
        
        assert request.limit == 100  # Default value
    
    def test_query_execution_request_limit_validation_min(self):
        """Test limit validation minimum value."""
        with pytest.raises(ValidationError):
            QueryExecutionRequest(
                sql_query="SELECT * FROM users",
                limit=0  # Below minimum
            )
    
    def test_query_execution_request_limit_validation_max(self):
        """Test limit validation maximum value."""
        with pytest.raises(ValidationError):
            QueryExecutionRequest(
                sql_query="SELECT * FROM users",
                limit=1001  # Above maximum
            )
    
    def test_query_execution_request_required_fields(self):
        """Test that sql_query is required."""
        with pytest.raises(ValidationError):
            QueryExecutionRequest()


@pytest.mark.unit
class TestQueryExecutionResponse:
    """Unit tests for QueryExecutionResponse schema."""
    
    def test_query_execution_response_initialization(self):
        """Test QueryExecutionResponse initialization."""
        response = QueryExecutionResponse(
            success=True,
            query_type="SELECT",
            results=[{"id": 1, "name": "John"}],
            columns=["id", "name"],
            row_count=1,
            total_count=1
        )
        
        assert response.success is True
        assert response.query_type == "SELECT"
        assert len(response.results) == 1
        assert response.columns == ["id", "name"]
        assert response.row_count == 1
        assert response.total_count == 1
    
    def test_query_execution_response_defaults(self):
        """Test QueryExecutionResponse default values."""
        response = QueryExecutionResponse(
            success=True,
            query_type="SELECT",
            row_count=0,
            total_count=0
        )
        
        assert response.results == []
        assert response.columns == []
        assert response.truncated is False
        assert response.message is None
        assert response.execution_time_ms is None
    
    def test_query_execution_response_with_execution_time(self):
        """Test QueryExecutionResponse with execution time."""
        response = QueryExecutionResponse(
            success=True,
            query_type="SELECT",
            row_count=10,
            total_count=10,
            execution_time_ms=45.5
        )
        
        assert response.execution_time_ms == 45.5
    
    def test_query_execution_response_with_message(self):
        """Test QueryExecutionResponse with message."""
        response = QueryExecutionResponse(
            success=True,
            query_type="SELECT",
            row_count=0,
            total_count=0,
            message="Query executed successfully"
        )
        
        assert response.message == "Query executed successfully"
    
    def test_query_execution_response_truncated(self):
        """Test QueryExecutionResponse with truncated results."""
        response = QueryExecutionResponse(
            success=True,
            query_type="SELECT",
            row_count=100,
            total_count=500,
            truncated=True
        )
        
        assert response.truncated is True
        assert response.row_count < response.total_count
