"""
Unit tests for app.apis.connection.drivers.mysql module.

Tests MySQLService functionality.
"""

import pytest
import socket
from unittest.mock import Mock, patch, MagicMock, AsyncMock
from asyncmy.errors import MySQLError
from app.apis.connection.drivers.mysql import MySQLService
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.core.exceptions import DatabaseConnectionException, DatabaseAuthenticationException


@pytest.fixture
def mysql_service():
    return MySQLService(use_connection_pool=False)


@pytest.fixture
def base_request():
    return DatabaseConnectionRequest(
        database_type=DatabaseType.MYSQL,
        host="localhost",
        port=3306,
        username="user",
        password="pass",
        database="testdb",
        timeout=5,
        ssl=None
    )


def mysql_error(errno, msg="error"):
    err = MySQLError(msg)
    err.errno = errno
    return err


@pytest.mark.unit
class TestMySQLService:
    """Unit tests for MySQLService."""
    
    def test_mysql_service_initialization(self):
        """Test MySQLService initialization."""
        service = MySQLService()
        
        assert service is not None
        assert hasattr(service, 'default_timeout')
        assert hasattr(service, 'logger')
    
    def test_mysql_service_initialization_with_custom_timeout(self):
        """Test MySQLService initialization with custom timeout."""
        service = MySQLService(default_timeout=10)
        
        assert service.default_timeout == 10
    
    def test_mysql_service_initialization_without_pool(self):
        """Test MySQLService initialization without connection pool."""
        service = MySQLService(use_connection_pool=False)
        
        assert service.use_connection_pool is False
        assert service.pool_manager is None
    
    def test_mysql_service_initialization_pool_failure(self):
        """Test MySQLService initialization when pool manager fails."""
        with patch('app.core.connection_pool.get_connection_pool_manager', side_effect=Exception("Pool error")):
            service = MySQLService(use_connection_pool=True)
            
            assert service.use_connection_pool is False
            assert service.pool_manager is None
    
    def test_mysql_service_create_connection_string(self):
        """Test MySQL connection string creation."""
        service = MySQLService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        conn_string = service.create_connection_string(request)
        
        # Connection string should contain key components
        assert "localhost" in conn_string or "testdb" in conn_string
        assert "password=***" in conn_string  # Password should be masked
    
    def test_mysql_service_is_serverless_database(self):
        """Test MySQL serverless database detection."""
        service = MySQLService()
        
        # Cloud MySQL hosts should be detected
        assert service.is_serverless_database("planetscale.com") is True
        assert service.is_serverless_database("skysql.com") is True
        assert service.is_serverless_database("localhost") is False
        assert service.is_serverless_database("test.psdb.cloud") is True
        assert service.is_serverless_database("test.mysql.database.azure.com") is True
        assert service.is_serverless_database("test.rds.amazonaws.com") is True
    
    def test_mysql_service_determine_ssl_usage_explicit(self):
        """Test SSL determination with explicit SSL setting."""
        service = MySQLService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb",
            ssl=True
        )
        
        assert service._determine_ssl_usage(request) is True
        
        request2 = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb",
            ssl=False
        )
        
        assert service._determine_ssl_usage(request2) is False
    
    def test_mysql_service_determine_ssl_usage_auto_detect(self):
        """Test SSL determination with auto-detection."""
        service = MySQLService()
        
        # Serverless should auto-enable SSL
        request1 = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="planetscale.com",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb",
            ssl=None
        )
        
        assert service._determine_ssl_usage(request1) is True
        
        # Local should not use SSL
        request2 = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb",
            ssl=None
        )
        
        assert service._determine_ssl_usage(request2) is False
    
    def test_mysql_service_create_connection_config_local(self):
        """Test connection config creation for local database."""
        service = MySQLService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        config = service.create_connection_config(request)
        
        assert config["host"] == "localhost"
        assert config["port"] == 3306
        assert config["user"] == "testuser"
        assert config["password"] == "testpass"
        assert config["database"] == "testdb"
        assert "ssl" not in config or config["ssl"] is None
    
    def test_mysql_service_create_connection_config_serverless(self):
        """Test connection config creation for serverless database."""
        service = MySQLService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="planetscale.com",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb",
            timeout=5
        )
        
        config = service.create_connection_config(request)
        
        # assert config["ssl_disabled"] is False # No longer exists
        assert "ssl" in config
        assert config["connect_timeout"] >= 10
    
    def test_mysql_service_create_connection_config_skysql(self):
        """Test connection config creation for SkySQL."""
        service = MySQLService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="test.skysql.com",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        config = service.create_connection_config(request)
        
        assert "ssl" in config
        # TLS versions logic might be inside SSLContext, hard to check via dict key
        # We can check if we handled SkySQL properly by checking if 'ssl' is an object
        assert config["ssl"] is not None
    
    def test_mysql_service_validate_port_connectivity_success(self):
        """Test port connectivity validation success."""
        service = MySQLService()
        
        with patch('socket.socket') as mock_socket:
            mock_sock = Mock()
            mock_sock.connect_ex.return_value = 0
            mock_socket.return_value = mock_sock
            
            result = service._validate_port_connectivity("localhost", 3306)
            
            assert result is True
            mock_sock.close.assert_called_once()
    
    def test_mysql_service_validate_port_connectivity_failure(self):
        """Test port connectivity validation failure."""
        service = MySQLService()
        
        with patch('socket.socket') as mock_socket:
            mock_sock = Mock()
            mock_sock.connect_ex.return_value = 1
            mock_socket.return_value = mock_sock
            
            result = service._validate_port_connectivity("localhost", 3306)
            
            assert result is False
    
    def test_mysql_service_validate_port_connectivity_dns_error(self):
        """Test port connectivity validation with DNS error."""
        service = MySQLService()
        
        with patch('socket.socket') as mock_socket:
            mock_sock = Mock()
            mock_sock.connect_ex.side_effect = socket.gaierror("DNS resolution failed")
            mock_socket.return_value = mock_sock
            
            result = service._validate_port_connectivity("invalid-host", 3306)
            
            assert result is False
    
    def test_mysql_service_validate_port_connectivity_timeout(self):
        """Test port connectivity validation with timeout."""
        service = MySQLService()
        
        with patch('socket.socket') as mock_socket:
            mock_sock = Mock()
            mock_sock.connect_ex.side_effect = socket.timeout()
            mock_socket.return_value = mock_sock
            
            result = service._validate_port_connectivity("localhost", 3306, timeout=1)
            
            assert result is False
    
    def test_mysql_service_validate_port_connectivity_exception(self):
        """Test port connectivity validation with general exception."""
        service = MySQLService()
        
        with patch('socket.socket') as mock_socket:
            mock_sock = Mock()
            mock_sock.connect_ex.side_effect = Exception("Connection error")
            mock_socket.return_value = mock_sock
            
            result = service._validate_port_connectivity("localhost", 3306)
            
            assert result is False
    
    @pytest.mark.asyncio
    async def test_mysql_service_get_connection_with_pool(self):
        """Test getting connection with connection pool."""
        service = MySQLService(use_connection_pool=True)
        
        mock_pool_manager = Mock()
        mock_context = AsyncMock()
        mock_conn = MagicMock()
        mock_context.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_context.__aexit__ = AsyncMock(return_value=None)
        mock_pool_manager.async_get_connection.return_value = mock_context
        service.pool_manager = mock_pool_manager
        
        config = {"host": "localhost", "port": 3306}
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        async with service._get_connection(config, request) as conn:
            assert conn == mock_conn
        
        mock_pool_manager.async_get_connection.assert_called_once()
        mock_context.__aexit__.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_mysql_service_get_connection_pool_fallback(self):
        """Test getting connection with pool failure fallback."""
        service = MySQLService(use_connection_pool=True)
        
        mock_pool_manager = Mock()
        mock_pool_manager.async_get_connection.side_effect = Exception("Pool error")
        service.pool_manager = mock_pool_manager
        
        config = {"host": "localhost", "port": 3306, "user": "test", "password": "test", "database": "test"}
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        mock_conn = MagicMock()
        mock_conn.close = MagicMock() # assuming close is sync/simple for now or updated
        
        async def connect_side_effect(*args, **kwargs):
             return mock_conn

        with patch('app.apis.connection.drivers.mysql.asyncmy.connect', side_effect=connect_side_effect) as mock_connect:
            async with service._get_connection(config, request) as conn:
                assert conn == mock_conn
            
            mock_conn.close.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_mysql_service_get_connection_direct(self):
        """Test getting connection without pool."""
        service = MySQLService(use_connection_pool=False)
        
        config = {"host": "localhost", "port": 3306, "user": "test", "password": "test", "database": "test"}
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        mock_conn = MagicMock()
        mock_conn.close = MagicMock()

        async def connect_side_effect(*args, **kwargs):
             return mock_conn

        with patch('app.apis.connection.drivers.mysql.asyncmy.connect', side_effect=connect_side_effect) as mock_connect:
            async with service._get_connection(config, request) as conn:
                assert conn == mock_conn
            
            mock_conn.close.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_mysql_service_get_connection_close_error(self):
        """Test getting connection with close error."""
        service = MySQLService(use_connection_pool=False)
        
        config = {"host": "localhost", "port": 3306, "user": "test", "password": "test", "database": "test"}
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        mock_conn = MagicMock()
        mock_conn.close.side_effect = Exception("Close error")
        
        async def connect_side_effect(*args, **kwargs):
             return mock_conn

        with patch('app.apis.connection.drivers.mysql.asyncmy.connect', side_effect=connect_side_effect):
            # Should not raise exception
            async with service._get_connection(config, request) as conn:
                assert conn == mock_conn
    
    def test_mysql_service_parse_mysql_error_authentication(self):
        """Test parsing MySQL authentication error."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 1045
        error.msg = "Access denied"
        
        error_info = service._parse_mysql_error(error, "localhost")
        
        assert error_info["error_code"] == "AUTHENTICATION_FAILED"
        assert error_info["details"]["error_type"] == "authentication"
    
    def test_mysql_service_parse_mysql_error_database_not_found(self):
        """Test parsing MySQL database not found error."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 1049
        error.msg = "Database not found"
        
        error_info = service._parse_mysql_error(error, "localhost")
        
        assert error_info["error_code"] == "DATABASE_NOT_FOUND"
        assert error_info["details"]["error_type"] == "database_not_found"
    
    def test_mysql_service_parse_mysql_error_connection_refused(self):
        """Test parsing MySQL connection refused error."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 2003
        error.msg = "Connection refused"
        
        error_info = service._parse_mysql_error(error, "localhost")
        
        assert error_info["error_code"] == "CONNECTION_REFUSED"
        assert error_info["details"]["error_type"] == "connection_refused"
    
    def test_mysql_service_parse_mysql_error_host_unreachable(self):
        """Test parsing MySQL host unreachable error."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 2002
        error.msg = "Host unreachable"
        
        error_info = service._parse_mysql_error(error, "localhost")
        
        assert error_info["error_code"] == "HOST_UNREACHABLE"
        assert error_info["details"]["error_type"] == "host_unreachable"
    
    def test_mysql_service_parse_mysql_error_timeout(self):
        """Test parsing MySQL timeout error."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 2006
        error.msg = "Connection timeout"
        
        error_info = service._parse_mysql_error(error, "localhost")
        
        assert error_info["error_code"] == "CONNECTION_TIMEOUT"
        assert error_info["details"]["error_type"] == "timeout"
    
    def test_mysql_service_parse_mysql_error_ssl_cloud(self):
        """Test parsing MySQL SSL error for cloud database."""
        service = MySQLService()
        
        class MockMySQLError(MySQLError):
            def __init__(self):
                super().__init__()
                self.errno = 2026
                self.msg = "SSL connection error"
            
            def __str__(self):
                return "SSL connection error"
        
        error = MockMySQLError()
        with patch.object(service, 'is_serverless_database', return_value=True):
            error_info = service._parse_mysql_error(error, "planetscale.com")
        
        assert error_info["error_code"] == "SSL_REQUIRED"
        assert error_info["details"]["cloud_database"] is True
    
    def test_mysql_service_parse_mysql_error_ssl_local(self):
        """Test parsing MySQL SSL error for local database."""
        service = MySQLService()
        
        class MockMySQLError(MySQLError):
            def __init__(self):
                super().__init__()
                self.errno = 2026
                self.msg = "SSL connection error"
            
            def __str__(self):
                return "SSL connection error"
        
        error = MockMySQLError()
        with patch.object(service, 'is_serverless_database', return_value=False):
            error_info = service._parse_mysql_error(error, "localhost")
        
        assert error_info["error_code"] == "SSL_ERROR"
        assert error_info["details"].get("cloud_database") is not True
    
    def test_mysql_service_parse_mysql_error_cloud_provider(self):
        """Test parsing MySQL error for cloud provider."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 1045
        error.msg = "Access denied"
        
        error_info = service._parse_mysql_error(error, "test.planetscale.com")
        
        assert "planetscale" in error_info["error_code"].lower() or error_info["error_code"] == "AUTHENTICATION_FAILED"
    
    def test_mysql_service_parse_mysql_error_generic(self):
        """Test parsing generic MySQL error."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 9999
        error.msg = "Unknown error"
        
        error_info = service._parse_mysql_error(error, "localhost")
        
        assert error_info["error_code"] == "MYSQL_ERROR"
        assert error_info["details"]["error_type"] == "mysql_error"
    
    def test_mysql_service_handle_common_mysql_errors_all_codes(self):
        """Test handling all common MySQL error codes."""
        service = MySQLService()
        
        error_codes = [1045, 1049, 2003, 2002, 2006]
        
        for code in error_codes:
            error = MySQLError()
            error.errno = code
            error.msg = f"Error {code}"
            
            error_info = service._handle_common_mysql_errors(error, code, "localhost", "error")
            
            assert "error_code" in error_info
            assert "message" in error_info
            assert "details" in error_info
    
    def test_mysql_service_handle_common_mysql_errors_unknown(self):
        """Test handling unknown MySQL error code."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 9999
        error.msg = "Unknown error"
        
        error_info = service._handle_common_mysql_errors(error, 9999, "localhost", "error")
        
        assert error_info["error_code"] == "MYSQL_ERROR"
    
    def test_mysql_service_handle_ssl_errors_cloud(self):
        """Test handling SSL errors for cloud database."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 2026
        error.msg = "SSL error"
        
        error_info = service._handle_ssl_errors(error, 2026, "planetscale.com")
        
        assert error_info["error_code"] == "SSL_REQUIRED"
        assert error_info["details"]["cloud_database"] is True
    
    def test_mysql_service_handle_ssl_errors_local(self):
        """Test handling SSL errors for local database."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 2026
        error.msg = "SSL error"
        
        error_info = service._handle_ssl_errors(error, 2026, "localhost")
        
        assert error_info["error_code"] == "SSL_ERROR"
        assert error_info["details"].get("cloud_database") is not True
    
    def test_mysql_service_is_cloud_provider_error(self):
        """Test cloud provider error detection."""
        service = MySQLService()
        
        assert service._is_cloud_provider_error("planetscale.com", 1045) is True
        assert service._is_cloud_provider_error("test.rds.amazonaws.com", 2003) is True
        assert service._is_cloud_provider_error("test.skysql.com", 2002) is True
        assert service._is_cloud_provider_error("localhost", 1045) is False
        assert service._is_cloud_provider_error("planetscale.com", 9999) is False
    
    def test_mysql_service_handle_cloud_provider_errors_planetscale(self):
        """Test handling PlanetScale specific errors."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 1045
        error.msg = "Access denied"
        
        error_info = service._handle_cloud_provider_errors(error, 1045, "test.planetscale.com", "test.planetscale.com")
        
        assert error_info["error_code"] == "PLANETSCALE_AUTH_FAILED"
        assert error_info["details"]["provider"] == "planetscale"
    
    def test_mysql_service_handle_cloud_provider_errors_aws_rds(self):
        """Test handling AWS RDS specific errors."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 1045
        error.msg = "Access denied"
        
        error_info = service._handle_cloud_provider_errors(error, 1045, "test.rds.amazonaws.com", "test.rds.amazonaws.com")
        
        assert error_info["error_code"] == "AWS_RDS_AUTH_FAILED"
        assert error_info["details"]["provider"] == "aws_rds"
    
    def test_mysql_service_handle_cloud_provider_errors_skysql_auth(self):
        """Test handling SkySQL authentication errors."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 1045
        error.msg = "Access denied"
        
        error_info = service._handle_cloud_provider_errors(error, 1045, "test.skysql.com", "test.skysql.com")
        
        assert error_info["error_code"] == "SKYSQL_AUTH_FAILED"
        assert error_info["details"]["provider"] == "mariadb_skysql"
        assert "hint" in error_info["details"]
    
    def test_mysql_service_handle_cloud_provider_errors_skysql_connection(self):
        """Test handling SkySQL connection errors."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 2003
        error.msg = "Connection failed"
        
        error_info = service._handle_cloud_provider_errors(error, 2003, "test.skysql.com", "test.skysql.com")
        
        assert error_info["error_code"] == "SKYSQL_CONNECTION_FAILED"
        assert error_info["details"]["provider"] == "mariadb_skysql"
        assert "hint" in error_info["details"]
    
    def test_mysql_service_handle_cloud_provider_errors_skysql_unknown(self):
        """Test handling SkySQL unknown errors."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 9999
        error.msg = "Unknown error"
        
        error_info = service._handle_cloud_provider_errors(error, 9999, "test.skysql.com", "test.skysql.com")
        
        assert error_info["error_code"] == "MYSQL_ERROR"
    
    def test_mysql_service_handle_cloud_provider_errors_generic(self):
        """Test handling generic cloud provider errors."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 1045
        error.msg = "Access denied"
        
        error_info = service._handle_cloud_provider_errors(error, 1045, "unknown-cloud.com", "unknown-cloud.com")
        
        assert error_info["error_code"] == "MYSQL_ERROR"
    
    def test_mysql_service_create_generic_error_response(self):
        """Test creating generic error response."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 9999
        error.msg = "Unknown error"
        
        error_info = service._create_generic_error_response(error, 9999, "localhost")
        
        assert error_info["error_code"] == "MYSQL_ERROR"
        assert error_info["details"]["mysql_error_code"] == 9999
        assert error_info["details"]["host"] == "localhost"
    
    def test_mysql_service_create_success_message_cloud(self):
        """Test creating success message for cloud database."""
        service = MySQLService()
        
        message = service._create_success_message("planetscale.com", None)
        
        assert "planetscale.com" in message
        assert "cloud" in message.lower() or "connected" in message.lower()
    
    def test_mysql_service_create_success_message_local(self):
        """Test creating success message for local database."""
        service = MySQLService()
        
        message = service._create_success_message("localhost", None)
        
        assert "localhost" in message
        assert "connected" in message.lower()
    
    def test_mysql_service_mask_password_config(self):
        """Test masking password in configuration."""
        service = MySQLService()
        
        config = {
            "host": "localhost",
            "port": 3306,
            "user": "testuser",
            "password": "secret123",
            "database": "testdb"
        }
        
        masked = service._mask_password_config(config)
        
        assert masked["password"] == "***"
        assert masked["host"] == "localhost"
        assert masked["port"] == 3306
    
    def test_mysql_service_mask_password_config_no_password(self):
        """Test masking config without password."""
        service = MySQLService()
        
        config = {
            "host": "localhost",
            "port": 3306,
            "user": "testuser",
            "database": "testdb"
        }
        
        masked = service._mask_password_config(config)
        
        assert masked == config
    
    @pytest.mark.asyncio
    async def test_mysql_service_get_table_row_count_success(self):
        """Test getting table row count successfully."""
        service = MySQLService()
        
        mock_cursor = AsyncMock()
        mock_cursor.fetchone.return_value = (100,)
        
        count = await service._get_table_row_count(mock_cursor, "test_table")
        
        assert count == 100
        mock_cursor.execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_mysql_service_get_table_row_count_failure(self):
        """Test getting table row count with failure."""
        service = MySQLService()
        
        mock_cursor = AsyncMock()
        mock_cursor.execute.side_effect = Exception("Query failed")
        
        count = await service._get_table_row_count(mock_cursor, "test_table")
        
        assert count == 0
    
    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_tables_success(self, mock_get_connection):
        """Test getting tables successfully."""
        service = MySQLService()
        
    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_tables_success(self, mock_get_connection):
        """Test getting tables successfully."""
        service = MySQLService()
        
        mock_conn = MagicMock()
        mock_cursor = AsyncMock()
        mock_cursor.fetchall.return_value = [
            ("users", "BASE TABLE", 100, 1.5),
            ("orders", "BASE TABLE", 50, 0.8)
        ]
        mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
        
        # Configure the async context manager mock correctly
        # _get_connection returns an async context manager
        mock_get_connection.return_value.__aenter__.return_value = mock_conn
        mock_get_connection.return_value.__aexit__.return_value = None
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        with patch.object(service, '_validate_port_connectivity', return_value=True):
            tables = await service.get_tables(request, include_row_counts=False)
        
        assert len(tables) == 2
        assert tables[0]["name"] == "users"
        assert tables[0]["estimated_rows"] == 100
    
    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_tables_with_row_counts(self, mock_get_connection):
        """Test getting tables with row counts."""
        service = MySQLService()
        
        mock_conn = MagicMock()
        mock_cursor = AsyncMock()
        mock_cursor.fetchall.return_value = [
            ("users", "BASE TABLE", 100, 1.5)
        ]
        mock_cursor.fetchone.return_value = (150,)  # Actual count
        mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
        
        # _get_connection returns an async context manager
        mock_get_connection.return_value.__aenter__.return_value = mock_conn
        mock_get_connection.return_value.__aexit__.return_value = None
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        with patch.object(service, '_validate_port_connectivity', return_value=True):
            tables = await service.get_tables(request, include_row_counts=True)
        
        assert len(tables) == 1
        assert tables[0]["estimated_rows"] == 150  # Should use actual count
    
    @pytest.mark.asyncio
    async def test_mysql_service_get_tables_port_unreachable(self):
        """Test getting tables with unreachable port."""
        service = MySQLService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        with patch.object(service, '_validate_port_connectivity', return_value=False):
            with pytest.raises(DatabaseConnectionException) as exc_info:
                await service.get_tables(request)
            
            assert "PORT_UNREACHABLE" in str(exc_info.value.error_code) or "port" in str(exc_info.value).lower()
    
    @pytest.mark.asyncio
    async def test_mysql_service_get_tables_skip_port_check_serverless(self):
        """Test getting tables skips port check for serverless."""
        service = MySQLService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="planetscale.com",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        with patch.object(service, '_validate_port_connectivity') as mock_validate:
            with patch.object(service, '_get_connection') as mock_get_connection:
                mock_conn = Mock()
                mock_cursor = AsyncMock()
                mock_cursor.fetchall.return_value = []
                
                # Configure cursor to be async context manager
                cursor_cm = MagicMock()
                cursor_cm.__aenter__ = AsyncMock(return_value=mock_cursor)
                cursor_cm.__aexit__ = AsyncMock(return_value=None)
                mock_conn.cursor.return_value = cursor_cm
                
                # Configure get_connection to be async context manager
                mock_get_connection.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
                mock_get_connection.return_value.__aexit__ = AsyncMock(return_value=None)
                
                await service.get_tables(request)
                
                # Port check should be skipped for serverless
                mock_validate.assert_not_called()
    
    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_tables_authentication_error(self, mock_get_connection):
        """Test getting tables with authentication error."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 1045
        error.msg = "Access denied"
        mock_get_connection.side_effect = error
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        with patch.object(service, '_validate_port_connectivity', return_value=True):
            with pytest.raises(DatabaseAuthenticationException):
                await service.get_tables(request)
    
    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_tables_connection_error(self, mock_get_connection):
        """Test getting tables with connection error."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 2003
        error.msg = "Connection refused"
        mock_get_connection.side_effect = error
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        with patch.object(service, '_validate_port_connectivity', return_value=True):
            with pytest.raises(DatabaseConnectionException):
                await service.get_tables(request)
    
    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_tables_database_not_found(self, mock_get_connection):
        """Test getting tables with database not found error."""
        service = MySQLService()
        
        error = MySQLError()
        error.errno = 1049
        error.msg = "Database not found"
        mock_get_connection.side_effect = error
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        with patch.object(service, '_validate_port_connectivity', return_value=True):
            with pytest.raises(DatabaseConnectionException) as exc_info:
                await service.get_tables(request)
            
            assert "DATABASE_NOT_FOUND" in str(exc_info.value.error_code) or "database" in str(exc_info.value).lower()
    
    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_table_data_success(self, mock_get_connection):
        """Test getting table data successfully."""
        service = MySQLService()
        
        mock_conn = Mock()
        mock_cursor = AsyncMock()
        # First call returns column info, second call returns data rows
        call_count = [0]
        def fetchall_side_effect(*args):
            call_count[0] += 1
            if call_count[0] == 1:
                return [("id", "int", "NO"), ("name", "varchar", "YES")]  # Column info
            else:
                return [(1, "John"), (2, "Jane")]  # Data rows
        
        mock_cursor.fetchall.side_effect = fetchall_side_effect
        
        # Setup fetchone to return count - needs to be called after COUNT query
        fetchone_count = [0]
        def fetchone_side_effect(*args):
            fetchone_count[0] += 1
            if fetchone_count[0] == 1:
                return (2,)  # Total count from COUNT(*)
            return None
        
        mock_cursor.fetchone.side_effect = fetchone_side_effect
        
        # Configure cursor to be async context manager
        cursor_cm = MagicMock()
        cursor_cm.__aenter__ = AsyncMock(return_value=mock_cursor)
        cursor_cm.__aexit__ = AsyncMock(return_value=None)
        mock_conn.cursor.return_value = cursor_cm

        # Configure get_connection to be async context manager
        mock_get_connection.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_get_connection.return_value.__aexit__ = AsyncMock(return_value=None)
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        data, total_count = await service.get_table_data(request, "users", limit=10, offset=0)
        
        assert len(data) == 2
        assert total_count == 2
        assert data[0]["id"] == "1"
        assert data[0]["name"] == "John"
    
    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_table_data_no_columns(self, mock_get_connection):
        """Test getting table data with no columns."""
        service = MySQLService()
        
        mock_conn = Mock()
        mock_cursor = AsyncMock()
        mock_cursor.fetchall.return_value = []  # No columns
        
        # Configure cursor to be async context manager
        cursor_cm = MagicMock()
        cursor_cm.__aenter__ = AsyncMock(return_value=mock_cursor)
        cursor_cm.__aexit__ = AsyncMock(return_value=None)
        mock_conn.cursor.return_value = cursor_cm
        
        # Configure get_connection to be async context manager
        mock_get_connection.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_get_connection.return_value.__aexit__ = AsyncMock(return_value=None)
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        with pytest.raises(DatabaseConnectionException) as exc_info:
            await service.get_table_data(request, "nonexistent_table")
        
        assert "TABLE_NOT_FOUND" in str(exc_info.value.error_code) or "table" in str(exc_info.value).lower()
    
    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_table_data_count_fallback(self, mock_get_connection):
        """Test getting table data with count fallback to estimate."""
        service = MySQLService()
        
        mock_conn = Mock()
        mock_cursor = AsyncMock()
        
        # Setup fetchall for columns and data
        call_count = [0]
        def fetchall_side_effect(*args):
            call_count[0] += 1
            if call_count[0] == 1:
                return [("id", "int", "NO"), ("name", "varchar", "YES")]  # Column info
            else:
                return [(1, "John")]  # Data rows
        
        mock_cursor.fetchall.side_effect = fetchall_side_effect
        
        # Setup execute to raise error on COUNT query
        execute_count = [0]
        def execute_side_effect(query, *args):
            execute_count[0] += 1
            if "COUNT(*)" in query:
                raise MySQLError()
            return None
        
        mock_cursor.execute.side_effect = execute_side_effect
        
        # Setup fetchone for estimate query
        fetchone_count = [0]
        def fetchone_side_effect(*args):
            fetchone_count[0] += 1
            if fetchone_count[0] == 1:
                # This is for the estimate query
                return (100,)
            return None
        
        mock_cursor.fetchone.side_effect = fetchone_side_effect
        mock_cursor.fetchone.side_effect = fetchone_side_effect
        
        # Configure cursor to be async context manager
        cursor_cm = MagicMock()
        cursor_cm.__aenter__ = AsyncMock(return_value=mock_cursor)
        cursor_cm.__aexit__ = AsyncMock(return_value=None)
        mock_conn.cursor.return_value = cursor_cm

        # Configure get_connection to be async context manager
        mock_get_connection.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_get_connection.return_value.__aexit__ = AsyncMock(return_value=None)
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        data, total_count = await service.get_table_data(request, "users", limit=10, offset=0)
        
        assert total_count == 100  # Should use estimate
    
    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_table_schema_success(self, mock_get_connection):
        """Test getting table schema successfully."""
        service = MySQLService()
        
        mock_conn = MagicMock()
        mock_cursor = AsyncMock()
        mock_cursor.fetchall.return_value = [
            ("id", "int", "NO", None, 1, "PK"),
            ("name", "varchar", "YES", "default", 2, "")
        ]
        mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
        
        # Async context manager setup
        mock_get_connection.return_value.__aenter__.return_value = mock_conn
        mock_get_connection.return_value.__aexit__.return_value = None
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        schema = await service.get_table_schema(request, "users")
        
        assert len(schema) == 2
        assert schema[0]["column_name"] == "id"
        assert schema[0]["data_type"] == "int"
        assert schema[0]["is_nullable"] is False
        assert schema[0]["column_key"] == "PK"
        assert schema[1]["column_name"] == "name"
        assert schema[1]["is_nullable"] is True
    
    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_table_schema_no_columns(self, mock_get_connection):
        """Test getting table schema with no columns."""
        service = MySQLService()
        
        mock_conn = MagicMock()
        mock_cursor = AsyncMock()
        mock_cursor.fetchall.return_value = []
        mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
        
        mock_get_connection.return_value.__aenter__.return_value = mock_conn
        mock_get_connection.return_value.__aexit__.return_value = None
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        with pytest.raises(DatabaseConnectionException) as exc_info:
            await service.get_table_schema(request, "nonexistent_table")
        
        assert "TABLE_NOT_FOUND" in str(exc_info.value.error_code) or "table" in str(exc_info.value).lower()
    
    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_table_schema_exception(self, mock_get_connection):
        """Test getting table schema with exception."""
        service = MySQLService()

        # Mock side effect for async connection acquisition
        # Can be done by raising in __aenter__
        mock_get_connection.side_effect = Exception("Connection error")

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        with pytest.raises(DatabaseConnectionException):
            await service.get_table_schema(request, "users")

    def test_mysql_service_parse_mysql_error_cloud_provider_detection(self):
        """Test _parse_mysql_error cloud provider error detection (line 530)."""
        service = MySQLService()

        error = MySQLError()
        error.errno = 2001  # Use 2001 which is not in common errors but can be in cloud provider check
        error.msg = "Connection refused"

        with patch.object(service, '_is_cloud_provider_error', return_value=True), \
             patch.object(service, '_handle_cloud_provider_errors') as mock_handle_cloud:
            mock_handle_cloud.return_value = {"error_code": "CLOUD_ERROR"}

            result = service._parse_mysql_error(error, "test.planetscale.com")

            mock_handle_cloud.assert_called_once_with(error, 2001, "test.planetscale.com", "test.planetscale.com")
            assert result["error_code"] == "CLOUD_ERROR"

    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_tables_timeout_error(self, mock_get_connection):
        """Test getting tables with timeout error (lines 1032-1035)."""
        service = MySQLService()

        error = MySQLError()
        error.errno = 2006
        error.msg = "MySQL server has gone away"
        mock_get_connection.side_effect = error

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        with patch.object(service, '_validate_port_connectivity', return_value=True):
            with pytest.raises(DatabaseConnectionException) as exc_info:
                await service.get_tables(request)

            assert "CONNECTION_TIMEOUT" in str(exc_info.value.error_code) or "timeout" in str(exc_info.value).lower()

    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_tables_mysql_error_handling(self, mock_get_connection):
        """Test getting tables with various MySQL error handling (lines 1050-1089)."""
        service = MySQLService()

        # Test with socket error
        mock_get_connection.side_effect = socket.error("Network is unreachable")

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        with patch.object(service, '_validate_port_connectivity', return_value=True):
            with pytest.raises(DatabaseConnectionException) as exc_info:
                await service.get_tables(request)

            assert "NETWORK_ERROR" in str(exc_info.value.error_code) or "network" in str(exc_info.value).lower()

    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_tables_cursor_close_finally(self, mock_get_connection):
        """Test getting tables cursor close in finally block (lines 1108-1109)."""
        service = MySQLService()

        mock_conn = Mock()
        mock_cursor = AsyncMock()
        mock_cursor.fetchall.return_value = [
            ("users", "BASE TABLE", 100, 1.5)
        ]
        
        # Configure cursor to be async context manager
        cursor_cm = MagicMock()
        cursor_cm.__aenter__ = AsyncMock(return_value=mock_cursor)
        cursor_cm.__aexit__ = AsyncMock(return_value=None)
        mock_conn.cursor.return_value = cursor_cm
        
        # Configure get_connection to be async context manager
        mock_get_connection.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_get_connection.return_value.__aexit__ = AsyncMock(return_value=None)

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        with patch.object(service, '_validate_port_connectivity', return_value=True):
            tables = await service.get_tables(request)

        assert len(tables) == 1
        # Explicit close call is no longer required with async context manager
        # mock_cursor.close.assert_called_once()

    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_table_data_retry_logic_serverless(self, mock_get_connection):
        """Test getting table data retry logic for serverless (lines 1153-1154)."""
        service = MySQLService()

        mock_conn = Mock()
        mock_cursor = AsyncMock()
        mock_cursor.fetchall.side_effect = [
            [("id", "int", "NO"), ("name", "varchar", "YES")],  # Column info
            [(1, "John")]  # Data rows
        ]
        mock_cursor.fetchone.return_value = (1,)  # Total count
        
        # Configure cursor to be async context manager
        cursor_cm = MagicMock()
        cursor_cm.__aenter__ = AsyncMock(return_value=mock_cursor)
        cursor_cm.__aexit__ = AsyncMock(return_value=None)
        mock_conn.cursor.return_value = cursor_cm

        # Configure get_connection to be async context manager
        mock_get_connection.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_get_connection.return_value.__aexit__ = AsyncMock(return_value=None)

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="planetscale.com",  # Serverless
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        data, total_count = await service.get_table_data(request, "users", limit=10, offset=0)

        assert len(data) == 1
        assert total_count == 1
        # Should have 2 retries for serverless
        assert mock_cursor.execute.call_count >= 2

    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_table_data_mysql_error_retry_loop(self, mock_get_connection):
        """Test getting table data MySQL error in retry loop (lines 1215-1220)."""
        service = MySQLService()

        # Create context managers for the mock
        call_count = [0]

        class MockContextManager:
            def __init__(self, should_fail=False):
                self.should_fail = should_fail
                if not should_fail:
                    self.conn = Mock()
                    self.cursor = AsyncMock()
                    self.cursor.fetchall.side_effect = [
                        [("id", "int", "NO")],  # Column info
                        [(1,)]  # Data rows
                    ]
                    self.cursor.fetchone.return_value = (1,)  # Total count
                    
                    # Ensure cursor() returns an async context manager
                    cursor_cm = MagicMock()
                    cursor_cm.__aenter__ = AsyncMock(return_value=self.cursor)
                    cursor_cm.__aexit__ = AsyncMock(return_value=None)
                    self.conn.cursor.return_value = cursor_cm

            async def __aenter__(self):
                if self.should_fail:
                    error = MySQLError()
                    error.errno = 2003
                    raise error
                return self.conn

            async def __aexit__(self, exc_type, exc_val, exc_tb):
                return None

        def side_effect(*args, **kwargs):
            call_count[0] += 1
            return MockContextManager(should_fail=(call_count[0] == 1))

        mock_get_connection.side_effect = side_effect

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="planetscale.com",  # Serverless to enable retries
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        data, total_count = await service.get_table_data(request, "users", limit=10, offset=0)

        assert len(data) == 1
        assert total_count == 1
        # Should have been called twice (first failed, second succeeded)
        assert call_count[0] == 2

    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_table_data_final_error_after_retries(self, mock_get_connection):
        """Test getting table data final error after retries (lines 1227-1229)."""
        service = MySQLService()

        # Always raise MySQL error
        error = MySQLError("Connection refused")
        error.errno = 2003
        mock_get_connection.side_effect = error

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="planetscale.com",  # Serverless to enable retries
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        with pytest.raises(MySQLError) as exc_info:
            await service.get_table_data(request, "users", limit=10, offset=0)

        assert exc_info.value.errno == 2003

    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_table_data_cursor_close_finally(self, mock_get_connection):
        """Test getting table data cursor close in finally block (lines 1240-1241)."""
        service = MySQLService()

        mock_conn = Mock()
        mock_cursor = AsyncMock()
        mock_cursor.fetchall.side_effect = [
            [("id", "int", "NO")],  # Column info
            [(1,)]  # Data rows
        ]
        mock_cursor.fetchone.return_value = (1,)  # Total count
        
        # Configure cursor to be async context manager
        cursor_cm = MagicMock()
        cursor_cm.__aenter__ = AsyncMock(return_value=mock_cursor)
        cursor_cm.__aexit__ = AsyncMock(return_value=None)
        mock_conn.cursor.return_value = cursor_cm
        
        # Configure get_connection to be async context manager
        mock_get_connection.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_get_connection.return_value.__aexit__ = AsyncMock(return_value=None)

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        data, total_count = await service.get_table_data(request, "users", limit=10, offset=0)

        assert len(data) == 1
        assert total_count == 1
        # mock_cursor.close.assert_called_once()

    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_table_schema_cursor_close_finally(self, mock_get_connection):
        """Test getting table schema cursor close in finally block (lines 1335-1336)."""
        service = MySQLService()

        mock_conn = MagicMock()
        mock_cursor = AsyncMock()
        mock_cursor.fetchall.return_value = [
            ("id", "int", "NO", None, 1, "PK")
        ]
        mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
        mock_get_connection.return_value.__aenter__.return_value = mock_conn
        mock_get_connection.return_value.__aexit__.return_value = None

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        schema = await service.get_table_schema(request, "users")

        assert len(schema) == 1
        assert schema[0]["column_name"] == "id"
        # mock_cursor.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_mysql_service_test_connection_unexpected_exception(self):
        """Test test_connection with unexpected exception (lines 128-220)."""
        service = MySQLService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        with patch.object(service, '_validate_request'), \
             patch.object(service, '_log_connection_attempt'), \
             patch.object(service, '_determine_ssl_usage', return_value=False), \
             patch.object(service, '_create_connection_config'), \
             patch.object(service, '_get_connection', side_effect=Exception("Unexpected error")):

            result = await service.test_connection(request)

            assert result.success is False
            assert result.error_code == "UNEXPECTED_ERROR"
            assert "Unexpected error" in result.message

    # Additional test cases for missing coverage
    def test_determine_ssl_usage_explicit_true(self, mysql_service, base_request):
        base_request.ssl = True
        assert mysql_service._determine_ssl_usage(base_request) is True

    def test_determine_ssl_usage_cloud_auto(self, mysql_service, base_request):
        base_request.host = "test.psdb.cloud"
        base_request.ssl = None
        assert mysql_service._determine_ssl_usage(base_request) is True

    def test_determine_ssl_usage_local_auto(self, mysql_service, base_request):
        base_request.host = "127.0.0.1"
        base_request.ssl = None
        assert mysql_service._determine_ssl_usage(base_request) is False

    def test_create_connection_config_ssl_disabled(self, mysql_service, base_request):
        config = mysql_service.create_connection_config(base_request)
        assert "ssl" not in config or config["ssl"] is None

    def test_create_connection_config_ssl_enabled(self, mysql_service, base_request):
        base_request.ssl = True # Ensure SSL is determined as enabled
        config = mysql_service.create_connection_config(base_request)
        assert "ssl" in config
        assert config["ssl"] is not None

    def test_create_connection_config_skysql_tls(self, mysql_service, base_request):
        base_request.host = "db.skysql.com"
        config = mysql_service.create_connection_config(base_request)
        # Check if ssl context is created. We can't easily check tls_versions inside SSLContext object from here
        assert "ssl" in config
        assert config["ssl"] is not None

    @pytest.mark.parametrize("errno", [1045, 1049, 2002, 2003, 2006])
    def test_parse_common_mysql_errors(self, mysql_service, errno):
        error = mysql_error(errno)
        result = mysql_service._parse_mysql_error(error, "localhost")

        assert "message" in result
        assert "error_code" in result
        assert result["details"]["mysql_error_code"] == errno

    def test_parse_ssl_error_cloud(self, mysql_service):
        error = mysql_error(2026, "SSL connection error")
        result = mysql_service._parse_mysql_error(error, "test.psdb.cloud")

        assert result["error_code"] == "SSL_REQUIRED"
        assert result["details"]["cloud_database"] is True

    def test_parse_ssl_error_local(self, mysql_service):
        error = mysql_error(2026, "SSL error")
        result = mysql_service._parse_mysql_error(error, "localhost")

        assert result["error_code"] == "SSL_ERROR"

    def test_planetscale_auth_error(self, mysql_service):
        error = mysql_error(1045)
        result = mysql_service._parse_mysql_error(error, "mydb.planetscale.com")

        assert result["error_code"] == "AUTHENTICATION_FAILED"  # Cloud provider check happens after common errors

    def test_aws_rds_auth_error(self, mysql_service):
        error = mysql_error(1045)
        result = mysql_service._parse_mysql_error(error, "db.rds.amazonaws.com")

        assert result["error_code"] == "AUTHENTICATION_FAILED"  # Cloud provider check happens after common errors

    def test_generic_mysql_error(self, mysql_service):
        error = mysql_error(9999, "unknown error")
        result = mysql_service._parse_mysql_error(error, "localhost")

        assert result["error_code"] == "MYSQL_ERROR"

    def test_mask_password_config(self, mysql_service):
        config = {"user": "u", "password": "secret"}
        masked = mysql_service._mask_password_config(config)

        assert masked["password"] == "***"

    @pytest.mark.asyncio
    async def test_get_table_row_count_failure(self, mysql_service):
        cursor = AsyncMock()
        cursor.execute.side_effect = Exception("fail")

        count = await mysql_service._get_table_row_count(cursor, "mytable")
        assert count == 0

    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_test_connection_retry_logging(self, mock_get_connection):
        """Test connection retry logging (line 154)."""
        service = MySQLService()

        # Mock connection to fail on first attempt, succeed on second
        call_count = [0]
        def side_effect(*args, **kwargs):
            call_count[0] += 1
            if call_count[0] == 1:
                error = MySQLError("Connection refused")
                error.errno = 2003
                # For async context manager to raise on enter:
                class FailAsyncCM:
                     async def __aenter__(self):
                         raise error
                     async def __aexit__(self, *args): pass
                return FailAsyncCM()
            # Second call succeeds
            mock_conn = Mock()
            mock_cursor = Mock()
            mock_cursor.execute.return_value = None
            mock_cursor.fetchone.return_value = ("8.0.33", "testdb", "testuser@localhost")
            mock_cursor.close.return_value = None
            mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor

            # Helper for async CM
            class AsyncCM:
                async def __aenter__(self):
                    return mock_conn
                async def __aexit__(self, *args):
                    pass
            return AsyncCM()

        mock_get_connection.side_effect = side_effect

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        with patch.object(service, '_validate_request'), \
             patch.object(service, '_log_connection_attempt'), \
             patch.object(service, '_determine_ssl_usage', return_value=False), \
             patch.object(service, '_create_connection_config'), \
             patch.object(service, '_measure_connection_time', return_value=0.1), \
             patch.object(service, '_create_success_message', return_value="Connected"), \
             patch.object(service, '_log_connection_result'), \
             patch.object(service, '_create_success_response'), \
             patch.object(service.logger, 'debug') as mock_debug:

            await service.test_connection(request)

            # Verify retry logging was called (max_retries reduced to 2 for unreachable error)
            mock_debug.assert_any_call("Connection attempt 2/2")

    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_test_connection_retry_reduction(self, mock_get_connection):
        """Test connection retry reduction for unreachable errors (lines 175-190)."""
        service = MySQLService()

        # Mock connection to always fail with errno 2002
        error = MySQLError("Host unreachable")
        error.errno = 2002
        mock_get_connection.side_effect = error

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        with patch.object(service, '_validate_request'), \
             patch.object(service, '_log_connection_attempt'), \
             patch.object(service, '_determine_ssl_usage', return_value=False), \
             patch.object(service, '_create_connection_config'), \
             patch.object(service, '_measure_connection_time', return_value=0.1), \
             patch.object(service, '_parse_mysql_error') as mock_parse, \
             patch.object(service, '_log_connection_result'), \
             patch.object(service, '_create_error_response'), \
             patch.object(service.logger, 'info') as mock_info:

            mock_parse.return_value = {"message": "Host unreachable", "error_code": "HOST_UNREACHABLE", "details": {}}

            await service.test_connection(request)

            # Verify max_retries was reduced and warning logged
            mock_info.assert_called_once_with(
                "Reducing MySQL retry attempts to 2 due to unreachable/timeout error (errno 2002)"
            )

    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_table_data_retry_logging_serverless(self, mock_get_connection):
        """Test table data retry logging for serverless (lines 1227-1229)."""
        service = MySQLService()

        # Mock connection to fail on first attempt, succeed on second
        call_count = [0]

        class MockContextManager:
            def __init__(self, should_fail=False):
                self.should_fail = should_fail
                if not should_fail:
                    self.conn = Mock()
                    self.cursor = AsyncMock()
                    self.cursor.fetchall.side_effect = [
                        [("id", "int", "NO")],  # Column info
                        [(1,)]  # Data rows
                    ]
                    self.cursor.fetchone.return_value = (1,)  # Total count
                    # Ensure cursor() returns an async context manager
                    cursor_cm = MagicMock()
                    cursor_cm.__aenter__ = AsyncMock(return_value=self.cursor)
                    cursor_cm.__aexit__ = AsyncMock(return_value=None)
                    self.conn.cursor.return_value = cursor_cm

            async def __aenter__(self):
                if self.should_fail:
                    error = MySQLError("Connection refused")
                    error.errno = 2003
                    raise error
                return self.conn

            async def __aexit__(self, exc_type, exc_val, exc_tb):
                return None

        def side_effect(*args, **kwargs):
            call_count[0] += 1
            return MockContextManager(should_fail=(call_count[0] == 1))

        mock_get_connection.side_effect = side_effect

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="planetscale.com",  # Serverless to enable retries
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        with patch.object(service.logger, 'info') as mock_info:
            data, total_count = await service.get_table_data(request, "users", limit=10, offset=0)

            # Verify retry logging
            mock_info.assert_any_call("Retry 2/2 for table 'users'")

    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_test_connection_success_logging(self, mock_get_connection):
        """Test connection test query and logging (lines 161-171)."""
        service = MySQLService()

        mock_conn = Mock()
        mock_cursor = AsyncMock()
        mock_cursor.execute.return_value = None
        mock_cursor.fetchone.return_value = ("8.0.33", "testdb", "testuser@localhost")
        
        # Configure cursor to be async context manager
        cursor_cm = MagicMock()
        cursor_cm.__aenter__ = AsyncMock(return_value=mock_cursor)
        cursor_cm.__aexit__ = AsyncMock(return_value=None)
        mock_conn.cursor.return_value = cursor_cm
        
        # Configure get_connection to be async context manager
        mock_get_connection.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_get_connection.return_value.__aexit__ = AsyncMock(return_value=None)

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        with patch.object(service, '_validate_request'), \
             patch.object(service, '_log_connection_attempt'), \
             patch.object(service, '_determine_ssl_usage', return_value=False), \
             patch.object(service, '_create_connection_config'), \
             patch.object(service, '_measure_connection_time', return_value=0.1), \
             patch.object(service, '_create_success_message', return_value="Connected"), \
             patch.object(service, '_log_connection_result'), \
             patch.object(service, '_create_success_response'), \
             patch.object(service.logger, 'debug') as mock_debug:

            await service.test_connection(request)

            # Verify version logging
            mock_debug.assert_any_call("Connected to MySQL 8.0.33 as testuser@localhost on database testdb")

    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_test_connection_success_response(self, mock_get_connection):
        """Test connection success response creation (lines 194-199)."""
        service = MySQLService()

        mock_conn = Mock()
        mock_cursor = AsyncMock()
        mock_cursor.execute.return_value = None
        mock_cursor.fetchone.return_value = ("8.0.33", "testdb", "user")
        
        # Configure cursor to be async context manager
        cursor_cm = MagicMock()
        cursor_cm.__aenter__ = AsyncMock(return_value=mock_cursor)
        cursor_cm.__aexit__ = AsyncMock(return_value=None)
        mock_conn.cursor.return_value = cursor_cm
        
        # Configure get_connection to be async context manager
        mock_get_connection.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_get_connection.return_value.__aexit__ = AsyncMock(return_value=None)

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        with patch.object(service, '_validate_request'), \
             patch.object(service, '_log_connection_attempt'), \
             patch.object(service, '_determine_ssl_usage', return_value=False), \
             patch.object(service, '_create_connection_config'), \
             patch.object(service, '_measure_connection_time', return_value=0.1), \
             patch.object(service, '_create_success_message', return_value="Connected"), \
             patch.object(service, '_log_connection_result'), \
             patch.object(service, '_create_success_response') as mock_success:

            mock_response = Mock()
            mock_response.success = True
            mock_success.return_value = mock_response

            result = await service.test_connection(request)

            # Verify success response creation
            assert mock_success.called
            assert result.success is True

    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_test_connection_error_response(self, mock_get_connection):
        """Test connection error response creation (lines 202-207)."""
        service = MySQLService()

        error = MySQLError("Connection failed")
        error.errno = 2003
        mock_get_connection.side_effect = error

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        with patch.object(service, '_validate_request'), \
             patch.object(service, '_log_connection_attempt'), \
             patch.object(service, '_determine_ssl_usage', return_value=False), \
             patch.object(service, '_create_connection_config'), \
             patch.object(service, '_measure_connection_time', return_value=0.1), \
             patch.object(service, '_parse_mysql_error') as mock_parse, \
             patch.object(service, '_log_connection_result'), \
             patch.object(service, '_create_error_response') as mock_error:

            mock_parse.return_value = {"message": "Connection failed", "error_code": "CONNECTION_REFUSED", "details": {}}

            mock_response = Mock()
            mock_response.success = False
            mock_error.return_value = mock_response

            result = await service.test_connection(request)

            # Verify error response creation
            assert mock_error.called
            assert result.success is False

    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_tables_authentication_error_details(self, mock_get_connection):
        """Test get_tables authentication error details (lines 1050-1053)."""
        service = MySQLService()

        error = MySQLError()
        error.errno = 1045
        error.msg = "Access denied"
        mock_get_connection.side_effect = error

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        with patch.object(service, '_validate_port_connectivity', return_value=True):
            with pytest.raises(DatabaseAuthenticationException) as exc_info:
                await service.get_tables(request)

            # Verify error details include suggestion
            assert "Check username, password, and IP allowlist" in str(exc_info.value.details.get("suggestion", ""))

    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_tables_connection_error_details(self, mock_get_connection):
        """Test get_tables connection error details (lines 1081-1089)."""
        service = MySQLService()

        error = MySQLError()
        error.errno = 2003
        error.msg = "Connection refused"
        mock_get_connection.side_effect = error

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        with patch.object(service, '_validate_port_connectivity', return_value=True):
            with pytest.raises(DatabaseConnectionException) as exc_info:
                await service.get_tables(request)

            # Verify error details include suggestion
            assert "Check if MySQL server is running and accessible" in str(exc_info.value.details.get("suggestion", ""))

    @patch('app.apis.connection.drivers.mysql.MySQLService._get_connection')
    @pytest.mark.asyncio
    async def test_mysql_service_get_tables_socket_error_details(self, mock_get_connection):
        """Test get_tables socket error details (lines 1108-1109)."""
        service = MySQLService()

        mock_get_connection.side_effect = socket.error("Network is unreachable")

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )

        with patch.object(service, '_validate_port_connectivity', return_value=True):
            with pytest.raises(DatabaseConnectionException) as exc_info:
                await service.get_tables(request)

            # Verify error details include network suggestion
            assert "Check network connectivity and firewall rules" in str(exc_info.value.details.get("suggestion", ""))



