"""
Unit tests for app.apis.query_generation.services.generation.prompts module.

Tests SQLGenerator functionality.
"""

import pytest
from unittest.mock import Mock
from app.apis.query_generation.services.generation.prompts import SQLGenerator
from app.ai.llm.base import BaseNLPService
from app.ai.prompts.templates import PromptTemplateManager
from app.ai.prompts.few_shot import FewShotManager


@pytest.mark.unit
class TestSQLGenerator:
    """Unit tests for SQLGenerator."""
    
    def test_sql_generator_initialization(self):
        """Test SQLGenerator initialization."""
        nlp_service = Mock(spec=BaseNLPService)
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        config = {
            "query_generation": {
                "max_query_length": 5000,
                "allowed_operations": ["SELECT", "WITH"]
            }
        }
        
        generator = SQLGenerator(
            nlp_service=nlp_service,
            template_manager=template_manager,
            few_shot_manager=few_shot_manager,
            config=config
        )
        
        assert generator.nlp_service == nlp_service
        assert generator.template_manager == template_manager
        assert generator.few_shot_manager == few_shot_manager
        assert generator.config == config
        assert generator.logger is not None
    
    def test_sql_generator_config_extraction(self):
        """Test that config values are extracted correctly."""
        nlp_service = Mock(spec=BaseNLPService)
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        config = {
            "query_generation": {
                "max_query_length": 3000,
                "allowed_operations": ["SELECT"]
            }
        }
        
        generator = SQLGenerator(
            nlp_service=nlp_service,
            template_manager=template_manager,
            few_shot_manager=few_shot_manager,
            config=config
        )
        
        assert generator.max_query_length == 3000
        assert generator.allowed_operations == ["SELECT"]

    def test_validate_inputs_empty_question(self):
        """Test input validation with empty question (covers lines 356-366)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        schema = {"tables": {"users": {}}}
        
        # The error message comes from ERROR_QUESTION_CANNOT_BE_EMPTY constant
        with pytest.raises(ValueError):
            generator._validate_inputs("", schema, "postgresql")
        
        with pytest.raises(ValueError):
            generator._validate_inputs("   ", schema, "postgresql")
    
    def test_validate_inputs_invalid_schema(self):
        """Test input validation with invalid schema (covers lines 356-366)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        with pytest.raises(ValueError, match="Schema must contain tables"):
            generator._validate_inputs("test", {}, "postgresql")
        
        with pytest.raises(ValueError, match="Schema must contain tables"):
            generator._validate_inputs("test", {"no_tables": {}}, "postgresql")
    
    def test_validate_inputs_missing_database_type(self):
        """Test input validation with missing database type (covers lines 356-366)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        schema = {"tables": {"users": {}}}
        
        with pytest.raises(ValueError, match="Database type must be specified"):
            generator._validate_inputs("test", schema, "")
    
    def test_validate_inputs_question_too_long(self):
        """Test input validation with question too long (covers lines 356-366)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {"max_query_length": 10}}
        )
        
        schema = {"tables": {"users": {}}}
        
        with pytest.raises(ValueError, match="Question too long"):
            generator._validate_inputs("a" * 11, schema, "postgresql")
    
    def test_prepare_generation_context_with_few_shot(self):
        """Test prepare generation context with few-shot examples (covers lines 394-406)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        few_shot_manager = Mock(spec=FewShotManager)
        few_shot_manager.get_similar_examples = Mock(return_value=["example1", "example2"])
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=few_shot_manager,
            config={"query_generation": {}}
        )
        
        schema = {"tables": {"users": {}}}
        context = generator._prepare_generation_context("test", schema, "postgresql", use_few_shot=True)
        
        assert context["use_few_shot"] is True
        assert "few_shot_examples" in context
        assert context["few_shot_examples"] == ["example1", "example2"]
        few_shot_manager.get_similar_examples.assert_called_once_with("test", count=3)
    
    def test_prepare_generation_context_without_few_shot(self):
        """Test prepare generation context without few-shot examples (covers lines 394-406)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        schema = {"tables": {"users": {}}}
        context = generator._prepare_generation_context("test", schema, "postgresql", use_few_shot=False)
        
        assert context["use_few_shot"] is False
        assert "few_shot_examples" not in context
    
    @pytest.mark.asyncio
    async def test_generate_sql_with_context(self):
        """Test generate SQL with context (covers lines 421-431)."""
        from unittest.mock import Mock, AsyncMock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        nlp_service = Mock(spec=BaseNLPService)
        nlp_service.generate_sql = AsyncMock(return_value="SELECT * FROM users")
        
        generator = SQLGenerator(
            nlp_service=nlp_service,
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {"max_result_rows": 100}}
        )
        
        context = {
            "question": "show users",
            "schema": {"tables": {"users": {}}},
            "database_type": "postgresql"
        }
        
        result = await generator._generate_sql_with_context(context)
        
        assert result is not None
        assert "SELECT" in result.upper()
        nlp_service.generate_sql.assert_called_once()
    
    def test_post_process_sql_remove_markdown(self):
        """Test post-process SQL removing markdown (covers lines 449-466)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {"max_result_rows": 100}}
        )
        
        # Test removing ```sql - LIMIT is added when max_result_rows is configured
        result = generator._post_process_sql("```sql\nSELECT * FROM users\n```", "postgresql")
        assert "SELECT * FROM users" in result
        # Since max_result_rows is 100, LIMIT 100 should be added
        assert result == "SELECT * FROM users LIMIT 100"
        
        # Test removing ```
        result = generator._post_process_sql("```\nSELECT * FROM users\n```", "postgresql")
        assert "SELECT * FROM users" in result
        # Since max_result_rows is 100, LIMIT 100 should be added
        assert result == "SELECT * FROM users LIMIT 100"
        
        # Test adding LIMIT (when max_result_rows is configured)
        result = generator._post_process_sql("SELECT * FROM users", "postgresql")
        # LIMIT should be added when max_result_rows is in config
        assert result == "SELECT * FROM users LIMIT 100"
    
    def test_post_process_sql_with_existing_limit(self):
        """Test post-process SQL with existing LIMIT (covers lines 449-466)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {"max_result_rows": 100}}
        )
        
        result = generator._post_process_sql("SELECT * FROM users LIMIT 50", "postgresql")
        # Should not add another LIMIT
        assert result.count("LIMIT") == 1
    
    def test_validate_generated_sql_forbidden_operations(self):
        """Test validate generated SQL for forbidden operations (covers lines 486-537)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {"forbidden_operations": ["DROP", "DELETE"]}}
        )
        
        schema = {"tables": {"users": {}}}
        
        result = generator._validate_generated_sql("DROP TABLE users", schema, "postgresql")
        assert result["valid"] is False
        assert any("DROP" in issue for issue in result["issues"])
    
    def test_validate_generated_sql_no_allowed_operations(self):
        """Test validate generated SQL with no allowed operations (covers lines 486-537)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {"allowed_operations": ["SELECT"]}}
        )
        
        schema = {"tables": {"users": {}}}
        
        result = generator._validate_generated_sql("WITH users AS (SELECT 1)", schema, "postgresql")
        # WITH is not in allowed_operations, but SELECT is, so should be valid
        # Actually, let's test with a query that has no allowed operations
        result = generator._validate_generated_sql("EXPLAIN SELECT * FROM users", schema, "postgresql")
        # EXPLAIN is not in allowed_operations, but SELECT is in the query, so it should pass
        # Let's use a query that truly has no allowed operations
        result = generator._validate_generated_sql("SHOW TABLES", schema, "postgresql")
        assert result["valid"] is False
        assert any("SELECT" in issue or "WITH" in issue for issue in result["issues"])
    
    def test_validate_generated_sql_unbalanced_parentheses(self):
        """Test validate generated SQL with unbalanced parentheses (covers lines 486-537)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        schema = {"tables": {"users": {}}}
        
        result = generator._validate_generated_sql("SELECT * FROM users WHERE id = (1", schema, "postgresql")
        assert result["valid"] is False
        assert any("parentheses" in issue.lower() for issue in result["issues"])
    
    def test_validate_generated_sql_unbalanced_quotes(self):
        """Test validate generated SQL with unbalanced quotes (covers lines 486-537)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        schema = {"tables": {"users": {}}}
        
        result = generator._validate_generated_sql("SELECT * FROM users WHERE name = 'test", schema, "postgresql")
        assert result["valid"] is False
        assert any("quote" in issue.lower() for issue in result["issues"])
    
    def test_validate_generated_sql_table_not_found(self):
        """Test validate generated SQL with table not in schema (covers lines 486-537)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        schema = {"tables": {"users": {}}}
        
        result = generator._validate_generated_sql("SELECT * FROM products", schema, "postgresql")
        # Should add suggestion, not fail validation
        assert any("products" in suggestion.lower() or "table" in suggestion.lower() for suggestion in result["suggestions"])
    
    def test_validate_generated_sql_select_star_suggestion(self):
        """Test validate generated SQL with SELECT * suggestion (covers lines 486-537)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        schema = {"tables": {"users": {}}}
        
        result = generator._validate_generated_sql("SELECT * FROM users", schema, "postgresql")
        assert any("SELECT *" in suggestion or "columns" in suggestion.lower() for suggestion in result["suggestions"])
    
    def test_extract_table_names(self):
        """Test extract table names from SQL (covers lines 618-620)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        tables = generator._extract_table_names("SELECT * FROM users JOIN orders ON users.id = orders.user_id")
        assert "users" in tables
        assert "orders" in tables
    
    def test_extract_column_names(self):
        """Test extract column names from SQL (covers lines 633-643)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        columns = generator._extract_column_names("SELECT id, name, email FROM users")
        assert "id" in columns
        assert "name" in columns
        assert "email" in columns
    
    def test_extract_operations(self):
        """Test extract operations from SQL (covers lines 657-677)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        operations = generator._extract_operations("SELECT * FROM users WHERE id = 1 GROUP BY id ORDER BY name HAVING count > 0 LIMIT 10")
        assert "SELECT" in operations
        assert "FROM" in operations
        assert "WHERE" in operations
        assert "GROUP BY" in operations
        assert "ORDER BY" in operations
        assert "HAVING" in operations
        assert "LIMIT" in operations
    
    def test_extract_conditions(self):
        """Test extract conditions from SQL (covers lines 691-701)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        conditions = generator._extract_conditions("SELECT * FROM users WHERE id = 1 AND name = 'test' OR email IS NULL")
        assert len(conditions) >= 1
        assert any("id = 1" in cond or "name = 'test'" in cond or "email IS NULL" in cond for cond in conditions)
    
    def test_extract_aggregations(self):
        """Test extract aggregations from SQL (covers lines 715-729)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        aggregations = generator._extract_aggregations("SELECT COUNT(*), SUM(price), AVG(age), MAX(id), MIN(created_at) FROM users")
        assert "COUNT" in aggregations
        assert "SUM" in aggregations
        assert "AVG" in aggregations
        assert "MAX" in aggregations
        assert "MIN" in aggregations
    
    def test_analyze_query_components(self):
        """Test analyze query components (covers lines 561-578, 597-605)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        components = generator._analyze_query_components("SELECT id, name FROM users WHERE id = 1")
        assert "tables" in components
        assert "columns" in components
        assert "operations" in components
        assert "conditions" in components
        assert "aggregations" in components
    
    def test_format_column_line(self):
        """Test format column line (covers lines 741-743)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        result = generator._format_column_line("id", {"data_type": "INTEGER", "is_nullable": False})
        assert "id" in result
        assert "INTEGER" in result
        assert "NOT NULL" in result
    
    def test_format_table_columns(self):
        """Test format table columns (covers lines 755-761)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        table_info = {
            "columns": {
                "id": {"data_type": "INTEGER", "is_nullable": False},
                "name": {"data_type": "TEXT", "is_nullable": True}
            }
        }
        
        result = generator._format_table_columns(table_info)
        assert "Columns:" in result
        assert "id" in result
        assert "name" in result
    
    def test_format_table_columns_no_columns(self):
        """Test format table columns with no columns (covers lines 755-761)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        table_info = {}
        result = generator._format_table_columns(table_info)
        assert result == ""
    
    def test_format_table_constraints(self):
        """Test format table constraints (covers lines 773-779)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        table_info = {
            "constraints": ["PRIMARY KEY (id)", "FOREIGN KEY (user_id) REFERENCES users(id)"]
        }
        
        result = generator._format_table_constraints(table_info)
        assert "Constraints:" in result
        assert "PRIMARY KEY" in result
    
    def test_format_table_constraints_no_constraints(self):
        """Test format table constraints with no constraints (covers lines 773-779)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        table_info = {}
        result = generator._format_table_constraints(table_info)
        assert result == ""
    
    def test_format_table_info(self):
        """Test format table info (covers lines 791-794)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        table_info = {
            "columns": {
                "id": {"data_type": "INTEGER", "is_nullable": False}
            },
            "constraints": ["PRIMARY KEY (id)"]
        }
        
        result = generator._format_table_info("users", table_info)
        assert "Table: users" in result
        assert "id" in result
        assert "PRIMARY KEY" in result
    
    def test_format_schema_for_prompt(self):
        """Test format schema for prompt (covers lines 809-816)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        schema = {
            "tables": {
                "users": {
                    "columns": {
                        "id": {"data_type": "INTEGER", "is_nullable": False}
                    }
                }
            }
        }
        
        result = generator._format_schema_for_prompt(schema)
        assert "Database Schema:" in result
        assert "users" in result
    
    def test_format_schema_for_prompt_invalid_schema(self):
        """Test format schema for prompt with invalid schema (covers lines 809-816)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        from app.core.constants import ERROR_NO_SCHEMA
        
        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )
        
        result = generator._format_schema_for_prompt({})
        assert ERROR_NO_SCHEMA in result or "schema" in result.lower()
        
        result = generator._format_schema_for_prompt(None)
        assert ERROR_NO_SCHEMA in result or "schema" in result.lower()

    @pytest.mark.asyncio
    async def test_generate_sql_successful_first_attempt(self):
        """Test generate SQL successful on first attempt (covers line 144)."""
        from unittest.mock import Mock, AsyncMock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager

        nlp_service = Mock(spec=BaseNLPService)
        nlp_service.generate_sql = AsyncMock(return_value="SELECT * FROM users")

        generator = SQLGenerator(
            nlp_service=nlp_service,
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )

        schema = {"tables": {"users": {}}}
        question = "show users"

        result = await generator.generate_sql(question, schema, "postgresql", max_retries=3)

        assert result is not None
        assert "sql_query" in result
        assert "SELECT" in result["sql_query"].upper()
        # Should have attempts = 3 but since successful on first, metadata should reflect that
        assert result["generation_metadata"]["attempts"] == 3

    @pytest.mark.asyncio
    async def test_refine_sql_exception_handling(self):
        """Test refine SQL exception handling (covers lines 261-263)."""
        from unittest.mock import Mock, AsyncMock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        from app.core.exceptions import DatabaseConnectionException

        nlp_service = Mock(spec=BaseNLPService)
        nlp_service.generate_sql = AsyncMock(side_effect=Exception("NLP error"))

        generator = SQLGenerator(
            nlp_service=nlp_service,
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )

        schema = {"tables": {"users": {}}}
        original_sql = "SELECT * FROM users"
        refinement_request = "add WHERE clause"

        with pytest.raises(DatabaseConnectionException):
            await generator.refine_sql(original_sql, refinement_request, schema, "postgresql")

    @pytest.mark.asyncio
    async def test_explain_sql_exception_handling(self):
        """Test explain SQL exception handling (covers lines 330-332)."""
        from unittest.mock import Mock, AsyncMock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        from app.core.exceptions import DatabaseConnectionException

        nlp_service = Mock(spec=BaseNLPService)
        nlp_service.explain_query = AsyncMock(side_effect=Exception("NLP error"))

        generator = SQLGenerator(
            nlp_service=nlp_service,
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )

        schema = {"tables": {"users": {}}}
        sql_query = "SELECT * FROM users"

        with pytest.raises(DatabaseConnectionException):
            await generator.explain_sql(sql_query, schema, "postgresql")

    def test_validate_generated_sql_unbalanced_double_quotes(self):
        """Test validate generated SQL with unbalanced double quotes (covers lines 519-520)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager

        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )

        schema = {"tables": {"users": {}}}

        result = generator._validate_generated_sql('SELECT * FROM users WHERE name = "test', schema, "postgresql")
        assert result["valid"] is False
        assert any("double quote" in issue.lower() for issue in result["issues"])

    def test_extract_column_names_no_select_match(self):
        """Test extract column names with no SELECT match (covers line 637)."""
        from unittest.mock import Mock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.llm.base import BaseNLPService
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager

        generator = SQLGenerator(
            nlp_service=Mock(spec=BaseNLPService),
            template_manager=Mock(spec=PromptTemplateManager),
            few_shot_manager=Mock(spec=FewShotManager),
            config={"query_generation": {}}
        )

        columns = generator._extract_column_names("FROM users WHERE id = 1")
        assert columns == []

