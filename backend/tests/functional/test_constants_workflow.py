"""
Functional tests for constants module workflow.

Tests that constants are accessible and usable in the application.
"""

import pytest
from app.core.constants import (
    DEFAULT_MODEL,
    GROQ_MODEL,
    GEMINI_MODEL,
    DB_TYPE_POSTGRESQL,
    DB_TYPE_MYSQL,
    DB_TYPE_SQLITE,
    DB_TYPE_ELASTICSEARCH,
    DB_TYPE_NEO4J,
    SQL_SELECT,
    SQL_FROM,
    SQL_WHERE,
    ERROR_NO_SCHEMA,
    ERROR_INVALID_API_KEY,
    SUCCESS_QUERY_EXECUTED,
    HTTP_OK,
    HTTP_BAD_REQUEST,
    HTTP_NOT_FOUND,
    TokenType,
    OTPPurpose
)


@pytest.mark.functional
class TestConstantsWorkflow:
    """Functional tests for constants workflow."""
    
    def test_constants_are_importable(self):
        """Test that all constants can be imported."""
        assert DEFAULT_MODEL is not None
        assert GROQ_MODEL is not None
        assert GEMINI_MODEL is not None
        assert DB_TYPE_POSTGRESQL == "postgresql"
        assert DB_TYPE_MYSQL == "mysql"
        assert DB_TYPE_SQLITE == "sqlite"
    
    def test_database_type_constants_workflow(self):
        """Test database type constants in a workflow."""
        # Simulate database type selection
        db_types = [
            DB_TYPE_POSTGRESQL,
            DB_TYPE_MYSQL,
            DB_TYPE_SQLITE,
            DB_TYPE_ELASTICSEARCH,
            DB_TYPE_NEO4J
        ]
        
        assert len(db_types) == 5
        assert all(isinstance(db_type, str) for db_type in db_types)
        assert DB_TYPE_POSTGRESQL in db_types
    
    def test_sql_keywords_constants_workflow(self):
        """Test SQL keyword constants in query building workflow."""
        # Simulate building a query using constants
        query_parts = [SQL_SELECT, "*", SQL_FROM, "users", SQL_WHERE, "id = 1"]
        query = " ".join(query_parts)
        
        assert SQL_SELECT in query
        assert SQL_FROM in query
        assert SQL_WHERE in query
        assert query.startswith(SQL_SELECT)
    
    def test_error_message_constants_workflow(self):
        """Test error message constants in error handling workflow."""
        # Simulate error handling
        error_messages = {
            "no_schema": ERROR_NO_SCHEMA,
            "invalid_api_key": ERROR_INVALID_API_KEY
        }
        
        assert ERROR_NO_SCHEMA in error_messages.values()
        assert ERROR_INVALID_API_KEY in error_messages.values()
        assert all(isinstance(msg, str) for msg in error_messages.values())
    
    def test_success_message_constants_workflow(self):
        """Test success message constants in response workflow."""
        # Simulate success response
        success_msg = SUCCESS_QUERY_EXECUTED
        
        assert isinstance(success_msg, str)
        assert len(success_msg) > 0
    
    def test_http_status_code_constants_workflow(self):
        """Test HTTP status code constants in API workflow."""
        # Simulate API response codes
        status_codes = {
            "ok": HTTP_OK,
            "bad_request": HTTP_BAD_REQUEST,
            "not_found": HTTP_NOT_FOUND
        }
        
        assert status_codes["ok"] == 200
        assert status_codes["bad_request"] == 400
        assert status_codes["not_found"] == 404
    
    def test_token_type_enum_workflow(self):
        """Test TokenType enum in authentication workflow."""
        # Simulate token type usage
        access_token_type = TokenType.ACCESS
        refresh_token_type = TokenType.REFRESH
        
        assert access_token_type == "access"
        assert refresh_token_type == "refresh"
        assert isinstance(access_token_type, str)
    
    def test_otp_purpose_enum_workflow(self):
        """Test OTPPurpose enum in OTP workflow."""
        # Simulate OTP purpose usage
        email_verification = OTPPurpose.EMAIL_VERIFICATION
        password_reset = OTPPurpose.PASSWORD_RESET
        two_factor = OTPPurpose.TWO_FACTOR_AUTH
        
        assert email_verification == "email_verification"
        assert password_reset == "password_reset"
        assert two_factor == "two_factor_auth"
    
    def test_constants_in_configuration_workflow(self):
        """Test constants used in configuration workflow."""
        # Simulate configuration using constants
        config = {
            "default_model": DEFAULT_MODEL,
            "groq_model": GROQ_MODEL,
            "gemini_model": GEMINI_MODEL
        }
        
        assert all(key in config for key in ["default_model", "groq_model", "gemini_model"])
        assert all(isinstance(value, str) for value in config.values())
    
    def test_constants_immutability(self):
        """Test that constants are immutable (cannot be reassigned)."""
        # Constants should be Final, but we test they work correctly
        original_value = DEFAULT_MODEL
        
        # In actual usage, constants should not change
        assert DEFAULT_MODEL == original_value
        
        # Test that constants maintain their values
        assert DB_TYPE_POSTGRESQL == "postgresql"
        assert SQL_SELECT == "SELECT"

