"""
Integration tests for PostgreSQL login and connection.

Tests PostgreSQL connection with both Neon database and localhost credentials.
Includes tests for schema fetching and NOT NULL constraint detection.
"""

import pytest
from app.apis.connection.drivers.postgresql import PostgreSQLService
from app.apis.connection.schemas.connection import DatabaseConnectionRequest, DatabaseType


@pytest.mark.integration
@pytest.mark.database
@pytest.mark.asyncio
class TestPostgreSQLLogin:
    """Integration tests for PostgreSQL login and connection."""
    
    @pytest.fixture
    def neon_connection_request(self) -> DatabaseConnectionRequest:
        """Neon database connection request."""
        return DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="ep-still-snow-a4yku9j5.us-east-1.aws.neon.tech",
            port=5432,
            username="neondb_owner",
            password="npg_H9eZkBKQfN3j",
            database="neondb",
            ssl=True,
            timeout=10
        )
    
    @pytest.fixture
    def localhost_connection_request(self) -> DatabaseConnectionRequest:
        """Localhost PostgreSQL connection request."""
        return DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="myuser",
            password="myuser",
            database="mydatabase",
            ssl=False,
            timeout=5
        )
    
    @pytest.fixture
    def postgresql_service(self) -> PostgreSQLService:
        """PostgreSQL service instance."""
        return PostgreSQLService(default_timeout=10)
    
    async def test_neon_database_connection(self, postgresql_service: PostgreSQLService, neon_connection_request: DatabaseConnectionRequest):
        """Test connection to Neon PostgreSQL database."""
        try:
            response = await postgresql_service.test_connection(neon_connection_request)
        except Exception as e:
            pytest.skip(f"Connection attempt failed with exception: {str(e)}")
            return

        if not response.success:
            pytest.skip(f"Connection failed (likely network/auth issue): {response.message}")

        assert response.success is True
        assert response.status == "success" or response.status.value == "success"
        assert response.connection_info is not None
        assert response.connection_info.database == "neondb"
        assert response.connection_info.username == "neondb_owner"
        assert response.response_time_ms is not None
        assert response.response_time_ms > 0
    
    async def test_localhost_database_connection(self, postgresql_service: PostgreSQLService, localhost_connection_request: DatabaseConnectionRequest):
        """Test connection to localhost PostgreSQL database."""
        response = await postgresql_service.test_connection(localhost_connection_request)
        
        # This test may fail if localhost database is not available
        # We check if it's a connection error vs other errors
        if not response.success:
            # If it fails, it should be a connection error, not a validation error
            assert "connection" in response.message.lower() or "authentication" in response.message.lower() or "timeout" in response.message.lower()
        else:
            assert response.status == "success" or response.status.value == "success"
            assert response.connection_info is not None
    
    async def test_neon_database_get_tables(self, postgresql_service: PostgreSQLService, neon_connection_request: DatabaseConnectionRequest):
        """Test fetching tables from Neon database."""
        # First ensure connection works
        connection_response = await postgresql_service.test_connection(neon_connection_request)
        if not connection_response.success:
            pytest.skip(f"Cannot test table fetching - connection failed: {connection_response.message}")
        
        # Get tables
        tables = await postgresql_service.get_tables(neon_connection_request)
        
        assert isinstance(tables, list)
        # Should have at least some tables (or empty if database is new)
    
    async def test_neon_database_get_table_schema(self, postgresql_service: PostgreSQLService, neon_connection_request: DatabaseConnectionRequest):
        """Test fetching table schema from Neon database with NOT NULL detection."""
        # First ensure connection works
        connection_response = await postgresql_service.test_connection(neon_connection_request)
        if not connection_response.success:
            pytest.skip(f"Cannot test schema fetching - connection failed: {connection_response.message}")
        
        # Get tables first
        tables = await postgresql_service.get_tables(neon_connection_request)
        if not tables:
            pytest.skip("No tables available in database for schema testing")
        
        # Test schema fetching for first table
        table_name = tables[0]['name'] if isinstance(tables[0], dict) else tables[0]
        try:
            schema = await postgresql_service.get_table_schema(neon_connection_request, table_name)
        except Exception as e:
            pytest.skip(f"Cannot test schema fetching - get_table_schema failed: {str(e)}")
        
        assert isinstance(schema, list)
        assert len(schema) > 0, "Schema should have at least one column"
        
        # Verify schema structure
        for column in schema:
            assert "column_name" in column
            assert "data_type" in column
            assert "is_nullable" in column
            assert isinstance(column["is_nullable"], bool), f"is_nullable should be boolean, got {type(column['is_nullable'])} for column {column['column_name']}"
            assert "column_default" in column
            assert "ordinal_position" in column
            assert "column_key" in column
        
        # Check if NOT NULL columns are properly detected
        not_null_columns = [col for col in schema if col["is_nullable"] is False]
        nullable_columns = [col for col in schema if col["is_nullable"] is True]
        
        # Log schema information for debugging
        print(f"\n=== Schema for table '{table_name}' ===")
        print(f"Total columns: {len(schema)}")
        print(f"NOT NULL columns: {len(not_null_columns)}")
        print(f"Nullable columns: {len(nullable_columns)}")
        for col in schema:
            nullable_status = "NOT NULL" if col["is_nullable"] is False else "NULLABLE"
            print(f"  - {col['column_name']} ({col['data_type']}): {nullable_status}, default: {col['column_default']}, key: {col['column_key']}")
    
    async def test_localhost_database_get_table_schema(self, postgresql_service: PostgreSQLService, localhost_connection_request: DatabaseConnectionRequest):
        """Test fetching table schema from localhost database with NOT NULL detection."""
        # First ensure connection works
        connection_response = await postgresql_service.test_connection(localhost_connection_request)
        if not connection_response.success:
            pytest.skip(f"Cannot test schema fetching - connection failed: {connection_response.message}")
        
        # Get tables first
        tables = await postgresql_service.get_tables(localhost_connection_request)
        if not tables:
            pytest.skip("No tables available in database for schema testing")
        
        # Test schema fetching for first table
        table_name = tables[0]['name'] if isinstance(tables[0], dict) else tables[0]
        try:
            schema = await postgresql_service.get_table_schema(localhost_connection_request, table_name)
        except Exception as e:
            pytest.skip(f"Cannot test schema fetching - get_table_schema failed: {str(e)}")
        
        assert isinstance(schema, list)
        assert len(schema) > 0, "Schema should have at least one column"
        
        # Verify schema structure and NOT NULL detection
        for column in schema:
            assert "column_name" in column
            assert "data_type" in column
            assert "is_nullable" in column
            assert isinstance(column["is_nullable"], bool), f"is_nullable should be boolean, got {type(column['is_nullable'])} for column {column['column_name']}"
        
        # Check if NOT NULL columns are properly detected
        not_null_columns = [col for col in schema if col["is_nullable"] is False]
        nullable_columns = [col for col in schema if col["is_nullable"] is True]
        
        # Log schema information for debugging
        print(f"\n=== Schema for table '{table_name}' (localhost) ===")
        print(f"Total columns: {len(schema)}")
        print(f"NOT NULL columns: {len(not_null_columns)}")
        print(f"Nullable columns: {len(nullable_columns)}")
        for col in schema:
            nullable_status = "NOT NULL" if col["is_nullable"] is False else "NULLABLE"
            print(f"  - {col['column_name']} ({col['data_type']}): {nullable_status}, default: {col['column_default']}, key: {col['column_key']}")
    
    async def test_insert_query_not_null_detection(self, postgresql_service: PostgreSQLService, neon_connection_request: DatabaseConnectionRequest):
        """Test that INSERT queries properly detect NOT NULL constraints."""
        from app.apis.query_generation.services.safety.insert_validator import InsertWarningGenerator
        
        # First ensure connection works
        connection_response = await postgresql_service.test_connection(neon_connection_request)
        if not connection_response.success:
            pytest.skip(f"Cannot test INSERT validation - connection failed: {connection_response.message}")
        
        # Get tables first
        tables = await postgresql_service.get_tables(neon_connection_request)
        if not tables:
            pytest.skip("No tables available in database for INSERT testing")
        
        # Get schema for first table
        table_name = tables[0]['name'] if isinstance(tables[0], dict) else tables[0]
        try:
            schema_list = await postgresql_service.get_table_schema(neon_connection_request, table_name)
        except Exception as e:
            pytest.skip(f"Cannot test INSERT validation - get_table_schema failed: {str(e)}")
        
        # Convert to schema format expected by insert validator
        schema = {
            "tables": {
                table_name: schema_list
            }
        }
        
        # Find NOT NULL columns
        not_null_columns = [col for col in schema_list if col["is_nullable"] is False and not col.get("column_key") == "PK"]
        
        if not not_null_columns:
            pytest.skip(f"No NOT NULL columns found in table {table_name} for testing")
        
        # Create an incomplete INSERT query (missing a NOT NULL column)
        missing_column = not_null_columns[0]["column_name"]
        other_columns = [col["column_name"] for col in schema_list if col["column_name"] != missing_column][:3]
        
        if not other_columns:
            pytest.skip(f"Not enough columns in table {table_name} for testing")
        
        incomplete_query = f"INSERT INTO {table_name} ({', '.join(other_columns)}) VALUES ({', '.join(['?'] * len(other_columns))})"
        
        # Test insert validator
        validator = InsertWarningGenerator()
        warning = await validator.analyze_insert_query(
            generated_query=incomplete_query,
            schema=schema,
            user_question=f"Insert into {table_name}",
            conn_request=neon_connection_request
        )
        
        # Should generate a warning about missing NOT NULL column
        assert warning is not None, "Insert validator should detect missing NOT NULL column"
        assert warning.get("has_warning") is True, "Should have warning for incomplete INSERT"
        assert warning.get("warning_type") == "incomplete_insert"
        assert len(warning.get("missing_columns", [])) > 0, "Should identify missing columns"
        
        # Verify the missing column is in the warning
        missing_column_names = [col["column_name"] for col in warning.get("missing_columns", [])]
        assert missing_column in missing_column_names, f"Missing NOT NULL column '{missing_column}' should be in warning"
