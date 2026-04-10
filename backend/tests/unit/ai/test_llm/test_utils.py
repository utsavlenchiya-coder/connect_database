"""
Unit tests for app.ai.llm.utils module.

Tests LLM utility functions.
"""

import pytest
from app.ai.llm.utils import (
    count_tokens,
    format_sql_query,
    validate_sql_syntax,
    extract_sql_from_text,
    _format_table_columns,
    _format_table_constraints,
    _format_single_table,
    format_schema_for_display,
    create_query_summary,
    sanitize_sql_input,
    extract_table_names,
    extract_column_names,
    create_error_response,
    create_success_response
)


@pytest.mark.unit
class TestLLMUtils:
    """Unit tests for LLM utilities."""
    
    def test_count_tokens(self):
        """Test token counting."""
        text = "This is a test string"
        
        token_count = count_tokens(text)
        
        assert token_count >= 0
        assert isinstance(token_count, int)
    
    def test_count_tokens_empty_string(self):
        """Test token counting with empty string."""
        token_count = count_tokens("")
        
        assert token_count == 0
    
    def test_format_sql_query(self):
        """Test SQL query formatting."""
        sql = "SELECT * FROM users WHERE id=1"
        
        formatted = format_sql_query(sql)
        
        assert formatted is not None
        assert isinstance(formatted, str)
        assert "SELECT" in formatted.upper()
    
    def test_format_sql_query_with_complex_query(self):
        """Test formatting complex SQL query."""
        sql = "SELECT u.id,u.name FROM users u JOIN orders o ON u.id=o.user_id WHERE o.status='active'"
        
        formatted = format_sql_query(sql)
        
        assert formatted is not None
        assert isinstance(formatted, str)
    
    def test_validate_sql_syntax_valid(self):
        """Test validating valid SQL query."""
        sql = "SELECT * FROM users"
        
        result = validate_sql_syntax(sql)
        
        assert isinstance(result, dict)
        assert "valid" in result
    
    def test_extract_sql_from_text(self):
        """Test extracting SQL from LLM response."""
        response = "Here is the SQL: ```sql\nSELECT * FROM users\n```"

        sql = extract_sql_from_text(response)

        assert sql is not None
        assert "SELECT" in sql.upper()

    def test_extract_sql_from_text_select_only(self):
        """Test extracting SQL from text with SELECT statement."""
        response = "The query is: SELECT id, name FROM users WHERE active = 1"

        sql = extract_sql_from_text(response)

        assert sql is not None
        assert sql == "SELECT id, name FROM users WHERE active = 1"

    def test_extract_sql_from_text_no_sql(self):
        """Test extracting SQL from text with no SQL."""
        response = "This is just a regular response with no SQL code."

        sql = extract_sql_from_text(response)

        assert sql is None

    def test_validate_sql_syntax_invalid_forbidden_operation(self):
        """Test validating SQL with forbidden operation."""
        sql = "DROP TABLE users"

        result = validate_sql_syntax(sql)

        assert result["valid"] is False
        assert len(result["issues"]) > 0
        assert "DROP" in str(result["issues"])

    def test_validate_sql_syntax_invalid_no_select(self):
        """Test validating SQL that doesn't start with SELECT."""
        sql = "INSERT INTO users VALUES (1, 'John')"

        result = validate_sql_syntax(sql)

        assert result["valid"] is False
        assert any("SELECT" in issue for issue in result["issues"])

    def test_validate_sql_syntax_invalid_unbalanced_parentheses(self):
        """Test validating SQL with unbalanced parentheses."""
        sql = "SELECT * FROM users WHERE id IN (1, 2"

        result = validate_sql_syntax(sql)

        assert result["valid"] is False
        assert any("parentheses" in issue.lower() for issue in result["issues"])

    def test_validate_sql_syntax_invalid_unbalanced_quotes(self):
        """Test validating SQL with unbalanced quotes."""
        sql = "SELECT * FROM users WHERE name = 'John"

        result = validate_sql_syntax(sql)

        assert result["valid"] is False
        assert any("quotes" in issue.lower() for issue in result["issues"])

    def test_validate_sql_syntax_invalid_unbalanced_double_quotes(self):
        """Test validating SQL with unbalanced double quotes."""
        sql = 'SELECT * FROM users WHERE name = "John'

        result = validate_sql_syntax(sql)

        assert result["valid"] is False
        assert any("quotes" in issue.lower() for issue in result["issues"])

    def test_validate_sql_syntax_with_suggestions(self):
        """Test validating SQL that generates suggestions."""
        sql = "SELECT * FROM users"

        result = validate_sql_syntax(sql)

        assert result["valid"] is True
        assert len(result["suggestions"]) > 0
        assert any("SELECT *" in suggestion for suggestion in result["suggestions"])

    def test_format_table_columns(self):
        """Test formatting table columns (covers lines 190-198)."""
        table_info = {
            "columns": {
                "id": {"data_type": "integer", "is_nullable": False},
                "name": {"data_type": "varchar", "is_nullable": True}
            }
        }

        result = _format_table_columns(table_info)

        assert "Columns:" in result
        assert "id: integer (NOT NULL)" in result
        assert "name: varchar (NULL)" in result

    def test_format_table_columns_no_columns(self):
        """Test formatting table with no columns."""
        table_info = {}

        result = _format_table_columns(table_info)

        assert result == ""

    def test_format_table_constraints(self):
        """Test formatting table constraints (covers lines 211-217)."""
        table_info = {
            "constraints": ["PRIMARY KEY (id)", "UNIQUE (email)"]
        }

        result = _format_table_constraints(table_info)

        assert "Constraints:" in result
        assert "PRIMARY KEY (id)" in result
        assert "UNIQUE (email)" in result

    def test_format_table_constraints_no_constraints(self):
        """Test formatting table with no constraints."""
        table_info = {}

        result = _format_table_constraints(table_info)

        assert result == ""

    def test_format_single_table(self):
        """Test formatting single table (covers lines 231-236)."""
        table_info = {
            "columns": {
                "id": {"data_type": "integer", "is_nullable": False}
            },
            "constraints": ["PRIMARY KEY (id)"]
        }

        result = _format_single_table("users", table_info)

        assert "Table: users" in result
        assert "Columns:" in result
        assert "Constraints:" in result

    def test_format_schema_for_display(self):
        """Test formatting schema for display (covers lines 249-258)."""
        schema = {
            "tables": {
                "users": {
                    "columns": {
                        "id": {"data_type": "integer", "is_nullable": False}
                    }
                }
            }
        }

        result = format_schema_for_display(schema)

        assert "Database Schema" in result
        assert "Table: users" in result

    def test_format_schema_for_display_no_schema(self):
        """Test formatting empty schema."""
        schema = {}

        result = format_schema_for_display(schema)

        assert "No schema information available" in result

    def test_create_query_summary(self):
        """Test creating query summary (covers line 273)."""
        sql = "SELECT * FROM users"
        result_count = 10
        execution_time = 0.123

        result = create_query_summary(sql, result_count, execution_time)

        assert result["query"] == sql
        assert result["result_count"] == result_count
        assert result["execution_time_ms"] == 123.0
        assert "timestamp" in result
        assert "formatted_query" in result

    def test_sanitize_sql_input(self):
        """Test sanitizing SQL input (covers lines 293-299)."""
        sql = "SELECT * FROM users -- this is a comment\n/* another comment */  WHERE id = 1"

        result = sanitize_sql_input(sql)

        assert "--" not in result
        assert "/*" not in result
        assert "*/" not in result
        assert "SELECT" in result

    def test_extract_table_names(self):
        """Test extracting table names from SQL (covers lines 314-317)."""
        sql = "SELECT u.name FROM users u JOIN orders o ON u.id = o.user_id"

        result = extract_table_names(sql)

        assert "users" in result
        assert "orders" in result

    def test_extract_table_names_no_tables(self):
        """Test extracting table names from SQL with no tables."""
        sql = "SELECT 1 + 1"

        result = extract_table_names(sql)

        assert result == []

    def test_extract_column_names(self):
        """Test extracting column names from SQL (covers lines 331-344)."""
        sql = "SELECT id, name, email FROM users WHERE active = 1"

        result = extract_column_names(sql)

        assert "id" in result
        assert "name" in result
        assert "email" in result

    def test_extract_column_names_no_select(self):
        """Test extracting column names from non-SELECT SQL."""
        sql = "INSERT INTO users VALUES (1, 'John')"

        result = extract_column_names(sql)

        assert result == []

    def test_create_error_response(self):
        """Test creating error response (covers lines 358-368)."""
        error = ValueError("Test error")
        context = {"query": "SELECT * FROM users"}

        result = create_error_response(error, context)

        assert result["success"] is False
        assert result["error"] == "Test error"
        assert result["error_type"] == "ValueError"
        assert "context" in result
        assert result["context"]["query"] == "SELECT * FROM users"

    def test_create_error_response_no_context(self):
        """Test creating error response without context."""
        error = Exception("Test error")

        result = create_error_response(error)

        assert result["success"] is False
        assert result["error"] == "Test error"
        assert "context" not in result

    def test_create_success_response(self):
        """Test creating success response (covers line 382)."""
        data = {"result": "success"}
        message = "Operation completed"

        result = create_success_response(data, message)

        assert result["success"] is True
        assert result["message"] == message
        assert result["data"] == data
        assert "timestamp" in result

