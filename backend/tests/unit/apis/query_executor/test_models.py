"""
Unit tests for app.apis.query_executor.models module.

Tests ExecutorQueryHistory model.
"""

import pytest
from app.apis.query_executor.models import ExecutorQueryHistory


@pytest.mark.unit
class TestExecutorQueryHistory:
    """Unit tests for ExecutorQueryHistory model."""
    
    def test_executor_query_history_initialization(self):
        """Test ExecutorQueryHistory initialization."""
        query = ExecutorQueryHistory(
            database_type="sqlite",
            query_text="SELECT * FROM users",
            query_type="SELECT",
            row_count=10,
            execution_time_ms=25,
            success=True
        )
        
        assert query.database_type == "sqlite"
        assert query.query_text == "SELECT * FROM users"
        assert query.query_type == "SELECT"
        assert query.row_count == 10
        assert query.execution_time_ms == 25
        assert query.success is True
    
    def test_executor_query_history_with_error(self):
        """Test ExecutorQueryHistory with error information."""
        query = ExecutorQueryHistory(
            database_type="sqlite",
            query_text="SELECT * FROM invalid_table",
            query_type="SELECT",
            success=False,
            error_message="Table does not exist"
        )
        
        assert query.success is False
        assert query.error_message == "Table does not exist"
    
    def test_executor_query_history_optional_fields(self):
        """Test ExecutorQueryHistory with optional fields."""
        query = ExecutorQueryHistory(
            database_type="postgresql",
            query_text="SELECT * FROM users",
            query_type="SELECT",
            connection_id=123,
            session_id="session-456",
            success=True
        )
        
        assert query.connection_id == 123
        assert query.session_id == "session-456"
    
    def test_to_dict(self):
        """Test to_dict method."""
        query = ExecutorQueryHistory(
            database_type="sqlite",
            query_text="SELECT * FROM users",
            query_type="SELECT",
            row_count=10,
            execution_time_ms=25,
            success=True
        )
        
        result = query.to_dict()
        
        assert isinstance(result, dict)
        assert result["database_type"] == "sqlite"
        assert result["query_type"] == "SELECT"
        assert result["row_count"] == 10
        assert result["execution_time_ms"] == 25
        assert result["success"] is True
        assert len(result["query_text"]) <= 203  # Max 200 + "..."
    
    def test_to_dict_truncates_long_query(self):
        """Test that to_dict truncates long query text."""
        long_query = "SELECT * FROM " + "a" * 300
        query = ExecutorQueryHistory(
            database_type="sqlite",
            query_text=long_query,
            query_type="SELECT",
            success=True
        )
        
        result = query.to_dict()
        
        assert result["query_text"].endswith("...")
        assert len(result["query_text"]) <= 203
    
    def test_repr(self):
        """Test string representation."""
        query = ExecutorQueryHistory(
            database_type="sqlite",
            query_text="SELECT * FROM users",
            query_type="SELECT",
            success=True
        )
        
        repr_str = repr(query)
        
        assert "ExecutorQueryHistory" in repr_str
        assert "SELECT" in repr_str
        assert "True" in repr_str or "success=True" in repr_str
