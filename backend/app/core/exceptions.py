"""
Custom Exception Classes

This module defines custom exception classes for better error handling
and more specific error responses in the API.
"""

from typing import Optional, Dict, Any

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


class DatabaseConnectionException(Exception):
    """
    Custom exception for database connection errors.
    
    Provides structured error information for better API responses.
    """
    
    def __init__(
        self,
        message: str,
        error_code: str = ERROR_DATABASE_CONNECTION_ERROR,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize database connection exception.
        
        Args:
            message (str): Human-readable error message
            error_code (str): Machine-readable error code
            details (Optional[Dict[str, Any]]): Additional error details
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.details = details or {}


class DatabaseValidationException(DatabaseConnectionException):
    """Exception for database validation errors."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        """
        Initialize database validation exception.
        
        Args:
            message (str): Human-readable error message
            details (Optional[Dict[str, Any]]): Additional error details
        """
        super().__init__(
            message=message,
            error_code=ERROR_DATABASE_VALIDATION_ERROR,
            details=details
        )


class DatabaseAuthenticationException(DatabaseConnectionException):
    """Exception for database authentication errors."""
    
    def __init__(
        self,
        message: str,
        error_code: str = ERROR_DATABASE_AUTHENTICATION_ERROR,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize database authentication exception.
        
        Args:
            message (str): Human-readable error message
            error_code (str): Machine-readable error code
            details (Optional[Dict[str, Any]]): Additional error details
        """
        super().__init__(
            message=message,
            error_code=error_code,
            details=details
        )


class DatabaseTimeoutException(DatabaseConnectionException):
    """Exception for database timeout errors."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        """
        Initialize database timeout exception.
        
        Args:
            message (str): Human-readable error message
            details (Optional[Dict[str, Any]]): Additional error details
        """
        super().__init__(
            message=message,
            error_code=ERROR_DATABASE_TIMEOUT_ERROR,
            details=details
        )


class DatabaseUnsupportedException(DatabaseConnectionException):
    """Exception for unsupported database types."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        """
        Initialize database unsupported exception.
        
        Args:
            message (str): Human-readable error message
            details (Optional[Dict[str, Any]]): Additional error details
        """
        super().__init__(
            message=message,
            error_code=ERROR_DATABASE_UNSUPPORTED_ERROR,
            details=details
        )


class ConfigurationException(Exception):
    """Exception for configuration-related errors."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        """
        Initialize configuration exception.
        
        Args:
            message (str): Human-readable error message
            details (Optional[Dict[str, Any]]): Additional error details
        """
        super().__init__(message)
        self.message = message
        self.details = details or {}


class RateLimitException(Exception):
    """Exception for rate limiting errors."""
    
    def __init__(self, message: str, retry_after: Optional[int] = None):
        """
        Initialize rate limit exception.
        
        Args:
            message (str): Human-readable error message
            retry_after (Optional[int]): Seconds to wait before retrying
        """
        super().__init__(message)
        self.message = message
        self.retry_after = retry_after


# ============ Authentication & Authorization Exceptions ============


class AuthenticationException(Exception):
    """
    Base exception for authentication errors.
    
    Raised when authentication fails for any reason.
    """
    
    def __init__(
        self,
        message: str,
        error_code: str = "AUTHENTICATION_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize authentication exception.
        
        Args:
            message (str): Human-readable error message
            error_code (str): Machine-readable error code
            details (Optional[Dict[str, Any]]): Additional error details
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.details = details or {}


class InvalidCredentialsException(AuthenticationException):
    """Exception for invalid credentials (wrong email or password)."""
    
    def __init__(self, message: str = ERROR_INVALID_CREDENTIALS):
        """
        Initialize invalid credentials exception.
        
        Args:
            message (str): Human-readable error message
        """
        super().__init__(
            message=message,
            error_code="INVALID_CREDENTIALS"
        )


class TokenExpiredException(AuthenticationException):
    """Exception for expired JWT tokens."""
    
    def __init__(self, message: str = ERROR_TOKEN_EXPIRED):
        """
        Initialize token expired exception.
        
        Args:
            message (str): Human-readable error message
        """
        super().__init__(
            message=message,
            error_code="TOKEN_EXPIRED"
        )


class InvalidTokenException(AuthenticationException):
    """Exception for invalid JWT tokens."""
    
    def __init__(self, message: str = ERROR_INVALID_TOKEN):
        """
        Initialize invalid token exception.
        
        Args:
            message (str): Human-readable error message
        """
        super().__init__(
            message=message,
            error_code="INVALID_TOKEN"
        )


class UserNotFoundException(AuthenticationException):
    """Exception for when user is not found."""
    
    def __init__(self, message: str = ERROR_USER_NOT_FOUND):
        """
        Initialize user not found exception.
        
        Args:
            message (str): Human-readable error message
        """
        super().__init__(
            message=message,
            error_code="USER_NOT_FOUND"
        )


class UserAlreadyExistsException(AuthenticationException):
    """Exception for when user already exists."""
    
    def __init__(self, message: str = ERROR_USER_ALREADY_EXISTS):
        """
        Initialize user already exists exception.
        
        Args:
            message (str): Human-readable error message
        """
        super().__init__(
            message=message,
            error_code="USER_ALREADY_EXISTS"
        )


class UserNotActiveException(AuthenticationException):
    """Exception for inactive user accounts."""
    
    def __init__(self, message: str = ERROR_USER_NOT_ACTIVE):
        """
        Initialize user not active exception.
        
        Args:
            message (str): Human-readable error message
        """
        super().__init__(
            message=message,
            error_code="USER_NOT_ACTIVE"
        )


class EmailNotVerifiedException(AuthenticationException):
    """Exception for unverified email addresses."""
    
    def __init__(self, message: str = ERROR_EMAIL_NOT_VERIFIED):
        """
        Initialize email not verified exception.
        
        Args:
            message (str): Human-readable error message
        """
        super().__init__(
            message=message,
            error_code="EMAIL_NOT_VERIFIED"
        )


class AuthorizationException(Exception):
    """
    Base exception for authorization errors.
    
    Raised when user doesn't have permission to perform an action.
    """
    
    def __init__(
        self,
        message: str,
        error_code: str = "AUTHORIZATION_ERROR",
        required_permission: Optional[str] = None
    ):
        """
        Initialize authorization exception.
        
        Args:
            message (str): Human-readable error message
            error_code (str): Machine-readable error code
            required_permission (Optional[str]): Permission that was required
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.required_permission = required_permission


class InsufficientPermissionsException(AuthorizationException):
    """Exception for insufficient permissions."""
    
    def __init__(
        self,
        message: str = ERROR_INSUFFICIENT_PERMISSIONS,
        required_permission: Optional[str] = None
    ):
        """
        Initialize insufficient permissions exception.
        
        Args:
            message (str): Human-readable error message
            required_permission (Optional[str]): Permission that was required
        """
        super().__init__(
            message=message,
            error_code="INSUFFICIENT_PERMISSIONS",
            required_permission=required_permission
        )


class RoleNotFoundException(AuthorizationException):
    """Exception for when role is not found."""
    
    def __init__(self, message: str = ERROR_ROLE_NOT_FOUND):
        """
        Initialize role not found exception.
        
        Args:
            message (str): Human-readable error message
        """
        super().__init__(
            message=message,
            error_code="ROLE_NOT_FOUND"
        )


class PermissionNotFoundException(AuthorizationException):
    """Exception for when permission is not found."""
    
    def __init__(self, message: str = ERROR_PERMISSION_NOT_FOUND):
        """
        Initialize permission not found exception.
        
        Args:
            message (str): Human-readable error message
        """
        super().__init__(
            message=message,
            error_code="PERMISSION_NOT_FOUND"
        )

