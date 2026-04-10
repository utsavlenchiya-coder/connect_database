"""
Unit tests for app.apis.connection.endpoints.testing module.

Tests connection testing endpoint functionality.
"""

import pytest
import json
from unittest.mock import Mock, AsyncMock, patch
from fastapi import HTTPException, status, UploadFile
from app.apis.connection.endpoints.testing import test_connection, validate_sqlite_file
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType, DatabaseConnectionResponse, ConnectionStatus
from app.apis.connection.schemas.connection import DatabaseConnectionInfo
from app.core.schemas import APIResponse
from app.core.exceptions import DatabaseConnectionException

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
class TestConnectionTestingEndpoint:
    """Unit tests for connection testing endpoint."""

    @pytest.mark.asyncio
    async def test_test_connection_success_postgresql(self, mock_request, mock_conn_request, mock_connection_manager, db_session):
        """Test successful PostgreSQL connection test."""
        request_data = json.dumps({
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "testuser",
            "password": "testpass",
            "database": "testdb"
        })

        connection_info = DatabaseConnectionInfo(
            host="localhost",
            port=5432,
            database="testdb",
            username="testuser",
            ssl_enabled=False,
            timeout=5
        )
        mock_response = DatabaseConnectionResponse(
            success=True,
            message="Connection successful",
            status=ConnectionStatus.SUCCESS,
            connection_info=connection_info,
            response_time_ms=10.5,
            timestamp="2023-01-01T00:00:00Z",
            error_code=None,
            error_details=None
        )

        with patch('app.apis.connection.endpoints.testing.parse_connection_request') as mock_parse, \
             patch('app.apis.connection.endpoints.testing.get_request_id', return_value="test-request-id") as mock_get_id:

            mock_parse.return_value = DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                port=5432,
                username="testuser",
                password="testpass",
                database="testdb"
            )
            mock_connection_manager.test_connection = AsyncMock(return_value=mock_response)

            result = await test_connection(
                mock_request,
                conn_request=mock_conn_request,
                file=None,
                db=db_session,
                connection_manager=mock_connection_manager
            )


            assert result.success is True
            assert result.message == "Connection successful"
            assert result.data["status"] == ConnectionStatus.SUCCESS
            assert result.request_id == "test-request-id"

    @pytest.mark.asyncio
    async def test_test_connection_sqlite_with_file_upload(self, mock_request, mock_connection_manager, db_session, tmp_path):
        """Test SQLite connection test with file upload."""
        sqlite_conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/dummy/path",
            port=0,
            username="",
            password="",
            database=""
        )

        request_data = json.dumps({
            "database_type": "sqlite",
            "host": "/dummy/path",
            "port": 0,
            "username": "",
            "password": "",
            "database": ""
        })

        # Create a mock file
        temp_file = tmp_path / "test.db"
        temp_file.write_text("")

        connection_info = DatabaseConnectionInfo(
            host=str(temp_file),
            port=0,
            database="",
            username="",
            ssl_enabled=False,
            timeout=5
        )
        mock_response = DatabaseConnectionResponse(
            success=True,
            message="Connection successful",
            status=ConnectionStatus.SUCCESS,
            connection_info=connection_info,
            response_time_ms=5.0,
            timestamp="2023-01-01T00:00:00Z",
            error_code=None,
            error_details=None
        )

        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.db"

        with patch('app.apis.connection.endpoints.testing.handle_sqlite_file_upload', new_callable=AsyncMock) as mock_upload, \
             patch('app.apis.connection.endpoints.testing.get_request_id', return_value="test-request-id") as mock_get_id, \
             patch('os.path.exists', return_value=True), \
             patch('os.unlink') as mock_unlink:

            mock_upload.return_value = str(temp_file)
            mock_connection_manager.test_connection = AsyncMock(return_value=mock_response)

            result = await test_connection(
                mock_request,
                conn_request=sqlite_conn_request,
                file=mock_file,
                db=db_session,
                connection_manager=mock_connection_manager
            )


            assert result.success is True
            assert result.message == "Connection successful"
            mock_upload.assert_called_once_with(mock_file)
            mock_unlink.assert_called_once_with(str(temp_file))

    @pytest.mark.asyncio
    async def test_test_connection_sqlite_with_host_no_file(self, mock_request, mock_connection_manager, db_session):
        """Test SQLite connection test with host provided, no file."""
        sqlite_conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/path/to/db.sqlite",
            port=0,
            username="",
            password="",
            database=""
        )

        request_data = json.dumps({
            "database_type": "sqlite",
            "host": "/path/to/db.sqlite",
            "port": 0,
            "username": "",
            "password": "",
            "database": ""
        })

        connection_info = DatabaseConnectionInfo(
            host="/path/to/db.sqlite",
            port=0,
            database="",
            username="",
            ssl_enabled=False,
            timeout=5
        )
        mock_response = DatabaseConnectionResponse(
            success=True,
            message="Connection successful",
            status=ConnectionStatus.SUCCESS,
            connection_info=connection_info,
            response_time_ms=5.0,
            timestamp="2023-01-01T00:00:00Z",
            error_code=None,
            error_details=None
        )

        with patch('app.apis.connection.endpoints.testing.get_request_id', return_value="test-request-id") as mock_get_id:

            mock_connection_manager.test_connection = AsyncMock(return_value=mock_response)

            result = await test_connection(
                mock_request,
                conn_request=sqlite_conn_request,
                file=None,
                db=db_session,
                connection_manager=mock_connection_manager
            )


            assert result.success is True
            assert result.message == "Connection successful"

    @pytest.mark.asyncio
    async def test_test_connection_sqlite_no_file_no_host(self, mock_request, mock_connection_manager, db_session):
        """Test SQLite connection test without file and without host - should raise error."""
        sqlite_conn_request = DatabaseConnectionRequest.model_construct(
            database_type=DatabaseType.SQLITE,
            host="", # Empty host to trigger error
            port=0,
            username="",
            password="",
            database=""
        )

        request_data = json.dumps({
            "database_type": "sqlite",
            "host": "/dummy",
            "port": 0,
            "username": "",
            "password": "",
            "database": ""
        })

        with pytest.raises(HTTPException) as exc_info:
                await test_connection(
                    mock_request,
                    conn_request=sqlite_conn_request,
                    file=None,
                    db=db_session,
                    connection_manager=mock_connection_manager
                )


        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        assert "SQLite connection requires a file upload or a valid file path" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_test_connection_database_connection_exception(self, mock_request, mock_conn_request, mock_connection_manager, db_session):
        """Test connection test with DatabaseConnectionException."""
        request_data = json.dumps({
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "testuser",
            "password": "testpass",
            "database": "testdb"
        })

        with patch('app.apis.connection.endpoints.testing.parse_connection_request') as mock_parse, \
             patch('app.apis.connection.endpoints.testing.logger') as mock_logger:

            mock_parse.return_value = DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                port=5432,
                username="testuser",
                password="testpass",
                database="testdb"
            )
            mock_connection_manager.test_connection = AsyncMock(side_effect=DatabaseConnectionException(
                message="Connection failed",
                error_code="CONNECTION_ERROR",
                details={"host": "localhost"}
            ))

            with pytest.raises(HTTPException) as exc_info:
                await test_connection(
                    mock_request,
                    conn_request=mock_conn_request,
                    file=None,
                    db=db_session,
                    connection_manager=mock_connection_manager
                )


            assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
            mock_logger.error.assert_called_once()

    @pytest.mark.asyncio
    async def test_test_connection_general_exception(self, mock_request, mock_conn_request, mock_connection_manager, db_session):
        """Test connection test with general exception."""
        request_data = json.dumps({
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "testuser",
            "password": "testpass",
            "database": "testdb"
        })

        with patch('app.apis.connection.endpoints.testing.parse_connection_request') as mock_parse, \
             patch('app.apis.connection.endpoints.testing.logger') as mock_logger:

            mock_parse.return_value = DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                port=5432,
                username="testuser",
                password="testpass",
                database="testdb"
            )
            mock_connection_manager.test_connection = AsyncMock(side_effect=Exception("Unexpected error"))

            with pytest.raises(HTTPException) as exc_info:
                await test_connection(
                    mock_request,
                    conn_request=mock_conn_request,
                    file=None,
                    db=db_session,
                    connection_manager=mock_connection_manager
                )


            assert exc_info.value.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
            mock_logger.error.assert_called_once()

    @pytest.mark.asyncio
    async def test_test_connection_cleanup_temp_file(self, mock_request, mock_connection_manager, db_session, tmp_path):
        """Test that temporary file is cleaned up in finally block."""
        sqlite_conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/dummy",
            port=0,
            username="",
            password="",
            database=""
        )

        request_data = json.dumps({
            "database_type": "sqlite",
            "host": "/dummy",
            "port": 0,
            "username": "",
            "password": "",
            "database": ""
        })

        temp_file = tmp_path / "test.db"
        temp_file.write_text("")

        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.db"

        with patch('app.apis.connection.endpoints.testing.handle_sqlite_file_upload', new_callable=AsyncMock) as mock_upload, \
             patch('os.path.exists', return_value=True), \
             patch('os.unlink') as mock_unlink, \
             patch('app.apis.connection.endpoints.testing.logger') as mock_logger:

            mock_upload.return_value = str(temp_file)
            mock_connection_manager.test_connection = AsyncMock(side_effect=Exception("Test error"))
            mock_unlink.side_effect = Exception("Unlink failed")

            with pytest.raises(HTTPException):
                await test_connection(
                    mock_request,
                    conn_request=sqlite_conn_request,
                    file=mock_file,
                    db=db_session,
                    connection_manager=mock_connection_manager
                )


            mock_unlink.assert_called_once_with(str(temp_file))
            mock_logger.warning.assert_called_once()


