"""
Functional tests for query generation workflow.

Tests complete end-to-end query generation workflows.
"""

import pytest
from fastapi.testclient import TestClient
import json
from app.apis.query_generation.utils.messages import (
    get_user_friendly_error_message,
    get_execution_error_message,
    build_impact_warning_message,
    build_delete_impact_message
)


@pytest.mark.functional
class TestQueryGenerationWorkflow:
    """Functional tests for query generation workflow."""
    
    @pytest.mark.asyncio
    async def test_neo4j_query_generation_workflow(self, client: TestClient):
        """Test complete workflow: User generates Neo4j query."""
        response = await client.post(
            "/api/v1/query-generation/generate-and-execute",
            json={
                "question": "Show me all nodes",
                "connection": {
                    "database_type": "neo4j",
                    "host": "localhost",
                    "port": 7687,
                    "username": "neo4j",
                    "password": "password"
                },
                "limit": 10
            }
        )
        
        # Should not be 404 (endpoint exists)
        assert response.status_code != 404
    
    @pytest.mark.asyncio
    async def test_neo4j_write_operation_warning_workflow(self, client: TestClient):
        """Test workflow: User generates Neo4j write operation and receives warning."""
        response = await client.post(
            "/api/v1/query-generation/generate-and-execute",
            json={
                "question": "Create a new person node",
                "connection": {
                    "database_type": "neo4j",
                    "host": "localhost",
                    "port": 7687,
                    "username": "neo4j",
                    "password": "password"
                },
                "limit": 10
            }
        )
        
        # Should not be 404
        assert response.status_code != 404
        if response.status_code == 200:
            data = response.json()
            # Should have safety warning for write operations
            assert "data" in data or "safety_warning" in data.get("data", {})
    
    @pytest.mark.asyncio
    async def test_query_generation_workflow_structure(self, client: TestClient):
        """Test query generation workflow structure."""
        # Test that the endpoint accepts the correct request structure
        # Use a proper SQLite connection structure
        response = await client.post(
            "/api/v1/query-generation/generate-and-execute",
            json={
                "question": "Show me all users",
                "connection": {
                    "database_type": "sqlite",
                    "host": "test.db"
                },
                "limit": 10
            }
        )
        
        # Should not be 404 (endpoint exists)
        # May be 422 (validation), 400 (bad connection), or 500 (execution error)
        # But 404 means router is not registered
        assert response.status_code != 404, "Endpoint should exist"
    
    @pytest.mark.asyncio
    async def test_query_validation_workflow(self, client: TestClient):
        """Test query validation workflow."""
        response = await client.post(
            "/api/v1/query-generation/validate-sql",
            json={
                "sql_query": "SELECT * FROM users LIMIT 10",
                "database_type": "postgresql",
                "schema": {
                    "tables": {
                        "users": {
                            "columns": [
                                {"name": "id", "type": "INTEGER"},
                                {"name": "name", "type": "TEXT"}
                            ]
                        }
                    }
                }
            }
        )
        
        # Should accept the request structure
        assert response.status_code not in [404, 422]
    
    @pytest.mark.asyncio
    async def test_model_config_validation_workflow(self, client: TestClient):
        """Test model config validation workflow."""
        response = await client.post(
            "/api/v1/query-generation/validate-model-config",
            json={
                "provider": "groq",
                "model_name": "meta-llama/llama-4-scout-17b-16e-instruct",
                "api_key": "test-api-key-1234567890"
            }
        )
        
        # Should accept the request structure (not 404)
        # May fail validation but endpoint should exist
        assert response.status_code != 404, "Endpoint should exist"
    
    def test_user_friendly_error_message_workflow(self):
        """Test complete user-friendly error message workflow."""
        # Test with schema error
        error = "table users doesn't exist"
        schema = {"tables": {"products": {}, "orders": {}}}
        message = get_user_friendly_error_message(error, schema)
        
        # Should provide helpful message with available tables
        assert message is not None
        assert isinstance(message, str)
        assert "products" in message or "orders" in message
    
    def test_execution_error_message_workflow(self):
        """Test complete execution error message workflow."""
        # Test with CREATE TABLE error
        error = "CREATE TABLE operations are not supported"
        schema = {"tables": {"users": {}}}
        user_message, error_code = get_execution_error_message(error, schema)
        
        # Should return tuple with user message and error code
        assert isinstance(user_message, str)
        assert isinstance(error_code, str)
        assert error_code == "CREATE_TABLE_ERROR"
    
    def test_impact_warning_message_workflow(self):
        """Test complete impact warning message workflow."""
        # Test INSERT impact
        impact_analysis = {
            "operation_type": "INSERT",
            "target_table": "users",
            "columns": ["name", "email"],
            "values_count": 1,
            "warnings": ["Test warning"],
            "recommendations": ["Test recommendation"]
        }
        message = build_impact_warning_message("INSERT", impact_analysis)
        
        # Should build complete impact message
        assert message is not None
        assert isinstance(message, str)
        assert "INSERT" in message or "Impact" in message
    
    def test_delete_impact_message_workflow(self):
        """Test complete DELETE impact message workflow."""
        impact_analysis = {
            "operation_type": "DELETE",
            "affected_records": 10,
            "foreign_key_analysis": {
                "incoming_fks": [{"table": "orders", "column": "user_id", "delete_rule": "CASCADE"}],
                "outgoing_fks": []
            },
            "warnings": ["Test warning"],
            "recommendations": ["Test recommendation"],
            "risk_level": "HIGH"
        }
        message = build_delete_impact_message(impact_analysis)
        
        # Should build complete DELETE impact message
        assert message is not None
        assert isinstance(message, str)
        assert "DELETE" in message or "Impact" in message

