"""
Unit tests for app.apis.query_generation.services.strategies.exceptions module.

Tests strategy execution exception classes.
"""

import pytest
from app.apis.query_generation.services.strategies.exceptions import (
    StrategyExecutionError,
    SqlExecutionError
)


@pytest.mark.unit
class TestStrategyExceptions:
    """Unit tests for strategy execution exceptions."""
    
    def test_strategy_execution_error_creation(self):
        """Test creating StrategyExecutionError."""
        error = StrategyExecutionError("Strategy execution failed")
        
        assert str(error) == "Strategy execution failed"
        assert error.message == "Strategy execution failed"
        assert error.error_code == "STRATEGY_EXECUTION_ERROR"
        assert error.details == {}
    
    def test_strategy_execution_error_with_original_error(self):
        """Test creating StrategyExecutionError with original error."""
        original = ValueError("Original error")
        error = StrategyExecutionError(
            "Strategy execution failed",
            original_error=original
        )
        
        assert error.original_error == original
        assert "Original" in str(error)
    
    def test_strategy_execution_error_with_details(self):
        """Test creating StrategyExecutionError with details."""
        details = {"query": "SELECT *", "database": "postgresql"}
        error = StrategyExecutionError(
            "Strategy execution failed",
            details=details
        )
        
        assert error.details == details
    
    def test_strategy_execution_error_with_error_code(self):
        """Test creating StrategyExecutionError with custom error code."""
        error = StrategyExecutionError(
            "Strategy execution failed",
            error_code="CUSTOM_ERROR"
        )
        
        assert error.error_code == "CUSTOM_ERROR"
    
    def test_sql_execution_error(self):
        """Test creating SqlExecutionError."""
        error = SqlExecutionError("SQL execution failed")
        
        assert error.message == "SQL execution failed"
        assert isinstance(error, StrategyExecutionError)

