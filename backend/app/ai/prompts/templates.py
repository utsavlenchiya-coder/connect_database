"""
Prompt Template Management

This module provides template management functionality for prompt engineering,
including template loading, formatting, and validation.
"""

from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple

import yaml
from app.core.constants import (
    ERROR_NO_SCHEMA,
    ERROR_TEMPLATE_FILE_NOT_FOUND,
)


class PromptTemplateManager:
    """
    Manager for prompt templates.
    
    Handles loading, formatting, and managing prompt templates for NLP services.
    """

    def __init__(self, config_path: str = "prompt_templates.yaml"):
        """
        Initialize prompt template manager.
        
        Args:
            config_path (str): Path to prompt templates configuration file (relative to this module's directory)
        """
        self.config_path = config_path
        self.templates = {}
        self._load_templates()

    def _load_templates(self) -> None:
        """
        Load prompt templates from configuration file.
        
        Loads templates into self.templates dictionary.
        
        Raises:
            FileNotFoundError: If template file is not found.
            yaml.YAMLError: If template file is invalid YAML.
        """
        try:
            # Get the absolute path to the config file (same directory as this module)
            config_file = Path(__file__).parent / self.config_path

            if not config_file.exists():
                raise FileNotFoundError(ERROR_TEMPLATE_FILE_NOT_FOUND.format(config_file=config_file))

            with open(config_file, 'r', encoding='utf-8') as file:
                self.templates = yaml.safe_load(file)

        except yaml.YAMLError as e:
            raise
        except Exception as e:
            raise

    def get_template(self, category: str, template_name: str) -> Optional[str]:
        """
        Get a specific prompt template.
        
        Args:
            category (str): Template category (e.g., 'sql_generation').
            template_name (str): Template name (e.g., 'system_prompt').
            
        Returns:
            Optional[str]: Template content or None if not found.
        """
        try:
            return self.templates.get(category, {}).get(template_name)
        except Exception as e:
            return None

    def format_template(
            self,
            category: str,
            template_name: str,
            **kwargs
    ) -> Optional[str]:
        """
        Format a prompt template with provided variables.
        
        Args:
            category (str): Template category.
            template_name (str): Template name.
            **kwargs: Variables to format the template with.
            
        Returns:
            Optional[str]: Formatted template or None if not found.
        """
        template = self.get_template(category, template_name)

        if not template:
            return None

        try:
            return template.format(**kwargs)
        except KeyError as e:
            return None
        except Exception as e:
            return None

    def get_sql_generation_prompt(
            self,
            question: str,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> Optional[str]:
        """
        Get formatted SQL generation prompt.
        
        Args:
            question (str): Natural language question.
            schema (Dict[str, Any]): Database schema information.
            database_type (str): Type of database. Defaults to "postgresql".
            
        Returns:
            Optional[str]: Formatted prompt.
        """
        # Format schema for prompt
        formatted_schema = self._format_schema_for_prompt(schema)
        formatted_tables = self._format_tables_for_prompt(schema)

        return self.format_template(
            'sql_generation',
            'user_prompt',
            question=question,
            schema=formatted_schema,
            tables=formatted_tables,
            database_type=database_type
        )

    def get_sql_generation_system_prompt(
            self,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> Optional[str]:
        """
        Get formatted SQL generation system prompt.
        
        Args:
            schema (Dict[str, Any]): Database schema information.
            database_type (str): Type of database. Defaults to "postgresql".
            
        Returns:
            Optional[str]: Formatted system prompt.
        """
        # Format schema for prompt
        formatted_schema = self._format_schema_for_prompt(schema)

        # Get syntax rules for the specific database type
        syntax_rules = ""
        try:
            sql_gen_templates = self.templates.get('sql_generation', {})
            syntax_rules_dict = sql_gen_templates.get('syntax_rules', {})
            syntax_rules = syntax_rules_dict.get(database_type, "")
            if not syntax_rules:
                # Fallback to postgresql if database_type not found
                syntax_rules = syntax_rules_dict.get('postgresql', "")
        except Exception as e:
            syntax_rules = ""

        return self.format_template(
            'sql_generation',
            'system_prompt',
            formatted_schema=formatted_schema,
            syntax_rules=syntax_rules,
            database_type=database_type
        )

    def get_query_explanation_prompt(
            self,
            sql_query: str,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> Optional[str]:
        """
        Get formatted query explanation prompt.
        
        Args:
            sql_query (str): SQL query to explain.
            schema (Dict[str, Any]): Database schema information.
            database_type (str): Type of database. Defaults to "postgresql".
            
        Returns:
            Optional[str]: Formatted prompt.
        """
        # Format schema for prompt
        formatted_schema = self._format_schema_for_prompt(schema)

        return self.format_template(
            'query_explanation',
            'user_prompt',
            sql_query=sql_query,
            schema=formatted_schema,
            database_type=database_type
        )

    def get_query_explanation_system_prompt(
            self,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> Optional[str]:
        """
        Get formatted query explanation system prompt.
        
        Args:
            schema (Dict[str, Any]): Database schema information.
            database_type (str): Type of database. Defaults to "postgresql".
            
        Returns:
            Optional[str]: Formatted system prompt.
        """
        # Format schema for prompt
        formatted_schema = self._format_schema_for_prompt(schema)

        return self.format_template(
            'query_explanation',
            'system_prompt',
            schema=formatted_schema,
            database_type=database_type
        )

    def get_query_validation_prompt(
            self,
            sql_query: str,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> Optional[str]:
        """
        Get formatted query validation prompt.
        
        Args:
            sql_query (str): SQL query to validate.
            schema (Dict[str, Any]): Database schema information.
            database_type (str): Type of database. Defaults to "postgresql".
            
        Returns:
            Optional[str]: Formatted prompt.
        """
        # Format schema for prompt
        formatted_schema = self._format_schema_for_prompt(schema)

        return self.format_template(
            'query_validation',
            'user_prompt',
            sql_query=sql_query,
            schema=formatted_schema,
            database_type=database_type
        )

    def get_query_validation_system_prompt(
            self,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> Optional[str]:
        """
        Get formatted query validation system prompt.
        
        Args:
            schema (Dict[str, Any]): Database schema information.
            database_type (str): Type of database. Defaults to "postgresql".
            
        Returns:
            Optional[str]: Formatted system prompt.
        """
        # Format schema for prompt
        formatted_schema = self._format_schema_for_prompt(schema)

        return self.format_template(
            'query_validation',
            'system_prompt',
            schema=formatted_schema,
            database_type=database_type
        )

    def get_schema_analysis_prompt(
            self,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> Optional[str]:
        """
        Get formatted schema analysis prompt.
        
        Args:
            schema (Dict[str, Any]): Database schema information.
            database_type (str): Type of database. Defaults to "postgresql".
            
        Returns:
            Optional[str]: Formatted prompt.
        """
        # Format schema for prompt
        formatted_schema = self._format_schema_for_prompt(schema)

        return self.format_template(
            'schema_analysis',
            'user_prompt',
            schema=formatted_schema,
            database_type=database_type
        )

    def get_schema_analysis_system_prompt(
            self,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> Optional[str]:
        """
        Get formatted schema analysis system prompt.
        
        Args:
            schema (Dict[str, Any]): Database schema information.
            database_type (str): Type of database. Defaults to "postgresql".
            
        Returns:
            Optional[str]: Formatted system prompt.
        """
        # Format schema for prompt
        formatted_schema = self._format_schema_for_prompt(schema)

        return self.format_template(
            'schema_analysis',
            'system_prompt',
            schema=formatted_schema,
            database_type=database_type
        )

    def get_few_shot_examples(self, category: str) -> List[Dict[str, str]]:
        """
        Get few-shot examples for a category.
        
        Args:
            category (str): Template category.
            
        Returns:
            List[Dict[str, str]]: List of few-shot examples.
        """
        try:
            return self.templates.get(category, {}).get('few_shot_examples', [])
        except Exception as e:
            return []

    def _format_column_info(self, column_name: str, column_info: Dict[str, Any]) -> str:
        """
        Format a single column's information.
        
        Args:
            column_name (str): Name of the column.
            column_info (Dict[str, Any]): Dictionary containing column metadata like 'data_type' and 'is_nullable'.
            
        Returns:
            str: Formatted column information string.
        """
        data_type = column_info.get('data_type', 'unknown')
        nullable = "NULL" if column_info.get('is_nullable', True) else "NOT NULL"
        return f"  - {column_name}: {data_type} ({nullable})\n"

    def _format_columns(self, table_info: Dict[str, Any]) -> str:
        """
        Format all columns for a table.
        
        Args:
            table_info (Dict[str, Any]): Dictionary containing table information with 'columns' key.
            
        Returns:
            str: Formatted string of all columns, or empty string if no columns found.
        """
        if 'columns' not in table_info:
            return ""

        result = "Columns:\n"
        for column_name, column_info in table_info['columns'].items():
            result += self._format_column_info(column_name, column_info)
        return result

    def _format_constraints(self, table_info: Dict[str, Any]) -> str:
        """
        Format all constraints for a table.
        
        Args:
            table_info (Dict[str, Any]): Dictionary containing table information with 'constraints' key.
            
        Returns:
            str: Formatted string of all constraints, or empty string if no constraints found.
        """
        if 'constraints' not in table_info:
            return ""

        result = "Constraints:\n"
        for constraint in table_info['constraints']:
            result += f"  - {constraint}\n"
        return result

    def _format_single_table(self, table_name: str, table_info: Dict[str, Any]) -> str:
        """
        Format a single table's information.
        
        Args:
            table_name (str): Name of the table.
            table_info (Dict[str, Any]): Dictionary containing table information including columns and constraints.
            
        Returns:
            str: Formatted string representation of the table with its columns and constraints.
        """
        result = f"\nTable: {table_name}\n"
        result += self._format_columns(table_info)
        result += self._format_constraints(table_info)
        return result

    def _format_schema_for_prompt(self, schema: Dict[str, Any]) -> str:
        """
        Format database schema for use in prompts.
        
        Args:
            schema (Dict[str, Any]): Database schema information.
            
        Returns:
            str: Formatted schema string.
        """
        if not schema or 'tables' not in schema:
            return ERROR_NO_SCHEMA

        formatted_schema = "Database Schema:\n"
        for table_name, table_info in schema['tables'].items():
            formatted_schema += self._format_single_table(table_name, table_info)

        return formatted_schema

    def _format_tables_for_prompt(self, schema: Dict[str, Any]) -> str:
        """
        Format table names for use in prompts.
        
        Args:
            schema (Dict[str, Any]): Database schema information.
            
        Returns:
            str: Comma-separated list of table names.
        """
        if not schema or 'tables' not in schema:
            return "No tables available"

        return ", ".join(schema['tables'].keys())

    def reload_templates(self) -> None:
        """
        Reload templates from configuration file.
        
        Reloads templates into self.templates dictionary.
        """
        self._load_templates()

    def get_available_categories(self) -> List[str]:
        """
        Get list of available template categories.
        
        Returns:
            List[str]: List of category names.
        """
        return list(self.templates.keys())

    def get_available_templates(self, category: str) -> List[str]:
        """
        Get list of available templates in a category.
        
        Args:
            category (str): Template category.
            
        Returns:
            List[str]: List of template names.
        """
        return list(self.templates.get(category, {}).keys())

    def get_intent_detection_prompt(self, question: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Get intent detection prompts.
        
        Args:
            question (str): User's natural language question.
            
        Returns:
            Tuple[Optional[str], Optional[str]]: Tuple containing (system_prompt, user_prompt).
        """
        system_prompt = self.get_template("intent_detection", "system_prompt")
        user_prompt_template = self.get_template("intent_detection", "user_prompt")

        if user_prompt_template:
            user_prompt = user_prompt_template.format(question=question)
            return (system_prompt, user_prompt)

        return (system_prompt, None)

    def get_relationship_explanation_prompt(
            self,
            question: str,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> Tuple[Optional[str], Optional[str]]:
        """
        Get relationship explanation prompts.
        
        Args:
            question (str): User's question about relationships.
            schema (Dict[str, Any]): Database schema information.
            database_type (str): Type of database. Defaults to "postgresql".
            
        Returns:
            Tuple[Optional[str], Optional[str]]: Tuple containing (system_prompt, user_prompt).
        """
        formatted_schema = self._format_schema_for_prompt(schema)

        system_prompt_template = self.get_template(
            "relationship_explanation_sql", "system_prompt"
        )
        user_prompt_template = self.get_template(
            "relationship_explanation_sql", "user_prompt"
        )

        if system_prompt_template:
            system_prompt = system_prompt_template.format(
                database_type=database_type,
                schema=formatted_schema
            )
        else:
            system_prompt = None

        if user_prompt_template:
            user_prompt = user_prompt_template.format(question=question)
        else:
            user_prompt = None

        return (system_prompt, user_prompt)

    def get_two_table_relationship_prompt(
            self,
            table1: str,
            table2: str,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> Tuple[Optional[str], Optional[str]]:
        """
        Get two-table relationship explanation prompts.
        
        Args:
            table1 (str): First table name.
            table2 (str): Second table name.
            schema (Dict[str, Any]): Database schema information.
            database_type (str): Type of database. Defaults to "postgresql".
            
        Returns:
            Tuple[Optional[str], Optional[str]]: Tuple containing (system_prompt, user_prompt).
        """
        formatted_schema = self._format_schema_for_prompt(schema)

        system_prompt_template = self.get_template(
            "relationship_between_two_tables", "system_prompt"
        )
        user_prompt_template = self.get_template(
            "relationship_between_two_tables", "user_prompt"
        )

        if system_prompt_template:
            system_prompt = system_prompt_template.format(
                database_type=database_type,
                table1=table1,
                table2=table2,
                schema=formatted_schema
            )
        else:
            system_prompt = None

        if user_prompt_template:
            user_prompt = user_prompt_template.format(
                table1=table1,
                table2=table2
            )
        else:
            user_prompt = None

        return (system_prompt, user_prompt)
