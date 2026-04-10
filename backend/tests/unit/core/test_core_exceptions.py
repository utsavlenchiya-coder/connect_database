"""
Unit tests for app.core.exceptions module.

Tests custom exception classes and their properties.
"""

import pytest
from app.core.exceptions import (
    DatabaseConnectionException,
    DatabaseValidationException,
    DatabaseAuthenticationException,
    DatabaseTimeoutException,
    DatabaseUnsupportedException,
    ConfigurationException,
    RateLimitException,
    AuthenticationException,
    InvalidCredentialsException,
    TokenExpiredException,
    InvalidTokenException,
    UserNotFoundException,
    UserAlreadyExistsException,
    UserNotActiveException,
    EmailNotVerifiedException,
    AuthorizationException,
    InsufficientPermissionsException,
    RoleNotFoundException,
    PermissionNotFoundException,
)
from app.core.constants import (
    ERROR_DATABASE_CONNECTION_ERROR,
    ERROR_DATABASE_VALIDATION_ERROR,
    ERROR_DATABASE_AUTHENTICATION_ERROR,
    ERROR_DATABASE_TIMEOUT_ERROR,
    ERROR_DATABASE_UNSUPPORTED_ERROR,
    ERROR_INVALID_CREDENTIALS,
    ERROR_INVALID_TOKEN,
    ERROR_TOKEN_EXPIRED,
    ERROR_USER_NOT_FOUND,
    ERROR_USER_ALREADY_EXISTS,
    ERROR_USER_NOT_ACTIVE,
    ERROR_EMAIL_NOT_VERIFIED,
    ERROR_INSUFFICIENT_PERMISSIONS,
    ERROR_ROLE_NOT_FOUND,
    ERROR_PERMISSION_NOT_FOUND,
)


@pytest.mark.unit
class TestDatabaseConnectionException:
    """Unit tests for DatabaseConnectionException."""
    
    def test_database_connection_exception_creation(self):
        """Test creating DatabaseConnectionException with default error code."""
        exc = DatabaseConnectionException("Connection failed")
        
        assert str(exc) == "Connection failed"
        assert exc.message == "Connection failed"
        assert exc.error_code == ERROR_DATABASE_CONNECTION_ERROR
        assert exc.details == {}
    
    def test_database_connection_exception_with_details(self):
        """Test creating DatabaseConnectionException with details."""
        details = {"host": "localhost", "port": 5432}
        exc = DatabaseConnectionException("Connection failed", details=details)
        
        assert exc.details == details


@pytest.mark.unit
class TestDatabaseValidationException:
    """Unit tests for DatabaseValidationException."""
    
    def test_database_validation_exception_creation(self):
        """Test creating DatabaseValidationException."""
        exc = DatabaseValidationException("Validation failed")
        
        assert exc.message == "Validation failed"
        assert exc.error_code == ERROR_DATABASE_VALIDATION_ERROR


@pytest.mark.unit
class TestDatabaseAuthenticationException:
    """Unit tests for DatabaseAuthenticationException."""
    
    def test_database_authentication_exception_creation(self):
        """Test creating DatabaseAuthenticationException."""
        exc = DatabaseAuthenticationException("Authentication failed")
        
        assert exc.message == "Authentication failed"
        assert exc.error_code == ERROR_DATABASE_AUTHENTICATION_ERROR


@pytest.mark.unit
class TestDatabaseTimeoutException:
    """Unit tests for DatabaseTimeoutException."""
    
    def test_database_timeout_exception_creation(self):
        """Test creating DatabaseTimeoutException."""
        exc = DatabaseTimeoutException("Connection timeout")
        
        assert exc.message == "Connection timeout"
        assert exc.error_code == ERROR_DATABASE_TIMEOUT_ERROR


@pytest.mark.unit
class TestDatabaseUnsupportedException:
    """Unit tests for DatabaseUnsupportedException."""
    
    def test_database_unsupported_exception_creation(self):
        """Test creating DatabaseUnsupportedException."""
        exc = DatabaseUnsupportedException("Unsupported database type")
        
        assert exc.message == "Unsupported database type"
        assert exc.error_code == ERROR_DATABASE_UNSUPPORTED_ERROR


@pytest.mark.unit
class TestConfigurationException:
    """Unit tests for ConfigurationException."""
    
    def test_configuration_exception_creation(self):
        """Test creating ConfigurationException."""
        exc = ConfigurationException("Configuration error")
        
        assert str(exc) == "Configuration error"
        assert exc.message == "Configuration error"
        assert exc.details == {}


@pytest.mark.unit
class TestRateLimitException:
    """Unit tests for RateLimitException."""
    
    def test_rate_limit_exception_creation(self):
        """Test creating RateLimitException."""
        exc = RateLimitException("Rate limit exceeded", retry_after=60)
        
        assert exc.message == "Rate limit exceeded"
        assert exc.retry_after == 60


