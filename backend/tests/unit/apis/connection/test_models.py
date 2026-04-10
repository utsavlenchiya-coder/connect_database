"""
Unit tests for app.apis.connection.models module.

Tests SavedConnection, ConnectionHistory, and QueryHistory models.
"""

import pytest
from app.apis.connection.models import SavedConnection, ConnectionHistory, QueryHistory
from app.apis.connection.schemas import DatabaseType, ConnectionStatus


@pytest.mark.unit
class TestSavedConnection:
    """Unit tests for SavedConnection model."""
    
    def test_saved_connection_initialization(self):
        """Test SavedConnection initialization."""
        # Note: host, username, password, database properties automatically encrypt on set
        connection = SavedConnection(
            name="Test DB",
            database_type=DatabaseType.SQLITE,
            host="localhost",  # This will be encrypted automatically via property setter
            port=5432,
            ssl=False,  # Explicitly set ssl
            timeout=5,  # Explicitly set timeout
            is_active=True  # Explicitly set is_active
        )
        
        assert connection.name == "Test DB"
        assert connection.database_type == DatabaseType.SQLITE
        # Host is encrypted in storage but decrypted via property
        assert connection.host == "localhost"  # Property getter decrypts
        assert connection.port == 5432
        assert connection.ssl is False
        assert connection.timeout == 5
        assert connection.is_active is True
    
    def test_encrypt_field(self):
        """Test field encryption."""
        connection = SavedConnection(
            name="Test",
            database_type=DatabaseType.SQLITE,
            host="test",
            port=5432
        )
        
        encrypted = connection.encrypt_field("test_value")
        
        assert encrypted != "test_value"
        assert isinstance(encrypted, str)
        assert len(encrypted) > 0
    
    def test_decrypt_field(self):
        """Test field decryption."""
        connection = SavedConnection(
            name="Test",
            database_type=DatabaseType.SQLITE,
            host="test",
            port=5432
        )
        
        encrypted = connection.encrypt_field("test_value")
        decrypted = connection.decrypt_field(encrypted)
        
        assert decrypted == "test_value"
    
    def test_host_property_getter_setter(self):
        """Test host property getter and setter."""
        connection = SavedConnection(
            name="Test",
            database_type=DatabaseType.SQLITE,
            host="original_host",
            port=5432
        )
        
        # Test getter
        assert connection.host == "original_host"
        
        # Test setter
        connection.host = "new_host"
        assert connection.host == "new_host"
        assert connection.host_encrypted != "new_host"  # Should be encrypted
    
    def test_username_property_getter_setter(self):
        """Test username property getter and setter."""
        connection = SavedConnection(
            name="Test",
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432
        )
        
        # Test setter
        connection.username = "testuser"
        assert connection.username == "testuser"
        
        # Test None value
        connection.username = None
        assert connection.username_encrypted is None
    
    def test_password_property_getter_setter(self):
        """Test password property getter and setter."""
        connection = SavedConnection(
            name="Test",
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432
        )
        
        # Test setter
        connection.password = "testpass"
        assert connection.password == "testpass"
        
        # Test None value
        connection.password = None
        assert connection.password_encrypted is None
    
    def test_database_property_getter_setter(self):
        """Test database property getter and setter."""
        connection = SavedConnection(
            name="Test",
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432
        )
        
        # Test setter
        connection.database = "testdb"
        assert connection.database == "testdb"
        
        # Test None value
        connection.database = None
        assert connection.database_encrypted is None
    
    def test_to_dict_without_credentials(self):
        """Test to_dict method without credentials."""
        connection = SavedConnection(
            name="Test DB",
            description="Test description",
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432,
            username="user",
            password="pass",
            database="db"
        )
        
        result = connection.to_dict(include_credentials=False)
        
        assert isinstance(result, dict)
        assert result["name"] == "Test DB"
        assert result["description"] == "Test description"
        assert result["database_type"] == "sqlite"
        assert "host" in result
        assert "username" in result
        assert "database" in result
        assert "password" not in result  # Should not include password
    
    def test_to_dict_with_credentials(self):
        """Test to_dict method with credentials."""
        connection = SavedConnection(
            name="Test DB",
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432,
            username="user",
            password="pass",
            database="db"
        )
        
        result = connection.to_dict(include_credentials=True)
        
        assert "password" in result
        assert result["password"] == "pass"
    
    def test_repr(self):
        """Test string representation."""
        connection = SavedConnection(
            name="Test DB",
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432
        )
        
        repr_str = repr(connection)
        
        assert "SavedConnection" in repr_str
        assert "Test DB" in repr_str
        assert "sqlite" in repr_str.lower()


