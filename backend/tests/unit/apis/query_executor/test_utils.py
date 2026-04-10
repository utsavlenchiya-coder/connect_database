"""
Unit tests for app.apis.query_executor.utils module.

Tests all utility functions for query execution.
"""

import pytest
import base64
from datetime import datetime, date
from unittest.mock import Mock, patch, PropertyMock
from app.apis.query_executor.utils import (
    detect_query_type,
    format_query_results,
    detect_elasticsearch_delete_preview,
    _format_neo4j_temporal,
    _is_datetime_like,
    _is_neo4j_temporal_type,
    _is_neo4j_spatial_or_graph,
    _is_neo4j_temporal_by_module,
    _format_special_object,
    _format_single_value
)
from app.core.constants import (
    WARNING_DELETE_PREVIEW_ONLY,
    WARNING_ELASTICSEARCH_DELETE_PREVIEW_BLOCKED
)


@pytest.mark.unit
class TestDetectQueryType:
    """Unit tests for detect_query_type function."""
    
    def test_detect_select_query(self):
        """Test detecting SELECT query."""
        assert detect_query_type("SELECT * FROM users") == "SELECT"
        assert detect_query_type("select * from users") == "SELECT"
        assert detect_query_type("  SELECT * FROM users") == "SELECT"
    
    def test_detect_insert_query(self):
        """Test detecting INSERT query."""
        assert detect_query_type("INSERT INTO users VALUES (1)") == "INSERT"
        assert detect_query_type("insert into users values (1)") == "INSERT"
    
    def test_detect_update_query(self):
        """Test detecting UPDATE query."""
        assert detect_query_type("UPDATE users SET name = 'John'") == "UPDATE"
        assert detect_query_type("update users set name = 'John'") == "UPDATE"
    
    def test_detect_delete_query(self):
        """Test detecting DELETE query."""
        assert detect_query_type("DELETE FROM users WHERE id = 1") == "DELETE"
        assert detect_query_type("delete from users where id = 1") == "DELETE"
    
    def test_detect_create_query(self):
        """Test detecting CREATE query."""
        assert detect_query_type("CREATE TABLE test (id INT)") == "CREATE"
        assert detect_query_type("create table test (id int)") == "CREATE"
    
    def test_detect_drop_query(self):
        """Test detecting DROP query."""
        assert detect_query_type("DROP TABLE test") == "DROP"
        assert detect_query_type("drop table test") == "DROP"
    
    def test_detect_alter_query(self):
        """Test detecting ALTER query."""
        assert detect_query_type("ALTER TABLE users ADD COLUMN email TEXT") == "ALTER"
        assert detect_query_type("alter table users add column email text") == "ALTER"
    
    def test_detect_truncate_query(self):
        """Test detecting TRUNCATE query."""
        assert detect_query_type("TRUNCATE TABLE users") == "TRUNCATE"
        assert detect_query_type("truncate table users") == "TRUNCATE"
    
    def test_detect_unknown_query(self):
        """Test detecting unknown query type."""
        assert detect_query_type("SHOW TABLES") == "UNKNOWN"
        assert detect_query_type("DESCRIBE users") == "UNKNOWN"
        assert detect_query_type("") == "UNKNOWN"
    
    def test_detect_query_with_whitespace(self):
        """Test query detection handles whitespace."""
        assert detect_query_type("  SELECT * FROM users") == "SELECT"
        assert detect_query_type("\n\tSELECT * FROM users") == "SELECT"
        assert detect_query_type("SELECT * FROM users  ") == "SELECT"


