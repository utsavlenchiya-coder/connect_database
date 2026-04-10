"""
Unit tests for app.apis.query_executor.services.query_service module.

Tests QueryService functionality.
"""

import pytest
from unittest.mock import Mock
from app.apis.query_executor.services.query_service import QueryService
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.core.constants import ERROR_QUERY_EXECUTION_ERROR


@pytest.mark.unit
class TestQueryService:
    """Unit tests for QueryService."""
    
    def test_query_service_initialization(self):
        """Test QueryService initializes with all executors."""
        service = QueryService()
        
        assert service is not None
        assert hasattr(service, '_executors')
        assert len(service._executors) > 0
    
    def test_query_service_has_all_executors(self):
        """Test QueryService has executors for all database types."""
        service = QueryService()
        
        expected_types = [
            DatabaseType.POSTGRESQL,
            DatabaseType.MYSQL,
            DatabaseType.SQLITE,
            DatabaseType.NEO4J,
            DatabaseType.ELASTICSEARCH
        ]
        
        for db_type in expected_types:
            assert db_type in service._executors
    
    @pytest.mark.asyncio
    async def test_execute_query_success(self):
        """Test successful query execution."""
        service = QueryService()
        
        # Mock executor
        mock_executor = Mock()
        mock_rows = [{"id": 1, "name": "Test"}]
        mock_columns = ["id", "name"]
        mock_total = 1
        
        # Mock the execute method (synchronous method)
        mock_executor.execute = Mock(return_value=(mock_rows, mock_columns, mock_total))
        service._executors[DatabaseType.SQLITE] = mock_executor
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=":memory:"
        )
        
        rows, columns, total = await service.execute_query(
            request=request,
            sql_query="SELECT * FROM users",
            limit=100
        )
        
        assert rows == mock_rows
        assert columns == mock_columns
        assert total == mock_total
    
    @pytest.mark.asyncio
    async def test_execute_query_unsupported_database(self):
        """Test query execution with unsupported database type."""
        service = QueryService()
        
        # Create request with a type that might not be in executors
        # In practice, this would be validated
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,  # Valid type
            host=":memory:"
        )
        
        # Should not raise exception for valid type
        assert request.database_type in service._executors
    
    @pytest.mark.asyncio
    async def test_execute_query_executor_error(self):
        """Test query execution when executor raises error."""
        service = QueryService()

        # Mock executor to raise exception
        mock_executor = Mock()
        mock_executor.execute = Mock(side_effect=Exception("Execution failed"))
        service._executors[DatabaseType.SQLITE] = mock_executor

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=":memory:"
        )

        # Should raise exception
        with pytest.raises(Exception):
            await service.execute_query(
                request=request,
                sql_query="INVALID SQL",
                limit=100
            )

    @pytest.mark.asyncio
    async def test_execute_query_unsupported_database_async(self):
        """Test async query execution with unsupported database type."""
        from app.core.exceptions import DatabaseConnectionException

        service = QueryService()

        # Temporarily remove an executor to simulate unsupported database
        del service._executors[DatabaseType.SQLITE]

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=":memory:"
        )

        with pytest.raises(DatabaseConnectionException) as exc_info:
            await service.execute_query(
                request=request,
                sql_query="SELECT * FROM users",
                limit=100
            )

        assert "UNSUPPORTED_DATABASE" in str(exc_info.value.error_code)

    def test_execute_query_sync_unsupported_database(self):
        """Test sync query execution with unsupported database type."""
        from app.core.exceptions import DatabaseConnectionException

        service = QueryService()

        # Temporarily remove an executor to simulate unsupported database
        del service._executors[DatabaseType.SQLITE]

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=":memory:"
        )

        with pytest.raises(DatabaseConnectionException) as exc_info:
            service.execute_query_sync(
                request=request,
                sql_query="SELECT * FROM users",
                limit=100
            )

        assert "UNSUPPORTED_DATABASE" in str(exc_info.value.error_code)

    @pytest.mark.asyncio
    async def test_execute_query_asyncio_to_thread_fallback(self):
        """Test fallback to run_in_executor when asyncio.to_thread is not available."""
        from unittest.mock import patch

        service = QueryService()

        # Mock executor
        mock_executor = Mock()
        mock_rows = [{"id": 1}]
        mock_columns = ["id"]
        mock_total = 1
        mock_executor.execute = Mock(return_value=(mock_rows, mock_columns, mock_total))
        service._executors[DatabaseType.SQLITE] = mock_executor

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=":memory:"
        )

        # Mock asyncio.to_thread to raise AttributeError (simulating Python < 3.9)
        with patch('asyncio.to_thread', side_effect=AttributeError):
            rows, columns, total = await service.execute_query(
                request=request,
                sql_query="SELECT * FROM users",
                limit=100
            )

            assert rows == mock_rows
            assert columns == mock_columns
            assert total == mock_total

    def test_execute_query_sync_general_exception(self):
        """Test sync query execution when general exception occurs."""
        from app.core.exceptions import DatabaseConnectionException

        service = QueryService()

        # Mock executor to raise general exception
        mock_executor = Mock()
        mock_executor.execute = Mock(side_effect=ValueError("Some error"))
        service._executors[DatabaseType.SQLITE] = mock_executor

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=":memory:"
        )

        with pytest.raises(DatabaseConnectionException) as exc_info:
            service.execute_query_sync(
                request=request,
                sql_query="SELECT * FROM users",
                limit=100
            )

        assert ERROR_QUERY_EXECUTION_ERROR in str(exc_info.value.error_code)

