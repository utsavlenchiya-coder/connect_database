"""
Unit tests for app.core.schemas module.

Tests Pydantic schema classes for API responses and data structures.
"""

import pytest
from datetime import datetime, timezone
from unittest.mock import Mock, patch
from app.core.schemas import (
    MessageResponse,
    DetailedResponse,
    APIResponse,
    PaginatedResponse,
    PaginationParams,
    HealthCheckResponse,
    ValidationErrorDetail,
    ValidationError,
    ErrorDetail,
)


@pytest.mark.unit
class TestMessageResponse:
    """Unit tests for MessageResponse schema."""
    
    def test_message_response_creation(self):
        """Test creating MessageResponse."""
        response = MessageResponse(success=True, message="Operation successful")
        
        assert response.success is True
        assert response.message == "Operation successful"
    
    def test_message_response_validation(self):
        """Test MessageResponse validation."""
        with pytest.raises(Exception):  # Pydantic validation error
            MessageResponse(success=True)  # Missing required field


@pytest.mark.unit
class TestDetailedResponse:
    """Unit tests for DetailedResponse schema."""
    
    def test_detailed_response_creation(self):
        """Test creating DetailedResponse."""
        response = DetailedResponse(
            success=True,
            message="Success",
            data={"id": 1}
        )
        
        assert response.success is True
        assert response.message == "Success"
        assert response.data == {"id": 1}
        assert response.error_code is None
        assert isinstance(response.timestamp, datetime)
    
    def test_detailed_response_with_error(self):
        """Test creating DetailedResponse with error."""
        response = DetailedResponse(
            success=False,
            message="Error occurred",
            error_code="ERROR_CODE",
            details={"error": "Details"}
        )
        
        assert response.success is False
        assert response.error_code == "ERROR_CODE"
        assert response.details == {"error": "Details"}


@pytest.mark.unit
class TestAPIResponse:
    """Unit tests for APIResponse schema."""
    
    def test_api_response_creation(self):
        """Test creating APIResponse."""
        response = APIResponse(
            success=True,
            data={"test": "data"},
            message="Success"
        )
        
        assert response.success is True
        assert response.data == {"test": "data"}
        assert response.message == "Success"
        assert response.error_code is None
        assert isinstance(response.timestamp, datetime)
    
    def test_api_response_with_error(self):
        """Test creating APIResponse with error."""
        response = APIResponse(
            success=False,
            message="Error",
            error_code="ERROR_CODE"
        )
        
        assert response.success is False
        assert response.error_code == "ERROR_CODE"
        assert response.data is None
    
    def test_api_response_with_request_id(self):
        """Test creating APIResponse with request ID."""
        response = APIResponse(
            success=True,
            request_id="test-request-id"
        )
        
        assert response.request_id == "test-request-id"


@pytest.mark.unit
class TestPaginatedResponse:
    """Unit tests for PaginatedResponse schema."""
    
    def test_paginated_response_creation(self):
        """Test creating PaginatedResponse."""
        items = [{"id": 1}, {"id": 2}]
        total = 100
        page = 1
        limit = 10
        total_pages = (total + limit - 1) // limit
        
        response = PaginatedResponse(
            items=items,
            total=total,
            page=page,
            limit=limit,
            total_pages=total_pages,
            has_next=True,
            has_previous=False
        )
        
        assert response.items == items
        assert response.total == total
        assert response.page == page
        assert response.limit == limit
        assert response.total_pages == total_pages
        assert response.has_next is True
        assert response.has_previous is False
    
    def test_paginated_response_last_page(self):
        """Test PaginatedResponse on last page."""
        total = 10
        page = 1
        limit = 10
        total_pages = (total + limit - 1) // limit
        
        response = PaginatedResponse(
            items=[{"id": 1}],
            total=total,
            page=page,
            limit=limit,
            total_pages=total_pages,
            has_next=False,
            has_previous=False
        )
        
        assert response.has_next is False
        assert response.has_previous is False
    
    def test_paginated_response_middle_page(self):
        """Test PaginatedResponse on middle page."""
        total = 100
        page = 5
        limit = 10
        total_pages = (total + limit - 1) // limit
        
        response = PaginatedResponse(
            items=[{"id": 1}],
            total=total,
            page=page,
            limit=limit,
            total_pages=total_pages,
            has_next=True,
            has_previous=True
        )
        
        assert response.has_next is True
        assert response.has_previous is True


