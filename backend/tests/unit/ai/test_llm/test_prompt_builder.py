"""
Unit tests for app.ai.llm.prompt_builder module.

Tests LLMPromptBuilder functionality.
"""

import pytest
from unittest.mock import Mock
from app.ai.llm.prompt_builder import LLMPromptBuilder
from app.ai.prompts.templates import PromptTemplateManager
from app.core.constants import ERROR_ELASTICSEARCH_PROMPT_TEMPLATE_EMPTY


@pytest.mark.unit
class TestLLMPromptBuilder:
    """Unit tests for LLMPromptBuilder."""
    
    def test_prompt_builder_initialization(self):
        """Test LLMPromptBuilder initialization."""
        template_manager = Mock(spec=PromptTemplateManager)
        builder = LLMPromptBuilder(template_manager)
        
        assert builder.template_manager == template_manager
        assert builder.schema_formatter is not None
    
    def test_build_system_prompt_for_sql(self):
        """Test building system prompt for SQL databases."""
        template_manager = Mock(spec=PromptTemplateManager)
        template_manager.format_template = Mock(return_value="System prompt")
        
        builder = LLMPromptBuilder(template_manager)
        
        schema = {
            "users": [
                {"column_name": "id", "type": "INTEGER"},
                {"column_name": "name", "type": "TEXT"}
            ]
        }
        
        prompt = builder.build_system_prompt("postgresql", schema)
        
        assert prompt is not None
        assert isinstance(prompt, str)
    
    def test_build_system_prompt_for_elasticsearch(self):
        """Test building system prompt for Elasticsearch."""
        template_manager = Mock(spec=PromptTemplateManager)
        template_manager.format_template = Mock(return_value="ES prompt")
        
        builder = LLMPromptBuilder(template_manager)
        
        schema = {"index_name": {"fields": []}}
        
        prompt = builder.build_system_prompt("elasticsearch", schema)
        
        assert prompt is not None
        template_manager.format_template.assert_called()
    
    def test_build_user_prompt(self):
        """Test building user prompt."""
        template_manager = Mock(spec=PromptTemplateManager)
        template_manager.format_template = Mock(return_value="User prompt: Show all users")
        builder = LLMPromptBuilder(template_manager)
        
        question = "Show all users"
        database_type = "postgresql"
        
        prompt = builder.build_user_prompt(question, database_type)
        
        assert prompt is not None
        assert isinstance(prompt, str)
        assert question in prompt

    def test_build_system_prompt_neo4j_with_relationships(self):
        """Test Neo4j system prompt with relationship schema splitting (covers lines 68-78)."""
        template_manager = Mock(spec=PromptTemplateManager)
        template_manager.format_template = Mock(return_value="Neo4j prompt")
        builder = LLMPromptBuilder(template_manager)

        # Mock schema formatter to return schema with relationship types
        builder.schema_formatter.format_schema = Mock(return_value="Node Schema\n=== RELATIONSHIP TYPES ===\nRel Schema")

        schema = {"nodes": [], "relationships": []}
        result = builder.build_system_prompt("neo4j", schema)

        template_manager.format_template.assert_called_with(
            "neo4j_generation", "system_prompt",
            node_schema="Node Schema",
            relationship_schema="=== RELATIONSHIP TYPES ===\nRel Schema"
        )
        assert result == "Neo4j prompt"

    def test_build_system_prompt_neo4j_no_relationships(self):
        """Test Neo4j system prompt without relationships (covers lines 74-76)."""
        template_manager = Mock(spec=PromptTemplateManager)
        template_manager.format_template = Mock(return_value="Neo4j prompt")
        builder = LLMPromptBuilder(template_manager)

        # Mock schema formatter to return schema without relationship types
        builder.schema_formatter.format_schema = Mock(return_value="Node Schema Only")

        schema = {"nodes": []}
        result = builder.build_system_prompt("neo4j", schema)

        template_manager.format_template.assert_called_with(
            "neo4j_generation", "system_prompt",
            node_schema="Node Schema Only",
            relationship_schema="=== RELATIONSHIP TYPES ===\n(No relationships available)"
        )

    def test_build_user_prompt_elasticsearch_success(self):
        """Test Elasticsearch user prompt building (covers lines 112-116)."""
        template_manager = Mock(spec=PromptTemplateManager)
        template_manager.format_template = Mock(return_value="ES user prompt")
        builder = LLMPromptBuilder(template_manager)

        result = builder.build_user_prompt("test question", "elasticsearch")
        assert result == "ES user prompt"

    def test_build_user_prompt_elasticsearch_empty_template(self):
        """Test Elasticsearch user prompt with empty template raises error (covers lines 117-119)."""
        template_manager = Mock(spec=PromptTemplateManager)
        template_manager.format_template = Mock(return_value="")
        builder = LLMPromptBuilder(template_manager)

        with pytest.raises(ValueError, match=ERROR_ELASTICSEARCH_PROMPT_TEMPLATE_EMPTY):
            builder.build_user_prompt("test question", "elasticsearch")

    def test_build_user_prompt_neo4j_success(self):
        """Test Neo4j user prompt building (covers lines 122-126)."""
        template_manager = Mock(spec=PromptTemplateManager)
        template_manager.format_template = Mock(return_value="Neo4j user prompt")
        builder = LLMPromptBuilder(template_manager)

        result = builder.build_user_prompt("test question", "neo4j")
        assert result == "Neo4j user prompt"

    def test_build_user_prompt_neo4j_fallback(self):
        """Test Neo4j user prompt fallback when template is empty (covers lines 127-130)."""
        template_manager = Mock(spec=PromptTemplateManager)
        template_manager.format_template = Mock(return_value="   ")  # Empty/whitespace
        builder = LLMPromptBuilder(template_manager)

        result = builder.build_user_prompt("test question", "neo4j")
        assert "User Question: test question" in result
        assert "Generate the Cypher query now" in result

    def test_get_database_syntax_rules_postgresql_fallback(self):
        """Test PostgreSQL fallback in syntax rules (covers line 158)."""
        template_manager = Mock(spec=PromptTemplateManager)
        template_manager.templates = {
            'sql_generation': {
                'syntax_rules': {'postgresql': 'PG rules'}
            }
        }
        builder = LLMPromptBuilder(template_manager)

        result = builder._get_database_syntax_rules("unknown_db")
        assert result == "PG rules"

    def test_get_database_syntax_rules_string_conversion(self):
        """Test string conversion fallback in syntax rules (covers line 161)."""
        template_manager = Mock(spec=PromptTemplateManager)
        template_manager.templates = {
            'sql_generation': {
                'syntax_rules': "string rules"
            }
        }
        builder = LLMPromptBuilder(template_manager)

        result = builder._get_database_syntax_rules("postgresql")
        assert result == "string rules"

    def test_get_database_syntax_rules_exception_handling(self):
        """Test exception handling in syntax rules (covers lines 163-164)."""
        template_manager = Mock(spec=PromptTemplateManager)
        template_manager.templates = None  # Causes exception
        builder = LLMPromptBuilder(template_manager)

        result = builder._get_database_syntax_rules("postgresql")
        assert result == ""

