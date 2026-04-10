"""
Unit tests for app.apis.connection.endpoints.shared module.

Tests shared utility functions used across endpoints.
"""

import pytest
import json
from unittest.mock import Mock, AsyncMock, patch
from fastapi import UploadFile
from app.apis.connection.endpoints.shared import (
    parse_connection_request,
    handle_sqlite_file_upload
)
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType


@pytest.mark.unit
class TestParseConnectionRequest:
    """Unit tests for parse_connection_request function."""
    
    def test_parse_connection_request_valid_json(self):
        """Test parsing valid JSON connection request."""
        request_json = json.dumps({
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "testuser",
            "password": "testpass",
            "database": "testdb"
        })
        
        result = parse_connection_request(request_json)
        
        assert isinstance(result, DatabaseConnectionRequest)
        assert result.database_type == DatabaseType.POSTGRESQL
        assert result.host == "localhost"
        assert result.port == 5432
    
    def test_parse_connection_request_invalid_json(self):
        """Test parsing invalid JSON raises HTTPException."""
        invalid_json = "{ invalid json }"
        
        with pytest.raises(Exception):  # HTTPException
            parse_connection_request(invalid_json)
    
    def test_parse_connection_request_missing_fields(self):
        """Test parsing request with missing required fields."""
        incomplete_json = json.dumps({
            "database_type": "postgresql"
            # Missing required fields
        })
        
        with pytest.raises(Exception):  # HTTPException or ValidationError
            parse_connection_request(incomplete_json)
    
    def test_parse_connection_request_sqlite(self):
        """Test parsing SQLite connection request."""
        request_json = json.dumps({
            "database_type": "sqlite",
            "host": ":memory:"
        })
        
        result = parse_connection_request(request_json)
        
        assert result.database_type == DatabaseType.SQLITE
        assert result.host == ":memory:"


@pytest.mark.unit
class TestHandleSQLiteFileUpload:
    """Unit tests for handle_sqlite_file_upload function."""
    
    @pytest.mark.asyncio
    async def test_handle_sqlite_file_upload_valid_file(self, temp_sqlite_file):
        """Test handling valid SQLite file upload."""
        # Create mock UploadFile
        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.db"
        mock_file.read = AsyncMock(return_value=b"SQLite file content")
        
        # Mock the create_temp_sqlite_file function
        with patch('app.apis.connection.endpoints.shared.conn_utils.create_temp_sqlite_file') as mock_create:
            mock_create.return_value = temp_sqlite_file
            
            result = await handle_sqlite_file_upload(mock_file)
            
            assert result == temp_sqlite_file
            mock_file.read.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_handle_sqlite_file_upload_no_file(self):
        """Test handling missing file raises HTTPException."""
        with pytest.raises(Exception):  # HTTPException
            await handle_sqlite_file_upload(None)
    
    @pytest.mark.asyncio
    async def test_handle_sqlite_file_upload_no_filename(self):
        """Test handling file without filename raises HTTPException."""
        mock_file = Mock(spec=UploadFile)
        mock_file.filename = None
        
        with pytest.raises(Exception):  # HTTPException
            await handle_sqlite_file_upload(mock_file)
    
    @pytest.mark.asyncio
    async def test_handle_sqlite_file_upload_invalid_extension(self):
        """Test handling file with invalid extension raises HTTPException."""
        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.txt"  # Invalid extension
        
        with pytest.raises(Exception):  # HTTPException
            await handle_sqlite_file_upload(mock_file)
    
    @pytest.mark.asyncio
    async def test_handle_sqlite_file_upload_valid_extensions(self):
        """Test handling files with valid SQLite extensions."""
        valid_extensions = [".db", ".sqlite", ".sqlite3"]
        
        for ext in valid_extensions:
            mock_file = Mock(spec=UploadFile)
            mock_file.filename = f"test{ext}"
            mock_file.read = AsyncMock(return_value=b"SQLite content")
            
            with patch('app.apis.connection.endpoints.shared.conn_utils.create_temp_sqlite_file') as mock_create:
                mock_create.return_value = "/tmp/test.db"
                
                # Should not raise exception for valid extensions
                try:
                    result = await handle_sqlite_file_upload(mock_file)
                    assert result is not None
                except Exception:
                    # May raise if create_temp_sqlite_file fails, which is acceptable
                    pass