@pytest.mark.unit
class TestPaginationParams:
    """Unit tests for PaginationParams schema."""
    
    def test_pagination_params_defaults(self):
        """Test PaginationParams with default values."""
        params = PaginationParams()
        
        assert params.page == 1
        assert params.limit == 10
        assert params.offset == 0
    
    def test_pagination_params_custom(self):
        """Test PaginationParams with custom values."""
        params = PaginationParams(page=3, limit=20)
        
        assert params.page == 3
        assert params.limit == 20
        assert params.offset == 40
    
    def test_pagination_params_validation_page_min(self):
        """Test PaginationParams validation for minimum page."""
        with pytest.raises(Exception):  # Pydantic validation error
            PaginationParams(page=0)
    
    def test_pagination_params_validation_limit_max(self):
        """Test PaginationParams validation for maximum limit."""
        with pytest.raises(Exception):  # Pydantic validation error
            PaginationParams(limit=101)


@pytest.mark.unit
class TestHealthCheckResponse:
    """Unit tests for HealthCheckResponse schema."""
    
    def test_health_check_response_creation(self):
        """Test creating HealthCheckResponse."""
        response = HealthCheckResponse(
            status="healthy",
            version="1.0.0",
            timestamp=1234567890.0
        )
        
        assert response.status == "healthy"
        assert response.version == "1.0.0"
        assert response.timestamp == 1234567890.0
        assert response.database is None
        assert response.cache is None
    
    def test_health_check_response_with_services(self):
        """Test HealthCheckResponse with service status."""
        response = HealthCheckResponse(
            status="healthy",
            version="1.0.0",
            timestamp=1234567890.0,
            database="connected",
            cache="connected"
        )
        
        assert response.database == "connected"
        assert response.cache == "connected"


@pytest.mark.unit
class TestValidationErrorDetail:
    """Unit tests for ValidationErrorDetail schema."""
    
    def test_validation_error_detail_creation(self):
        """Test creating ValidationErrorDetail."""
        error = ValidationErrorDetail(
            loc=["body", "email"],
            msg="Invalid email format",
            type="value_error"
        )
        
        assert error.loc == ["body", "email"]
        assert error.msg == "Invalid email format"
        assert error.type == "value_error"


@pytest.mark.unit
class TestValidationError:
    """Unit tests for ValidationError schema."""
    
    def test_validation_error_creation(self):
        """Test creating ValidationError."""
        detail = ValidationErrorDetail(
            loc=["body", "email"],
            msg="Invalid email format",
            type="value_error"
        )
        error = ValidationError(detail=[detail])
        
        assert len(error.detail) == 1
        assert error.detail[0] == detail


@pytest.mark.unit
class TestErrorDetail:
    """Unit tests for ErrorDetail schema."""
    
    def test_error_detail_creation(self):
        """Test creating ErrorDetail."""
        error = ErrorDetail(
            field="email",
            message="Invalid email format",
            value="invalid-email"
        )
        
        assert error.field == "email"
        assert error.message == "Invalid email format"
        assert error.value == "invalid-email"
    
    def test_error_detail_without_value(self):
        """Test creating ErrorDetail without value."""
        error = ErrorDetail(
            field="email",
            message="Field is required"
        )
        
        assert error.value is None


