"""
Unit tests for app.core.constants module.

Tests all constants, enums, and constant values.
"""

import pytest
from app.core.constants import (
    # LLM Configuration
    DEFAULT_MODEL,
    GROQ_MODEL,
    GROQ_MAX_TOKENS,
    GROQ_TEMPERATURE,
    GEMINI_MODEL,
    GEMINI_MAX_TOKENS,
    GEMINI_TEMPERATURE,
    DEFAULT_MAX_TOKENS,
    DEFAULT_TEMPERATURE,
    DEFAULT_MAX_RETRIES,
    
    # Database Types
    DB_TYPE_POSTGRESQL,
    DB_TYPE_MYSQL,
    DB_TYPE_SQLITE,
    DB_TYPE_ELASTICSEARCH,
    DB_TYPE_NEO4J,
    
    # SQL Keywords
    SQL_SELECT,
    SQL_FROM,
    SQL_WHERE,
    SQL_GROUP_BY,
    SQL_ORDER_BY,
    SQL_HAVING,
    SQL_LIMIT,
    SQL_JOIN,
    SQL_MAJOR_KEYWORDS,
    
    # Error Messages
    ERROR_NO_SCHEMA,
    ERROR_INVALID_API_KEY,
    ERROR_QUESTION_REQUIRED,
    ERROR_HOST_CANNOT_BE_EMPTY,
    
    # Success Messages
    SUCCESS_QUERY_EXECUTED,
    SUCCESS_QUERY_GENERATED,
    
    # HTTP Status Codes
    HTTP_OK,
    HTTP_BAD_REQUEST,
    HTTP_NOT_FOUND,
    HTTP_INTERNAL_SERVER_ERROR,
    
    # Enums
    TokenType,
    OTPPurpose,
    
    # Other constants
    APP_VERSION,
    APP_TITLE,
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE
)


@pytest.mark.unit
class TestLLMConstants:
    """Unit tests for LLM configuration constants."""
    
    def test_default_model_constant(self):
        """Test DEFAULT_MODEL constant."""
        assert isinstance(DEFAULT_MODEL, str)
        assert len(DEFAULT_MODEL) > 0
    
    def test_groq_constants(self):
        """Test Groq-related constants."""
        assert isinstance(GROQ_MODEL, str)
        assert isinstance(GROQ_MAX_TOKENS, int)
        assert isinstance(GROQ_TEMPERATURE, float)
        assert GROQ_MAX_TOKENS > 0
        assert 0 <= GROQ_TEMPERATURE <= 1
    
    def test_gemini_constants(self):
        """Test Gemini-related constants."""
        assert isinstance(GEMINI_MODEL, str)
        assert isinstance(GEMINI_MAX_TOKENS, int)
        assert isinstance(GEMINI_TEMPERATURE, float)
        assert GEMINI_MAX_TOKENS > 0
        assert 0 <= GEMINI_TEMPERATURE <= 1
    
    def test_default_config_constants(self):
        """Test default configuration constants."""
        assert isinstance(DEFAULT_MAX_TOKENS, int)
        assert isinstance(DEFAULT_TEMPERATURE, float)
        assert isinstance(DEFAULT_MAX_RETRIES, int)
        assert DEFAULT_MAX_TOKENS > 0
        assert 0 <= DEFAULT_TEMPERATURE <= 1
        assert DEFAULT_MAX_RETRIES > 0


@pytest.mark.unit
class TestDatabaseTypeConstants:
    """Unit tests for database type constants."""
    
    def test_database_type_constants(self):
        """Test all database type constants."""
        assert DB_TYPE_POSTGRESQL == "postgresql"
        assert DB_TYPE_MYSQL == "mysql"
        assert DB_TYPE_SQLITE == "sqlite"
        assert DB_TYPE_ELASTICSEARCH == "elasticsearch"
        assert DB_TYPE_NEO4J == "neo4j"
    
    def test_database_types_are_strings(self):
        """Test that all database types are strings."""
        db_types = [
            DB_TYPE_POSTGRESQL,
            DB_TYPE_MYSQL,
            DB_TYPE_SQLITE,
            DB_TYPE_ELASTICSEARCH,
            DB_TYPE_NEO4J
        ]
        
        assert all(isinstance(db_type, str) for db_type in db_types)


@pytest.mark.unit
class TestSQLKeywordConstants:
    """Unit tests for SQL keyword constants."""
    
    def test_sql_keyword_constants(self):
        """Test SQL keyword constants."""
        assert SQL_SELECT == "SELECT"
        assert SQL_FROM == "FROM"
        assert SQL_WHERE == "WHERE"
        assert SQL_GROUP_BY == "GROUP BY"
        assert SQL_ORDER_BY == "ORDER BY"
        assert SQL_HAVING == "HAVING"
        assert SQL_LIMIT == "LIMIT"
        assert SQL_JOIN == "JOIN"
    
    def test_sql_major_keywords_list(self):
        """Test SQL_MAJOR_KEYWORDS list."""
        assert isinstance(SQL_MAJOR_KEYWORDS, list)
        assert len(SQL_MAJOR_KEYWORDS) > 0
        assert SQL_SELECT in SQL_MAJOR_KEYWORDS
        assert SQL_FROM in SQL_MAJOR_KEYWORDS
        assert SQL_WHERE in SQL_MAJOR_KEYWORDS