@pytest.mark.unit
class TestValidateSQLiteFileEndpoint:
    """Unit tests for validate_sqlite_file endpoint."""

    @pytest.mark.asyncio
    async def test_validate_sqlite_file_success(self, mock_request, mock_conn_request, mock_sqlite_service, db_session, tmp_path):
        """Test successful SQLite file validation."""
        temp_file = tmp_path / "test.db"
        temp_file.write_text("")

        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.db"
        mock_file.size = 1024

        validation_result = {"valid": True, "tables": ["users", "products"]}

        with patch('app.apis.connection.endpoints.testing.handle_sqlite_file_upload', new_callable=AsyncMock) as mock_upload, \
             patch('app.apis.connection.endpoints.testing.get_request_id', return_value="test-request-id") as mock_get_id, \
             patch('os.path.exists', return_value=True), \
             patch('os.unlink') as mock_unlink:

            mock_upload.return_value = str(temp_file)
            mock_sqlite_service.validate_database_file = Mock(return_value=validation_result)

            result = await validate_sqlite_file(
                mock_request,
                file=mock_file,
                db=db_session,
                sqlite_service=mock_sqlite_service
            )


            assert result.success is True
            assert "SQLite file validated successfully" in result.message
            assert result.data["filename"] == "test.db"
            assert result.data["validation"] == validation_result
            mock_unlink.assert_called_once_with(str(temp_file))

    @pytest.mark.asyncio
    async def test_validate_sqlite_file_validation_failure(self, mock_request, mock_conn_request, mock_sqlite_service, db_session, tmp_path):
        """Test SQLite file validation failure."""
        temp_file = tmp_path / "test.db"
        temp_file.write_text("")

        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.db"
        mock_file.size = 1024

        validation_result = {"valid": False, "error": "Invalid SQLite file"}

        with patch('app.apis.connection.endpoints.testing.handle_sqlite_file_upload', new_callable=AsyncMock) as mock_upload, \
             patch('app.apis.connection.endpoints.testing.get_request_id', return_value="test-request-id") as mock_get_id, \
             patch('os.path.exists', return_value=True), \
             patch('os.unlink') as mock_unlink:

            mock_upload.return_value = str(temp_file)
            mock_sqlite_service.validate_database_file = Mock(return_value=validation_result)

            result = await validate_sqlite_file(
                mock_request,
                file=mock_file,
                db=db_session,
                sqlite_service=mock_sqlite_service
            )


            assert result.success is False
            assert result.error_code == "VALIDATION_FAILED"
            assert result.data["validation"] == validation_result
            mock_unlink.assert_called_once_with(str(temp_file))

    @pytest.mark.asyncio
    async def test_validate_sqlite_file_exception(self, mock_request, mock_conn_request, mock_sqlite_service, db_session, tmp_path):
        """Test SQLite file validation with exception."""
        temp_file = tmp_path / "test.db"
        temp_file.write_text("")

        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.db"
        mock_file.size = 1024

        with patch('app.apis.connection.endpoints.testing.handle_sqlite_file_upload', new_callable=AsyncMock) as mock_upload, \
             patch('app.apis.connection.endpoints.testing.logger') as mock_logger, \
             patch('os.path.exists', return_value=True), \
             patch('os.unlink') as mock_unlink:

            mock_upload.return_value = str(temp_file)
            mock_sqlite_service.validate_database_file = Mock(side_effect=Exception("Validation error"))

            with pytest.raises(HTTPException) as exc_info:
                await validate_sqlite_file(
                    mock_request,
                    file=mock_file,
                    db=db_session,
                    sqlite_service=mock_sqlite_service
                )


            assert exc_info.value.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
            mock_logger.error.assert_called_once()
            mock_unlink.assert_called_once_with(str(temp_file))

    @pytest.mark.asyncio
    async def test_validate_sqlite_file_cleanup_failure(self, mock_request, mock_conn_request, mock_sqlite_service, db_session, tmp_path):
        """Test SQLite file validation with cleanup failure."""
        temp_file = tmp_path / "test.db"
        temp_file.write_text("")

        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.db"
        mock_file.size = 1024

        validation_result = {"valid": True, "tables": ["users"]}

        with patch('app.apis.connection.endpoints.testing.handle_sqlite_file_upload', new_callable=AsyncMock) as mock_upload, \
             patch('app.apis.connection.endpoints.testing.get_request_id', return_value="test-request-id") as mock_get_id, \
             patch('os.path.exists', return_value=True), \
             patch('os.unlink') as mock_unlink, \
             patch('app.apis.connection.endpoints.testing.logger') as mock_logger:

            mock_upload.return_value = str(temp_file)
            mock_sqlite_service.validate_database_file = Mock(return_value=validation_result)
            mock_unlink.side_effect = Exception("Unlink failed")

            result = await validate_sqlite_file(
                mock_request,
                file=mock_file,
                db=db_session,
                sqlite_service=mock_sqlite_service
            )


            assert result.success is True
            mock_unlink.assert_called_once_with(str(temp_file))
            mock_logger.warning.assert_called_once()

    @pytest.mark.asyncio
    async def test_validate_sqlite_file_http_exception_from_upload(self, mock_request, mock_conn_request, mock_sqlite_service, db_session):
        """Test SQLite file validation with HTTPException from file upload."""
        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.db"

        with patch('app.apis.connection.endpoints.testing.handle_sqlite_file_upload', new_callable=AsyncMock) as mock_upload, \
             patch('os.path.exists', return_value=False):

            mock_upload.side_effect = HTTPException(status_code=400, detail="Invalid file")

            with pytest.raises(HTTPException) as exc_info:
                await validate_sqlite_file(
                    mock_request,
                    file=mock_file,
                    db=db_session,
                    sqlite_service=mock_sqlite_service
                )


            assert exc_info.value.status_code == 400
            assert exc_info.value.detail == "Invalid file"

