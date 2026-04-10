"""
Functional tests for query executor utils workflow.

Tests the complete workflow of using query executor utilities as users would
in real application scenarios.
"""

import pytest
from datetime import datetime
from app.apis.query_executor.utils import (
    detect_query_type,
    format_query_results,
    detect_elasticsearch_delete_preview
)


@pytest.mark.functional
class TestQueryExecutorUtilsWorkflow:
    """Functional tests for query executor utils workflow."""
    
    def test_user_can_detect_query_type_in_workflow(self):
        """
        Test workflow: User executes query and system detects type.
        
        This functional test defines the query type detection workflow:
        1. User provides SQL query
        2. System detects query type
        3. System uses type for safety checks and routing
        """
        # Arrange: Various query types
        queries = [
            ("SELECT * FROM users", "SELECT"),
            ("INSERT INTO users VALUES (1, 'John')", "INSERT"),
            ("UPDATE users SET name = 'Jane'", "UPDATE"),
            ("DELETE FROM users WHERE id = 1", "DELETE"),
            ("CREATE TABLE test (id INT)", "CREATE"),
            ("DROP TABLE test", "DROP"),
            ("ALTER TABLE users ADD COLUMN email TEXT", "ALTER"),
            ("TRUNCATE TABLE users", "TRUNCATE"),
        ]
        
        # Act & Assert: System detects correct type for each query
        for query, expected_type in queries:
            detected_type = detect_query_type(query)
            assert detected_type == expected_type, f"Failed for query: {query}"
    
    def test_user_can_format_query_results_in_workflow(self):
        """
        Test workflow: User executes query and system formats results.
        
        This functional test defines the result formatting workflow:
        1. User executes query
        2. System gets raw results
        3. System formats results for API response
        4. User receives properly formatted JSON
        """
        # Arrange: Query results with various data types
        rows = [
            {"id": 1, "name": "John", "age": 30, "created_at": datetime(2024, 1, 1, 12, 0, 0)},
            {"id": 2, "name": "Jane", "age": 25, "created_at": datetime(2024, 1, 2, 12, 0, 0)},
        ]
        columns = ["id", "name", "age", "created_at"]
        
        # Act: System formats results
        formatted = format_query_results(rows, columns)
        
        # Assert: Results are properly formatted for JSON
        assert len(formatted) == 2
        assert formatted[0]["id"] == 1
        assert formatted[0]["name"] == "John"
        assert isinstance(formatted[0]["created_at"], str)  # Datetime converted to string
        assert "2024-01-01" in formatted[0]["created_at"]
    
    def test_user_receives_warning_for_elasticsearch_delete(self):
        """
        Test workflow: User attempts Elasticsearch DELETE and receives warning.
        
        This functional test defines the Elasticsearch DELETE detection workflow:
        1. User provides Elasticsearch DELETE query
        2. System detects DELETE operation
        3. System returns warnings
        4. User is informed about preview-only mode
        """
        # Arrange: Elasticsearch DELETE query
        delete_query = '{"delete_by_query": {"query": {"match_all": {}}}}'
        
        # Act: System detects DELETE
        is_delete, warnings = detect_elasticsearch_delete_preview(delete_query)
        
        # Assert: System correctly identifies DELETE and provides warnings
        assert is_delete is True
        assert len(warnings) > 0
        assert any("preview" in warning.lower() or "blocked" in warning.lower() for warning in warnings)
    
    def test_user_can_format_results_with_binary_data(self):
        """
        Test workflow: User queries data with binary fields.
        
        This functional test defines the binary data formatting workflow:
        1. User executes query with binary data
        2. System formats binary as base64
        3. User receives JSON-safe representation
        """
        # Arrange: Query results with binary data
        rows = [
            {"id": 1, "name": "test.jpg", "data": b"binary_data_here"},
            {"id": 2, "name": "test.png", "data": bytearray(b"more_binary_data")},
        ]
        columns = ["id", "name", "data"]
        
        # Act: System formats results
        formatted = format_query_results(rows, columns)
        
        # Assert: Binary data is base64 encoded
        assert len(formatted) == 2
        assert isinstance(formatted[0]["data"], str)  # Base64 string
        assert isinstance(formatted[1]["data"], str)  # Base64 string
    
    def test_user_can_format_results_with_none_values(self):
        """
        Test workflow: User queries data with NULL values.
        
        This functional test defines the NULL handling workflow:
        1. User executes query with NULL values
        2. System formats NULL as None
        3. User receives proper JSON representation
        """
        # Arrange: Query results with NULL values
        rows = [
            {"id": 1, "name": "John", "email": None},
            {"id": 2, "name": None, "email": "test@example.com"},
        ]
        columns = ["id", "name", "email"]
        
        # Act: System formats results
        formatted = format_query_results(rows, columns)
        
        # Assert: NULL values are handled correctly
        assert len(formatted) == 2
        assert formatted[0]["email"] is None
        assert formatted[1]["name"] is None
    
    def test_user_can_detect_unknown_query_type(self):
        """
        Test workflow: User provides unrecognized query.
        
        This functional test defines the unknown query handling workflow:
        1. User provides query that doesn't match known types
        2. System detects as UNKNOWN
        3. System handles gracefully
        """
        # Arrange: Unrecognized query
        unknown_query = "SHOW TABLES"
        
        # Act: System detects query type
        detected_type = detect_query_type(unknown_query)
        
        # Assert: System returns UNKNOWN for unrecognized queries
        assert detected_type == "UNKNOWN"