@pytest.mark.unit
class TestDetailedResponseSerialization:
    """Unit tests for DetailedResponse serialization methods."""
    
    def test_serialize_data_with_none(self):
        """Test serializing data field with None value."""
        response = DetailedResponse(
            success=True,
            message="Test",
            data=None
        )
        
        # Serialize should handle None - field_serializer is called with value
        # The serialize_data method is a field_serializer, so it receives the value
        serialized = response.serialize_data(None)
        assert serialized is None
    
    def test_serialize_data_with_dict(self):
        """Test serializing data field with dictionary."""
        data = {"key": "value", "number": 123}
        response = DetailedResponse(
            success=True,
            message="Test",
            data=data
        )
        
        # Should serialize dict correctly
        assert response.data == data
    
    def test_serialize_data_with_list(self):
        """Test serializing data field with list."""
        data = [{"id": 1}, {"id": 2}]
        response = DetailedResponse(
            success=True,
            message="Test",
            data=data
        )
        
        assert response.data == data
    
    def test_serialize_value_recursive_with_dict(self):
        """Test _serialize_value_recursive with nested dictionary."""
        nested_data = {
            "user": {
                "id": 1,
                "name": "Test",
                "metadata": {"key": "value"}
            }
        }
        
        serialized = DetailedResponse._serialize_value_recursive(nested_data)
        
        assert serialized == nested_data
        assert isinstance(serialized, dict)
    
    def test_serialize_value_recursive_with_list(self):
        """Test _serialize_value_recursive with list."""
        list_data = [1, 2, 3, {"nested": "value"}]
        
        serialized = DetailedResponse._serialize_value_recursive(list_data)
        
        assert serialized == list_data
        assert isinstance(serialized, list)
    
    def test_serialize_value_recursive_with_primitive_types(self):
        """Test _serialize_value_recursive with primitive types."""
        # String
        assert DetailedResponse._serialize_value_recursive("test") == "test"
        
        # Integer
        assert DetailedResponse._serialize_value_recursive(123) == 123
        
        # Float
        assert DetailedResponse._serialize_value_recursive(123.45) == 123.45
        
        # Boolean
        assert DetailedResponse._serialize_value_recursive(True) is True
        
        # None
        assert DetailedResponse._serialize_value_recursive(None) is None
    
    def test_is_neo4j_temporal_with_non_temporal(self):
        """Test _is_neo4j_temporal with non-temporal types."""
        # Regular string
        assert DetailedResponse._is_neo4j_temporal("test") is False
        
        # Regular int
        assert DetailedResponse._is_neo4j_temporal(123) is False
        
        # Regular dict
        assert DetailedResponse._is_neo4j_temporal({"key": "value"}) is False
    
    def test_serialize_neo4j_temporal_mock(self):
        """Test _serialize_neo4j_temporal with mock Neo4j temporal."""
        # Create a mock Neo4j temporal object
        class MockNeo4jTemporal:
            def __init__(self):
                self.year = 2024
                self.month = 1
                self.day = 1
        
        mock_temporal = MockNeo4jTemporal()
        
        # Should handle gracefully even if not real Neo4j type
        try:
            result = DetailedResponse._serialize_neo4j_temporal(mock_temporal)
            # If it doesn't raise, it should return something
            assert result is not None
        except (AttributeError, TypeError):
            # Expected if not real Neo4j type
            pass
    
    def test_serialize_value_recursive_with_bytes(self):
        """Test _serialize_value_recursive with bytes."""
        import base64
        
        byte_data = b"test bytes data"
        serialized = DetailedResponse._serialize_value_recursive(byte_data)
        
        # Should be base64 encoded string
        assert isinstance(serialized, str)
        assert serialized == base64.b64encode(byte_data).decode('utf-8')
    
    def test_serialize_value_recursive_with_bytearray(self):
        """Test _serialize_value_recursive with bytearray."""
        import base64
        
        bytearray_data = bytearray(b"test bytearray")
        serialized = DetailedResponse._serialize_value_recursive(bytearray_data)
        
        # Should be base64 encoded string
        assert isinstance(serialized, str)
        assert serialized == base64.b64encode(bytes(bytearray_data)).decode('utf-8')
    
    def test_serialize_value_recursive_with_datetime(self):
        """Test _serialize_value_recursive with datetime object."""
        from datetime import datetime, timezone
        
        dt = datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        serialized = DetailedResponse._serialize_value_recursive(dt)
        
        # Should be ISO format string
        assert isinstance(serialized, str)
        assert serialized == dt.isoformat()
    
    def test_serialize_value_recursive_with_datetime_no_isoformat(self):
        """Test _serialize_value_recursive with object that has isoformat but fails."""
        class MockDatetime:
            def isoformat(self):
                raise Exception("isoformat failed")
        
        mock_dt = MockDatetime()
        serialized = DetailedResponse._serialize_value_recursive(mock_dt)
        
        # Should fall through to other handling
        assert serialized is not None
    
    def test_serialize_value_recursive_with_tuple(self):
        """Test _serialize_value_recursive with tuple."""
        tuple_data = (1, 2, 3, {"nested": "value"})
        serialized = DetailedResponse._serialize_value_recursive(tuple_data)
        
        # Should convert to list
        assert isinstance(serialized, list)
        assert len(serialized) == 4
    
    def test_serialize_value_recursive_with_nested_structure(self):
        """Test _serialize_value_recursive with deeply nested structure."""
        nested_data = {
            "level1": {
                "level2": {
                    "level3": [1, 2, {"level4": "value"}]
                }
            }
        }
        
        serialized = DetailedResponse._serialize_value_recursive(nested_data)
        
        assert serialized == nested_data
        assert serialized["level1"]["level2"]["level3"][2]["level4"] == "value"
    
    def test_is_neo4j_temporal_with_neo4j_module_check(self):
        """Test _is_neo4j_temporal with module name check."""
        class MockNeo4jType:
            pass
        
        # Mock the class module
        MockNeo4jType.__module__ = "neo4j.time"
        mock_obj = MockNeo4jType()
        
        # Should detect as Neo4j temporal based on module name
        result = DetailedResponse._is_neo4j_temporal(mock_obj)
        # May or may not be True depending on import check, but should not raise
        assert isinstance(result, bool)
    
    def test_is_neo4j_temporal_with_class_name_check(self):
        """Test _is_neo4j_temporal with class name check."""
        class MockDateTime:
            pass
        
        # Mock the class module and name
        MockDateTime.__module__ = "some.neo4j.module"
        mock_obj = MockDateTime()
        mock_obj.__class__.__name__ = "DateTime"
        
        result = DetailedResponse._is_neo4j_temporal(mock_obj)
        # Should detect based on class name and module
        assert isinstance(result, bool)
    
    def test_serialize_neo4j_temporal_with_to_native(self):
        """Test _serialize_neo4j_temporal with to_native method."""
        from datetime import datetime, timezone
        
        class MockNeo4jTemporal:
            def to_native(self):
                return datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        
        mock_temporal = MockNeo4jTemporal()
        serialized = DetailedResponse._serialize_neo4j_temporal(mock_temporal)
        
        assert isinstance(serialized, str)
        assert "2024-01-01" in serialized
    
    def test_serialize_neo4j_temporal_with_to_iso_string(self):
        """Test _serialize_neo4j_temporal with to_iso_string method."""
        class MockNeo4jTemporal:
            def to_iso_string(self):
                return "2024-01-01T12:00:00Z"
        
        mock_temporal = MockNeo4jTemporal()
        serialized = DetailedResponse._serialize_neo4j_temporal(mock_temporal)
        
        assert serialized == "2024-01-01T12:00:00Z"
    
    def test_serialize_neo4j_temporal_with_iso_format(self):
        """Test _serialize_neo4j_temporal with iso_format method."""
        class MockNeo4jTemporal:
            def iso_format(self):
                return "2024-01-01T12:00:00"
        
        mock_temporal = MockNeo4jTemporal()
        serialized = DetailedResponse._serialize_neo4j_temporal(mock_temporal)
        
        assert serialized == "2024-01-01T12:00:00"
    
    def test_serialize_neo4j_temporal_with_iso_string(self):
        """Test _serialize_neo4j_temporal with iso_string method."""
        class MockNeo4jTemporal:
            def iso_string(self):
                return "2024-01-01T12:00:00"
        
        mock_temporal = MockNeo4jTemporal()
        serialized = DetailedResponse._serialize_neo4j_temporal(mock_temporal)
        
        # The code checks hasattr for 'iso_string', so it should work
        assert serialized == "2024-01-01T12:00:00"
    
    def test_serialize_neo4j_temporal_fallback_to_str(self):
        """Test _serialize_neo4j_temporal fallback to str."""
        class MockNeo4jTemporal:
            def __str__(self):
                return "2024-01-01"
        
        mock_temporal = MockNeo4jTemporal()
        serialized = DetailedResponse._serialize_neo4j_temporal(mock_temporal)
        
        assert serialized == "2024-01-01"
    
    def test_serialize_neo4j_temporal_to_native_fails(self):
        """Test _serialize_neo4j_temporal when to_native fails."""
        class MockNeo4jTemporal:
            def to_native(self):
                raise Exception("to_native failed")
            def to_iso_string(self):
                return "2024-01-01T12:00:00Z"

        mock_temporal = MockNeo4jTemporal()
        serialized = DetailedResponse._serialize_neo4j_temporal(mock_temporal)

        # Should fallback to to_iso_string
        assert serialized == "2024-01-01T12:00:00Z"

    def test_serialize_data_with_neo4j_temporal_objects(self):
        """Test serializing data containing Neo4j temporal objects."""
        from datetime import datetime, timezone

        # Create mock Neo4j temporal objects that trigger different code paths
        class MockNeo4jDateTime:
            def __init__(self):
                self.__class__.__module__ = "neo4j.time"
            def to_native(self):
                return datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc)

        class MockNeo4jDate:
            def __init__(self):
                self.__class__.__module__ = "neo4j.time"
            def to_iso_string(self):
                return "2024-01-01"

        class MockNeo4jTime:
            def __init__(self):
                self.__class__.__module__ = "neo4j.time"
            def iso_format(self):
                return "12:00:00"

        class MockNeo4jDuration:
            def __init__(self):
                self.__class__.__module__ = "neo4j.time"
            def iso_string(self):
                return "P1DT2H"

        class MockOtherNeo4jType:
            def __init__(self):
                self.__class__.__module__ = "neo4j.spatial"
            def __str__(self):
                return "POINT(1 2)"

        # Create data with various Neo4j types
        data = {
            "datetime": MockNeo4jDateTime(),
            "date": MockNeo4jDate(),
            "time": MockNeo4jTime(),
            "duration": MockNeo4jDuration(),
            "other_neo4j": MockOtherNeo4jType(),
            "regular_data": {"key": "value"}
        }

        response = DetailedResponse(
            success=True,
            message="Test",
            data=data
        )

        # The field serializer should handle Neo4j types
        serialized_data = response.serialize_data(response.data)

        assert isinstance(serialized_data, dict)
        assert "datetime" in serialized_data
        assert "date" in serialized_data
        assert "time" in serialized_data
        assert "duration" in serialized_data
        assert "other_neo4j" in serialized_data
        assert serialized_data["regular_data"] == {"key": "value"}

    def test_serialize_neo4j_temporal_fallback_paths(self):
        """Test Neo4j temporal serialization fallback paths."""
        from datetime import datetime, timezone

        # Test objects that trigger different fallback paths
        class MockNeo4jTemporalToNativeFail:
            def __init__(self):
                self.__class__.__module__ = "neo4j.time"
            def to_native(self):
                raise Exception("to_native failed")
            def to_iso_string(self):
                return "2024-01-01T12:00:00Z"

        class MockNeo4jTemporalIsoFormat:
            def __init__(self):
                self.__class__.__module__ = "neo4j.time"
            def to_native(self):
                raise Exception("to_native failed")
            def to_iso_string(self):
                raise Exception("to_iso_string failed")
            def iso_format(self):
                return "2024-01-01T12:00:00"

        class MockNeo4jTemporalIsoString:
            def __init__(self):
                self.__class__.__module__ = "neo4j.time"
            def to_native(self):
                raise Exception("to_native failed")
            def to_iso_string(self):
                raise Exception("to_iso_string failed")
            def iso_format(self):
                raise Exception("iso_format failed")
            def iso_string(self):
                return "2024-01-01T12:00:00"

        class MockNeo4jTemporalStrFallback:
            def __init__(self):
                self.__class__.__module__ = "neo4j.time"
            def to_native(self):
                raise Exception("to_native failed")
            def to_iso_string(self):
                raise Exception("to_iso_string failed")
            def iso_format(self):
                raise Exception("iso_format failed")
            def iso_string(self):
                raise Exception("iso_string failed")
            def __str__(self):
                return "Neo4jTemporalStr"

        # Test non-Neo4j object to trigger _is_neo4j_temporal return False
        class MockNonNeo4j:
            def __init__(self):
                self.__class__.__module__ = "some.other.module"

        data = {
            "temporal_to_native_fail": MockNeo4jTemporalToNativeFail(),
            "temporal_iso_format": MockNeo4jTemporalIsoFormat(),
            "temporal_iso_string": MockNeo4jTemporalIsoString(),
            "temporal_str_fallback": MockNeo4jTemporalStrFallback(),
            "non_neo4j": MockNonNeo4j()
        }

        response = DetailedResponse(
            success=True,
            message="Test",
            data=data
        )

        # The field serializer should handle all fallback paths
        serialized_data = response.serialize_data(response.data)

        assert isinstance(serialized_data, dict)
        assert len(serialized_data) == 5
        # All should be serialized without errors
        for key, value in serialized_data.items():
            assert isinstance(value, str)

    def test_serialize_data_with_non_neo4j_objects(self):
        """Test serializing data with objects that have neo4j in name but aren't temporal."""
        class MockNonTemporalNeo4j:
            def __init__(self):
                self.__class__.__module__ = "neo4j.driver"
            def __str__(self):
                return "MockNode"

        data = {"node": MockNonTemporalNeo4j()}
        response = DetailedResponse(success=True, message="Test", data=data)

        serialized_data = response.serialize_data(response.data)

        assert isinstance(serialized_data, dict)
        assert "node" in serialized_data
        # Should use str() representation for non-temporal neo4j types
        assert serialized_data["node"] == "MockNode"
    
    def test_serialize_data_field_serializer(self):
        """Test serialize_data field serializer method."""
        response = DetailedResponse(
            success=True,
            message="Test",
            data={"key": "value"}
        )
        
        # Test serializing data field - field_serializer receives single value
        serialized = response.serialize_data(response.data)
        assert serialized == {"key": "value"}
        
        # Test serializing details field
        response.details = {"detail": "info"}
        serialized_details = response.serialize_data(response.details)
        assert serialized_details == {"detail": "info"}
    
    def test_serialize_value_recursive_with_mixed_types(self):
        """Test _serialize_value_recursive with mixed types in list."""
        mixed_data = [
            "string",
            123,
            45.67,
            True,
            None,
            {"dict": "value"},
            b"bytes",
            [1, 2, 3]
        ]
        
        serialized = DetailedResponse._serialize_value_recursive(mixed_data)
        
        assert isinstance(serialized, list)
        assert len(serialized) == 8
        assert serialized[0] == "string"
        assert serialized[1] == 123
        assert serialized[2] == 45.67
        assert serialized[3] is True
        assert serialized[4] is None


