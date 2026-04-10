"""
Unit tests for app.apis.connection.services.sqlite.async_wrapper module.

Tests AsyncSQLiteOperations functionality.
"""

import pytest
from unittest.mock import Mock
from app.apis.connection.services.sqlite.async_wrapper import AsyncSQLiteOperations
from app.apis.connection.services.sqlite.operations import SQLiteOperationsService


@pytest.mark.unit
class TestAsyncSQLiteOperations:
    """Unit tests for AsyncSQLiteOperations."""
    
    def test_async_sqlite_operations_initialization(self):
        """Test AsyncSQLiteOperations initialization."""
        operations_service = Mock(spec=SQLiteOperationsService)
        async_ops = AsyncSQLiteOperations(operations_service)
        
        assert async_ops.operations == operations_service
        assert async_ops.logger is not None
    
    @pytest.mark.asyncio
    async def test_validate_database_file_async(self):
        """Test async database file validation."""
        operations_service = Mock(spec=SQLiteOperationsService)
        operations_service.validate_database_file = Mock(return_value={"valid": True})
        
        async_ops = AsyncSQLiteOperations(operations_service)
        
        result = await async_ops.validate_database_file("/path/to/db.sqlite")
        
        assert result is not None
        assert result.get("valid") is True
        operations_service.validate_database_file.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_execute_select_query_async(self):
        """Test async SELECT query execution."""
        operations_service = Mock(spec=SQLiteOperationsService)
        operations_service.execute_select_query = Mock(
            return_value=([{"id": 1, "name": "Test"}], 0.1)
        )
        
        async_ops = AsyncSQLiteOperations(operations_service)
        
        rows, exec_time = await async_ops.execute_select_query(
            "/path/to/db.sqlite",
            "SELECT * FROM users"
        )
        
        assert rows is not None
        assert isinstance(rows, list)
        assert exec_time >= 0

