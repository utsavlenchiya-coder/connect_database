"""
Unit tests for app.apis.query_executor.services.executors.sql module.

Tests SQLUtils functionality.
"""

import pytest
from unittest.mock import patch
from app.apis.query_executor.services.executors.sql import SQLUtils
from app.core.exceptions import DatabaseConnectionException


@pytest.mark.unit
class TestSQLUtils:
    """Unit tests for SQLUtils."""

    def test_validate_query_format_multiple_statements(self):
        """Test validate_query_format raises exception for multiple statements (line 38)."""
        with pytest.raises(DatabaseConnectionException):
            SQLUtils.validate_query_format("SELECT * FROM users; DELETE FROM users;")

    def test_validate_malformed_query_with_current_schema(self):
        """Test validate_malformed_query raises exception for 'with current' queries (lines 73-74)."""
        with pytest.raises(DatabaseConnectionException):
            SQLUtils.validate_malformed_query("with the current database schema")

    def test_convert_to_count_query_no_select(self):
        """Test convert_to_count_query with query without SELECT."""
        result = SQLUtils.convert_to_count_query("INVALID QUERY")
        assert result == "INVALID QUERY"

    def test_generate_unique_column_names_none_empty_names(self):
        """Test generate_unique_column_names handles None/empty names (line 155)."""
        result = SQLUtils.generate_unique_column_names([None, "", "name"])
        assert "column" in result
        assert "column_2" in result

    def test_generate_unique_column_names_duplicates(self):
        """Test generate_unique_column_names handles duplicates (lines 164-166)."""
        result = SQLUtils.generate_unique_column_names(["name", "name", "other"])
        assert result == ["name", "name_2", "other"]

    def test_derive_column_aliases_no_query(self):
        """Test _derive_column_aliases returns None when no query (line 183)."""
        result = SQLUtils._derive_column_aliases(None, ["col1"])
        assert result is None

    def test_derive_column_aliases_with_alias(self):
        """Test _derive_column_aliases handles explicit aliases (lines 199-200)."""
        query = "SELECT col1 AS alias1 FROM table1"
        result = SQLUtils._derive_column_aliases(query, ["col1"])
        assert result == ["alias1"]

    def test_derive_column_aliases_with_table_column(self):
        """Test _derive_column_aliases handles table.column format (lines 204-205)."""
        query = "SELECT t1.col1 FROM table1 t1"
        result = SQLUtils._derive_column_aliases(query, ["col1"])
        assert result == ["table1_col1"]

    def test_split_select_items_parentheses(self):
        """Test _split_select_items handles parentheses (lines 243, 245)."""
        result = SQLUtils._split_select_items("col1, func(col2), col3")
        assert len(result) == 3

    def test_parse_select_item_alias(self):
        """Test _parse_select_item_alias extracts alias (lines 294-295)."""
        result = SQLUtils._parse_select_item_alias("col1 AS alias1")
        assert result == "alias1"

    def test_parse_table_and_column(self):
        """Test _parse_table_and_column formats table_column (lines 312-315)."""
        alias_map = {"t1": "table1"}
        result = SQLUtils._parse_table_and_column("t1.col1", alias_map)
        assert result == "table1_col1"

    def test_extract_table_name_insert(self):
        """Test extract_table_name for INSERT query (lines 131-133)."""
        result = SQLUtils.extract_table_name("INSERT INTO users VALUES (1)", "INSERT")
        assert result == "users"

    def test_extract_table_name_update(self):
        """Test extract_table_name for UPDATE query (lines 131-133)."""
        result = SQLUtils.extract_table_name("UPDATE users SET name = 'John'", "UPDATE")
        assert result == "users"

    def test_extract_table_name_no_match(self):
        """Test extract_table_name when no match (lines 131-133)."""
        result = SQLUtils.extract_table_name("SELECT * FROM users", "INSERT")
        assert result == "unknown_table"

    def test_derive_column_aliases_length_mismatch(self):
        """Test _derive_column_aliases with length mismatch (line 191)."""
        query = "SELECT col1 FROM table1"
        result = SQLUtils._derive_column_aliases(query, ["col1", "col2"])  # Different lengths
        assert result is None

    def test_validate_malformed_query_any_indicator(self):
        """Test validate_malformed_query checks any indicator (lines 80-81)."""
        with pytest.raises(DatabaseConnectionException):
            SQLUtils.validate_malformed_query("syntax error in query")

    def test_extract_select_clause_return_match(self):
        """Test _extract_select_clause returns match (line 224)."""
        result = SQLUtils._extract_select_clause("SELECT col1, col2 FROM table1")
        assert result == " col1, col2 "

    @patch('app.apis.query_executor.services.executors.sql.re.sub')
    def test_convert_to_count_query_exception_handling(self, mock_re_sub):
        """Test convert_to_count_query returns None on exception (lines 116-117)."""
        mock_re_sub.side_effect = Exception("Regex error")
        result = SQLUtils.convert_to_count_query("SELECT * FROM users")
        assert result is None

    def test_derive_column_aliases_no_select_clause(self):
        """Test _derive_column_aliases returns None when select clause extraction fails (line 187)."""
        result = SQLUtils._derive_column_aliases("INVALID QUERY WITHOUT SELECT", ["col1"])
        assert result is None