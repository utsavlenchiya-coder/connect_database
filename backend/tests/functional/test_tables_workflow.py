"""
Functional tests for tables endpoint workflow.

Following Pytest Contribution Guidelines: Functional tests written FIRST.
These tests define the expected user-facing behavior for table listing.
"""

import pytest
import json
from fastapi.testclient import TestClient


@pytest.mark.functional
class TestTablesWorkflow:
    """Functional tests for tables endpoint - user-facing behavior."""
    
    @pytest.mark.asyncio
    async def test_user_can_list_tables_with_sqlite_file(self, client: TestClient, temp_sqlite_file, auth_headers):
        """
        Test workflow: User uploads SQLite file and lists tables.
        
        This functional test defines SQLite-specific behavior:
        1. User uploads SQLite file
        2. System processes file
        3. System returns tables from file
        """
        # Arrange: Create SQLite file with tables
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.execute("CREATE TABLE orders (id INTEGER, user_id INTEGER)")
        conn.commit()
        conn.close()
        
        # Override dependency to simulate SQLite connection from token/request
        from app.main import app
        from app.core.deps import get_current_connection
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        def mock_get_sqlite_connection():
            return DatabaseConnectionRequest(
                database_type=DatabaseType.SQLITE,
                host=temp_sqlite_file,
                port=0,
                username="",
                password=""
            )
            
        app.dependency_overrides[get_current_connection] = mock_get_sqlite_connection
        
        try:
            # Act: User uploads file and requests tables
            with open(temp_sqlite_file, "rb") as f:
                connection_data = {
                    "database_type": "sqlite",
                    "host": temp_sqlite_file
                }
                response = await client.post(
                    "/api/v1/connection/tables",
                    data={"request": json.dumps(connection_data)},
                    files={"file": (temp_sqlite_file, f, "application/x-sqlite3")},
                    headers=auth_headers
                )
            
            # Assert: User receives tables from SQLite file
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert "data" in data
            
        finally:
            app.dependency_overrides = {}