@pytest.mark.unit
class TestErrorMessageConstants:
    """Unit tests for error message constants."""
    
    def test_error_message_constants_exist(self):
        """Test that error message constants exist."""
        assert isinstance(ERROR_NO_SCHEMA, str)
        assert isinstance(ERROR_INVALID_API_KEY, str)
        assert isinstance(ERROR_QUESTION_REQUIRED, str)
        assert isinstance(ERROR_HOST_CANNOT_BE_EMPTY, str)
    
    def test_error_messages_are_non_empty(self):
        """Test that error messages are non-empty."""
        error_messages = [
            ERROR_NO_SCHEMA,
            ERROR_INVALID_API_KEY,
            ERROR_QUESTION_REQUIRED,
            ERROR_HOST_CANNOT_BE_EMPTY
        ]
        
        assert all(len(msg) > 0 for msg in error_messages)


@pytest.mark.unit
class TestSuccessMessageConstants:
    """Unit tests for success message constants."""
    
    def test_success_message_constants_exist(self):
        """Test that success message constants exist."""
        assert isinstance(SUCCESS_QUERY_EXECUTED, str)
        assert isinstance(SUCCESS_QUERY_GENERATED, str)
    
    def test_success_messages_are_non_empty(self):
        """Test that success messages are non-empty."""
        assert len(SUCCESS_QUERY_EXECUTED) > 0
        assert len(SUCCESS_QUERY_GENERATED) > 0


@pytest.mark.unit
class TestHTTPStatusCodeConstants:
    """Unit tests for HTTP status code constants."""
    
    def test_http_status_code_constants(self):
        """Test HTTP status code constants."""
        assert HTTP_OK == 200
        assert HTTP_BAD_REQUEST == 400
        assert HTTP_NOT_FOUND == 404
        assert HTTP_INTERNAL_SERVER_ERROR == 500
    
    def test_http_status_codes_are_integers(self):
        """Test that HTTP status codes are integers."""
        status_codes = [
            HTTP_OK,
            HTTP_BAD_REQUEST,
            HTTP_NOT_FOUND,
            HTTP_INTERNAL_SERVER_ERROR
        ]
        
        assert all(isinstance(code, int) for code in status_codes)
        assert all(100 <= code < 600 for code in status_codes)


@pytest.mark.unit
class TestEnums:
    """Unit tests for enum constants."""
    
    def test_token_type_enum(self):
        """Test TokenType enum."""
        assert TokenType.ACCESS == "access"
        assert TokenType.REFRESH == "refresh"
        
        # Test enum values
        assert isinstance(TokenType.ACCESS, str)
        assert isinstance(TokenType.REFRESH, str)
    
    def test_otp_purpose_enum(self):
        """Test OTPPurpose enum."""
        assert OTPPurpose.EMAIL_VERIFICATION == "email_verification"
        assert OTPPurpose.PASSWORD_RESET == "password_reset"
        assert OTPPurpose.TWO_FACTOR_AUTH == "two_factor_auth"
        
        # Test enum values
        assert isinstance(OTPPurpose.EMAIL_VERIFICATION, str)
        assert isinstance(OTPPurpose.PASSWORD_RESET, str)
        assert isinstance(OTPPurpose.TWO_FACTOR_AUTH, str)


@pytest.mark.unit
class TestApplicationConstants:
    """Unit tests for application-level constants."""
    
    def test_app_version_constant(self):
        """Test APP_VERSION constant."""
        assert isinstance(APP_VERSION, str)
        assert len(APP_VERSION) > 0
    
    def test_app_title_constant(self):
        """Test APP_TITLE constant."""
        assert isinstance(APP_TITLE, str)
        assert len(APP_TITLE) > 0
    
    def test_pagination_constants(self):
        """Test pagination constants."""
        assert isinstance(DEFAULT_PAGE_SIZE, int)
        assert isinstance(MAX_PAGE_SIZE, int)
        assert DEFAULT_PAGE_SIZE > 0
        assert MAX_PAGE_SIZE > 0
        assert MAX_PAGE_SIZE >= DEFAULT_PAGE_SIZE


@pytest.mark.unit
class TestConstantsImmutability:
    """Unit tests to verify constants are properly defined."""
    
    def test_constants_have_expected_types(self):
        """Test that constants have expected types."""
        # String constants
        assert isinstance(DEFAULT_MODEL, str)
        assert isinstance(DB_TYPE_POSTGRESQL, str)
        assert isinstance(SQL_SELECT, str)
        
        # Integer constants
        assert isinstance(GROQ_MAX_TOKENS, int)
        assert isinstance(HTTP_OK, int)
        assert isinstance(DEFAULT_PAGE_SIZE, int)
        
        # Float constants
        assert isinstance(GROQ_TEMPERATURE, float)
        assert isinstance(DEFAULT_TEMPERATURE, float)
    
    def test_constants_are_accessible(self):
        """Test that all constants can be accessed without errors."""
        # This test ensures constants are properly exported
        constants_to_test = [
            DEFAULT_MODEL,
            GROQ_MODEL,
            GEMINI_MODEL,
            DB_TYPE_POSTGRESQL,
            SQL_SELECT,
            ERROR_NO_SCHEMA,
            SUCCESS_QUERY_EXECUTED,
            HTTP_OK,
            TokenType.ACCESS,
            OTPPurpose.EMAIL_VERIFICATION,
            APP_VERSION
        ]
        
        # All should be accessible
        assert len(constants_to_test) > 0
        assert all(const is not None for const in constants_to_test)

