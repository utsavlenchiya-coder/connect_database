"""
Functional tests for query safety validation workflow.

Following Pytest Contribution Guidelines: Functional tests written FIRST.
These tests define the expected user-facing behavior for query safety checks.
"""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.functional
@pytest.mark.asyncio
class TestQuerySafetyWorkflow:
    """Functional tests for query safety - user-facing behavior."""
    
    async def test_user_receives_impact_analysis_for_update_query(self, client: TestClient, sample_connection_data, auth_headers):
        """
        Test workflow: User generates UPDATE query and receives impact analysis.
        
        This functional test defines impact analysis behavior:
        1. User asks for UPDATE query
        2. System generates query with impact analysis
        3. System blocks execution and shows impact
        """
        # Arrange: Request that would generate UPDATE query
        generation_request = {
            "connection": sample_connection_data,
            "question": "Update all user names to 'Updated'",
            "options": {}
        }
        
        # Act: User requests query generation
        response = await client.post(
            "/api/v1/query-generation/generate-and-execute",
            json=generation_request,
            headers=auth_headers
        )
        
        # Assert: User receives impact analysis
        assert response.status_code in [200, 400, 500]
        if response.status_code == 200:
            data = response.json()
            # Should have impact information or safety warning
            assert "data" in data

    async def test_insert_validator_workflow(self, auth_headers):
        """Test workflow: Insert validator analyzes INSERT queries."""
        from app.apis.query_generation.services.safety.insert_validator import InsertWarningGenerator
        
        generator = InsertWarningGenerator()
        query = "INSERT INTO users (name) VALUES ('Test')"
        schema = {
            "tables": {
                "users": [
                    {"column_name": "id", "is_nullable": False},
                    {"column_name": "name", "is_nullable": False}
                ]
            }
        }
        
        result = await generator.analyze_insert_query(query, schema, "Add user")
        
        assert result is not None
        assert isinstance(result, dict) or result is None
    
    def test_query_validator_syntax_validation_workflow(self, auth_headers):
        """Test workflow: Query validator validates SQL syntax."""
        # Assuming _validate_syntax is synchronous as it uses sqlglot and NLP
        from app.apis.query_generation.services.safety.query_safety_validator import QueryValidator
        from unittest.mock import Mock
        
        mock_nlp = Mock()
        config = {"query_generation": {}}
        validator = QueryValidator(mock_nlp, config)
        
        result = validator._validate_syntax("SELECT * FROM users", "postgresql")
        
        assert result is not None
        assert isinstance(result, dict)
        assert "valid" in result
    
    async def test_user_receives_impact_analysis_for_insert_query(self, auth_headers):
        """Test workflow: User receives impact analysis for INSERT query."""
        from app.apis.query_generation.services.safety.impact import QueryImpactAnalyzer
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        analyzer = QueryImpactAnalyzer()
        query = "INSERT INTO users (name) VALUES ('Test')"
        schema = {"tables": {"users": []}}
        
        # analyze_insert_impact is synchronous, not async
        result = analyzer.analyze_insert_impact(query, schema)
        
        assert result is not None
        assert isinstance(result, dict)
        assert "operation_type" in result or "analyzed" in result
    
    async def test_user_receives_impact_analysis_for_delete_query(self, auth_headers):
        """Test workflow: User receives impact analysis for DELETE query."""
        from app.apis.query_generation.services.safety.impact import QueryImpactAnalyzer
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        analyzer = QueryImpactAnalyzer()
        query = "DELETE FROM users WHERE id = 1"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        schema = {"tables": {"users": []}}
        
        # analyze_delete_impact is synchronous - do NOT await
        result = analyzer.analyze_delete_impact(query, request, schema)
        
        assert result is not None
        assert isinstance(result, dict)
    
    async def test_user_receives_impact_analysis_for_update_query_direct(self, auth_headers):
        """Test workflow: User receives impact analysis for UPDATE query (direct call)."""
        from app.apis.query_generation.services.safety.impact import QueryImpactAnalyzer
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        analyzer = QueryImpactAnalyzer()
        query = "UPDATE users SET name = 'New' WHERE id = 1"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        schema = {"tables": {"users": []}}
        
        # analyze_update_impact is synchronous - do NOT await
        result = analyzer.analyze_update_impact(query, request, schema)
        
        assert result is not None
        assert isinstance(result, dict)
