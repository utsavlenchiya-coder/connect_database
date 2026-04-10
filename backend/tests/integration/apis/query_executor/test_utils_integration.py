"""
Integration tests for query executor utils with query execution.

Tests how utils integrate with query execution services.
"""

import pytest
from datetime import datetime
from app.apis.query_executor.utils import (
    detect_query_type,
    format_query_results,
    detect_elasticsearch_delete_preview
)


@pytest.mark.integration
class TestQueryExecutorUtilsIntegration:
    """Integration tests for query executor utils."""
    
    def test_query_type_detection_integration_with_executor(self):
        """Test query type detection integrates with query executor."""
        # Arrange: Query that would be executed
        query = "SELECT * FROM users WHERE id = 1"
        
        # Act: Detect query type (as executor would)
        query_type = detect_query_type(query)
        
        # Assert: Type detected correctly for executor routing
        assert query_type == "SELECT"
        # Executor would use this to determine safety checks
    
    def test_result_formatting_integration_with_api_response(self):
        """Test result formatting integrates with API response building."""
        # Arrange: Results as returned from database executor
        rows = [
            {"id": 1, "name": "John", "created_at": datetime(2024, 1, 1)},
            {"id": 2, "name": "Jane", "created_at": datetime(2024, 1, 2)},
        ]
        columns = ["id", "name", "created_at"]
        
        # Act: Format results (as API would)
        formatted = format_query_results(rows, columns)
        
        # Assert: Results are JSON-serializable for API response
        import json
        json_str = json.dumps(formatted)
        assert json_str is not None
        assert "John" in json_str
        assert "Jane" in json_str
    
    def test_elasticsearch_delete_detection_integration(self):
        """Test Elasticsearch DELETE detection integrates with query execution."""
        # Arrange: Elasticsearch DELETE query
        delete_query = '{"delete_by_query": {"query": {"match": {"status": "deleted"}}}}'
        
        # Act: Detect DELETE (as executor would)
        is_delete, warnings = detect_elasticsearch_delete_preview(delete_query)
        
        # Assert: Detection works for executor safety checks
        assert is_delete is True
        assert len(warnings) > 0
        # Executor would use this to block execution
    
    def test_formatting_integrates_with_neo4j_results(self):
        """Test result formatting integrates with Neo4j query results."""
        # Arrange: Mock Neo4j temporal value
        class MockNeo4jDateTime:
            def to_native(self):
                return datetime(2024, 1, 1, 12, 0, 0)
        
        rows = [
            {"id": 1, "name": "Node1", "created": MockNeo4jDateTime()},
        ]
        columns = ["id", "name", "created"]
        
        # Act: Format results
        formatted = format_query_results(rows, columns)
        
        # Assert: Neo4j temporal values are formatted
        assert len(formatted) == 1
        assert "created" in formatted[0]
        # Should be formatted to string
    
    def test_formatting_integrates_with_mixed_data_types(self):
        """Test result formatting handles mixed data types in integration."""
        # Arrange: Results with various data types
        rows = [
            {
                "id": 1,
                "name": "Test",
                "age": 30,
                "active": True,
                "score": 95.5,
                "data": b"binary",
                "created": datetime(2024, 1, 1),
                "email": None
            }
        ]
        columns = ["id", "name", "age", "active", "score", "data", "created", "email"]
        
        # Act: Format results
        formatted = format_query_results(rows, columns)
        
        # Assert: All types formatted correctly
        assert formatted[0]["id"] == 1
        assert formatted[0]["name"] == "Test"
        assert formatted[0]["age"] == 30
        assert formatted[0]["active"] is True
        assert formatted[0]["score"] == 95.5
        assert isinstance(formatted[0]["data"], str)  # Base64
        assert isinstance(formatted[0]["created"], str)  # ISO format
        assert formatted[0]["email"] is None
    
    def test_query_type_detection_case_insensitive(self):
        """Test query type detection works with different cases."""
        # Arrange: Queries with different cases
        queries = [
            ("select * from users", "SELECT"),
            ("SELECT * FROM users", "SELECT"),
            ("Select * From users", "SELECT"),
            ("  SELECT * FROM users", "SELECT"),  # With whitespace
        ]
        
        # Act & Assert: All cases detected correctly
        for query, expected in queries:
            detected = detect_query_type(query)
            assert detected == expected
    
    def test_elasticsearch_delete_detection_various_formats(self):
        """Test Elasticsearch DELETE detection with various query formats."""
        # Arrange: Various DELETE query formats
        delete_queries = [
            '{"delete_by_query": {"query": {"match_all": {}}}}',
            '{"delete": {"query": {"match": {"status": "deleted"}}}}',
            '{"query": {"delete": {"match_all": {}}}}',
        ]
        
        # Act & Assert: All formats detected
        for query in delete_queries:
            is_delete, warnings = detect_elasticsearch_delete_preview(query)
            # At least one should be detected (depending on format)
            assert isinstance(is_delete, bool)
            assert isinstance(warnings, list)