@pytest.mark.unit
class TestConnectionHistory:
    """Unit tests for ConnectionHistory model."""
    
    def test_connection_history_initialization(self):
        """Test ConnectionHistory initialization."""
        history = ConnectionHistory(
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432,
            status=ConnectionStatus.SUCCESS,
            response_time_ms=150
        )
        
        assert history.database_type == DatabaseType.SQLITE
        assert history.host == "localhost"
        assert history.port == 5432
        assert history.status == ConnectionStatus.SUCCESS
        assert history.response_time_ms == 150
    
    def test_connection_history_with_error(self):
        """Test ConnectionHistory with error information."""
        history = ConnectionHistory(
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432,
            status=ConnectionStatus.FAILED,
            error_message="Connection timeout",
            error_code="TIMEOUT"
        )
        
        assert history.status == ConnectionStatus.FAILED
        assert history.error_message == "Connection timeout"
        assert history.error_code == "TIMEOUT"
    
    def test_to_dict(self):
        """Test to_dict method."""
        history = ConnectionHistory(
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432,
            status=ConnectionStatus.SUCCESS,
            response_time_ms=150
        )
        
        result = history.to_dict()
        
        assert isinstance(result, dict)
        assert result["database_type"] == "sqlite"
        assert result["host"] == "localhost"
        assert result["port"] == 5432
        assert result["status"] == "success"
        assert result["response_time_ms"] == 150
    
    def test_repr(self):
        """Test string representation."""
        history = ConnectionHistory(
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432,
            status=ConnectionStatus.SUCCESS
        )
        
        repr_str = repr(history)
        
        assert "ConnectionHistory" in repr_str
        assert "success" in repr_str.lower()


@pytest.mark.unit
class TestQueryHistory:
    """Unit tests for QueryHistory model."""
    
    def test_query_history_initialization(self):
        """Test QueryHistory initialization."""
        query = QueryHistory(
            database_type=DatabaseType.SQLITE,
            query_text="SELECT * FROM users",
            query_type="SELECT",
            row_count=10,
            execution_time_ms=45,
            success=True
        )
        
        assert query.database_type == DatabaseType.SQLITE
        assert query.query_text == "SELECT * FROM users"
        assert query.query_type == "SELECT"
        assert query.row_count == 10
        assert query.execution_time_ms == 45
        assert query.success is True
    
    def test_query_history_with_error(self):
        """Test QueryHistory with error information."""
        query = QueryHistory(
            database_type=DatabaseType.SQLITE,
            query_text="SELECT * FROM invalid_table",
            query_type="SELECT",
            success=False,
            error_message="Table does not exist"
        )
        
        assert query.success is False
        assert query.error_message == "Table does not exist"
    
    def test_to_dict(self):
        """Test to_dict method."""
        query = QueryHistory(
            database_type=DatabaseType.SQLITE,
            query_text="SELECT * FROM users",
            query_type="SELECT",
            row_count=10,
            execution_time_ms=45,
            success=True
        )
        
        result = query.to_dict()
        
        assert isinstance(result, dict)
        assert result["database_type"] == "sqlite"
        assert result["query_type"] == "SELECT"
        assert result["row_count"] == 10
        assert result["success"] is True
        assert len(result["query_text"]) <= 203  # Max 200 + "..."
    
    def test_to_dict_truncates_long_query(self):
        """Test that to_dict truncates long query text."""
        long_query = "SELECT * FROM " + "a" * 300
        query = QueryHistory(
            database_type=DatabaseType.SQLITE,
            query_text=long_query,
            query_type="SELECT",
            success=True
        )
        
        result = query.to_dict()
        
        assert result["query_text"].endswith("...")
        assert len(result["query_text"]) <= 203
    
    def test_repr(self):
        """Test string representation."""
        query = QueryHistory(
            database_type=DatabaseType.SQLITE,
            query_text="SELECT * FROM users",
            query_type="SELECT",
            success=True
        )
        
        repr_str = repr(query)
        
        assert "QueryHistory" in repr_str
        assert "SELECT" in repr_str
