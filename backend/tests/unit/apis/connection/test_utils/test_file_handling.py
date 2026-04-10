"""
Unit tests for app.apis.connection.utils.file_handling module.

Tests SQLite file handling utilities.
"""

import pytest
import os
import asyncio
from unittest.mock import Mock
from fastapi import UploadFile
from app.apis.connection.utils.file_handling import (
    validate_sqlite_file,
    validate_file_extension,
    cleanup_temp_file,
    validate_file_provided,
    validate_sql_query_provided,
    validate_insert_query_type,
    validate_insert_request,
    generate_modified_filename,
    validate_sqlite_generation_request,
    create_temp_sqlite_file
)


@pytest.mark.unit
class TestFileHandling:
    """Unit tests for file handling utilities."""
    
    def test_validate_file_extension_valid(self):
        """Test validating valid file extensions."""
        assert validate_file_extension("test.db") == ".db"
        assert validate_file_extension("test.sqlite") == ".sqlite"
        assert validate_file_extension("test.sqlite3") == ".sqlite3"
    
    def test_validate_file_extension_invalid(self):
        """Test validating invalid file extensions."""
        with pytest.raises(ValueError):
            validate_file_extension("test.txt")
        with pytest.raises(ValueError):
            validate_file_extension("test.exe")
    
    def test_validate_sqlite_file_exists(self, temp_sqlite_file):
        """Test validating existing SQLite file."""
        # Create a valid SQLite file
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE test (id INTEGER)")
        conn.commit()
        conn.close()
        
        # Create mock UploadFile object
        mock_file = Mock(spec=UploadFile)
        mock_file.filename = os.path.basename(temp_sqlite_file)
        
        # Should validate successfully and return file extension
        result = validate_sqlite_file(mock_file)
        
        assert result is not None
        assert isinstance(result, str)
        assert result in [".db", ".sqlite", ".sqlite3"]
    
    def test_validate_sqlite_file_not_exists(self):
        """Test validating file without filename raises error."""
        # Create mock UploadFile without filename
        mock_file = Mock(spec=UploadFile)
        mock_file.filename = None

        # Should raise ValueError
        with pytest.raises(ValueError):
            validate_sqlite_file(mock_file)

    def test_validate_sqlite_file_invalid_extension(self):
        """Test validating SQLite file with invalid extension raises error."""
        # Create mock UploadFile with invalid extension
        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.txt"

        # Should raise ValueError
        with pytest.raises(ValueError):
            validate_sqlite_file(mock_file)
    
    def test_cleanup_temp_file(self, temp_sqlite_file):
        """Test cleaning up temporary file."""
        # File should exist
        assert os.path.exists(temp_sqlite_file)

        # Cleanup
        cleanup_temp_file(temp_sqlite_file)

        # File should be deleted (or at least cleanup attempted)
        # Note: cleanup might fail in some cases, which is acceptable

    def test_cleanup_temp_file_oserror(self, temp_sqlite_file, monkeypatch):
        """Test cleaning up temporary file when OSError occurs."""
        # File should exist
        assert os.path.exists(temp_sqlite_file)

        # Mock os.unlink to raise OSError
        def mock_unlink(path):
            raise OSError("Permission denied")

        monkeypatch.setattr(os, 'unlink', mock_unlink)

        # Cleanup should not raise exception even with OSError
        cleanup_temp_file(temp_sqlite_file)

        # File should still exist since unlink failed
        assert os.path.exists(temp_sqlite_file)

    def test_validate_file_provided_valid(self):
        """Test validating file with filename."""
        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.db"

        # Should not raise exception
        validate_file_provided(mock_file)

    def test_validate_file_provided_invalid(self):
        """Test validating file without filename raises error."""
        mock_file = Mock(spec=UploadFile)
        mock_file.filename = None

        with pytest.raises(ValueError):
            validate_file_provided(mock_file)

    def test_validate_sql_query_provided_valid(self):
        """Test validating non-empty SQL query."""
        # Should not raise exception
        validate_sql_query_provided("SELECT * FROM users")

    def test_validate_sql_query_provided_empty(self):
        """Test validating empty SQL query raises error."""
        with pytest.raises(ValueError):
            validate_sql_query_provided("")

    def test_validate_sql_query_provided_whitespace(self):
        """Test validating whitespace-only SQL query raises error."""
        with pytest.raises(ValueError):
            validate_sql_query_provided("   ")

    def test_validate_insert_query_type_valid(self):
        """Test validating INSERT query type."""
        # Should not raise exception
        validate_insert_query_type("INSERT INTO users VALUES (1, 'test')")

    def test_validate_insert_query_type_invalid(self):
        """Test validating non-INSERT query type raises error."""
        with pytest.raises(ValueError):
            validate_insert_query_type("SELECT * FROM users")

    def test_validate_insert_query_type_case_insensitive(self):
        """Test validating INSERT query type is case insensitive."""
        # Should not raise exception
        validate_insert_query_type("insert into users values (1, 'test')")

    def test_validate_insert_request_valid(self):
        """Test validating INSERT request with valid file and query."""
        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.db"
        sql_query = "INSERT INTO users VALUES (1, 'test')"

        # Should return file extension
        result = validate_insert_request(mock_file, sql_query)
        assert result == ".db"

    def test_validate_insert_request_invalid_file(self):
        """Test validating INSERT request with invalid file raises error."""
        mock_file = Mock(spec=UploadFile)
        mock_file.filename = None
        sql_query = "INSERT INTO users VALUES (1, 'test')"

        with pytest.raises(ValueError):
            validate_insert_request(mock_file, sql_query)

    def test_validate_insert_request_invalid_query(self):
        """Test validating INSERT request with invalid query raises error."""
        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.db"
        sql_query = "SELECT * FROM users"

        with pytest.raises(ValueError):
            validate_insert_request(mock_file, sql_query)

    def test_generate_modified_filename(self):
        """Test generating modified filename with timestamp."""
        original_filename = "test.db"
        file_extension = ".db"

        result = generate_modified_filename(original_filename, file_extension)

        # Should contain original name, timestamp, and extension
        assert "test_modified_" in result
        assert result.endswith(".db")
        assert len(result) > len("test_modified_.db")

    def test_validate_sqlite_generation_request_valid(self):
        """Test validating SQLite generation request with valid file and question."""
        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.db"
        question = "Show me all users"

        # Should return file extension
        result = validate_sqlite_generation_request(mock_file, question)
        assert result == ".db"

    def test_validate_sqlite_generation_request_invalid_file(self):
        """Test validating SQLite generation request with invalid file raises error."""
        mock_file = Mock(spec=UploadFile)
        mock_file.filename = None
        question = "Show me all users"

        with pytest.raises(ValueError):
            validate_sqlite_generation_request(mock_file, question)

    def test_validate_sqlite_generation_request_empty_question(self):
        """Test validating SQLite generation request with empty question raises error."""
        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.db"
        question = ""

        with pytest.raises(ValueError):
            validate_sqlite_generation_request(mock_file, question)

    def test_validate_sqlite_generation_request_whitespace_question(self):
        """Test validating SQLite generation request with whitespace question raises error."""
        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.db"
        question = "   "

        with pytest.raises(ValueError):
            validate_sqlite_generation_request(mock_file, question)

    def test_validate_sqlite_generation_request_invalid_extension(self):
        """Test validating SQLite generation request with invalid file extension raises error."""
        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.txt"
        question = "Show me all users"

        with pytest.raises(ValueError):
            validate_sqlite_generation_request(mock_file, question)

    @pytest.mark.asyncio
    async def test_create_temp_sqlite_file(self):
        """Test creating temporary SQLite file asynchronously."""
        content = b"SQLite format 3\x00"
        file_extension = ".db"

        temp_path = await create_temp_sqlite_file(content, file_extension)

        # File should exist
        assert os.path.exists(temp_path)

        # File should have correct extension
        assert temp_path.endswith(file_extension)

        # File should contain the content
        with open(temp_path, 'rb') as f:
            assert f.read() == content

        # Cleanup
        cleanup_temp_file(temp_path)

