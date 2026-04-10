"""
Unit tests for app.apis.connection.schemas.connection module.

Tests database connection request and response schemas.
"""

import pytest
from pydantic import ValidationError
from app.apis.connection.schemas.connection import (
    DatabaseConnectionRequest,
    DatabaseConnectionResponse,
)
from app.apis.connection.schemas.common import DatabaseType, ConnectionStatus


@pytest.mark.unit
class TestDatabaseConnectionRequest:
    """Unit tests for DatabaseConnectionRequest schema."""
    
    def test_request_creation_postgresql(self):
        """Test creating PostgreSQL connection request."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        assert request.database_type == DatabaseType.POSTGRESQL
        assert request.host == "localhost"
        assert request.port == 5432
        assert request.username == "testuser"
        assert request.database == "testdb"
    
    def test_request_creation_sqlite(self):
        """Test creating SQLite connection request."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=":memory:"
        )
        
        assert request.database_type == DatabaseType.SQLITE
        assert request.host == ":memory:"
        assert request.port == 0
    
    def test_request_host_validation_empty(self):
        """Test host validation rejects empty string."""
        with pytest.raises(ValidationError):
            DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host=""
            )
    
    def test_request_host_validation_whitespace(self):
        """Test host validation rejects whitespace-only string."""
        with pytest.raises(ValidationError):
            DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="   "
            )
    
    def test_request_host_stripping(self):
        """Test host value is stripped of whitespace."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="  localhost  ",
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        assert request.host == "localhost"
    
    def test_request_port_validation_min(self):
        """Test port validation accepts minimum value."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=0,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        assert request.port == 0
    
    def test_request_port_validation_max(self):
        """Test port validation accepts maximum value."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=65535,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        assert request.port == 65535
    
    def test_request_port_validation_invalid(self):
        """Test port validation rejects invalid values."""
        with pytest.raises(ValidationError):
            DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                port=65536,
                username="testuser",
                password="testpass",
                database="testdb"
            )
    
    def test_request_timeout_validation(self):
        """Test timeout validation."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            username="testuser",
            password="testpass",
            database="testdb",
            timeout=30
        )
        
        assert request.timeout == 30
    
    def test_request_timeout_validation_invalid(self):
        """Test timeout validation rejects invalid values."""
        with pytest.raises(ValidationError):
            DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                timeout=0
            )


@pytest.mark.unit
class TestDatabaseConnectionResponse:
    """Unit tests for DatabaseConnectionResponse schema."""
    
    def test_response_creation_success(self):
        """Test creating successful connection response."""
        from app.apis.connection.schemas.connection import DatabaseConnectionInfo
        
        connection_info = DatabaseConnectionInfo(
            host="localhost",
            port=5432,
            database="testdb",
            username="testuser",
            ssl_enabled=False,
            timeout=5
        )
        
        response = DatabaseConnectionResponse(
            success=True,
            message="Connection successful",
            status=ConnectionStatus.SUCCESS,
            connection_info=connection_info,
            response_time_ms=10.5
        )
        
        assert response.success is True
        assert response.message == "Connection successful"
        assert response.status == ConnectionStatus.SUCCESS
        assert response.connection_info is not None
        assert response.connection_info.host == "localhost"
        assert response.response_time_ms == 10.5
    
    def test_response_creation_failure(self):
        """Test creating failed connection response."""
        response = DatabaseConnectionResponse(
            success=False,
            message="Connection failed",
            status=ConnectionStatus.FAILED,
            connection_info=None,
            response_time_ms=0
        )
        
        assert response.success is False
        assert response.status == ConnectionStatus.FAILED

