"""
Unit tests for app.apis.connection.drivers.neo4j module.

Tests Neo4jService functionality.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from app.apis.connection.drivers.neo4j import Neo4jService
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.core.exceptions import DatabaseConnectionException
from neo4j import GraphDatabase
from neo4j.time import DateTime, Date, Time, Duration


@pytest.mark.unit
class TestNeo4jService:
    """Unit tests for Neo4jService."""
    
    def test_neo4j_service_initialization(self):
        """Test Neo4jService initialization."""
        service = Neo4jService(default_timeout=10)
        
        assert service.default_timeout == 10
        assert service.logger is not None
    
    def test_serialize_neo4j_temporal(self):
        """Test serializing Neo4j temporal types."""
        service = Neo4jService()

        # Test to_native method
        mock_temporal = Mock()
        mock_native = Mock()
        mock_native.isoformat = Mock(return_value="2024-01-01T00:00:00")
        mock_temporal.to_native = Mock(return_value=mock_native)

        result = service._serialize_neo4j_temporal(mock_temporal)

        assert result == "2024-01-01T00:00:00"

    def test_serialize_neo4j_temporal_to_iso_string_fallback(self):
        """Test serializing Neo4j temporal types using to_iso_string fallback."""
        service = Neo4jService()

        # Mock temporal value without to_native, using to_iso_string
        mock_temporal = Mock()
        mock_temporal.to_native = Mock(side_effect=Exception("No to_native"))
        mock_temporal.to_iso_string = Mock(return_value="2024-01-01T00:00:00Z")

        result = service._serialize_neo4j_temporal(mock_temporal)

        assert result == "2024-01-01T00:00:00Z"

    def test_serialize_neo4j_temporal_iso_format_fallback(self):
        """Test serializing Neo4j temporal types using iso_format fallback."""
        service = Neo4jService()

        # Mock temporal value using iso_format
        mock_temporal = Mock()
        mock_temporal.to_native = Mock(side_effect=Exception("No to_native"))
        mock_temporal.to_iso_string = Mock(side_effect=Exception("No to_iso_string"))
        mock_temporal.iso_format = Mock(return_value="2024-01-01T00:00:00")

        result = service._serialize_neo4j_temporal(mock_temporal)

        assert result == "2024-01-01T00:00:00"

    def test_serialize_neo4j_temporal_iso_string_fallback(self):
        """Test serializing Neo4j temporal types using iso_string fallback."""
        service = Neo4jService()

        # Mock temporal value using iso_string
        mock_temporal = Mock()
        mock_temporal.to_native = Mock(side_effect=Exception("No to_native"))
        mock_temporal.to_iso_string = Mock(side_effect=Exception("No to_iso_string"))
        mock_temporal.iso_format = Mock(side_effect=Exception("No iso_format"))
        mock_temporal.iso_string = Mock(return_value="2024-01-01T00:00:00")

        result = service._serialize_neo4j_temporal(mock_temporal)

        assert result == "2024-01-01T00:00:00"

    def test_serialize_neo4j_temporal_final_fallback(self):
        """Test serializing Neo4j temporal types using final str fallback."""
        service = Neo4jService()

        # Mock temporal value with no methods, final fallback
        mock_temporal = Mock()
        mock_temporal.to_native = Mock(side_effect=Exception("No to_native"))
        mock_temporal.to_iso_string = Mock(side_effect=Exception("No to_iso_string"))
        mock_temporal.iso_format = Mock(side_effect=Exception("No iso_format"))
        mock_temporal.iso_string = Mock(side_effect=Exception("No iso_string"))
        mock_temporal.__str__ = Mock(return_value="temporal_string")

        result = service._serialize_neo4j_temporal(mock_temporal)

        assert result == "temporal_string"

    def test_serialize_neo4j_value_none(self):
        """Test serializing None value."""
        service = Neo4jService()

        result = service._serialize_neo4j_value(None)

        assert result is None

    def test_serialize_neo4j_value_temporal_types(self):
        """Test serializing Neo4j temporal types."""
        service = Neo4jService()

        # Test DateTime
        datetime_obj = DateTime(2024, 1, 1, 12, 0, 0)
        result = service._serialize_neo4j_value(datetime_obj)
        assert isinstance(result, str)

        # Test Date
        date_obj = Date(2024, 1, 1)
        result = service._serialize_neo4j_value(date_obj)
        assert isinstance(result, str)

        # Test Time
        time_obj = Time(12, 0, 0)
        result = service._serialize_neo4j_value(time_obj)
        assert isinstance(result, str)

        # Test Duration
        duration_obj = Duration(seconds=3600)
        result = service._serialize_neo4j_value(duration_obj)
        assert isinstance(result, str)

    def test_serialize_neo4j_value_list(self):
        """Test serializing list values."""
        service = Neo4jService()

        test_list = [1, "test", None]
        result = service._serialize_neo4j_value(test_list)

        assert result == [1, "test", None]

    def test_serialize_neo4j_value_dict(self):
        """Test serializing dictionary values."""
        service = Neo4jService()

        test_dict = {"key": "value", "number": 42}
        result = service._serialize_neo4j_value(test_dict)

        assert result == {"key": "value", "number": 42}

    def test_serialize_neo4j_value_with_isoformat(self):
        """Test serializing objects with isoformat method."""
        service = Neo4jService()

        mock_obj = Mock()
        mock_obj.isoformat = Mock(return_value="2024-01-01")
        mock_obj.__class__.__module__ = "datetime"  # Not neo4j.time

        result = service._serialize_neo4j_value(mock_obj)

        assert result == "2024-01-01"

    def test_serialize_neo4j_value_json_serializable(self):
        """Test serializing JSON-serializable values."""
        service = Neo4jService()

        # Test basic types
        assert service._serialize_neo4j_value(42) == 42
        assert service._serialize_neo4j_value("string") == "string"
        assert service._serialize_neo4j_value(True) == True

    def test_serialize_neo4j_value_non_json_serializable(self):
        """Test serializing non-JSON-serializable values."""
        service = Neo4jService()

        # Mock object that fails JSON serialization and doesn't have isoformat
        mock_obj = Mock()
        mock_obj.__class__.__module__ = "custom"
        mock_obj.__str__ = Mock(return_value="string_repr")
        # Remove isoformat so it doesn't go through that path
        del mock_obj.isoformat

        # Mock json.dumps to raise TypeError
        with patch('app.apis.connection.drivers.neo4j.json.dumps', side_effect=TypeError):
            result = service._serialize_neo4j_value(mock_obj)

        assert result == "string_repr"

    def test_serialize_neo4j_node_properties(self):
        """Test serializing Neo4j node properties."""
        service = Neo4jService()

        # Mock node with items() method
        mock_node = Mock()
        mock_node.items.return_value = [("name", "John"), ("age", 30), ("active", True)]

        result = service._serialize_neo4j_node_properties(mock_node)

        expected = {"name": "John", "age": 30, "active": True}
        assert result == expected

    def test_classify_string_type_url(self):
        """Test classifying URL strings."""
        service = Neo4jService()

        assert service._classify_string_type("http://example.com") == "URL"
        assert service._classify_string_type("https://example.com") == "URL"
        assert service._classify_string_type("ftp://example.com") == "URL"

    def test_classify_string_type_email(self):
        """Test classifying email strings."""
        service = Neo4jService()

        assert service._classify_string_type("user@example.com") == "Email"
        assert service._classify_string_type("test.email@domain.org") == "Email"

    def test_classify_string_type_generic(self):
        """Test classifying generic strings."""
        service = Neo4jService()

        assert service._classify_string_type("hello world") == "String"
        assert service._classify_string_type("123456") == "String"

    def test_get_value_type_none(self):
        """Test getting type of None value."""
        service = Neo4jService()

        assert service._get_value_type(None) is None

    def test_get_value_type_boolean(self):
        """Test getting type of boolean values."""
        service = Neo4jService()

        assert service._get_value_type(True) == "Boolean"
        assert service._get_value_type(False) == "Boolean"

    def test_get_value_type_integer(self):
        """Test getting type of integer values."""
        service = Neo4jService()

        assert service._get_value_type(42) == "Integer"
        assert service._get_value_type(-1) == "Integer"

    def test_get_value_type_float(self):
        """Test getting type of float values."""
        service = Neo4jService()

        assert service._get_value_type(3.14) == "Float"
        assert service._get_value_type(-2.5) == "Float"

    def test_get_value_type_string_types(self):
        """Test getting type of string values."""
        service = Neo4jService()

        assert service._get_value_type("http://example.com") == "URL"
        assert service._get_value_type("user@example.com") == "Email"
        assert service._get_value_type("hello") == "String"

    def test_get_value_type_list(self):
        """Test getting type of list values."""
        service = Neo4jService()

        assert service._get_value_type([1, 2, 3]) == "List"
        assert service._get_value_type([]) == "List"

    def test_get_value_type_dict(self):
        """Test getting type of dict values."""
        service = Neo4jService()

        assert service._get_value_type({"key": "value"}) == "Map"
        assert service._get_value_type({}) == "Map"

    def test_get_value_type_unknown(self):
        """Test getting type of unknown values."""
        service = Neo4jService()

        class CustomClass:
            pass

        assert service._get_value_type(CustomClass()) == "Unknown"

    def test_select_most_specific_type(self):
        """Test selecting most specific type from set."""
        service = Neo4jService()

        # Test priority order
        assert service._select_most_specific_type({"String", "Integer"}) == "Integer"
        assert service._select_most_specific_type({"Float", "Boolean"}) == "Boolean"
        assert service._select_most_specific_type({"URL", "Email"}) == "URL"
        assert service._select_most_specific_type({"List", "Map"}) == "List"
        assert service._select_most_specific_type({"Unknown", "String"}) == "String"

    def test_determine_property_type_empty(self):
        """Test determining property type with empty sample values."""
        service = Neo4jService()

        assert service._determine_property_type([]) == "Unknown"

    def test_determine_property_type_with_samples(self):
        """Test determining property type with sample values."""
        service = Neo4jService()

        # Test with mixed types
        samples = [1, 2, 3]
        assert service._determine_property_type(samples) == "Integer"

        samples = ["hello", "world"]
        assert service._determine_property_type(samples) == "String"

        samples = [True, False]
        assert service._determine_property_type(samples) == "Boolean"

    def test_create_success_message_cloud(self):
        """Test creating success message for cloud databases."""
        service = Neo4jService()

        message = service._create_success_message("aura.neo4j.io", "testdb")
        assert "cloud Neo4j database" in message
        assert "testdb" in message
        assert "aura.neo4j.io" in message

    def test_create_success_message_local(self):
        """Test creating success message for local databases."""
        service = Neo4jService()

        message = service._create_success_message("localhost", "testdb")
        assert "Neo4j" in message
        assert "testdb" in message
        assert "localhost" in message

    def test_mask_password(self):
        """Test masking password in connection URI."""
        service = Neo4jService()

        # Test with URI containing password= pattern at the end
        uri_with_password = "neo4j://localhost:7687?user=neo4j&password=secret123"
        masked = service._mask_password(uri_with_password)

        assert "secret123" not in masked
        assert "password=***" in masked
        assert "neo4j://localhost:7687?user=neo4j&password=***" == masked

    def test_determine_ssl_usage_explicit_true(self):
        """Test SSL determination with explicit True setting."""
        service = Neo4jService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password",
            ssl=True
        )

        assert service._determine_ssl_usage(request) is True

    def test_determine_ssl_usage_explicit_false(self):
        """Test SSL determination with explicit False setting."""
        service = Neo4jService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password",
            ssl=False
        )

        assert service._determine_ssl_usage(request) is False

    def test_parse_neo4j_error_authentication_failed(self):
        """Test parsing authentication error."""
        service = Neo4jService()

        # Mock Neo4j authentication error
        error = Mock()
        error.code = "Neo.ClientError.Security.Unauthorized"
        error.__str__ = Mock(return_value="authentication failed")

        result = service._parse_neo4j_error(error, "localhost")

        assert result["error_code"] == "AUTHENTICATION_FAILED"
        assert "authentication" in result["message"].lower()

    def test_parse_neo4j_error_ssl_required_cloud(self):
        """Test parsing SSL error for cloud database."""
        service = Neo4jService()

        error = Mock()
        error.code = "Neo.ClientError.Security.SSLHandshakeError"
        error.__str__ = Mock(return_value="SSL handshake failed")

        result = service._parse_neo4j_error(error, "aura.neo4j.io")

        assert result["error_code"] == "SSL_REQUIRED"
        assert "SSL" in result["message"]

    def test_parse_neo4j_error_ssl_error_local(self):
        """Test parsing SSL error for local database."""
        service = Neo4jService()

        error = Mock()
        error.code = "Neo.ClientError.Security.SSLHandshakeError"
        error.__str__ = Mock(return_value="SSL handshake failed")

        result = service._parse_neo4j_error(error, "localhost")

        assert result["error_code"] == "SSL_ERROR"
        assert "SSL" in result["message"]

    def test_parse_neo4j_error_timeout(self):
        """Test parsing timeout error."""
        service = Neo4jService()

        error = Mock()
        error.code = "Neo.ClientError.Transaction.TransactionTimedOut"
        error.__str__ = Mock(return_value="transaction timeout")

        result = service._parse_neo4j_error(error, "localhost")

        assert result["error_code"] == "CONNECTION_TIMEOUT"
        assert "timeout" in result["message"].lower()

    def test_parse_neo4j_error_connection_refused(self):
        """Test parsing connection refused error."""
        service = Neo4jService()

        error = Mock()
        error.code = ""
        error.__str__ = Mock(return_value="Connection refused")

        result = service._parse_neo4j_error(error, "localhost")

        assert result["error_code"] == "CONNECTION_REFUSED"
        assert "refused" in result["message"].lower()

    def test_parse_neo4j_error_database_not_found(self):
        """Test parsing database not found error."""
        service = Neo4jService()

        error = Mock()
        error.code = "Neo.ClientError.Database.DatabaseNotFound"
        error.__str__ = Mock(return_value="database not found")

        result = service._parse_neo4j_error(error, "localhost")

        assert result["error_code"] == "DATABASE_NOT_FOUND"
        assert "not found" in result["message"].lower()

    def test_parse_neo4j_error_host_unreachable(self):
        """Test parsing host unreachable error."""
        service = Neo4jService()

        error = Mock()
        error.code = ""
        error.__str__ = Mock(return_value="Name resolution failure")

        result = service._parse_neo4j_error(error, "localhost")

        assert result["error_code"] == "HOST_UNREACHABLE"
        assert "unreachable" in result["message"].lower()

    def test_parse_neo4j_error_aura_timeout(self):
        """Test parsing AuraDB timeout error."""
        service = Neo4jService()

        # Note: The current code checks for 'timeout' first, so aura-specific check never reaches
        # This test verifies the current behavior
        error = Mock()
        error.code = ""
        error.__str__ = Mock(return_value="timeout")

        result = service._parse_neo4j_error(error, "aura.neo4j.io")

        assert result["error_code"] == "CONNECTION_TIMEOUT"  # General timeout takes precedence
        assert "timeout" in result["message"].lower()

    def test_parse_neo4j_error_generic(self):
        """Test parsing generic Neo4j error."""
        service = Neo4jService()

        error = Mock()
        error.code = "Neo.ClientError.General.UnknownError"
        error.__str__ = Mock(return_value="Unknown error occurred")

        result = service._parse_neo4j_error(error, "localhost")

        assert result["error_code"] == "NEO4J_ERROR"
        assert "Unknown error occurred" in result["message"]

    @patch('app.apis.connection.drivers.neo4j.GraphDatabase')
    def test_get_relationships_success(self, mock_graph_db):
        """Test successful retrieval of relationships."""
        service = Neo4jService()

        # Mock the driver and session
        mock_driver = Mock()
        mock_session = Mock()
        mock_graph_db.driver.return_value = mock_driver

        # Mock relationship types query result
        rel_types_result = [MagicMock()]
        rel_types_result[0].__getitem__ = Mock(return_value="FOLLOWS")

        # Mock pattern query result
        pattern_result = Mock()
        pattern_record = MagicMock()
        pattern_record.__getitem__ = Mock(side_effect=lambda key: {"source": "User", "target": "User"}[key])
        pattern_result.single.return_value = pattern_record

        # Configure session.run to return different results
        mock_session.run.side_effect = [rel_types_result, pattern_result]

        mock_session.__enter__ = Mock(return_value=mock_session)
        mock_session.__exit__ = Mock(return_value=None)
        mock_driver.session.return_value = mock_session

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password",
            database="neo4j"
        )

        result = service.get_relationships(request)

        assert "FOLLOWS" in result
        assert result["FOLLOWS"]["source_label"] == "User"
        assert result["FOLLOWS"]["target_label"] == "User"
        assert result["FOLLOWS"]["type"] == "relationship"

    @patch('app.apis.connection.drivers.neo4j.GraphDatabase')
    def test_get_relationships_no_pattern_found(self, mock_graph_db):
        """Test relationships retrieval when no pattern is found."""
        service = Neo4jService()

        # Mock the driver and session
        mock_driver = Mock()
        mock_session = Mock()
        mock_graph_db.driver.return_value = mock_driver

        # Mock relationship types query result
        rel_types_result = [MagicMock()]
        rel_types_result[0].__getitem__ = Mock(return_value="LIKES")

        # Mock pattern query returning None
        pattern_result = Mock()
        pattern_result.single.return_value = None

        # Configure session.run to return different results
        mock_session.run.side_effect = [rel_types_result, pattern_result]

        mock_session.__enter__ = Mock(return_value=mock_session)
        mock_session.__exit__ = Mock(return_value=None)
        mock_driver.session.return_value = mock_session

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password",
            database="neo4j"
        )

        result = service.get_relationships(request)

        assert "LIKES" in result
        assert result["LIKES"]["description"] == "Relationship type LIKES"
        assert result["LIKES"]["type"] == "relationship"

    @patch('app.apis.connection.drivers.neo4j.GraphDatabase')
    def test_get_relationships_error(self, mock_graph_db):
        """Test relationships retrieval with error."""
        service = Neo4jService()

        # Mock the driver to raise an exception
        mock_graph_db.driver.side_effect = Exception("Connection failed")

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )

        result = service.get_relationships(request)

        assert result == {}

    @patch('app.apis.connection.drivers.neo4j.GraphDatabase')
    def test_get_tables_success(self, mock_graph_db):
        """Test successful retrieval of tables (labels)."""
        service = Neo4jService()

        # Mock the driver and session
        mock_driver = Mock()
        mock_session = Mock()
        mock_graph_db.driver.return_value = mock_driver

        # Mock labels query result
        labels_result = [MagicMock()]
        labels_result[0].__getitem__ = Mock(return_value="Person")

        # Mock count query result
        count_result = Mock()
        count_record = MagicMock()
        count_record.__getitem__ = Mock(return_value=150)
        count_result.single.return_value = count_record

        # Configure session.run to return different results
        mock_session.run.side_effect = [labels_result, count_result]

        mock_session.__enter__ = Mock(return_value=mock_session)
        mock_session.__exit__ = Mock(return_value=None)
        mock_driver.session.return_value = mock_session

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password",
            database="neo4j"
        )

        result = service.get_tables(request)

        assert len(result) == 1
        assert result[0]["name"] == "Person"
        assert result[0]["type"] == "node_label"
        assert result[0]["estimated_rows"] == 150
        assert result[0]["icon"] == "node"

    @patch('app.apis.connection.drivers.neo4j.GraphDatabase')
    def test_get_tables_error(self, mock_graph_db):
        """Test tables retrieval with error."""
        service = Neo4jService()

        # Mock the driver to raise an exception
        mock_graph_db.driver.side_effect = Exception("Connection failed")

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )

        with pytest.raises(DatabaseConnectionException) as exc_info:
            service.get_tables(request)

        assert exc_info.value.error_code == "LABEL_FETCH_ERROR"

    @patch('app.apis.connection.drivers.neo4j.GraphDatabase')
    def test_get_table_data_success(self, mock_graph_db):
        """Test successful retrieval of table data."""
        service = Neo4jService()

        # Mock the driver and session
        mock_driver = Mock()
        mock_session = Mock()
        mock_graph_db.driver.return_value = mock_driver

        # Mock count query
        count_result = Mock()
        count_record = MagicMock()
        count_record.__getitem__ = Mock(return_value=100)
        count_result.single.return_value = count_record

        # Mock data query result
        data_result = [MagicMock()]
        mock_node = Mock()
        mock_node.id = 1
        mock_node.labels = ["Person"]
        mock_node.items.return_value = [("name", "John"), ("age", 30)]
        data_result[0].__getitem__ = Mock(return_value=mock_node)

        # Configure session.run to return different results
        mock_session.run.side_effect = [count_result, data_result]

        mock_session.__enter__ = Mock(return_value=mock_session)
        mock_session.__exit__ = Mock(return_value=None)
        mock_driver.session.return_value = mock_session

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password",
            database="neo4j"
        )

        node_data, total_count = service.get_table_data(request, "Person", limit=10, offset=0)

        assert total_count == 100
        assert len(node_data) == 1
        assert node_data[0]["name"] == "John"
        assert node_data[0]["age"] == 30
        assert node_data[0]["_id"] == 1
        assert node_data[0]["_labels"] == ["Person"]

    @patch('app.apis.connection.drivers.neo4j.GraphDatabase')
    def test_get_table_data_error(self, mock_graph_db):
        """Test table data retrieval with error."""
        service = Neo4jService()

        # Mock the driver to raise an exception
        mock_graph_db.driver.side_effect = Exception("Connection failed")

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )

        with pytest.raises(DatabaseConnectionException) as exc_info:
            service.get_table_data(request, "Person")

        assert exc_info.value.error_code == "LABEL_DATA_FETCH_ERROR"

    @patch('app.apis.connection.drivers.neo4j.GraphDatabase')
    def test_get_table_schema_success(self, mock_graph_db):
        """Test successful retrieval of table schema."""
        service = Neo4jService()

        # Mock the driver and session
        mock_driver = Mock()
        mock_session = Mock()
        mock_graph_db.driver.return_value = mock_driver

        # Mock schema query result
        schema_result = [MagicMock()]
        schema_result[0].__getitem__ = Mock(side_effect=lambda key: {
            "propertyKey": "name",
            "non_null_count": 10,
            "total_count": 10,
            "sample_values": ["John", "Jane", "Bob"]
        }[key])

        mock_session.run.return_value = schema_result
        mock_session.__enter__ = Mock(return_value=mock_session)
        mock_session.__exit__ = Mock(return_value=None)
        mock_driver.session.return_value = mock_session

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password",
            database="neo4j"
        )

        result = service.get_table_schema(request, "Person")

        assert len(result) == 1
        assert result[0]["column_name"] == "name"
        assert result[0]["data_type"] == "String"

    @patch('app.apis.connection.drivers.neo4j.GraphDatabase')
    def test_get_table_schema_error(self, mock_graph_db):
        """Test table schema retrieval with error."""
        service = Neo4jService()

        # Mock the driver to raise an exception
        mock_graph_db.driver.side_effect = Exception("Connection failed")

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )

        with pytest.raises(DatabaseConnectionException) as exc_info:
            service.get_table_schema(request, "Person")

        assert exc_info.value.error_code == "LABEL_SCHEMA_FETCH_ERROR"

    def test_determine_ssl_usage_auto_cloud(self):
        """Test SSL determination auto-detection for cloud hosts."""
        service = Neo4jService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="aura.neo4j.io",
            port=7687,
            username="neo4j",
            password="password"
        )

        assert service._determine_ssl_usage(request) is True

    def test_determine_ssl_usage_auto_local(self):
        """Test SSL determination auto-detection for local hosts."""
        service = Neo4jService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )

        assert service._determine_ssl_usage(request) is False
    
    def test_create_connection_string(self):
        """Test creating Neo4j connection string."""
        service = Neo4jService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )
        
        conn_string = service.create_connection_string(request)
        
        assert conn_string is not None
        assert isinstance(conn_string, str)
        assert "neo4j" in conn_string.lower() or "bolt" in conn_string.lower()
    
    @patch('app.apis.connection.drivers.neo4j.GraphDatabase')
    def test_test_connection_success_local(self, mock_graph_db):
        """Test successful Neo4j connection to local database."""
        service = Neo4jService()

        # Mock successful connection
        mock_driver = Mock()
        mock_session = Mock()
        mock_result = Mock()
        mock_record = MagicMock()
        mock_record.__getitem__ = Mock(return_value="Neo4j connection test")
        mock_result.single.return_value = mock_record

        mock_session.run.return_value = mock_result
        mock_session.__enter__ = Mock(return_value=mock_session)
        mock_session.__exit__ = Mock(return_value=None)
        mock_driver.session.return_value = mock_session
        mock_graph_db.driver.return_value = mock_driver

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password",
            database="neo4j"
        )

        result = service.test_connection(request)

        assert result.success is True
        assert "Neo4j" in result.message
        assert "localhost" in result.message

    @patch('app.apis.connection.drivers.neo4j.GraphDatabase')
    def test_test_connection_success_cloud(self, mock_graph_db):
        """Test successful Neo4j connection to cloud database."""
        service = Neo4jService()

        # Mock successful connection
        mock_driver = Mock()
        mock_session = Mock()
        mock_result = Mock()
        mock_record = MagicMock()
        mock_record.__getitem__ = Mock(return_value="Neo4j connection test")
        mock_result.single.return_value = mock_record

        mock_session.run.return_value = mock_result
        mock_session.__enter__ = Mock(return_value=mock_session)
        mock_session.__exit__ = Mock(return_value=None)
        mock_driver.session.return_value = mock_session
        mock_graph_db.driver.return_value = mock_driver

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="aura.neo4j.io",
            port=7687,
            username="neo4j",
            password="password",
            database="neo4j"
        )

        result = service.test_connection(request)

        assert result.success is True
        assert "cloud Neo4j database" in result.message

    @patch('app.apis.connection.drivers.neo4j.GraphDatabase')
    def test_test_connection_error(self, mock_graph_db):
        """Test Neo4j connection with error."""
        service = Neo4jService()

        # Mock connection failure
        mock_graph_db.driver.side_effect = Exception("Connection refused")

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )

        result = service.test_connection(request)

        assert result.success is False
        assert result.error_code == "CONNECTION_REFUSED"


