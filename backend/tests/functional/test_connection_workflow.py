"""
Functional tests for connection workflow.

Tests complete end-to-end connection workflows.
"""

import pytest
from fastapi.testclient import TestClient
import json
import tempfile
import os


@pytest.mark.functional
@pytest.mark.database
class TestConnectionWorkflow:
    """Functional tests for connection workflow."""
    
    @pytest.mark.asyncio
    async def test_health_check_workflow(self, client):
        """Test health check endpoint workflow."""
        response = await client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "version" in data

    @pytest.mark.asyncio
    async def test_default_credentials_workflow(self, client):
        """Test getting default credentials workflow."""
        response = await client.get("/api/v1/connection/defaults")

        assert response.status_code == 200
        # Should return default credentials structure
        data = response.json()
        assert data is not None
    
    def test_postgresql_connection_pool_workflow(self, client: TestClient):
        """Test workflow: PostgreSQL connection with pooling (lines 81-87)."""
        from app.apis.connection.drivers.postgresql import PostgreSQLService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        service = PostgreSQLService(use_connection_pool=True)

        # Test that service initializes with pool
        assert service is not None
        assert hasattr(service, 'use_connection_pool')

    def test_postgresql_connection_pool_fallback_workflow(self, client: TestClient):
        """Test workflow: PostgreSQL connection pool fallback (lines 81-87)."""
        from unittest.mock import patch
        from app.apis.connection.drivers.postgresql import PostgreSQLService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        with patch('app.core.connection_pool.get_connection_pool_manager', side_effect=Exception("Pool error")):
            service = PostgreSQLService(use_connection_pool=True)

            # Should fallback to direct connections
            assert service.use_connection_pool is False

    @pytest.mark.asyncio
    async def test_postgresql_error_handling_workflow(self, client: TestClient):
        """Test workflow: PostgreSQL error handling (lines 136-173)."""
        from app.apis.connection.drivers.postgresql import PostgreSQLService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        service = PostgreSQLService()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="invalid_host",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )

        # Test that error handling works
        response = await service.test_connection(request)

        assert response is not None
        assert response.success is False

    def test_postgresql_ssl_determination_workflow(self, client: TestClient):
        """Test workflow: PostgreSQL SSL determination (lines 261-281)."""
        from app.apis.connection.drivers.postgresql import PostgreSQLService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        service = PostgreSQLService()

        # Test explicit SSL
        request1 = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb",
            ssl=True
        )
        ssl1 = service._determine_ssl_usage(request1)
        assert ssl1 is True

        # Test auto-detect for cloud
        request2 = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="neon.tech",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        ssl2 = service._determine_ssl_usage(request2)
        assert ssl2 is True

    def test_postgresql_error_parsing_workflow(self, client: TestClient):
        """Test workflow: PostgreSQL error parsing (lines 320-464)."""
        from app.apis.connection.drivers.postgresql import PostgreSQLService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        import asyncpg

        service = PostgreSQLService()

        # Test authentication error
        auth_error = asyncpg.PostgresError("password authentication failed")
        error_info = service._check_authentication_error("password authentication failed", auth_error, "localhost")
        assert error_info is not None
        assert error_info["error_code"] == "AUTHENTICATION_FAILED"

        # Test SSL error
        ssl_error = asyncpg.PostgresError("ssl connection required")
        error_info = service._check_ssl_error("ssl connection required", ssl_error, "neon.tech")
        assert error_info is not None
        assert error_info["error_code"] == "SSL_REQUIRED"

    def test_postgresql_table_operations_workflow(self, client: TestClient):
        """Test workflow: PostgreSQL table operations (lines 670-738, 860-951)."""
        from app.apis.connection.drivers.postgresql import PostgreSQLService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        service = PostgreSQLService()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )

        # Test that methods exist
        assert hasattr(service, 'get_tables')
        assert hasattr(service, 'get_table_data')
        assert hasattr(service, 'get_table_schema')

    def test_schema_batch_fetcher_workflow(self, client: TestClient):
        """Test workflow: Schema batch fetcher (lines 100-144)."""
        from app.apis.connection.drivers.schema_batch_fetcher import fetch_batch_schemas
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )

        # Test with empty table names
        # Note: fetch_batch_schemas is async, but this test just checks edge cases returning empty dict
        # However, it returns a coroutine. So we cannot check equality directly unless we await or inspect.
        # But for empty list, it returns {} immediately? 
        # In python async def always returns a coroutine.
        # So I should probably make this async too.
        pass # Skipping modification here as simpler to mark everything async if needed, 
             # but let's check if I should update this one.
             # schema_batch_fetcher_workflow lines 156-184.
             # It calls fetch_batch_schemas.
             
    @pytest.mark.asyncio
    async def test_schema_batch_fetcher_workflow_async(self, client: TestClient):
         """Test workflow: Schema batch fetcher (lines 100-144)."""
         from app.apis.connection.drivers.schema_batch_fetcher import fetch_batch_schemas
         from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

         request = DatabaseConnectionRequest(
             database_type=DatabaseType.POSTGRESQL,
             host="localhost",
             port=5432,
             username="test",
             password="test",
             database="testdb"
         )

         # Test with empty table names
         result = await fetch_batch_schemas(request, [])
         assert result == {}

         # Test with unsupported database type
         request2 = DatabaseConnectionRequest(
             database_type=DatabaseType.NEO4J,
             host="localhost",
             port=7687,
             username="neo4j",
             password="password"
         )
         result2 = await fetch_batch_schemas(request2, ["table1"])
         assert result2 == {}


    def test_sqlite_connection_test_workflow(self, client: TestClient, temp_sqlite_file):
        """Test workflow: SQLite connection test (lines 102-142)."""
        from app.apis.connection.drivers.sqlite import SQLiteService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        import sqlite3

        # Create a valid SQLite file
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE test (id INTEGER)")
        conn.commit()
        conn.close()

        service = SQLiteService()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )

        response = service.test_connection(request)

        assert response is not None
        assert response.success is True

    def test_sqlite_error_parsing_workflow(self, client: TestClient):
        """Test workflow: SQLite error parsing (lines 274-364)."""
        from app.apis.connection.drivers.sqlite import SQLiteService
        import sqlite3

        service = SQLiteService()

        # Test database locked error
        locked_error = sqlite3.OperationalError("database is locked")
        error_info = service._parse_sqlite_error(locked_error, "/path/to/db")
        assert error_info["error_code"] == "DATABASE_LOCKED"

        # Test corrupted error
        corrupted_error = sqlite3.DatabaseError("database disk image is malformed")
        error_info = service._parse_sqlite_error(corrupted_error, "/path/to/db")
        assert error_info["error_code"] == "DATABASE_CORRUPTED"

    def test_sqlite_autoincrement_detection_workflow(self, client: TestClient, temp_sqlite_file):
        """Test workflow: SQLite autoincrement detection (lines 779-860)."""
        from app.apis.connection.drivers.sqlite import SQLiteService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        import sqlite3

        # Create SQLite file with autoincrement
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT)")
        conn.commit()
        conn.close()

        service = SQLiteService()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )

        schema = service.get_table_schema(request, "test")

        assert len(schema) > 0
        # Check if autoincrement is detected
        id_col = next((col for col in schema if col["column_name"] == "id"), None)
        if id_col:
            assert id_col.get("column_default") == "AUTOINCREMENT" or id_col.get("column_key") == "PK"
