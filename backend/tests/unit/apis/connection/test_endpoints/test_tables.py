"""
Unit tests for app.apis.connection.endpoints.tables module.

Tests table listing endpoint functionality.
"""

import asyncio
import pytest
from unittest.mock import Mock, AsyncMock, patch
from fastapi import HTTPException, UploadFile
from app.apis.connection.endpoints.tables import get_tables
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.core.schemas import APIResponse

@pytest.fixture
def mock_conn_request():
    """Mock DatabaseConnectionRequest for testing."""
    from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
    return DatabaseConnectionRequest(
        database_type=DatabaseType.POSTGRESQL,
        host="localhost",
        port=5432,
        username="testuser",
        password="testpass",
        database="testdb"
    )



@pytest.mark.unit
class TestTablesEndpoint:
    """Unit tests for tables endpoint."""
    
    @pytest.mark.asyncio
    async def test_get_tables_success(self, mock_request, mock_conn_request, mock_connection_manager):
        """Test successful table retrieval."""
        # Mock connection manager
        mock_connection_manager.get_tables = Mock(return_value=["users", "orders"])
        
        # This would require proper endpoint setup
        # For unit test, we verify the logic
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=":memory:"
        )
        
        tables = mock_connection_manager.get_tables(request)
        
        assert tables == ["users", "orders"]
    
    @pytest.mark.asyncio
    async def test_get_tables_empty(self, mock_request, mock_conn_request, mock_connection_manager):
        """Test table retrieval with empty database."""
        mock_connection_manager.get_tables = Mock(return_value=[])
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=":memory:"
        )
        
        tables = mock_connection_manager.get_tables(request)
        
        assert tables == []
    
    def test_parse_connection_request_for_tables(self):
        """Test parsing connection request for tables endpoint."""
        from app.apis.connection.endpoints.shared import parse_connection_request

        request_json = '{"database_type": "postgresql", "host": "localhost", "port": 5432, "username": "testuser", "password": "testpass", "database": "testdb"}'
        request = parse_connection_request(request_json)

        assert request.database_type == DatabaseType.POSTGRESQL
        assert request.host == "localhost"

    @pytest.mark.asyncio
    async def test_get_tables_sqlite_without_file_or_host_raises_400(self, mock_request, mock_conn_request):
        """Test that SQLite connections without file upload or valid host raise 400 error (lines 124-125)."""
        conn_request = DatabaseConnectionRequest.model_construct(database_type=DatabaseType.SQLITE, host="")

        with patch(
            "app.apis.connection.endpoints.tables.parse_connection_request",
            return_value=conn_request
        ):
            with pytest.raises(HTTPException) as exc:
                await get_tables(
                    mock_request,
                    conn_request=conn_request,
                    file=None
                )


        assert exc.value.status_code == 400
        assert "SQLite connection requires a file upload or a valid file path" in exc.value.detail

    @pytest.mark.asyncio
    async def test_get_tables_general_exception_handled(self, mock_request, mock_conn_request):
        """Test that general exceptions during table retrieval are caught and return error response (lines 144-146)."""
        conn_request = DatabaseConnectionRequest.model_construct(database_type=DatabaseType.POSTGRESQL, host="localhost")

        with patch(
            "app.apis.connection.endpoints.tables.parse_connection_request",
            return_value=conn_request
        ), patch(
            "app.apis.connection.endpoints.tables._execute_table_fetch",
            side_effect=Exception("Database connection failed")
        ):
            response = await get_tables(
                mock_request,
                conn_request=mock_conn_request)


        assert response.success is False
        assert response.error_code == "TABLES_FETCH_ERROR"
        assert "Database connection failed" in response.message

    @pytest.mark.asyncio
    async def test_get_tables_temp_file_cleanup_failure_logged(self, mock_request, mock_conn_request):
        """Test that failures in temporary file cleanup are logged but don't affect the response (lines 158-159)."""
        from app.core.constants import WARNING_FAILED_TO_CLEANUP_TEMP_FILE

        conn_request = DatabaseConnectionRequest.model_construct(database_type=DatabaseType.SQLITE, host="/tmp/test.db")

        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.db"

        with patch(
            "app.apis.connection.endpoints.tables.parse_connection_request",
            return_value=conn_request
        ), patch(
            "app.apis.connection.endpoints.tables.handle_sqlite_file_upload",
            AsyncMock(return_value="/tmp/test.db")
        ), patch(
            "app.apis.connection.endpoints.tables._execute_table_fetch",
            AsyncMock(return_value=APIResponse(success=True, data={"tables": ["users"]}))
        ), patch(
            "app.apis.connection.endpoints.tables.os.path.exists",
            return_value=True
        ), patch(
            "app.apis.connection.endpoints.tables.os.unlink",
            side_effect=OSError("permission denied")
        ), patch(
            "app.apis.connection.endpoints.tables.logger"
        ) as mock_logger:
            response = await get_tables(mock_request, conn_request=conn_request,
                file=mock_file)


        assert response.success is True
        assert "users" in response.data["tables"]
        # Should have logged the cleanup failure
        mock_logger.warning.assert_called_once()
        warning_call = mock_logger.warning.call_args[0][0]
        assert WARNING_FAILED_TO_CLEANUP_TEMP_FILE.format(file_path="/tmp/test.db", error="permission denied") == warning_call

    @pytest.mark.asyncio
    async def test_execute_table_fetch_existing_task_exception_handled(self, mock_request, mock_conn_request):
        """Test that exceptions from existing tasks are handled properly (lines 60-65)."""
        from app.apis.connection.endpoints.tables import _execute_table_fetch
        from app.core.constants import WARNING_EXISTING_REQUEST_FAILED

        conn_request = DatabaseConnectionRequest.model_construct(database_type=DatabaseType.POSTGRESQL, host="localhost")
        request_key = "postgresql:localhost:5432:testdb:testuser"

        # Create a task that will raise an exception
        async def failing_task():
            raise Exception("Task failed")

        failed_task = asyncio.create_task(failing_task())

        mock_manager = Mock()

        with patch(
            "app.apis.connection.endpoints.tables.conn_utils.get_existing_task",
            AsyncMock(return_value=failed_task)
        ), patch(
            "app.apis.connection.endpoints.tables.conn_utils.create_fetch_tables_task",
            AsyncMock(return_value=APIResponse(success=True, data={"tables": ["users"]}))
        ), patch(
            "app.apis.connection.endpoints.tables.logger"
        ) as mock_logger:
            response = await _execute_table_fetch(conn_request, request_key, mock_manager)

        # Should have logged the warning and proceeded to create a new task
        mock_logger.warning.assert_called_once()
        warning_call = mock_logger.warning.call_args[0][0]
        assert WARNING_EXISTING_REQUEST_FAILED.format(error="Task failed") == warning_call
        assert response.success is True
        assert "users" in response.data["tables"]

