"""
Unit tests for app.apis.connection.utils.validation module.

Tests SQL validation utilities.
"""

import pytest
from app.apis.connection.utils.validation import (
    validate_sql_query,
    detect_query_type,
    sanitize_table_name,
    extract_tables_from_sql,
    estimate_query_cost
)


@pytest.mark.unit
class TestSQLValidation:
    """Unit tests for SQL validation utilities."""
    
    def test_validate_sql_query_select(self):
        """Test validating SELECT query."""
        result = validate_sql_query("SELECT * FROM users", "postgresql")
        
        assert result["is_valid"] is True
        assert result["query_type"] == "SELECT"
    
    def test_validate_sql_query_delete(self):
        """Test validating DELETE query."""
        result = validate_sql_query("DELETE FROM users WHERE id = 1", "postgresql")
        
        assert result["query_type"] == "DELETE"
        assert "warnings" in result
    
    def test_validate_sql_query_update(self):
        """Test validating UPDATE query."""
        result = validate_sql_query("UPDATE users SET name = 'Test' WHERE id = 1", "postgresql")
        
        assert result["query_type"] == "UPDATE"
        assert "warnings" in result
    
    def test_detect_query_type_select(self):
        """Test detecting SELECT query type."""
        query_type = detect_query_type("SELECT * FROM users")
        
        assert query_type == "SELECT"
    
    def test_detect_query_type_insert(self):
        """Test detecting INSERT query type."""
        query_type = detect_query_type("INSERT INTO users VALUES (1, 'Test')")
        
        assert query_type == "INSERT"
    
    def test_detect_query_type_delete(self):
        """Test detecting DELETE query type."""
        query_type = detect_query_type("DELETE FROM users WHERE id = 1")
        
        assert query_type == "DELETE"
    
    def test_sanitize_table_name(self):
        """Test sanitizing table name."""
        sanitized = sanitize_table_name("users")
        
        assert sanitized == "users"
    
    def test_sanitize_table_name_sql_injection(self):
        """Test sanitizing table name with SQL injection attempt."""
        sanitized = sanitize_table_name("users; DROP TABLE users;--")
        
        # Should sanitize dangerous characters
        assert "DROP" not in sanitized or ";" not in sanitized
    
    def test_extract_tables_from_sql(self):
        """Test extracting table names from SQL."""
        tables = extract_tables_from_sql("SELECT * FROM users JOIN orders ON users.id = orders.user_id")
        
        # Convert to lowercase for case-insensitive comparison
        tables_lower = [t.lower() for t in tables]
        assert "users" in tables_lower
        assert "orders" in tables_lower
    
    def test_estimate_query_cost(self):
        """Test estimating query cost."""
        cost = estimate_query_cost("SELECT * FROM users")
        
        assert isinstance(cost, dict)
        assert "complexity" in cost
        assert "estimated_time" in cost
        assert isinstance(cost["complexity"], str)
    
    def test_check_dangerous_patterns_drop_table(self):
        """Test _check_dangerous_patterns with DROP TABLE (lines 50-51)."""
        from app.apis.connection.utils.validation import _check_dangerous_patterns
        
        result = {"warnings": [], "safety_level": "safe"}
        _check_dangerous_patterns("DROP TABLE users", result)
        
        assert result["safety_level"] == "dangerous"
        assert len(result["warnings"]) > 0
    
    def test_check_dangerous_patterns_drop_database(self):
        """Test _check_dangerous_patterns with DROP DATABASE (line 50)."""
        from app.apis.connection.utils.validation import _check_dangerous_patterns
        
        result = {"warnings": [], "safety_level": "safe"}
        _check_dangerous_patterns("DROP DATABASE testdb", result)
        
        assert result["safety_level"] == "dangerous"
        assert len(result["warnings"]) > 0
    
    def test_check_dangerous_patterns_truncate(self):
        """Test _check_dangerous_patterns with TRUNCATE (line 50)."""
        from app.apis.connection.utils.validation import _check_dangerous_patterns
        
        result = {"warnings": [], "safety_level": "safe"}
        _check_dangerous_patterns("TRUNCATE TABLE users", result)
        
        assert result["safety_level"] == "dangerous"
        assert len(result["warnings"]) > 0
    
    def test_validate_delete_query_without_where(self):
        """Test _validate_delete_query without WHERE (lines 66-67)."""
        from app.apis.connection.utils.validation import _validate_delete_query
        
        result = {"warnings": [], "suggestions": [], "safety_level": "safe"}
        _validate_delete_query("DELETE FROM users", result)
        
        assert result["safety_level"] == "dangerous"
        assert len(result["warnings"]) > 0
        assert len(result["suggestions"]) > 0
    
    def test_validate_delete_query_with_where(self):
        """Test _validate_delete_query with WHERE (line 65)."""
        from app.apis.connection.utils.validation import _validate_delete_query
        
        result = {"warnings": [], "suggestions": [], "safety_level": "safe"}
        _validate_delete_query("DELETE FROM users WHERE id = 1", result)
        
        assert result["safety_level"] == "safe"
        assert len(result["suggestions"]) > 0
    
    def test_validate_update_query_without_where(self):
        """Test _validate_update_query without WHERE (lines 83-84)."""
        from app.apis.connection.utils.validation import _validate_update_query
        
        result = {"warnings": [], "suggestions": [], "safety_level": "safe"}
        _validate_update_query("UPDATE users SET name = 'Test'", result)
        
        assert result["safety_level"] == "dangerous"
        assert len(result["warnings"]) > 0
        assert len(result["suggestions"]) > 0
    
    def test_validate_update_query_with_where(self):
        """Test _validate_update_query with WHERE (line 82)."""
        from app.apis.connection.utils.validation import _validate_update_query
        
        result = {"warnings": [], "suggestions": [], "safety_level": "safe"}
        _validate_update_query("UPDATE users SET name = 'Test' WHERE id = 1", result)
        
        assert result["safety_level"] == "safe"
        assert len(result["suggestions"]) > 0
    
    def test_detect_query_type_create(self):
        """Test detect_query_type with CREATE (line 167)."""
        query_type = detect_query_type("CREATE TABLE users")
        
        assert query_type == "CREATE"
    
    def test_detect_query_type_drop(self):
        """Test detect_query_type with DROP (line 169)."""
        query_type = detect_query_type("DROP TABLE users")
        
        assert query_type == "DROP"
    
    def test_detect_query_type_alter(self):
        """Test detect_query_type with ALTER (line 171)."""
        query_type = detect_query_type("ALTER TABLE users")
        
        assert query_type == "ALTER"
    
    def test_detect_query_type_truncate(self):
        """Test detect_query_type with TRUNCATE (line 173)."""
        query_type = detect_query_type("TRUNCATE TABLE users")
        
        assert query_type == "TRUNCATE"
    
    def test_detect_query_type_match(self):
        """Test detect_query_type with MATCH (line 175)."""
        query_type = detect_query_type("MATCH (n) RETURN n")
        
        assert query_type == "CYPHER"
    
    def test_detect_query_type_merge(self):
        """Test detect_query_type with MERGE (line 175)."""
        query_type = detect_query_type("MERGE (n:Person)")
        
        assert query_type == "CYPHER"
    
    def test_detect_query_type_unknown(self):
        """Test detect_query_type with unknown query (line 178)."""
        query_type = detect_query_type("UNKNOWN QUERY TYPE")
        
        assert query_type == "UNKNOWN"
    
    def test_sanitize_table_name_starts_with_number(self):
        """Test sanitize_table_name starting with number (line 200)."""
        sanitized = sanitize_table_name("123table")
        
        assert sanitized.startswith("_")
        assert sanitized == "_123table"
    
    def test_estimate_query_cost_multiple_joins(self):
        """Test estimate_query_cost with multiple JOINs (lines 241-245)."""
        cost = estimate_query_cost("SELECT * FROM users JOIN orders JOIN items JOIN products JOIN categories")
        
        assert cost["complexity"] == "high"
        assert len(cost["warnings"]) > 0
    
    def test_estimate_query_cost_cross_join(self):
        """Test estimate_query_cost with CROSS JOIN (lines 248-250)."""
        cost = estimate_query_cost("SELECT * FROM users CROSS JOIN orders")
        
        assert cost["complexity"] == "very_high"
        assert len(cost["warnings"]) > 0
    
    def test_estimate_query_cost_group_by(self):
        """Test estimate_query_cost with GROUP BY (line 253)."""
        cost = estimate_query_cost("SELECT * FROM users GROUP BY id")
        
        assert cost["complexity"] == "medium"
    
    def test_estimate_query_cost_order_by(self):
        """Test estimate_query_cost with ORDER BY (line 253)."""
        cost = estimate_query_cost("SELECT * FROM users ORDER BY id")
        
        assert cost["complexity"] == "medium"
    
    def test_estimate_query_cost_distinct(self):
        """Test estimate_query_cost with DISTINCT (line 253)."""
        cost = estimate_query_cost("SELECT DISTINCT * FROM users")
        
        assert cost["complexity"] == "medium"
    
    def test_estimate_query_cost_like_leading_wildcard(self):
        """Test estimate_query_cost with LIKE leading wildcard (lines 256-257)."""
        cost = estimate_query_cost("SELECT * FROM users WHERE name LIKE '%test%'")
        
        assert len(cost["warnings"]) > 0

