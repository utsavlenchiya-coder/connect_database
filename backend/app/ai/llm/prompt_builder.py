"""
LLM Prompt Builder

This module provides utility classes for building prompts for LLM clients.
Extracted from individual client classes to eliminate duplication and
provide a single source of truth for prompt construction logic.
"""

from typing import Dict, Any, Optional

from app.ai.llm.formatters import SchemaFormatter
from app.ai.prompts.templates import PromptTemplateManager
from app.core.constants import (
    SCHEMA_HEADER_RELATIONSHIP_TYPES,
    ERROR_NO_RELATIONSHIPS_AVAILABLE,
    ERROR_ELASTICSEARCH_PROMPT_TEMPLATE_EMPTY
)


class LLMPromptBuilder:
    """
    Utility class for building prompts for LLM queries.
    
    This class centralizes all prompt building logic that was previously
    duplicated across OpenAI, Groq, and Gemini clients. It handles:
    - System prompt construction
    - User prompt construction
    - Database-specific prompt formatting
    """

    def __init__(self, template_manager: PromptTemplateManager):
        """
        Initialize the prompt builder.
        
        Args:
            template_manager (PromptTemplateManager): Template manager for accessing prompt templates
        """
        self.template_manager = template_manager
        self.schema_formatter = SchemaFormatter()

    def build_system_prompt(self, database_type: str, schema: Dict[str, Any], question_guidelines: Optional[str] = None) -> str:
        """
        Build comprehensive system prompt with database-specific rules.
        
        Args:
            database_type (str): Type of database (postgresql, neo4j, elasticsearch, etc.)
            schema (Dict[str, Any]): Database schema information
            question_guidelines (Optional[str]): Question analysis guidelines (for Elasticsearch)
            
        Returns:
            str: Formatted system prompt string
        """
        # Use YAML templates for Elasticsearch and Neo4j
        if database_type == "elasticsearch":
            formatted_schema = self.schema_formatter.format_schema(database_type, schema)
            # Format question guidelines if provided
            guidelines_text = question_guidelines if question_guidelines else "No question analysis provided. Generate query based on question and schema."
            # Note: question is passed separately in user_prompt, but we include it here for template compatibility
            return self.template_manager.format_template(
                "elasticsearch_generation",
                "system_prompt",
                question="",  # Will be set in user_prompt
                index_info=formatted_schema,
                question_guidelines=guidelines_text
            )

        if database_type == "neo4j":
            formatted_schema = self.schema_formatter.format_schema(database_type, schema)
            # Split the formatted schema into nodes and relationships
            if SCHEMA_HEADER_RELATIONSHIP_TYPES in formatted_schema:
                parts = formatted_schema.split(SCHEMA_HEADER_RELATIONSHIP_TYPES)
                node_schema = parts[0].strip()
                relationship_schema = SCHEMA_HEADER_RELATIONSHIP_TYPES + parts[1] if len(parts) > 1 else ""
            else:
                node_schema = formatted_schema
                relationship_schema = f"{SCHEMA_HEADER_RELATIONSHIP_TYPES}\n{ERROR_NO_RELATIONSHIPS_AVAILABLE}"

            return self.template_manager.format_template(
                "neo4j_generation",
                "system_prompt",
                node_schema=node_schema,
                relationship_schema=relationship_schema
            )

        # Format schema for SQL databases
        formatted_schema = self.schema_formatter.format_schema(database_type, schema)

        # Get database-specific syntax rules from YAML
        syntax_rules = self._get_database_syntax_rules(database_type)

        # Use YAML template for SQL databases
        return self.template_manager.format_template(
            "sql_generation",
            "system_prompt",
            formatted_schema=formatted_schema,
            syntax_rules=syntax_rules
        )

    def build_user_prompt(self, question: str, database_type: str) -> str:
        """
        Build user prompt for query generation.
        
        Args:
            question (str): Natural language question
            database_type (str): Database type (postgresql, neo4j, elasticsearch, etc.)
            
        Returns:
            str: Formatted user prompt string
        """
        # Use YAML templates for Elasticsearch and Neo4j
        if database_type == "elasticsearch":
            prompt = self.template_manager.format_template(
                "elasticsearch_generation",
                "user_prompt",
                question=question
            )
            if not prompt or not prompt.strip():
                raise ValueError(ERROR_ELASTICSEARCH_PROMPT_TEMPLATE_EMPTY)
            return prompt

        if database_type == "neo4j":
            prompt = self.template_manager.format_template(
                "neo4j_generation",
                "user_prompt",
                question=question
            )
            if not prompt or not prompt.strip():
                # Fallback to a simple prompt if template fails
                return f"User Question: {question}\n\nGenerate the Cypher query now. Output the query directly without any additional text."
            return prompt

        # SQL databases - use YAML template
        return self.template_manager.format_template(
            "sql_generation",
            "user_prompt",
            question=question
        )

    def _get_database_syntax_rules(self, database_type: str) -> str:
        """
        Get syntax rules for specific database type.
        
        Args:
            database_type (str): Database type (postgresql, mysql, etc.)
            
        Returns:
            str: Syntax rules string or empty string if not found
        """
        try:
            sql_gen_templates = self.template_manager.templates.get('sql_generation', {})
            syntax_rules_dict = sql_gen_templates.get('syntax_rules', {})

            if isinstance(syntax_rules_dict, dict):
                # Get the syntax rules for the specific database type
                syntax_rules = syntax_rules_dict.get(database_type, "")
                if not syntax_rules:
                    # Fallback to postgresql if database_type not found
                    syntax_rules = syntax_rules_dict.get('postgresql', "")
                return syntax_rules
            else:
                return str(syntax_rules_dict) if syntax_rules_dict else ""

        except Exception as e:
            return ""