@pytest.mark.unit
class TestAuthenticationException:
    """Unit tests for AuthenticationException."""
    
    def test_authentication_exception_creation(self):
        """Test creating AuthenticationException."""
        exc = AuthenticationException("Authentication failed")
        
        assert exc.message == "Authentication failed"
        assert exc.error_code == "AUTHENTICATION_ERROR"
        assert exc.details == {}


@pytest.mark.unit
class TestInvalidCredentialsException:
    """Unit tests for InvalidCredentialsException."""
    
    def test_invalid_credentials_exception_creation(self):
        """Test creating InvalidCredentialsException with default message."""
        exc = InvalidCredentialsException()
        
        assert exc.message == ERROR_INVALID_CREDENTIALS
        assert exc.error_code == "INVALID_CREDENTIALS"
    
    def test_invalid_credentials_exception_custom_message(self):
        """Test creating InvalidCredentialsException with custom message."""
        exc = InvalidCredentialsException("Custom error message")
        
        assert exc.message == "Custom error message"


@pytest.mark.unit
class TestTokenExceptions:
    """Unit tests for token-related exceptions."""
    
    def test_token_expired_exception(self):
        """Test creating TokenExpiredException."""
        exc = TokenExpiredException()
        
        assert exc.message == ERROR_TOKEN_EXPIRED
        assert exc.error_code == "TOKEN_EXPIRED"
    
    def test_invalid_token_exception(self):
        """Test creating InvalidTokenException."""
        exc = InvalidTokenException()
        
        assert exc.message == ERROR_INVALID_TOKEN
        assert exc.error_code == "INVALID_TOKEN"


@pytest.mark.unit
class TestUserExceptions:
    """Unit tests for user-related exceptions."""
    
    def test_user_not_found_exception(self):
        """Test creating UserNotFoundException."""
        exc = UserNotFoundException()
        
        assert exc.message == ERROR_USER_NOT_FOUND
        assert exc.error_code == "USER_NOT_FOUND"
    
    def test_user_already_exists_exception(self):
        """Test creating UserAlreadyExistsException."""
        exc = UserAlreadyExistsException()
        
        assert exc.message == ERROR_USER_ALREADY_EXISTS
        assert exc.error_code == "USER_ALREADY_EXISTS"
    
    def test_user_not_active_exception(self):
        """Test creating UserNotActiveException."""
        exc = UserNotActiveException()
        
        assert exc.message == ERROR_USER_NOT_ACTIVE
        assert exc.error_code == "USER_NOT_ACTIVE"
    
    def test_email_not_verified_exception(self):
        """Test creating EmailNotVerifiedException."""
        exc = EmailNotVerifiedException()
        
        assert exc.message == ERROR_EMAIL_NOT_VERIFIED
        assert exc.error_code == "EMAIL_NOT_VERIFIED"


@pytest.mark.unit
class TestAuthorizationException:
    """Unit tests for AuthorizationException."""
    
    def test_authorization_exception_creation(self):
        """Test creating AuthorizationException."""
        exc = AuthorizationException("Access denied")
        
        assert exc.message == "Access denied"
        assert exc.error_code == "AUTHORIZATION_ERROR"
        assert exc.required_permission is None
    
    def test_authorization_exception_with_permission(self):
        """Test creating AuthorizationException with required permission."""
        exc = AuthorizationException("Access denied", required_permission="read:users")
        
        assert exc.required_permission == "read:users"


@pytest.mark.unit
class TestInsufficientPermissionsException:
    """Unit tests for InsufficientPermissionsException."""
    
    def test_insufficient_permissions_exception_default(self):
        """Test creating InsufficientPermissionsException with default message."""
        exc = InsufficientPermissionsException()
        
        assert exc.message == ERROR_INSUFFICIENT_PERMISSIONS
        assert exc.error_code == "INSUFFICIENT_PERMISSIONS"
    
    def test_insufficient_permissions_exception_with_permission(self):
        """Test creating InsufficientPermissionsException with required permission."""
        exc = InsufficientPermissionsException(required_permission="write:users")
        
        assert exc.required_permission == "write:users"


@pytest.mark.unit
class TestRoleAndPermissionExceptions:
    """Unit tests for role and permission exceptions."""
    
    def test_role_not_found_exception(self):
        """Test creating RoleNotFoundException."""
        exc = RoleNotFoundException()
        
        assert exc.message == ERROR_ROLE_NOT_FOUND
        assert exc.error_code == "ROLE_NOT_FOUND"
    
    def test_permission_not_found_exception(self):
        """Test creating PermissionNotFoundException."""
        exc = PermissionNotFoundException()
        
        assert exc.message == ERROR_PERMISSION_NOT_FOUND
        assert exc.error_code == "PERMISSION_NOT_FOUND"

