"""
Unit tests for app.apis.connection.drivers.driver_base module.

Tests BaseDatabaseService abstract base class functionality.
"""

import pytest
from app.apis.connection.drivers.driver_base import BaseDatabaseService


@pytest.mark.unit
class TestBaseDatabaseService:
    """Unit tests for BaseDatabaseService."""
    
    def test_base_database_service_initialization(self):
        """Test BaseDatabaseService initialization."""
        # Create a concrete implementation for testing
        class TestService(BaseDatabaseService):
            def test_connection(self, request):
                pass
            
            def create_connection_string(self, request):
                return "test://connection"
            
            def get_tables(self, request):
                return []
            
            def get_table_data(self, request, table_name, limit=10, offset=0):
                return [], 0
            
            def get_table_schema(self, request, table_name):
                return []
            
            def is_serverless_database(self, host):
                return False
        
        service = TestService(default_timeout=10)
        
        assert service.default_timeout == 10
        assert service.logger is not None
    
    def test_is_local_database_with_localhost(self):
        """Test is_local_database with localhost."""
        class TestService(BaseDatabaseService):
            def test_connection(self, request):
                pass
            
            def create_connection_string(self, request):
                return "test://connection"
            
            def get_tables(self, request):
                return []
            
            def get_table_data(self, request, table_name, limit=10, offset=0):
                return [], 0
            
            def get_table_schema(self, request, table_name):
                return []
            
            def is_serverless_database(self, host):
                return False
        
        service = TestService()
        
        assert service.is_local_database("localhost") is True
        assert service.is_local_database("127.0.0.1") is True
        assert service.is_local_database("::1") is True
    
    def test_is_local_database_with_private_ip(self):
        """Test is_local_database with private IP addresses."""
        class TestService(BaseDatabaseService):
            def test_connection(self, request):
                pass
            
            def create_connection_string(self, request):
                return "test://connection"
            
            def get_tables(self, request):
                return []
            
            def get_table_data(self, request, table_name, limit=10, offset=0):
                return [], 0
            
            def get_table_schema(self, request, table_name):
                return []
            
            def is_serverless_database(self, host):
                return False
        
        service = TestService()
        
        assert service.is_local_database("192.168.1.1") is True
        assert service.is_local_database("10.0.0.1") is True
        assert service.is_local_database("172.16.0.1") is True
    
    def test_is_local_database_with_public_ip(self):
        """Test is_local_database with public IP addresses."""
        class TestService(BaseDatabaseService):
            def test_connection(self, request):
                pass
            
            def create_connection_string(self, request):
                return "test://connection"
            
            def get_tables(self, request):
                return []
            
            def get_table_data(self, request, table_name, limit=10, offset=0):
                return [], 0
            
            def get_table_schema(self, request, table_name):
                return []
            
            def is_serverless_database(self, host):
                return False
        
        service = TestService()
        
        assert service.is_local_database("8.8.8.8") is False
        assert service.is_local_database("1.1.1.1") is False
    
    def test_abstract_methods_must_be_implemented(self):
        """Test that abstract methods must be implemented."""
        with pytest.raises(TypeError):
            # Should fail because abstract methods aren't implemented
            BaseDatabaseService()

    def test_is_local_database_empty_host(self):
        """Test is_local_database with empty host (line 97)."""
        class TestService(BaseDatabaseService):
            def test_connection(self, request):
                pass

            def create_connection_string(self, request):
                return "test://connection"

            def get_tables(self, request):
                return []

            def get_table_data(self, request, table_name, limit=10, offset=0):
                return [], 0

            def get_table_schema(self, request, table_name):
                return []

            def is_serverless_database(self, host):
                return False

        service = TestService()

        assert service.is_local_database("") is False
        assert service.is_local_database("   ") is False

    def test_is_local_database_local_domain(self):
        """Test is_local_database with .local domain (line 107)."""
        class TestService(BaseDatabaseService):
            def test_connection(self, request):
                pass

            def create_connection_string(self, request):
                return "test://connection"

            def get_tables(self, request):
                return []

            def get_table_data(self, request, table_name, limit=10, offset=0):
                return [], 0

            def get_table_schema(self, request, table_name):
                return []

            def is_serverless_database(self, host):
                return False

        service = TestService()

        assert service.is_local_database("myhost.local") is True
        assert service.is_local_database("database.local") is True

    def test_is_local_database_dns_resolution_private_ip(self):
        """Test is_local_database with DNS resolution to private IP (line 124)."""
        class TestService(BaseDatabaseService):
            def test_connection(self, request):
                pass

            def create_connection_string(self, request):
                return "test://connection"

            def get_tables(self, request):
                return []

            def get_table_data(self, request, table_name, limit=10, offset=0):
                return [], 0

            def get_table_schema(self, request, table_name):
                return []

            def is_serverless_database(self, host):
                return False

        service = TestService()

        # Test with a hostname that resolves to a private IP
        # We'll mock socket.gethostbyname to return a private IP
        import socket
        original_gethostbyname = socket.gethostbyname

        def mock_gethostbyname(hostname):
            if hostname == "internal-db.company.com":
                return "192.168.1.100"
            return original_gethostbyname(hostname)

        socket.gethostbyname = mock_gethostbyname

        try:
            assert service.is_local_database("internal-db.company.com") is True
        finally:
            socket.gethostbyname = original_gethostbyname

    def test_validate_request_empty_host(self):
        """Test _validate_request with empty host (line 248)."""
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        from app.core.exceptions import DatabaseConnectionException

        class TestService(BaseDatabaseService):
            def test_connection(self, request):
                pass

            def create_connection_string(self, request):
                return "test://connection"

            def get_tables(self, request):
                return []

            def get_table_data(self, request, table_name, limit=10, offset=0):
                return [], 0

            def get_table_schema(self, request, table_name):
                return []

            def is_serverless_database(self, host):
                return False

        service = TestService()

        # Create a mock request with empty host
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="validhost",  # Valid host initially
            port=5432,
            database="testdb",
            username="user",
            password="pass"
        )
        # Manually set host to empty to bypass Pydantic validation
        request.host = ""

        with pytest.raises(DatabaseConnectionException) as exc_info:
            service._validate_request(request)

        assert exc_info.value.error_code == "INVALID_HOST"

    def test_validate_request_sqlite_early_return(self):
        """Test _validate_request with SQLite returns early (line 256)."""
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        class TestService(BaseDatabaseService):
            def test_connection(self, request):
                pass

            def create_connection_string(self, request):
                return "test://connection"

            def get_tables(self, request):
                return []

            def get_table_data(self, request, table_name, limit=10, offset=0):
                return [], 0

            def get_table_schema(self, request, table_name):
                return []

            def is_serverless_database(self, host):
                return False

        service = TestService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/path/to/db.sqlite",
            port=0,  # SQLite doesn't use port
            database="",  # SQLite doesn't require database name
            username="",  # SQLite doesn't require username
            password=""   # SQLite doesn't require password
        )

        # Should not raise any exception - early return for SQLite
        service._validate_request(request)

    def test_validate_request_empty_username(self):
        """Test _validate_request with empty username (line 260)."""
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        from app.core.exceptions import DatabaseConnectionException

        class TestService(BaseDatabaseService):
            def test_connection(self, request):
                pass

            def create_connection_string(self, request):
                return "test://connection"

            def get_tables(self, request):
                return []

            def get_table_data(self, request, table_name, limit=10, offset=0):
                return [], 0

            def get_table_schema(self, request, table_name):
                return []

            def is_serverless_database(self, host):
                return False

        service = TestService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            database="testdb",
            username="validuser",  # Valid initially
            password="pass"
        )
        # Manually set username to empty
        request.username = ""

        with pytest.raises(DatabaseConnectionException) as exc_info:
            service._validate_request(request)

        assert exc_info.value.error_code == "INVALID_USERNAME"

    def test_validate_request_empty_password(self):
        """Test _validate_request with empty password (line 267)."""
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        from app.core.exceptions import DatabaseConnectionException

        class TestService(BaseDatabaseService):
            def test_connection(self, request):
                pass

            def create_connection_string(self, request):
                return "test://connection"

            def get_tables(self, request):
                return []

            def get_table_data(self, request, table_name, limit=10, offset=0):
                return [], 0

            def get_table_schema(self, request, table_name):
                return []

            def is_serverless_database(self, host):
                return False

        service = TestService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            database="testdb",
            username="user",
            password="validpass"  # Valid initially
        )
        # Manually set password to empty
        request.password = ""

        with pytest.raises(DatabaseConnectionException) as exc_info:
            service._validate_request(request)

        assert exc_info.value.error_code == "INVALID_PASSWORD"

    def test_validate_request_empty_database_non_es_neo4j(self):
        """Test _validate_request with empty database for non-ES/Neo4j (line 277)."""
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        from app.core.exceptions import DatabaseConnectionException

        class TestService(BaseDatabaseService):
            def test_connection(self, request):
                pass

            def create_connection_string(self, request):
                return "test://connection"

            def get_tables(self, request):
                return []

            def get_table_data(self, request, table_name, limit=10, offset=0):
                return [], 0

            def get_table_schema(self, request, table_name):
                return []

            def is_serverless_database(self, host):
                return False

        service = TestService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            database="validdb",  # Valid initially
            username="user",
            password="pass"
        )
        # Manually set database to empty
        request.database = ""

        with pytest.raises(DatabaseConnectionException) as exc_info:
            service._validate_request(request)

        assert exc_info.value.error_code == "INVALID_DATABASE"

    def test_validate_request_invalid_port(self):
        """Test _validate_request with invalid port (line 284)."""
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        from app.core.exceptions import DatabaseConnectionException

        class TestService(BaseDatabaseService):
            def test_connection(self, request):
                pass

            def create_connection_string(self, request):
                return "test://connection"

            def get_tables(self, request):
                return []

            def get_table_data(self, request, table_name, limit=10, offset=0):
                return [], 0

            def get_table_schema(self, request, table_name):
                return []

            def is_serverless_database(self, host):
                return False

        service = TestService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,  # Valid port initially
            database="testdb",
            username="user",
            password="pass"
        )
        # Manually set port to invalid value
        request.port = 99999

        with pytest.raises(DatabaseConnectionException) as exc_info:
            service._validate_request(request)

        assert exc_info.value.error_code == "INVALID_PORT"