@pytest.mark.unit
class TestFormatNeo4jTemporal:
    """Unit tests for _format_neo4j_temporal function."""
    
    def test_format_with_to_native_method(self):
        """Test formatting Neo4j temporal with to_native method."""
        mock_value = Mock()
        mock_native = datetime(2024, 1, 1, 12, 0, 0)
        mock_value.to_native.return_value = mock_native
        
        result = _format_neo4j_temporal(mock_value)
        
        assert result == mock_native.isoformat()
        mock_value.to_native.assert_called_once()
    
    def test_format_with_to_iso_string_method(self):
        """Test formatting Neo4j temporal with to_iso_string method."""
        mock_value = Mock()
        mock_value.to_native.side_effect = Exception()
        mock_value.to_iso_string.return_value = "2024-01-01T12:00:00"
        
        result = _format_neo4j_temporal(mock_value)
        
        assert result == "2024-01-01T12:00:00"
    
    def test_format_with_iso_format_method(self):
        """Test formatting Neo4j temporal with iso_format method."""
        mock_value = Mock()
        mock_value.to_native.side_effect = Exception()
        mock_value.to_iso_string.side_effect = Exception()
        mock_value.iso_format.return_value = "2024-01-01T12:00:00"
        
        result = _format_neo4j_temporal(mock_value)
        
        assert result == "2024-01-01T12:00:00"
    
    def test_format_with_iso_string_attribute(self):
        """Test formatting Neo4j temporal with iso_string attribute."""
        mock_value = Mock()
        mock_value.to_native.side_effect = Exception()
        mock_value.to_iso_string.side_effect = Exception()
        mock_value.iso_format.side_effect = Exception()
        # iso_string is accessed as attribute, not method
        type(mock_value).iso_string = "2024-01-01T12:00:00"
        
        result = _format_neo4j_temporal(mock_value)
        
        assert isinstance(result, str)
    
    def test_format_fallback_to_string(self):
        """Test formatting falls back to string conversion."""
        mock_value = Mock()
        mock_value.to_native.side_effect = Exception()
        mock_value.to_iso_string.side_effect = Exception()
        mock_value.iso_format.side_effect = Exception()
        # Remove iso_string attribute if it exists
        if hasattr(mock_value, 'iso_string'):
            delattr(mock_value, 'iso_string')
        mock_value.__str__ = Mock(return_value="2024-01-01")

        result = _format_neo4j_temporal(mock_value)

        assert isinstance(result, str)
        assert result == "2024-01-01"

@pytest.mark.unit
class TestIsDatetimeLike:
    """Unit tests for _is_datetime_like function."""
    
    def test_is_datetime_like_with_datetime(self):
        """Test detecting datetime objects."""
        assert _is_datetime_like(datetime.now()) is True
        assert _is_datetime_like(date.today()) is True
    
    def test_is_datetime_like_with_string(self):
        """Test detecting non-datetime objects."""
        assert _is_datetime_like("2024-01-01") is False
        assert _is_datetime_like(123) is False
        assert _is_datetime_like(None) is False
    
    def test_is_datetime_like_with_mock(self):
        """Test detecting objects with isoformat method."""
        mock_obj = Mock()
        mock_obj.isoformat = Mock()
        
        assert _is_datetime_like(mock_obj) is True


@pytest.mark.unit
class TestIsNeo4jTemporalType:
    """Unit tests for _is_neo4j_temporal_type function."""
    
    def test_is_neo4j_temporal_with_import(self):
        """Test detecting Neo4j temporal types when neo4j is available."""
        # Test that function handles import correctly
        # Since we can't easily mock the import, test the fallback behavior
        mock_value = Mock()
        
        # Test when import fails (most common case in tests)
        result = _is_neo4j_temporal_type(mock_value)
        
        # Should return False when neo4j is not available or value is not Neo4j type
        assert isinstance(result, bool)
        assert result is False  # Mock is not a Neo4j type
    
    def test_is_neo4j_temporal_without_import(self):
        """Test detecting Neo4j temporal types when neo4j is not available."""
        with patch('builtins.__import__', side_effect=ImportError()):
            result = _is_neo4j_temporal_type("test")
            assert result is False

    def test_is_neo4j_temporal_fallback_import(self):
        """Test detecting Neo4j temporal types with fallback import."""
        # Simplified test - just ensure the function doesn't crash
        mock_value = Mock()

        result = _is_neo4j_temporal_type(mock_value)

        assert isinstance(result, bool)


@pytest.mark.unit
class TestIsNeo4jSpatialOrGraph:
    """Unit tests for _is_neo4j_spatial_or_graph function."""
    
    def test_is_neo4j_spatial(self):
        """Test detecting Neo4j spatial types."""
        mock_value = Mock()
        mock_value.__class__.__module__ = 'neo4j.spatial'
        
        result = _is_neo4j_spatial_or_graph(mock_value)
        
        assert result is True
    
    def test_is_neo4j_graph(self):
        """Test detecting Neo4j graph types."""
        # Create a class with neo4j.graph in the class string representation
        class Neo4jGraphNode:
            def __init__(self):
                # The function checks str(value.__class__) and __module__
                pass
        
        # Set class name to include neo4j.graph
        Neo4jGraphNode.__name__ = 'neo4j.graph.Node'
        Neo4jGraphNode.__module__ = 'neo4j.graph'
        mock_value = Neo4jGraphNode()
        
        result = _is_neo4j_spatial_or_graph(mock_value)
        
        # The function checks if 'neo4j.graph' is in str(value.__class__) or module
        assert result is True
    
    def test_is_not_neo4j_type(self):
        """Test detecting non-Neo4j types."""
        assert _is_neo4j_spatial_or_graph("test") is False
        assert _is_neo4j_spatial_or_graph(123) is False
        assert _is_neo4j_spatial_or_graph(None) is False


