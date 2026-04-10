"""
Unit tests for app.apis.query_generation.utils.messages module.

Tests message formatting utilities.
"""

import pytest
from app.apis.query_generation.utils.messages import (
    get_user_friendly_error_message,
    get_execution_error_message,
    append_warnings_section,
    append_recommendations_section,
    append_risk_level_section,
    build_insert_impact_message,
    build_delete_impact_message,
    build_legacy_impact_message,
    build_impact_warning_message
)


@pytest.mark.unit
class TestMessages:
    """Unit tests for message utilities."""
    
    def test_get_user_friendly_error_message(self):
        """Test getting user-friendly error message."""
        error = "Database connection failed"
        schema = {"tables": {"users": {}}}
        message = get_user_friendly_error_message(error, schema)
        
        assert message is not None
        assert isinstance(message, str)
        assert len(message) > 0
    
    def test_get_user_friendly_error_message_empty(self):
        """Test getting error message for empty error."""
        schema = {"tables": {}}
        message = get_user_friendly_error_message("", schema)
        
        assert message is not None
        assert isinstance(message, str)
    
    def test_get_execution_error_message(self):
        """Test getting execution error message."""
        error = "Query execution failed"
        schema = {"tables": {"users": {}}}
        message = get_execution_error_message(error, schema)
        
        assert message is not None
        assert isinstance(message, tuple)
        assert len(message) == 2
        assert isinstance(message[0], str)  # user_message
        assert isinstance(message[1], str)  # error_code
    
    def test_get_execution_error_message_with_details(self):
        """Test getting execution error message with details."""
        error = "Syntax error in SQL query"
        schema = {"tables": {"users": {}}}
        message = get_execution_error_message(error, schema)
        
        assert message is not None
        assert isinstance(message, tuple)
        assert len(message) == 2
        assert isinstance(message[0], str)
        assert isinstance(message[1], str)
    
    def test_get_user_friendly_error_message_safety_filter(self):
        """Test error message for AI safety filter blocks."""
        error = "finish_reason: 2"
        schema = {"tables": {}}
        message = get_user_friendly_error_message(error, schema)
        
        assert message is not None
        assert isinstance(message, str)
    
    def test_get_user_friendly_error_message_quota(self):
        """Test error message for API quota issues."""
        error = "API quota exceeded"
        schema = {"tables": {}}
        message = get_user_friendly_error_message(error, schema)
        
        assert message is not None
        assert isinstance(message, str)
    
    def test_get_user_friendly_error_message_model_unavailable(self):
        """Test error message for model availability issues."""
        error = "model not found"
        schema = {"tables": {}}
        message = get_user_friendly_error_message(error, schema)
        
        assert message is not None
        assert isinstance(message, str)
    
    def test_get_user_friendly_error_message_schema_error_with_tables(self):
        """Test schema error message with available tables."""
        error = "table users doesn't exist"
        schema = {"tables": {"products": {}, "orders": {}}}
        message = get_user_friendly_error_message(error, schema)
        
        assert message is not None
        assert "products" in message or "orders" in message
    
    def test_get_user_friendly_error_message_schema_error_no_tables(self):
        """Test schema error message without available tables."""
        error = "table users doesn't exist"
        schema = {"tables": {}}
        message = get_user_friendly_error_message(error, schema)
        
        assert message is not None
        assert isinstance(message, str)
    
    def test_get_user_friendly_error_message_malformed_sql_with_tables(self):
        """Test malformed SQL error with available tables."""
        error = "with the current database schema"
        schema = {"tables": {"users": {}}}
        message = get_user_friendly_error_message(error, schema)
        
        assert message is not None
        assert "users" in message
    
    def test_get_user_friendly_error_message_malformed_sql_no_tables(self):
        """Test malformed SQL error without available tables."""
        error = "near \"current\""
        schema = {"tables": {}}
        message = get_user_friendly_error_message(error, schema)
        
        assert message is not None
        assert isinstance(message, str)
    
    def test_get_user_friendly_error_message_syntax_error(self):
        """Test SQL syntax error message."""
        error = "SQL syntax error"
        schema = {"tables": {}}
        message = get_user_friendly_error_message(error, schema)
        
        assert message is not None
        assert isinstance(message, str)
    
    def test_append_warnings_section_with_warnings(self):
        """Test appending warnings section with warnings."""
        message = "Base message"
        warnings = ["Warning 1", "Warning 2"]
        result = append_warnings_section(message, warnings)
        
        assert result != message
        assert "Warning 1" in result or "Warning" in result
    
    def test_append_warnings_section_no_warnings(self):
        """Test appending warnings section without warnings."""
        message = "Base message"
        warnings = []
        result = append_warnings_section(message, warnings)
        
        assert result == message
    
    def test_append_warnings_section_none_warnings(self):
        """Test appending warnings section with None warnings."""
        message = "Base message"
        result = append_warnings_section(message, None)
        
        assert result == message
    
    def test_append_recommendations_section_with_recommendations(self):
        """Test appending recommendations section with recommendations."""
        message = "Base message"
        recommendations = ["Rec 1", "Rec 2"]
        result = append_recommendations_section(message, recommendations)
        
        assert result != message
        assert "Rec 1" in result or "Rec" in result
    
    def test_append_recommendations_section_with_limit(self):
        """Test appending recommendations section with limit."""
        message = "Base message"
        recommendations = ["Rec 1", "Rec 2", "Rec 3", "Rec 4", "Rec 5"]
        result = append_recommendations_section(message, recommendations, limit=2)
        
        assert result != message
        assert "Rec 1" in result
        assert "Rec 3" not in result or "Rec 5" not in result
    
    def test_append_recommendations_section_no_recommendations(self):
        """Test appending recommendations section without recommendations."""
        message = "Base message"
        recommendations = []
        result = append_recommendations_section(message, recommendations)
        
        assert result == message
    
    def test_append_risk_level_section_critical(self):
        """Test appending risk level section for CRITICAL."""
        message = "Base message"
        result = append_risk_level_section(message, "CRITICAL")
        
        assert result != message
        assert isinstance(result, str)
    
    def test_append_risk_level_section_high(self):
        """Test appending risk level section for HIGH."""
        message = "Base message"
        result = append_risk_level_section(message, "HIGH")
        
        assert result != message
        assert isinstance(result, str)
    
    def test_append_risk_level_section_medium(self):
        """Test appending risk level section for MEDIUM."""
        message = "Base message"
        result = append_risk_level_section(message, "MEDIUM")
        
        assert result != message
        assert isinstance(result, str)
    
    def test_append_risk_level_section_other(self):
        """Test appending risk level section for other values."""
        message = "Base message"
        result = append_risk_level_section(message, "LOW")
        
        assert result == message
    
    def test_build_insert_impact_message_basic(self):
        """Test building INSERT impact message with basic info."""
        impact_analysis = {
            "target_table": "users",
            "columns": ["name", "email"],
            "values_count": 1
        }
        message = build_insert_impact_message(impact_analysis)
        
        assert message is not None
        assert "users" in message
        assert "INSERT" in message or "Impact" in message
    
    def test_build_insert_impact_message_with_warnings(self):
        """Test building INSERT impact message with warnings."""
        impact_analysis = {
            "target_table": "users",
            "warnings": ["Warning 1"],
            "recommendations": ["Rec 1"]
        }
        message = build_insert_impact_message(impact_analysis)
        
        assert message is not None
        assert "Warning 1" in message or "Warning" in message
    
    def test_build_insert_impact_message_no_columns(self):
        """Test building INSERT impact message without columns."""
        impact_analysis = {
            "target_table": "users",
            "values_count": 1
        }
        message = build_insert_impact_message(impact_analysis)
        
        assert message is not None
        assert "users" in message
    
    def test_build_delete_impact_message_basic(self):
        """Test building DELETE impact message with basic info."""
        impact_analysis = {
            "affected_records": 10
        }
        message = build_delete_impact_message(impact_analysis)
        
        assert message is not None
        assert "DELETE" in message or "Impact" in message
    
    def test_build_delete_impact_message_with_incoming_fks(self):
        """Test building DELETE impact message with incoming foreign keys."""
        impact_analysis = {
            "affected_records": 10,
            "foreign_key_analysis": {
                "incoming_fks": [
                    {"table": "orders", "column": "user_id", "delete_rule": "CASCADE"}
                ],
                "outgoing_fks": []
            }
        }
        message = build_delete_impact_message(impact_analysis)
        
        assert message is not None
        assert "orders" in message or "Foreign Key" in message
    
    def test_build_delete_impact_message_with_outgoing_fks(self):
        """Test building DELETE impact message with outgoing foreign keys."""
        impact_analysis = {
            "affected_records": 10,
            "foreign_key_analysis": {
                "incoming_fks": [],
                "outgoing_fks": [
                    {"foreign_table": "categories", "column": "category_id"}
                ]
            }
        }
        message = build_delete_impact_message(impact_analysis)
        
        assert message is not None
        assert "categories" in message or "References" in message
    
    def test_build_delete_impact_message_with_risk_level(self):
        """Test building DELETE impact message with risk level."""
        impact_analysis = {
            "affected_records": 10,
            "risk_level": "CRITICAL",
            "warnings": ["Warning"],
            "recommendations": ["Rec 1", "Rec 2", "Rec 3", "Rec 4", "Rec 5"]
        }
        message = build_delete_impact_message(impact_analysis)
        
        assert message is not None
        assert "CRITICAL" in message or "Critical" in message
    
    def test_build_legacy_impact_message_basic(self):
        """Test building legacy impact message with basic info."""
        impact_analysis = {
            "target_table": "users",
            "estimated_rows_affected": 10,
            "has_where_clause": True
        }
        message = build_legacy_impact_message(impact_analysis)
        
        assert message is not None
        assert "users" in message
        assert "Impact" in message
    
    def test_build_legacy_impact_message_with_related_tables(self):
        """Test building legacy impact message with related tables."""
        impact_analysis = {
            "target_table": "users",
            "estimated_rows_affected": 10,
            "has_where_clause": False,
            "related_tables": {
                "referenced_by": ["orders", "profiles"]
            }
        }
        message = build_legacy_impact_message(impact_analysis)
        
        assert message is not None
        assert "orders" in message or "profiles" in message
    
    def test_build_legacy_impact_message_with_cascade(self):
        """Test building legacy impact message with cascade effects."""
        impact_analysis = {
            "target_table": "users",
            "estimated_rows_affected": 10,
            "has_where_clause": True,
            "cascade_effects": {
                "has_child_tables": True,
                "cascade_message": "Cascade warning"
            }
        }
        message = build_legacy_impact_message(impact_analysis)
        
        assert message is not None
        assert "Cascade" in message or "cascade" in message
    
    def test_build_impact_warning_message_insert(self):
        """Test building impact warning message for INSERT."""
        impact_analysis = {
            "operation_type": "INSERT",
            "target_table": "users",
            "columns": ["name"],
            "values_count": 1
        }
        message = build_impact_warning_message("INSERT", impact_analysis)
        
        assert message is not None
        assert isinstance(message, str)
    
    def test_build_impact_warning_message_delete(self):
        """Test building impact warning message for DELETE."""
        impact_analysis = {
            "operation_type": "DELETE",
            "affected_records": 10
        }
        message = build_impact_warning_message("DELETE", impact_analysis)
        
        assert message is not None
        assert isinstance(message, str)
    
    def test_build_impact_warning_message_legacy_not_analyzed(self):
        """Test building impact warning message for legacy format not analyzed."""
        impact_analysis = {
            "analyzed": False
        }
        message = build_impact_warning_message("UPDATE", impact_analysis)
        
        assert message is not None
        assert isinstance(message, str)
    
    def test_build_impact_warning_message_legacy_analyzed(self):
        """Test building impact warning message for legacy format analyzed."""
        impact_analysis = {
            "analyzed": True,
            "target_table": "users",
            "estimated_rows_affected": 10
        }
        message = build_impact_warning_message("UPDATE", impact_analysis)
        
        assert message is not None
        assert isinstance(message, str)
    
    def test_get_execution_error_message_create_table_with_tables(self):
        """Test execution error message for CREATE TABLE with available tables."""
        error = "CREATE TABLE operations are not supported"
        schema = {"tables": {"users": {}}}
        user_message, error_code = get_execution_error_message(error, schema)
        
        assert error_code == "CREATE_TABLE_ERROR"
        assert "users" in user_message
    
    def test_get_execution_error_message_create_table_no_tables(self):
        """Test execution error message for CREATE TABLE without available tables."""
        error = "table creation not supported"
        schema = {"tables": {}}
        user_message, error_code = get_execution_error_message(error, schema)
        
        assert error_code == "CREATE_TABLE_ERROR"
        assert isinstance(user_message, str)
    
    def test_get_execution_error_message_malformed_with_tables(self):
        """Test execution error message for malformed query with available tables."""
        error = "your question cannot be answered with the current database schema"
        schema = {"tables": {"users": {}}}
        user_message, error_code = get_execution_error_message(error, schema)
        
        assert error_code == "SCHEMA_ERROR"
        assert "users" in user_message
    
    def test_get_execution_error_message_malformed_no_tables(self):
        """Test execution error message for malformed query without available tables."""
        error = "malformed_query"
        schema = {"tables": {}}
        user_message, error_code = get_execution_error_message(error, schema)
        
        assert error_code == "SCHEMA_ERROR"
        assert isinstance(user_message, str)
    
    def test_get_execution_error_message_schema_error_with_tables(self):
        """Test execution error message for schema error with available tables."""
        error = "table products doesn't exist"
        schema = {"tables": {"users": {}}}
        user_message, error_code = get_execution_error_message(error, schema)
        
        assert error_code == "SCHEMA_ERROR"
        assert "users" in user_message
    
    def test_get_execution_error_message_schema_error_no_tables(self):
        """Test execution error message for schema error without available tables."""
        error = "relation users does not exist"
        schema = {"tables": {}}
        user_message, error_code = get_execution_error_message(error, schema)
        
        assert error_code == "SCHEMA_ERROR"
        assert isinstance(user_message, str)
    
    def test_get_execution_error_message_syntax_error(self):
        """Test execution error message for syntax error."""
        # Use "invalid" keyword which triggers SYNTAX_ERROR (not "syntax error" which might match malformed)
        error = "invalid SQL statement"
        schema = {"tables": {}}
        user_message, error_code = get_execution_error_message(error, schema)
        
        assert error_code == "SYNTAX_ERROR"
        assert isinstance(user_message, str)
    
    def test_get_execution_error_message_permission_error(self):
        """Test execution error message for permission error."""
        error = "permission denied"
        schema = {"tables": {}}
        user_message, error_code = get_execution_error_message(error, schema)
        
        assert error_code == "PERMISSION_ERROR"
        assert isinstance(user_message, str)
    
    def test_get_execution_error_message_access_error(self):
        """Test execution error message for access error."""
        error = "access denied"
        schema = {"tables": {}}
        user_message, error_code = get_execution_error_message(error, schema)
        
        assert error_code == "PERMISSION_ERROR"
        assert isinstance(user_message, str)
    
    def test_get_execution_error_message_default_fallback(self):
        """Test execution error message default fallback."""
        error = "Unknown error occurred"
        schema = {"tables": {}}
        user_message, error_code = get_execution_error_message(error, schema)
        
        assert error_code is not None
        assert isinstance(user_message, str)
        assert "Unknown error" in user_message or "execution" in user_message.lower()

