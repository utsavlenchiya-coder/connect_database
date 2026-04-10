"""
Functional tests for data endpoint workflow.

Following Pytest Contribution Guidelines: Functional tests written FIRST.
These tests define the expected user-facing behavior for table data retrieval.
"""

import pytest
import json
from fastapi.testclient import TestClient


@pytest.mark.functional
class TestDataWorkflow:
    """Functional tests for data endpoint - user-facing behavior."""
    

    @pytest.mark.asyncio
    async def test_user_can_get_table_data_with_sqlite_file(self, client: TestClient, temp_sqlite_file, auth_headers):
        """
        Test workflow: User uploads SQLite file and retrieves table data.
        
        This functional test defines SQLite-specific behavior:
        1. User uploads SQLite file
        2. User requests data from a table
        3. System returns table data
        """
        # Arrange: Create SQLite file with data
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.execute("INSERT INTO users VALUES (1, 'Test User')")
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
            # Act: User uploads file and requests data
            with open(temp_sqlite_file, "rb") as f:
                connection_data = {
                    "database_type": "sqlite",
                    "host": temp_sqlite_file
                }
                response = await client.post(
                    "/api/v1/connection/data",
                    data={
                        "request": json.dumps(connection_data),
                        "table_name": "users",
                        "page": 1,
                        "limit": 10
                    },
                    files={"file": (temp_sqlite_file, f, "application/x-sqlite3")},
                    headers=auth_headers
                )
            
            # Assert: User receives table data
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert "data" in data
            
        finally:
            app.dependency_overrides = {}
    


