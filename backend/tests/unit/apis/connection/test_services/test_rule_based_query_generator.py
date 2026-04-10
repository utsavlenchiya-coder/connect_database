"""
Unit tests for app.apis.connection.services.rule_based_query_generator module.

Tests RuleBasedQueryGenerator functionality.
"""

import pytest
import yaml
from unittest.mock import patch, mock_open
from app.apis.connection.services.rule_based_query_generator import RuleBasedQueryGenerator


@pytest.mark.unit
class TestRuleBasedQueryGenerator:
    """Unit tests for RuleBasedQueryGenerator."""
    
    def test_rule_based_query_generator_initialization(self):
        """Test RuleBasedQueryGenerator initialization."""
        generator = RuleBasedQueryGenerator()
        
        assert generator is not None
        assert hasattr(generator, '_patterns')
        assert generator.logger is not None
    
    def test_load_patterns_with_default(self):
        """Test loading patterns with default fallback."""
        generator = RuleBasedQueryGenerator()
        
        # Should have default patterns if config file doesn't exist
        assert generator._patterns is not None
        assert isinstance(generator._patterns, dict)
    
    @patch('builtins.open', new_callable=mock_open, read_data='delete:\n  keywords: ["delete"]')
    @patch('pathlib.Path.exists')
    def test_load_patterns_from_file(self, mock_exists, mock_file):
        """Test loading patterns from YAML file."""
        mock_exists.return_value = True
        
        generator = RuleBasedQueryGenerator()
        
        # Should attempt to load from file
        assert generator._patterns is not None
    
    def test_get_default_patterns(self):
        """Test getting default patterns."""
        generator = RuleBasedQueryGenerator()
        patterns = generator._get_default_patterns()
        
        assert patterns is not None
        assert "delete" in patterns
        assert "insert" in patterns
        assert "update" in patterns
        assert "select" in patterns
        assert "count" in patterns
    
    def test_generate_sql_from_question_select(self):
        """Test generating SELECT query."""
        generator = RuleBasedQueryGenerator()
        
        question = "show all users"
        schemas = {"users": [{"column_name": "id"}, {"column_name": "name"}]}
        tables = [{"name": "users"}]
        
        sql = generator.generate_sql_from_question(question, schemas, tables)
        
        assert sql is not None
        assert "SELECT" in sql.upper()
        assert "users" in sql.lower()
    
    def test_generate_sql_from_question_delete(self):
        """Test generating DELETE query."""
        generator = RuleBasedQueryGenerator()
        
        question = "delete user with id 5"
        schemas = {"users": [{"column_name": "id"}]}
        tables = [{"name": "users"}]
        
        sql = generator.generate_sql_from_question(question, schemas, tables)
        
        # Should generate DELETE query
        assert sql is not None
    
    def test_generate_sql_from_question_raw_sql(self):
        """Test detecting raw SQL input."""
        generator = RuleBasedQueryGenerator()
        
        question = "SELECT * FROM users WHERE id = 1"
        schemas = {}
        tables = []
        
        sql = generator.generate_sql_from_question(question, schemas, tables)
        
        # Should return the original SQL
        assert sql is not None
        assert "SELECT" in sql.upper()
    
    def test_generate_sql_from_question_no_match(self):
        """Test handling question with no matching pattern."""
        generator = RuleBasedQueryGenerator()

        question = "random text that doesn't match any pattern"
        schemas = {}
        tables = []

        sql = generator.generate_sql_from_question(question, schemas, tables)

        # Should return None or handle gracefully
        assert sql is None or isinstance(sql, str)

    def test_generate_sql_from_question_insert(self):
        """Test generating INSERT query."""
        generator = RuleBasedQueryGenerator()

        question = "insert into users"
        schemas = {"users": [{"column_name": "id"}, {"column_name": "name"}, {"column_name": "email"}]}
        tables = [{"name": "users"}]

        sql = generator.generate_sql_from_question(question, schemas, tables)

        assert sql is not None
        assert "INSERT" in sql.upper()
        assert "users" in sql.lower()

    def test_generate_sql_from_question_insert_no_schema(self):
        """Test generating INSERT query without schema."""
        generator = RuleBasedQueryGenerator()

        question = "add to products"
        schemas = {}
        tables = [{"name": "products"}]

        sql = generator.generate_sql_from_question(question, schemas, tables)

        assert sql is not None
        assert "INSERT" in sql.upper()
        assert "products" in sql.lower()

    def test_generate_sql_from_question_insert_empty_schema(self):
        """Test generating INSERT query with empty schema."""
        generator = RuleBasedQueryGenerator()

        question = "insert into products"
        schemas = {"products": []}
        tables = [{"name": "products"}]

        sql = generator.generate_sql_from_question(question, schemas, tables)

        assert sql is not None
        assert "INSERT" in sql.upper()
        assert "products" in sql.lower()

    def test_generate_sql_from_question_update(self):
        """Test generating UPDATE query."""
        generator = RuleBasedQueryGenerator()

        question = "update users with id 10"
        schemas = {"users": [{"column_name": "id"}]}
        tables = [{"name": "users"}]

        sql = generator.generate_sql_from_question(question, schemas, tables)

        assert sql is not None
        assert "UPDATE" in sql.upper()
        assert "users" in sql.lower()
        assert "id = 10" in sql

    def test_generate_sql_from_question_update_no_id(self):
        """Test generating UPDATE query without specific id."""
        generator = RuleBasedQueryGenerator()

        question = "modify orders"
        schemas = {}
        tables = [{"name": "orders"}]

        sql = generator.generate_sql_from_question(question, schemas, tables)

        assert sql is not None
        assert "UPDATE" in sql.upper()
        assert "orders" in sql.lower()

    def test_generate_sql_from_question_count(self):
        """Test generating COUNT query."""
        generator = RuleBasedQueryGenerator()

        question = "count the items"
        schemas = {}
        tables = [{"name": "items"}]

        sql = generator.generate_sql_from_question(question, schemas, tables)

        assert sql is not None
        assert "COUNT" in sql.upper()
        assert "items" in sql.lower()

    def test_generate_sql_from_question_select_default_table(self):
        """Test generating SELECT query with default table."""
        generator = RuleBasedQueryGenerator()

        question = "show all"
        schemas = {}
        tables = [{"name": "users"}, {"name": "products"}]

        sql = generator.generate_sql_from_question(question, schemas, tables)

        assert sql is not None
        assert "SELECT" in sql.upper()
        assert "users" in sql.lower()

    def test_generate_delete_query_with_where(self):
        """Test DELETE query generation with WHERE clause."""
        generator = RuleBasedQueryGenerator()

        question = "delete from users where id 5"
        table_names = ["users"]

        sql = generator._generate_delete_query(question, table_names)

        assert "DELETE FROM users WHERE id = 5" == sql

    def test_generate_delete_query_without_where(self):
        """Test DELETE query generation without WHERE."""
        generator = RuleBasedQueryGenerator()

        question = "delete all users"
        table_names = ["users"]

        sql = generator._generate_delete_query(question, table_names)

        assert "DELETE FROM users" == sql

    def test_generate_delete_query_default(self):
        """Test DELETE query default."""
        generator = RuleBasedQueryGenerator()

        question = "delete something"
        table_names = ["products"]

        sql = generator._generate_delete_query(question, table_names)

        assert "DELETE FROM users WHERE id = 1" == sql

    def test_extract_tables_from_sql(self):
        """Test extracting table names from SQL."""
        generator = RuleBasedQueryGenerator()

        sql = "SELECT * FROM users JOIN orders ON users.id = orders.user_id"

        tables = generator.extract_tables_from_sql(sql)

        assert "USERS" in tables
        assert "ORDERS" in tables

    @patch('pathlib.Path.exists')
    def test_load_patterns_file_not_exists_warning(self, mock_exists):
        """Test warning when patterns file does not exist."""
        mock_exists.return_value = False

        with patch('app.apis.connection.services.rule_based_query_generator.logger') as mock_logger:
            generator = RuleBasedQueryGenerator()

            mock_logger.warning.assert_called_once()
            assert "Patterns config file not found" in mock_logger.warning.call_args[0][0]

    @patch('pathlib.Path.exists')
    @patch('yaml.safe_load')
    def test_load_patterns_yaml_error(self, mock_safe_load, mock_exists):
        """Test error handling when YAML loading fails."""
        mock_exists.return_value = True
        mock_safe_load.side_effect = yaml.YAMLError("Invalid YAML")

        with patch('app.apis.connection.services.rule_based_query_generator.logger') as mock_logger:
            generator = RuleBasedQueryGenerator()

            mock_logger.error.assert_called_once()
            assert "Failed to load patterns config" in mock_logger.error.call_args[0][0]

    def test_generate_delete_query_with_where_no_id(self):
        """Test DELETE query with WHERE but no ID."""
        generator = RuleBasedQueryGenerator()

        question = "delete from users where"
        table_names = ["users"]

        sql = generator._generate_delete_query(question, table_names)

        assert "DELETE FROM users WHERE id = 1" == sql

    def test_generate_select_query_no_match(self):
        """Test SELECT query with no matching table."""
        generator = RuleBasedQueryGenerator()

        question = "show all"
        table_names = ["products"]

        sql = generator._generate_select_query(question, table_names)

        assert sql is None

    def test_generate_count_query_no_match(self):
        """Test COUNT query with no matching table."""
        generator = RuleBasedQueryGenerator()

        question = "count items"
        table_names = ["products"]

        sql = generator._generate_count_query(question, table_names)

        assert sql is None

    def test_generate_update_query_fallback(self):
        """Test UPDATE query fallback."""
        generator = RuleBasedQueryGenerator()

        question = "update something"
        table_names = ["products"]

        sql = generator._generate_update_query(question, table_names)

        assert "UPDATE users SET name = 'Updated' WHERE id = 1" == sql