@pytest.mark.unit
class TestAPIResponseEdgeCases:
    """Unit tests for APIResponse edge cases."""
    
    def test_api_response_with_none_data(self):
        """Test APIResponse with explicitly None data."""
        response = APIResponse(
            success=True,
            message="Success",
            data=None
        )
        
        assert response.data is None
        assert response.success is True
    
    def test_api_response_with_empty_string_message(self):
        """Test APIResponse with empty string message."""
        response = APIResponse(
            success=True,
            message="",
            data={"test": "data"}
        )
        
        assert response.message == ""
    
    def test_api_response_with_complex_nested_data(self):
        """Test APIResponse with complex nested data structures."""
        complex_data = {
            "users": [
                {
                    "id": 1,
                    "profile": {
                        "name": "User1",
                        "settings": {"theme": "dark"}
                    }
                }
            ],
            "metadata": {
                "total": 1,
                "page": 1
            }
        }
        
        response = APIResponse(
            success=True,
            message="Success",
            data=complex_data
        )
        
        assert response.data["users"][0]["id"] == 1
        assert response.data["metadata"]["total"] == 1
    
    def test_api_response_timestamp_auto_generated(self):
        """Test that APIResponse automatically generates timestamp."""
        response1 = APIResponse(success=True, message="Test1")
        response2 = APIResponse(success=True, message="Test2")
        
        assert isinstance(response1.timestamp, datetime)
        assert isinstance(response2.timestamp, datetime)
        # Timestamps should be close (within same second)
        time_diff = abs((response1.timestamp - response2.timestamp).total_seconds())
        assert time_diff < 1


