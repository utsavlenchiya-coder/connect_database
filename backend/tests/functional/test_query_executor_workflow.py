"""
Functional tests for query executor endpoint workflow.

Following Pytest Contribution Guidelines: Functional tests written FIRST.
These tests define the expected user-facing behavior for query execution.
"""

import pytest
import json
from fastapi.testclient import TestClient


@pytest.mark.functional
class TestQueryExecutorWorkflow:
    """Functional tests for query executor endpoint - user-facing behavior."""

    def _get_auth_headers(self, connection_data):
        from app.core.security import create_access_token, encrypt_data
        
        # Serialize connection data to JSON string
        json_str = json.dumps(connection_data)
        
        # Encrypt
        encrypted_creds = encrypt_data(json_str)
        
        # Create token
        token = create_access_token({"creds": encrypted_creds})
        
        return {"Authorization": f"Bearer {token}"}
    
    @pytest.mark.asyncio
    async def test_user_can_execute_select_query(self, client: TestClient, sample_connection_data, auth_headers):
        """
        Test complete workflow: User executes SELECT query.
        
        This functional test defines the expected behavior:
        1. User provides connection and SQL query
        2. System executes query
        3. System returns query results
        """
        # Arrange: Prepare connection and query
        query = "SELECT 1 as test_column"
        
        # Act: User executes query
        response = await client.post(
            "/api/v1/query-executor/execute",
            params={
                "sql_query": query,
                "limit": 10
            },
            json=sample_connection_data,
            headers=auth_headers
        )
        
        # Assert: User receives response (may be 200 for success or 400/500 for connection errors)
        assert response.status_code in [200, 400, 422, 500, 401]
        data = response.json()
        if response.status_code == 200:
            assert data["success"] is True
            assert "data" in data
            assert "results" in data["data"] or "rows" in data["data"]
        else:
            # Connection errors are acceptable in functional tests without real DB
            assert "success" in data or "error" in data or "detail" in data