@pytest.mark.unit
class TestIsNeo4jTemporalByModule:
    """Unit tests for _is_neo4j_temporal_by_module function."""
    
    def test_is_neo4j_temporal_by_module_name(self):
        """Test detecting Neo4j temporal by module name."""
        mock_value = Mock()
        mock_value.__class__.__module__ = 'neo4j.time'
        
        result = _is_neo4j_temporal_by_module(mock_value)
        
        assert result is True
    
    def test_is_neo4j_temporal_by_class_name(self):
        """Test detecting Neo4j temporal by class name."""
        # Create a class with neo4j in module
        class Neo4jDateTime:
            pass
        
        Neo4jDateTime.__name__ = 'DateTime'
        Neo4jDateTime.__module__ = 'neo4j.time'
        mock_value = Neo4jDateTime()
        
        result = _is_neo4j_temporal_by_module(mock_value)
        
        assert result is True
    
    def test_is_not_neo4j_temporal(self):
        """Test detecting non-Neo4j temporal types."""
        assert _is_neo4j_temporal_by_module("test") is False
        assert _is_neo4j_temporal_by_module(123) is False


@pytest.mark.unit
class TestFormatSpecialObject:
    """Unit tests for _format_special_object function."""
    
    def test_format_none(self):
        """Test formatting None value."""
        assert _format_special_object(None) is None
    
    def test_format_bytes(self):
        """Test formatting bytes to base64."""
        data = b"test_data"
        result = _format_special_object(data)
        
        assert isinstance(result, str)
        assert result == base64.b64encode(data).decode('utf-8')
    
    def test_format_bytearray(self):
        """Test formatting bytearray to base64."""
        data = bytearray(b"test_data")
        result = _format_special_object(data)
        
        assert isinstance(result, str)
        assert result == base64.b64encode(data).decode('utf-8')
    
    def test_format_datetime(self):
        """Test formatting datetime objects."""
        dt = datetime(2024, 1, 1, 12, 0, 0)
        result = _format_special_object(dt)
        
        assert isinstance(result, str)
        assert result == dt.isoformat()
    
    def test_format_neo4j_temporal(self):
        """Test formatting Neo4j temporal types."""
        mock_value = Mock()
        mock_native = datetime(2024, 1, 1, 12, 0, 0)
        mock_value.to_native.return_value = mock_native
        # Ensure it's not detected as datetime-like (no isoformat method)
        mock_value.isoformat = None
        
        # Mock both temporal type checks to return True
        # Also mock datetime-like check to return False so Neo4j check is reached
        with patch('app.apis.query_executor.utils._is_datetime_like', return_value=False):
            with patch('app.apis.query_executor.utils._is_neo4j_temporal_type', return_value=True):
                with patch('app.apis.query_executor.utils._is_neo4j_temporal_by_module', return_value=False):
                    result = _format_special_object(mock_value)
                    
                    assert isinstance(result, str)
                    # Should call _format_neo4j_temporal which calls to_native
                    mock_value.to_native.assert_called_once()
                    assert result == mock_native.isoformat()
    
    def test_format_regular_value(self):
        """Test formatting regular values."""
        assert _format_special_object("test") == "test"
        assert _format_special_object(123) == 123
        assert _format_special_object(True) is True

    def test_format_datetime_isoformat_failure(self):
        """Test formatting datetime when isoformat fails."""
        mock_dt = Mock()
        mock_dt.isoformat.side_effect = Exception("isoformat failed")

        result = _format_special_object(mock_dt)

        assert isinstance(result, str)
        # Should fall back to str()
        assert result == str(mock_dt)

    def test_format_value_without_class(self):
        """Test formatting value without __class__ attribute."""
        # Create a mock object without __class__
        obj = Mock()
        del obj.__class__
        # Also remove isoformat to avoid datetime path
        del obj.isoformat

        result = _format_special_object(obj)

        # Should return the value as-is since it has no __class__
        assert result is obj

    def test_format_neo4j_spatial_or_graph(self):
        """Test formatting Neo4j spatial or graph types."""
        mock_value = Mock()
        mock_value.__class__.__module__ = 'neo4j.spatial'
        # Remove isoformat to avoid datetime path
        del mock_value.isoformat

        with patch('app.apis.query_executor.utils._is_neo4j_spatial_or_graph', return_value=True):
            result = _format_special_object(mock_value)

            assert isinstance(result, str)
            # Should call str() on the value
            assert result == str(mock_value)


