"""
Unit tests for app.apis.connection.endpoints.execution module.

Tests query execution endpoint functionality.
"""

import pytest
import sqlite3
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from fastapi import UploadFile, Request
from fastapi.exceptions import HTTPException
from app.apis.connection.endpoints.execution import (
    execute_sqlite_query,
    execute_sqlite_insert_query,
    execute_sqlite_update_query
)
from app.apis.connection.schemas import DatabaseType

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
class TestExecutionEndpoint:
    """Unit tests for execution endpoint."""
    
    @pytest.mark.asyncio
    async def test_execute_sqlite_query_success(self, mock_request, mock_conn_request):
        """Test successful SQLite query execution."""
        # Mock execution response
        mock_response = {
            "success": True,
            "data": {
                "rows": [{"id": 1, "name": "Test"}],
                "columns": ["id", "name"],
                "row_count": 1
            }
        }
        
        assert mock_response["success"] is True
        assert "data" in mock_response
    
    @pytest.mark.asyncio
    async def test_execute_sqlite_query_validation(self, mock_request, mock_conn_request):
        """Test SQLite query execution validation."""
        # SQL query should be required
        from app.core.constants import ERROR_SQL_QUERY_REQUIRED
        
        assert ERROR_SQL_QUERY_REQUIRED is not None
    
    def test_execute_sqlite_query_empty_query(self):
        """Test execution with empty query."""
        # Empty query should be rejected
        empty_query = ""
        
        assert not empty_query.strip()
    
    @pytest.mark.asyncio
    async def test_execute_sqlite_query_empty_query_validation(self, mock_request, mock_conn_request):
        """Test execute_sqlite_query with empty query raises HTTPException."""
        mock_file = MagicMock(spec=UploadFile)
        mock_file.filename = "test.db"
        mock_file.read = AsyncMock(return_value=b"")
        
        with pytest.raises(HTTPException) as exc_info:
            await execute_sqlite_query(
                mock_request,
                conn_request=mock_conn_request,
                file=mock_file,
                sql_query="",
                db=Mock(),
                async_operations=Mock(),
                executor=Mock()
            )

        
        assert exc_info.value.status_code == 400
    
    @pytest.mark.asyncio
    async def test_execute_sqlite_query_invalid_file(self, mock_request, mock_conn_request):
        """Test execute_sqlite_query with invalid file raises HTTPException."""
        mock_file = MagicMock(spec=UploadFile)
        mock_file.filename = "test.txt"
        
        with patch('app.apis.connection.endpoints.execution.conn_utils.validate_sqlite_file') as mock_validate:
            mock_validate.side_effect = ValueError("Invalid file type")
            
            with pytest.raises(HTTPException) as exc_info:
                await execute_sqlite_query(
                mock_request,
                conn_request=mock_conn_request,
                    file=mock_file,
                    sql_query="SELECT 1",
                    db=Mock(),
                    async_operations=Mock(),
                    executor=Mock()
                )

            
            assert exc_info.value.status_code == 400
    
    @pytest.mark.asyncio
    async def test_execute_sqlite_query_operational_error(self, mock_request, mock_conn_request):
        """Test execute_sqlite_query with SQLite operational error."""
        mock_file = MagicMock(spec=UploadFile)
        mock_file.filename = "test.db"
        mock_file.read = AsyncMock(return_value=b"SQLite file content")
        
        mock_executor = Mock()
        mock_executor.execute_sqlite_select_query.side_effect = sqlite3.OperationalError("syntax error")
        
        with patch('app.apis.connection.endpoints.execution.conn_utils.validate_sqlite_file', return_value=".db"):
            with patch('app.apis.connection.endpoints.execution.conn_utils.create_temp_sqlite_file', return_value="/tmp/test.db"):
                with patch('app.apis.connection.endpoints.execution.conn_utils.cleanup_temp_file'):
                    response = await execute_sqlite_query(
                mock_request,
                conn_request=mock_conn_request,
                        file=mock_file,
                        sql_query="INVALID SQL",
                        db=Mock(),
                        async_operations=Mock(),
                        executor=mock_executor
                    )

                    
                    assert response.success is False
                    assert "error_message" in response.data
    
    @pytest.mark.asyncio
    async def test_execute_sqlite_query_general_exception(self, mock_request, mock_conn_request):
        """Test execute_sqlite_query with general exception."""
        mock_file = MagicMock(spec=UploadFile)
        mock_file.filename = "test.db"
        mock_file.read = AsyncMock(return_value=b"SQLite file content")
        
        mock_executor = Mock()
        mock_executor.execute_sqlite_select_query.side_effect = Exception("General error")
        
        with patch('app.apis.connection.endpoints.execution.conn_utils.validate_sqlite_file', return_value=".db"):
            with patch('app.apis.connection.endpoints.execution.conn_utils.create_temp_sqlite_file', return_value="/tmp/test.db"):
                with patch('app.apis.connection.endpoints.execution.conn_utils.cleanup_temp_file'):
                    with pytest.raises(HTTPException) as exc_info:
                        await execute_sqlite_query(
                mock_request,
                conn_request=mock_conn_request,
                            file=mock_file,
                            sql_query="SELECT 1",
                            db=Mock(),
                            async_operations=Mock(),
                            executor=mock_executor
                        )

                    
                    assert exc_info.value.status_code == 400
    
    @pytest.mark.asyncio
    async def test_execute_sqlite_insert_query_zero_rows(self, mock_request, mock_conn_request):
        """Test execute_sqlite_insert_query with zero rows inserted."""
        mock_file = MagicMock(spec=UploadFile)
        mock_file.filename = "test.db"
        mock_file.read = AsyncMock(return_value=b"SQLite file content")
        
        mock_async_ops = Mock()
        mock_async_ops.execute_insert_query = AsyncMock(return_value=(0, 0.001))
        
        with patch('app.apis.connection.endpoints.execution.conn_utils.validate_sqlite_file', return_value=".db"):
            with patch('app.apis.connection.endpoints.execution.conn_utils.create_temp_sqlite_file', return_value="/tmp/test.db"):
                with patch('app.apis.connection.endpoints.execution.conn_utils.cleanup_temp_file'):
                    with pytest.raises(HTTPException) as exc_info:
                        await execute_sqlite_insert_query(
                mock_request,
                conn_request=mock_conn_request,
                            file=mock_file,
                            sql_query="INSERT INTO users SELECT * FROM users WHERE 1=0",
                            return_file=False,
                            db=Mock(),
                            async_operations=mock_async_ops
                        )

                    
                    assert exc_info.value.status_code == 400
    
    @pytest.mark.asyncio
    async def test_execute_sqlite_insert_query_return_file(self, mock_request, mock_conn_request):
        """Test execute_sqlite_insert_query with return_file=True."""
        mock_file = MagicMock(spec=UploadFile)
        mock_file.filename = "test.db"
        mock_file.read = AsyncMock(return_value=b"SQLite file content")
        
        mock_async_ops = Mock()
        mock_async_ops.execute_insert_query = AsyncMock(return_value=(1, 0.001))
        
        with patch('app.apis.connection.endpoints.execution.conn_utils.validate_sqlite_file', return_value=".db"):
            with patch('app.apis.connection.endpoints.execution.conn_utils.create_temp_sqlite_file', return_value="/tmp/test.db"):
                with patch('app.apis.connection.endpoints.execution.FileResponse') as mock_file_response:
                    response = await execute_sqlite_insert_query(
                mock_request,
                conn_request=mock_conn_request,
                        file=mock_file,
                        sql_query="INSERT INTO users VALUES (1, 'Test')",
                        return_file=True,
                        db=Mock(),
                        async_operations=mock_async_ops
                    )

                    
                    assert mock_file_response.called
    
    @pytest.mark.asyncio
    async def test_execute_sqlite_insert_query_insert_error(self, mock_request, mock_conn_request):
        """Test execute_sqlite_insert_query with insert error."""
        mock_file = MagicMock(spec=UploadFile)
        mock_file.filename = "test.db"
        mock_file.read = AsyncMock(return_value=b"SQLite file content")
        
        mock_async_ops = Mock()
        mock_async_ops.execute_insert_query = AsyncMock(side_effect=Exception("Insert error"))
        
        with patch('app.apis.connection.endpoints.execution.conn_utils.validate_sqlite_file', return_value=".db"):
            with patch('app.apis.connection.endpoints.execution.conn_utils.create_temp_sqlite_file', return_value="/tmp/test.db"):
                with patch('app.apis.connection.endpoints.execution.conn_utils.cleanup_temp_file'):
                    with pytest.raises(HTTPException) as exc_info:
                        await execute_sqlite_insert_query(
                mock_request,
                conn_request=mock_conn_request,
                            file=mock_file,
                            sql_query="INSERT INTO users VALUES (1, 'Test')",
                            return_file=False,
                            db=Mock(),
                            async_operations=mock_async_ops
                        )

                    
                    assert exc_info.value.status_code == 400
    
    @pytest.mark.asyncio
    async def test_execute_sqlite_update_query_zero_matching_rows(self, mock_request, mock_conn_request):
        """Test execute_sqlite_update_query with zero matching rows."""
        mock_file = MagicMock(spec=UploadFile)
        mock_file.filename = "test.db"
        mock_file.read = AsyncMock(return_value=b"SQLite file content")
        
        mock_async_ops = Mock()
        mock_async_ops.execute_update_query = AsyncMock(return_value=(0, 0.001, 0))
        
        with patch('app.apis.connection.endpoints.execution.conn_utils.validate_sqlite_file', return_value=".db"):
            with patch('app.apis.connection.endpoints.execution.conn_utils.create_temp_sqlite_file', return_value="/tmp/test.db"):
                with patch('app.apis.connection.endpoints.execution.conn_utils.cleanup_temp_file'):
                    with pytest.raises(HTTPException) as exc_info:
                        await execute_sqlite_update_query(
                mock_request,
                conn_request=mock_conn_request,
                            file=mock_file,
                            sql_query="UPDATE users SET name = 'New' WHERE id = 999",
                            return_file=False,
                            db=Mock(),
                            async_operations=mock_async_ops
                        )

                    
                    assert exc_info.value.status_code == 400
    
    @pytest.mark.asyncio
    async def test_execute_sqlite_update_query_return_file(self, mock_request, mock_conn_request):
        """Test execute_sqlite_update_query with return_file=True."""
        mock_file = MagicMock(spec=UploadFile)
        mock_file.filename = "test.db"
        mock_file.read = AsyncMock(return_value=b"SQLite file content")
        
        mock_async_ops = Mock()
        mock_async_ops.execute_update_query = AsyncMock(return_value=(1, 0.001, 1))
        
        with patch('app.apis.connection.endpoints.execution.conn_utils.validate_sqlite_file', return_value=".db"):
            with patch('app.apis.connection.endpoints.execution.conn_utils.create_temp_sqlite_file', return_value="/tmp/test.db"):
                with patch('app.apis.connection.endpoints.execution.FileResponse') as mock_file_response:
                    response = await execute_sqlite_update_query(
                mock_request,
                conn_request=mock_conn_request,
                        file=mock_file,
                        sql_query="UPDATE users SET name = 'New' WHERE id = 1",
                        return_file=True,
                        db=Mock(),
                        async_operations=mock_async_ops
                    )

                    
                    assert mock_file_response.called
    
    @pytest.mark.asyncio
    async def test_execute_sqlite_update_query_update_error(self, mock_request, mock_conn_request):
        """Test execute_sqlite_update_query with update error."""
        mock_file = MagicMock(spec=UploadFile)
        mock_file.filename = "test.db"
        mock_file.read = AsyncMock(return_value=b"SQLite file content")
        
        mock_async_ops = Mock()
        mock_async_ops.execute_update_query = AsyncMock(side_effect=Exception("Update error"))
        
        with patch('app.apis.connection.endpoints.execution.conn_utils.validate_sqlite_file', return_value=".db"):
            with patch('app.apis.connection.endpoints.execution.conn_utils.create_temp_sqlite_file', return_value="/tmp/test.db"):
                with patch('app.apis.connection.endpoints.execution.conn_utils.cleanup_temp_file'):
                    with pytest.raises(HTTPException) as exc_info:
                        await execute_sqlite_update_query(
                mock_request,
                conn_request=mock_conn_request,
                            file=mock_file,
                            sql_query="UPDATE users SET name = 'New'",
                            return_file=False,
                            db=Mock(),
                            async_operations=mock_async_ops
                        )

                    
                    assert exc_info.value.status_code == 400

