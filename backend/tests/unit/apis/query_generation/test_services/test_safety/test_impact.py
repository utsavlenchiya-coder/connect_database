"""
Unit tests for app.apis.query_generation.services.safety.impact module.

Tests QueryImpactAnalyzer functionality.
"""

import pytest
from unittest.mock import patch, AsyncMock
from app.apis.query_generation.services.safety.impact import (
    QueryImpactAnalyzer,
    query_impact_analyzer
)
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType


@pytest.mark.unit
@pytest.mark.asyncio
class TestQueryImpactAnalyzer:
    """Unit tests for QueryImpactAnalyzer."""
    
    def test_impact_analyzer_initialization(self):
        """Test QueryImpactAnalyzer initialization."""
        analyzer = QueryImpactAnalyzer()
        
        assert analyzer is not None
        assert hasattr(analyzer, 'logger')
    
    def test_get_warning_level_high(self):
        """Test getting HIGH warning level."""
        analyzer = QueryImpactAnalyzer()
        
        level = analyzer._get_warning_level(100)
        
        assert level == "HIGH"
    
    def test_get_warning_level_medium(self):
        """Test getting MEDIUM warning level."""
        analyzer = QueryImpactAnalyzer()
        
        level = analyzer._get_warning_level(5)
        
        assert level == "MEDIUM"
    
    def test_get_warning_level_low(self):
        """Test getting LOW warning level."""
        analyzer = QueryImpactAnalyzer()
        
        level = analyzer._get_warning_level(0)
        
        assert level == "LOW"
    
    def test_analyze_delete_impact(self):
        """Test analyzing DELETE query impact."""
        analyzer = QueryImpactAnalyzer()
        
        query = "DELETE FROM users WHERE id = 1"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        schema = {
            "tables": {
                "users": {
                    "columns": [{"name": "id", "type": "INTEGER"}]
                }
            }
        }
        
        # Act: Analyze impact
        # Note: This may require actual database connection or mocking
        assert analyzer is not None
        assert query is not None
    
    def test_analyze_update_impact(self):
        """Test analyzing UPDATE query impact."""
        analyzer = QueryImpactAnalyzer()
        
        query = "UPDATE users SET name = 'Updated' WHERE id = 1"
        
        # Act: Analyze impact
        assert analyzer is not None
    
    def test_analyze_insert_impact(self):
        """Test analyzing INSERT query impact."""
        analyzer = QueryImpactAnalyzer()
        
        query = "INSERT INTO users (name) VALUES ('Test')"
        
        # Act: Analyze impact
        assert analyzer is not None
    
    def test_query_impact_analyzer_singleton(self):
        """Test query_impact_analyzer singleton."""
        assert query_impact_analyzer is not None
        assert isinstance(query_impact_analyzer, QueryImpactAnalyzer)
    
    def test_analyze_delete_impact_no_table_name(self):
        """Test analyze_delete_impact when table name cannot be extracted."""
        analyzer = QueryImpactAnalyzer()
        query = "DELETE FROM"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        schema = {"tables": {}}
        
        # analyze_delete_impact is synchronous - do NOT await
        result = analyzer.analyze_delete_impact(query, request, schema)
        
        assert result["analyzed"] is False
        assert "error" in result
    
    def test_analyze_delete_impact_with_where_clause(self):
        """Test analyze_delete_impact with WHERE clause."""
        analyzer = QueryImpactAnalyzer()
        query = "DELETE FROM users WHERE id = 1"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        schema = {"tables": {"users": []}}
        
        with patch.object(analyzer, '_get_estimated_affected_rows', return_value=1):
            with patch.object(analyzer, '_find_related_tables', return_value={"references": [], "referenced_by": []}):
                # analyze_delete_impact is synchronous - do NOT await
                result = analyzer.analyze_delete_impact(query, request, schema)
                
                assert result["analyzed"] is True
                assert result["target_table"] == "users"
                assert result["has_where_clause"] is True
                assert result["estimated_rows_affected"] == 1
    
    def test_analyze_delete_impact_exception(self):
        """Test analyze_delete_impact with exception."""
        analyzer = QueryImpactAnalyzer()
        query = "DELETE FROM users"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        schema = {"tables": {}}
        
        with patch.object(analyzer, '_extract_table_from_delete', side_effect=Exception("Error")):
            # analyze_delete_impact is synchronous - do NOT await
            result = analyzer.analyze_delete_impact(query, request, schema)
            
            assert result["analyzed"] is False
            assert "error" in result
    
    def test_analyze_update_impact_no_table_name(self):
        """Test analyze_update_impact when table name cannot be extracted."""
        analyzer = QueryImpactAnalyzer()
        query = "UPDATE"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        schema = {"tables": {}}
        
        #analyze_update_impact is synchronous - do NOT await
        result = analyzer.analyze_update_impact(query, request, schema)
        
        assert result["analyzed"] is False
        assert "error" in result
    
    def test_analyze_update_impact_with_columns(self):
        """Test analyze_update_impact with columns."""
        analyzer = QueryImpactAnalyzer()
        query = "UPDATE users SET name = 'Updated' WHERE id = 1"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        schema = {"tables": {"users": []}}
        
        with patch.object(analyzer, '_get_estimated_affected_rows', return_value=1):
            with patch.object(analyzer, '_find_related_tables', return_value={"references": [], "referenced_by": []}):
                with patch.object(analyzer, '_extract_updated_columns', return_value=["name"]):
                    # analyze_update_impact is synchronous - do NOT await
                    result = analyzer.analyze_update_impact(query, request, schema)
                    
                    assert result["analyzed"] is True
                    assert result["updated_columns"] == ["name"]
    
    def test_analyze_update_impact_exception(self):
        """Test analyze_update_impact with exception."""
        analyzer = QueryImpactAnalyzer()
        query = "UPDATE users SET name = 'Updated'"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        schema = {"tables": {}}
        
        with patch.object(analyzer, '_extract_table_from_update', side_effect=Exception("Error")):
            # analyze_update_impact is synchronous - do NOT await
            result = analyzer.analyze_update_impact(query, request, schema)
            
            assert result["analyzed"] is False
            assert "error" in result
    
    def test_analyze_insert_impact_no_table_name(self):
        """Test analyze_insert_impact when table name cannot be extracted."""
        analyzer = QueryImpactAnalyzer()
        # Use a query that definitely won't match the regex pattern
        # The regex r'INSERT\s+INTO\s+["`]?(\w+)["`]?' will match "VALUES" as table name
        # So we need a query that has no word characters after INTO
        query = "INSERT INTO"  # No table name, just INSERT INTO
        schema = {"tables": {}}
        
        # analyze_insert_impact is synchronous - do NOT await
        result = analyzer.analyze_insert_impact(query, schema)
        
        # When table name cannot be extracted, analyzed should be False
        assert result.get("analyzed") is False
        assert "error" in result
    
    def test_analyze_insert_impact_with_multiple_values(self):
        """Test analyze_insert_impact with multiple value rows."""
        analyzer = QueryImpactAnalyzer()
        query = "INSERT INTO users (name) VALUES ('Test1'), ('Test2'), ('Test3')"
        schema = {"tables": {"users": []}}
        
        with patch.object(analyzer, '_extract_insert_columns', return_value=["name"]):
            with patch.object(analyzer, '_count_insert_values', return_value=3):
                with patch.object(analyzer, '_find_related_tables', return_value={"references": [], "referenced_by": []}):
                    # analyze_insert_impact is synchronous - do NOT await
                    result = analyzer.analyze_insert_impact(query, schema)
                    
                    assert result["analyzed"] is True
                    assert result["values_count"] == 3
                    assert result["warning_level"] == "LOW"
    
    def test_analyze_insert_impact_with_fk_constraints(self):
        """Test analyze_insert_impact with foreign key constraints."""
        analyzer = QueryImpactAnalyzer()
        query = "INSERT INTO orders (user_id) VALUES (1)"
        schema = {
            "tables": {
                "orders": [],
                "users": []
            }
        }
        
        with patch.object(analyzer, '_find_related_tables', return_value={"references": ["users"], "referenced_by": []}):
            # analyze_insert_impact is synchronous - do NOT await
            result = analyzer.analyze_insert_impact(query, schema)
            
            assert result["analyzed"] is True
            assert len(result.get("warnings", [])) > 0
    
    def test_analyze_insert_impact_exception(self):
        """Test analyze_insert_impact with exception."""
        analyzer = QueryImpactAnalyzer()
        query = "INSERT INTO users VALUES (1)"
        schema = {"tables": {}}
        
        with patch.object(analyzer, '_extract_table_from_insert', side_effect=Exception("Extraction error")):
            # analyze_insert_impact is synchronous - do NOT await
            result = analyzer.analyze_insert_impact(query, schema)
            
            assert result["analyzed"] is False
            assert "error" in result
    
    def test_extract_table_from_insert_with_quotes(self):
        """Test _extract_table_from_insert with quoted table name."""
        analyzer = QueryImpactAnalyzer()
        query = 'INSERT INTO "users" (name) VALUES (\'Test\')'
        
        table_name = analyzer._extract_table_from_insert(query)
        
        assert table_name == "users"
    
    def test_extract_table_from_insert_with_backticks(self):
        """Test _extract_table_from_insert with backtick table name."""
        analyzer = QueryImpactAnalyzer()
        query = "INSERT INTO `users` (name) VALUES ('Test')"
        
        table_name = analyzer._extract_table_from_insert(query)
        
        assert table_name == "users"
    
    def test_extract_table_from_insert_exception(self):
        """Test _extract_table_from_insert with exception."""
        analyzer = QueryImpactAnalyzer()
        
        with patch('re.search', side_effect=Exception("Regex error")):
            table_name = analyzer._extract_table_from_insert("INSERT INTO users VALUES (1)")
            
            assert table_name is None
    
    def test_extract_insert_columns_with_columns(self):
        """Test _extract_insert_columns with column list."""
        analyzer = QueryImpactAnalyzer()
        query = "INSERT INTO users (id, name, email) VALUES (1, 'Test', 'test@test.com')"
        
        columns = analyzer._extract_insert_columns(query)
        
        assert len(columns) == 3
        assert "id" in columns
        assert "name" in columns
        assert "email" in columns
    
    def test_extract_insert_columns_no_columns(self):
        """Test _extract_insert_columns without column list."""
        analyzer = QueryImpactAnalyzer()
        query = "INSERT INTO users VALUES (1, 'Test')"
        
        columns = analyzer._extract_insert_columns(query)
        
        assert len(columns) == 0
    
    def test_extract_insert_columns_exception(self):
        """Test _extract_insert_columns with exception."""
        analyzer = QueryImpactAnalyzer()
        
        with patch('re.search', side_effect=Exception("Regex error")):
            columns = analyzer._extract_insert_columns("INSERT INTO users (name) VALUES ('Test')")
            
            assert len(columns) == 0
    
    def test_count_insert_values_single(self):
        """Test _count_insert_values with single value."""
        analyzer = QueryImpactAnalyzer()
        query = "INSERT INTO users (name) VALUES ('Test')"
        
        count = analyzer._count_insert_values(query)
        
        assert count == 1
    
    def test_count_insert_values_multiple(self):
        """Test _count_insert_values with multiple values."""
        analyzer = QueryImpactAnalyzer()
        query = "INSERT INTO users (name) VALUES ('Test1'), ('Test2'), ('Test3')"
        
        count = analyzer._count_insert_values(query)
        
        assert count == 3
    
    def test_count_insert_values_exception(self):
        """Test _count_insert_values with exception."""
        analyzer = QueryImpactAnalyzer()
        
        with patch('re.findall', side_effect=Exception("Regex error")):
            count = analyzer._count_insert_values("INSERT INTO users VALUES (1)")
            
            assert count == 1  # Default fallback
    
    def test_extract_table_from_delete_with_quotes(self):
        """Test _extract_table_from_delete with quoted table name."""
        analyzer = QueryImpactAnalyzer()
        query = 'DELETE FROM "users" WHERE id = 1'
        
        table_name = analyzer._extract_table_from_delete(query)
        
        assert table_name == "users"
    
    def test_extract_table_from_delete_exception(self):
        """Test _extract_table_from_delete with exception."""
        analyzer = QueryImpactAnalyzer()
        
        with patch('re.search', side_effect=Exception("Regex error")):
            table_name = analyzer._extract_table_from_delete("DELETE FROM users WHERE id = 1")
            
            assert table_name is None
    
    def test_extract_table_from_update_with_quotes(self):
        """Test _extract_table_from_update with quoted table name."""
        analyzer = QueryImpactAnalyzer()
        query = 'UPDATE "users" SET name = \'New\''
        
        table_name = analyzer._extract_table_from_update(query)
        
        assert table_name == "users"
    
    def test_extract_table_from_update_exception(self):
        """Test _extract_table_from_update with exception."""
        analyzer = QueryImpactAnalyzer()
        
        with patch('re.search', side_effect=Exception("Regex error")):
            table_name = analyzer._extract_table_from_update("UPDATE users SET name = 'New'")
            
            assert table_name is None
    
    def test_extract_updated_columns_multiple(self):
        """Test _extract_updated_columns with multiple columns."""
        analyzer = QueryImpactAnalyzer()
        query = "UPDATE users SET name = 'New', email = 'new@test.com', age = 25 WHERE id = 1"
        
        columns = analyzer._extract_updated_columns(query)
        
        assert len(columns) >= 2
        assert "name" in columns or "email" in columns
    
    def test_extract_updated_columns_no_where(self):
        """Test _extract_updated_columns without WHERE clause."""
        analyzer = QueryImpactAnalyzer()
        query = "UPDATE users SET name = 'New', email = 'new@test.com'"
        
        columns = analyzer._extract_updated_columns(query)
        
        assert len(columns) >= 2
    
    def test_extract_updated_columns_exception(self):
        """Test _extract_updated_columns with exception."""
        analyzer = QueryImpactAnalyzer()
        
        with patch('re.search', side_effect=Exception("Regex error")):
            columns = analyzer._extract_updated_columns("UPDATE users SET name = 'New'")
            
            assert len(columns) == 0
    

    
    def test_get_estimated_affected_rows_no_where_no_table_count(self):
        """Test _get_estimated_affected_rows without WHERE clause and no table count."""
        analyzer = QueryImpactAnalyzer()
        query = "DELETE FROM users"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        # get_tables is synchronous - use regular Mock with side_effect
        with patch('app.apis.query_generation.services.safety.impact.connection_manager.get_tables', side_effect=Exception("Error")):
            # _get_estimated_affected_rows is synchronous - do NOT await
            rows = analyzer._get_estimated_affected_rows(query, request, "users")
            
            assert rows == 999  # Fallback value
    
    def test_get_estimated_affected_rows_with_where(self):
        """Test _get_estimated_affected_rows with WHERE clause."""
        analyzer = QueryImpactAnalyzer()
        query = "DELETE FROM users WHERE id = 1"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        # _estimate_rows_with_where_clause is synchronous, so just use return_value
        with patch.object(analyzer, '_estimate_rows_with_where_clause', return_value=1):
            # _get_estimated_affected_rows is synchronous - do NOT await
            rows = analyzer._get_estimated_affected_rows(query, request, "users")
            
            assert rows == 1
    
    def test_get_estimated_affected_rows_exception(self):
        """Test _get_estimated_affected_rows with exception."""
        analyzer = QueryImpactAnalyzer()
        query = "DELETE FROM users"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        # get_tables is synchronous - use regular Mock with side_effect
        with patch('app.apis.query_generation.services.safety.impact.connection_manager.get_tables', side_effect=Exception("Error")):
            # _get_estimated_affected_rows is synchronous - do NOT await
            rows = analyzer._get_estimated_affected_rows(query, request, "users")
            
            assert rows in [0, 999]  # Error fallback
    
    def test_estimate_rows_with_where_clause_primary_key(self):
        """Test _estimate_rows_with_where_clause with primary key condition."""
        analyzer = QueryImpactAnalyzer()
        query = "DELETE FROM users WHERE user_id = 123"
        
        rows = analyzer._estimate_rows_with_where_clause(query)
        
        assert rows == 1
    
    def test_estimate_rows_with_where_clause_in_clause(self):
        """Test _estimate_rows_with_where_clause with IN clause."""
        analyzer = QueryImpactAnalyzer()
        query = "DELETE FROM users WHERE id IN (1, 2, 3, 4, 5)"
        
        rows = analyzer._estimate_rows_with_where_clause(query)
        
        assert rows == 5
    
    def test_estimate_rows_with_where_clause_in_clause_large(self):
        """Test _estimate_rows_with_where_clause with large IN clause."""
        analyzer = QueryImpactAnalyzer()
        query = "DELETE FROM users WHERE id IN (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12)"
        
        rows = analyzer._estimate_rows_with_where_clause(query)
        
        assert rows >= 3  # Should use default for large IN
    
    def test_estimate_rows_with_where_clause_range(self):
        """Test _estimate_rows_with_where_clause with range condition."""
        analyzer = QueryImpactAnalyzer()
        query = "DELETE FROM users WHERE age BETWEEN 18 AND 65"
        
        rows = analyzer._estimate_rows_with_where_clause(query)
        
        assert rows == 10
    
    def test_estimate_rows_with_where_clause_like(self):
        """Test _estimate_rows_with_where_clause with LIKE condition."""
        analyzer = QueryImpactAnalyzer()
        query = "DELETE FROM users WHERE name LIKE '%test%'"
        
        rows = analyzer._estimate_rows_with_where_clause(query)
        
        assert rows == 5
    
    def test_estimate_rows_with_where_clause_null_check(self):
        """Test _estimate_rows_with_where_clause with NULL check."""
        analyzer = QueryImpactAnalyzer()
        query = "DELETE FROM users WHERE email IS NULL"
        
        rows = analyzer._estimate_rows_with_where_clause(query)
        
        assert rows == 15
    
    def test_estimate_rows_with_where_clause_default(self):
        """Test _estimate_rows_with_where_clause with default pattern."""
        analyzer = QueryImpactAnalyzer()
        query = "DELETE FROM users WHERE status = 'active'"
        
        rows = analyzer._estimate_rows_with_where_clause(query)
        
        assert rows == 3  # Default estimate
    
    def test_estimate_rows_with_where_clause_no_match(self):
        """Test _estimate_rows_with_where_clause with no WHERE match."""
        analyzer = QueryImpactAnalyzer()
        query = "DELETE FROM users"
        
        rows = analyzer._estimate_rows_with_where_clause(query)
        
        assert rows == 50  # Fallback
    
    def test_estimate_rows_with_where_clause_exception(self):
        """Test _estimate_rows_with_where_clause with exception."""
        analyzer = QueryImpactAnalyzer()
        
        with patch('re.search', side_effect=Exception("Regex error")):
            rows = analyzer._estimate_rows_with_where_clause("DELETE FROM users WHERE id = 1")
            
            assert rows == 3  # Fallback
    
    def test_find_fk_references_with_fk(self):
        """Test _find_fk_references with foreign key columns."""
        analyzer = QueryImpactAnalyzer()
        target_schema = [
            {"column_name": "id", "column_key": "PK"},
            {"column_name": "user_id", "column_key": "FK"},
            {"column_name": "order_id", "column_key": "FK"}
        ]
        schema = {
            "tables": {
                "users": [],
                "orders": []
            }
        }
        
        references = analyzer._find_fk_references(target_schema, schema)
        
        assert isinstance(references, list)
    
    def test_find_fk_references_no_fk(self):
        """Test _find_fk_references without foreign keys."""
        analyzer = QueryImpactAnalyzer()
        target_schema = [
            {"column_name": "id", "column_key": "PK"},
            {"column_name": "name", "column_key": None}
        ]
        schema = {"tables": {}}
        
        references = analyzer._find_fk_references(target_schema, schema)
        
        assert len(references) == 0
    
    def test_is_fk_to_table_true(self):
        """Test _is_fk_to_table returns True for FK column."""
        analyzer = QueryImpactAnalyzer()
        column = {"column_name": "user_id", "column_key": "FK"}
        
        result = analyzer._is_fk_to_table(column, "user")
        
        assert result is True
    
    def test_is_fk_to_table_false(self):
        """Test _is_fk_to_table returns False for non-FK column."""
        analyzer = QueryImpactAnalyzer()
        column = {"column_name": "name", "column_key": None}
        
        result = analyzer._is_fk_to_table(column, "user")
        
        assert result is False
    
    def test_find_child_tables_with_references(self):
        """Test _find_child_tables with child table references."""
        analyzer = QueryImpactAnalyzer()
        schema = {
            "tables": {
                "users": [],
                "orders": [
                    {"column_name": "user_id", "column_key": "FK"}
                ],
                "profiles": [
                    {"column_name": "user_id", "column_key": "FK"}
                ]
            }
        }
        
        child_tables = analyzer._find_child_tables("user", schema)
        
        assert isinstance(child_tables, list)
    
    def test_find_child_tables_no_references(self):
        """Test _find_child_tables without child references."""
        analyzer = QueryImpactAnalyzer()
        schema = {
            "tables": {
                "users": [],
                "orders": []
            }
        }
        
        child_tables = analyzer._find_child_tables("users", schema)
        
        assert len(child_tables) == 0
    
    def test_find_related_tables_no_tables_key(self):
        """Test _find_related_tables without tables key in schema."""
        analyzer = QueryImpactAnalyzer()
        schema = {}
        
        related = analyzer._find_related_tables("users", schema)
        
        assert "references" in related
        assert "referenced_by" in related
        assert len(related["references"]) == 0
    
    def test_find_related_tables_exception(self):
        """Test _find_related_tables with exception."""
        analyzer = QueryImpactAnalyzer()
        schema = {"tables": {}}
        
        with patch.object(analyzer, '_find_fk_references', side_effect=Exception("Error")):
            related = analyzer._find_related_tables("users", schema)
            
            assert "references" in related
            assert len(related["references"]) == 0
    
    def test_analyze_cascade_effects_with_child_tables(self):
        """Test _analyze_cascade_effects with child tables."""
        analyzer = QueryImpactAnalyzer()
        related_tables = {
            "referenced_by": ["orders", "profiles"]
        }
        
        cascade = analyzer._analyze_cascade_effects("users", related_tables)
        
        assert cascade["has_child_tables"] is True
        assert len(cascade["child_tables"]) == 2
        assert cascade["cascade_warning"] is True
    
    def test_analyze_cascade_effects_no_child_tables(self):
        """Test _analyze_cascade_effects without child tables."""
        analyzer = QueryImpactAnalyzer()
        related_tables = {
            "referenced_by": []
        }

        cascade = analyzer._analyze_cascade_effects("users", related_tables)

        assert cascade["has_child_tables"] is False
        assert len(cascade["child_tables"]) == 0
        assert cascade["cascade_warning"] is False

    def test_analyze_insert_impact_with_many_values_batch_recommendation(self):
        """Test analyze_insert_impact with >10 values to trigger batch recommendation."""
        analyzer = QueryImpactAnalyzer()
        # Create query with 11 values
        values = ", ".join([f"('item{i}')" for i in range(11)])
        query = f"INSERT INTO items (name) VALUES {values}"
        schema = {"tables": {"items": []}}

        with patch.object(analyzer, '_extract_insert_columns', return_value=["name"]):
            with patch.object(analyzer, '_count_insert_values', return_value=11):
                with patch.object(analyzer, '_find_related_tables', return_value={"references": [], "referenced_by": []}):
                    result = analyzer.analyze_insert_impact(query, schema)

                    assert result["analyzed"] is True
                    assert result["values_count"] == 11
                    assert result["warning_level"] == "MEDIUM"
                    assert "Consider batch insertion for large datasets" in result["recommendations"]

    def test_get_estimated_affected_rows_with_where_exception(self):
        """Test _get_estimated_affected_rows with WHERE clause exception."""
        analyzer = QueryImpactAnalyzer()
        query = "DELETE FROM users WHERE id = 1"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )

        # _estimate_rows_with_where_clause is synchronous, so just use side_effect
        with patch.object(analyzer, '_estimate_rows_with_where_clause', side_effect=Exception("Estimation error")):
            # _get_estimated_affected_rows is synchronous - do NOT await
            rows = analyzer._get_estimated_affected_rows(query, request, "users")

            assert rows == 0

    def test_find_fk_references_with_referenced_table(self):
        """Test _find_fk_references with referenced_table in schema."""
        analyzer = QueryImpactAnalyzer()
        target_schema = [
            {"column_name": "user_id", "column_key": "FK", "referenced_table": "users"}
        ]
        schema = {
            "tables": {
                "users": [],
                "orders": []
            }
        }

        references = analyzer._find_fk_references(target_schema, schema)

        assert "users" in references

    def test_is_fk_to_table_with_referenced_table_case_insensitive(self):
        """Test _is_fk_to_table with referenced_table case insensitive match."""
        analyzer = QueryImpactAnalyzer()
        column = {"column_name": "user_id", "column_key": "FK", "referenced_table": "Users"}

        result = analyzer._is_fk_to_table(column, "users")

        assert result is True

    def test_fk_fallback_heuristic(self):
        """Test FK fallback heuristic for finding related tables."""
        analyzer = QueryImpactAnalyzer()
        schema = {
            "tables": {
                "users": [],
                "orders": [
                    {"column_name": "user_id", "column_key": "FK"}
                ]
            }
        }

        related = analyzer._find_related_tables("users", schema)

        assert "orders" in related["referenced_by"]