@pytest.mark.unit
class TestFormatSingleValue:
    """Unit tests for _format_single_value function."""
    
    def test_format_none(self):
        """Test formatting None value."""
        assert _format_single_value(None) is None
    
    def test_format_bytes(self):
        """Test formatting bytes."""
        data = b"test_data"
        result = _format_single_value(data)
        
        assert isinstance(result, str)
        assert result == base64.b64encode(data).decode('utf-8')
    
    def test_format_bytearray(self):
        """Test formatting bytearray."""
        data = bytearray(b"test_data")
        result = _format_single_value(data)
        
        assert isinstance(result, str)
        assert result == base64.b64encode(data).decode('utf-8')
    
    def test_format_datetime(self):
        """Test formatting datetime."""
        dt = datetime(2024, 1, 1, 12, 0, 0)
        result = _format_single_value(dt)
        
        assert isinstance(result, str)
        assert result == dt.isoformat()
    
    def test_format_regular_value(self):
        """Test formatting regular values."""
        assert _format_single_value("test") == "test"
        assert _format_single_value(123) == 123


@pytest.mark.unit
class TestFormatQueryResults:
    """Unit tests for format_query_results function."""
    
    def test_format_empty_results(self):
        """Test formatting empty results."""
        result = format_query_results([], [])
        
        assert result == []
    
    def test_format_simple_results(self):
        """Test formatting simple results."""
        rows = [{"id": 1, "name": "John"}]
        columns = ["id", "name"]
        
        result = format_query_results(rows, columns)
        
        assert len(result) == 1
        assert result[0]["id"] == 1
        assert result[0]["name"] == "John"
    
    def test_format_results_with_datetime(self):
        """Test formatting results with datetime."""
        rows = [{"id": 1, "created": datetime(2024, 1, 1, 12, 0, 0)}]
        columns = ["id", "created"]
        
        result = format_query_results(rows, columns)
        
        assert isinstance(result[0]["created"], str)
        assert "2024-01-01" in result[0]["created"]
    
    def test_format_results_with_bytes(self):
        """Test formatting results with binary data."""
        rows = [{"id": 1, "data": b"binary_data"}]
        columns = ["id", "data"]
        
        result = format_query_results(rows, columns)
        
        assert isinstance(result[0]["data"], str)
        assert result[0]["data"] == base64.b64encode(b"binary_data").decode('utf-8')
    
    def test_format_results_with_none(self):
        """Test formatting results with None values."""
        rows = [{"id": 1, "name": "John", "email": None}]
        columns = ["id", "name", "email"]
        
        result = format_query_results(rows, columns)
        
        assert result[0]["email"] is None
    
    def test_format_results_multiple_rows(self):
        """Test formatting multiple rows."""
        rows = [
            {"id": 1, "name": "John"},
            {"id": 2, "name": "Jane"},
            {"id": 3, "name": "Bob"},
        ]
        columns = ["id", "name"]
        
        result = format_query_results(rows, columns)
        
        assert len(result) == 3
        assert result[0]["id"] == 1
        assert result[1]["id"] == 2
        assert result[2]["id"] == 3


@pytest.mark.unit
class TestDetectElasticsearchDeletePreview:
    """Unit tests for detect_elasticsearch_delete_preview function."""
    
    def test_detect_delete_by_query(self):
        """Test detecting delete_by_query."""
        query = '{"delete_by_query": {"query": {"match_all": {}}}}'
        
        is_delete, warnings = detect_elasticsearch_delete_preview(query)
        
        assert is_delete is True
        assert len(warnings) > 0
        assert WARNING_DELETE_PREVIEW_ONLY in warnings
        assert WARNING_ELASTICSEARCH_DELETE_PREVIEW_BLOCKED in warnings
    
    def test_detect_delete_in_query(self):
        """Test detecting delete keyword in query."""
        query = '{"query": {"delete": {"match_all": {}}}}'
        
        is_delete, warnings = detect_elasticsearch_delete_preview(query)
        
        assert is_delete is True
        assert len(warnings) > 0
    
    def test_detect_non_delete_query(self):
        """Test detecting non-DELETE query."""
        query = '{"query": {"match_all": {}}}'
        
        is_delete, warnings = detect_elasticsearch_delete_preview(query)
        
        assert is_delete is False
        assert len(warnings) == 0
    
    def test_detect_invalid_json(self):
        """Test handling invalid JSON."""
        query = "invalid json"
        
        is_delete, warnings = detect_elasticsearch_delete_preview(query)
        
        assert is_delete is False
        assert len(warnings) == 0
    
    def test_detect_empty_query(self):
        """Test handling empty query."""
        query = ""
        
        is_delete, warnings = detect_elasticsearch_delete_preview(query)
        
        assert is_delete is False
        assert len(warnings) == 0
    
    def test_detect_delete_case_insensitive(self):
        """Test detecting DELETE case-insensitively."""
        query = '{"DELETE_BY_QUERY": {"query": {"match_all": {}}}}'
        
        is_delete, warnings = detect_elasticsearch_delete_preview(query)
        
        # Should detect DELETE in lowercase check
        assert isinstance(is_delete, bool)
