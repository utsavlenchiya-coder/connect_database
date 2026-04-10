"""
Unit tests for app.apis.query_executor.services.executors.base module.

Tests BaseExecutor abstract class and ExecutorError.
"""

import pytest
from app.apis.query_executor.services.executors.base import (
    BaseExecutor,
    ExecutorError
)


@pytest.mark.unit
class TestBaseExecutor:
    """Unit tests for BaseExecutor."""
    
    def test_base_executor_is_abstract(self):
        """Test that BaseExecutor is an abstract class."""
        # Should not be able to instantiate directly
        with pytest.raises(TypeError):
            BaseExecutor()
    
    def test_base_executor_has_required_methods(self):
        """Test that BaseExecutor defines required abstract methods."""
        # Check for abstract method
        assert hasattr(BaseExecutor, 'execute')
        assert hasattr(BaseExecutor, 'validate_query_safety')
    
    def test_base_executor_initialization(self):
        """Test BaseExecutor initialization structure."""
        # Create a concrete implementation for testing
        class ConcreteExecutor(BaseExecutor):
            def execute(self, request, sql_query, limit=100, bypass_safety_checks=False):
                return ([], [], 0)
        
        executor = ConcreteExecutor()
        
        assert hasattr(executor, 'logger')
        assert executor is not None


@pytest.mark.unit
class TestExecutorError:
    """Unit tests for ExecutorError."""
    
    def test_executor_error_creation(self):
        """Test creating ExecutorError."""
        error = ExecutorError("Query execution failed")
        
        assert str(error) == "Query execution failed"
        assert error.extra_data == {}
    
    def test_executor_error_with_extra_data(self):
        """Test creating ExecutorError with extra data."""
        extra_data = {"query": "SELECT * FROM users", "database": "testdb"}
        error = ExecutorError("Query execution failed", extra_data=extra_data)
        
        assert error.extra_data == extra_data