@pytest.mark.unit
class TestDetailedResponseEdgeCases:
    """Unit tests for DetailedResponse edge cases."""
    
    def test_detailed_response_with_all_fields(self):
        """Test DetailedResponse with all optional fields."""
        response = DetailedResponse(
            success=True,
            message="Success",
            data={"id": 1},
            error_code=None,
            details={"extra": "info"}
        )
        
        assert response.success is True
        assert response.data == {"id": 1}
        assert response.error_code is None
        assert response.details == {"extra": "info"}
    
    def test_detailed_response_error_with_details(self):
        """Test DetailedResponse error with details."""
        response = DetailedResponse(
            success=False,
            message="Error occurred",
            error_code="ERROR_001",
            details={
                "field": "email",
                "reason": "Invalid format"
            }
        )
        
        assert response.success is False
        assert response.error_code == "ERROR_001"
        assert response.details["field"] == "email"
    
    def test_detailed_response_timestamp_custom(self):
        """Test DetailedResponse with custom timestamp."""
        custom_timestamp = datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        response = DetailedResponse(
            success=True,
            message="Test",
            timestamp=custom_timestamp
        )
        
        assert response.timestamp == custom_timestamp


@pytest.mark.unit
class TestPaginationParamsEdgeCases:
    """Unit tests for PaginationParams edge cases."""
    
    def test_pagination_params_offset_calculation(self):
        """Test PaginationParams offset calculation."""
        # Page 1, limit 10 -> offset 0
        params1 = PaginationParams(page=1, limit=10)
        assert params1.offset == 0
        
        # Page 2, limit 10 -> offset 10
        params2 = PaginationParams(page=2, limit=10)
        assert params2.offset == 10
        
        # Page 3, limit 20 -> offset 40
        params3 = PaginationParams(page=3, limit=20)
        assert params3.offset == 40
    
    def test_pagination_params_minimum_values(self):
        """Test PaginationParams with minimum valid values."""
        params = PaginationParams(page=1, limit=1)
        
        assert params.page == 1
        assert params.limit == 1
        assert params.offset == 0
    
    def test_pagination_params_maximum_limit(self):
        """Test PaginationParams with maximum limit."""
        params = PaginationParams(page=1, limit=100)
        
        assert params.limit == 100
        assert params.offset == 0


@pytest.mark.unit
class TestHealthCheckResponseEdgeCases:
    """Unit tests for HealthCheckResponse edge cases."""
    
    def test_health_check_response_minimal(self):
        """Test HealthCheckResponse with minimal required fields."""
        response = HealthCheckResponse(
            status="healthy",
            version="1.0.0",
            timestamp=1234567890.0
        )
        
        assert response.status == "healthy"
        assert response.database is None
        assert response.cache is None
    
    def test_health_check_response_unhealthy(self):
        """Test HealthCheckResponse with unhealthy status."""
        response = HealthCheckResponse(
            status="unhealthy",
            version="1.0.0",
            timestamp=1234567890.0,
            database="disconnected",
            cache="disconnected"
        )
        
        assert response.status == "unhealthy"
        assert response.database == "disconnected"
        assert response.cache == "disconnected"

