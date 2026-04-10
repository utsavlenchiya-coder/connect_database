"""
Unit tests for app.apis.connection.utils.connection_strings module.

Tests connection string building utilities.
"""

import pytest
from app.apis.connection.utils.connection_strings import build_connection_string
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType


@pytest.mark.unit
class TestConnectionStrings:
    """Unit tests for connection string utilities."""
    
    def test_build_connection_string_postgresql(self):
        """Test building PostgreSQL connection string."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        conn_string = build_connection_string(request)
        
        assert conn_string is not None
        assert isinstance(conn_string, str)
        assert len(conn_string) > 0
    
    def test_build_connection_string_mysql(self):
        """Test building MySQL connection string."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        conn_string = build_connection_string(request)
        
        assert conn_string is not None
        assert isinstance(conn_string, str)
    
    def test_build_connection_string_sqlite(self):
        """Test building SQLite connection string."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=":memory:"
        )
        
        conn_string = build_connection_string(request)
        
        assert conn_string is not None
        assert ":memory:" in conn_string or "sqlite" in conn_string.lower()
    
    def test_build_connection_string_with_masking(self):
        """Test building connection string with password masking."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        conn_string = build_connection_string(request, mask_password=True)
        
        # Password should be masked
        assert "testpass" not in conn_string or "***" in conn_string

