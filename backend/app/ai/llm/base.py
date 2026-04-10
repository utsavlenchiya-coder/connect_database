"""
Base NLP Service

This module defines the base class for all NLP services,
providing common functionality and enforcing consistent interfaces.

Implements the Template Method pattern where common operations are
defined in the base class, and only API-specific methods need to be
implemented by subclasses.
"""

import logging
from abc import ABC, abstractmethod
from typing import Dict, Any

from app.ai.llm.formatters import SchemaFormatter
from app.ai.llm.prompt_builder import LLMPromptBuilder
from app.ai.prompts.templates import PromptTemplateManager
from app.apis.query_generation.utils.query_formatters import (
    clean_generated_sql,
    clean_generated_elasticsearch_query,
)


class BaseNLPService(ABC):
    """
    Base class for NLP services with template method pattern.
    
    Provides concrete implementations for common operations (generate_sql,
    explain_query, validate_query, analyze_schema) using utility classes.
    Subclasses only need to implement the _call_api() method with their
    specific API logic.
    
    This eliminates code duplication across OpenAI, Groq, and Gemini clients.
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the NLP service.
        
        Args:
            config (Dict[str, Any]): Configuration dictionary for the NLP service
        """
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
        self.model_config = config.get('models', {})

        # Initialize shared utility classes
        self.prompt_manager = PromptTemplateManager()
        self.prompt_builder = LLMPromptBuilder(self.prompt_manager)
        self.schema_formatter = SchemaFormatter()

    @abstractmethod
    async def _call_api(
            self,
            prompt: str,
            system_prompt: str = None,
            temperature: float = None,
            max_tokens: int = None
    ) -> str:
        """
        Call the specific LLM API. Must be implemented by subclasses.
        
        This is the ONLY method that needs to be implemented by each client
        (OpenAI, Groq, Gemini, etc.) with their specific API calling logic.
        
        Args:
            prompt (str): User prompt
            system_prompt (str): System prompt (optional)
            temperature (float): Temperature for generation (optional)
            max_tokens (int): Max tokens for generation (optional)
            
        Returns:
            str: Generated text response from the API
            
        Raises:
            Exception: If API call fails
        """
        pass

    async def generate_sql(
            self,
            question: str,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> str:
        """
        Generate SQL query from natural language question.
        
        Template method that orchestrates query generation using utility classes.
        Subclasses do NOT need to override this method.
        
        Args:
            question (str): Natural language question
            schema (Dict[str, Any]): Database schema information
            database_type (str): Type of database (postgresql, mysql, etc.)
            
        Returns:
            str: Generated SQL query
            
        Raises:
            Exception: If SQL generation fails
        """
        try:
            # Build prompts using shared prompt builder
            system_prompt = self.prompt_builder.build_system_prompt(database_type, schema)
            user_prompt = self.prompt_builder.build_user_prompt(question, database_type)

            self.logger.info(f"Generating {database_type} query for: {question}")

            # Call the API using subclass-specific implementation
            response = await self._call_api(
                user_prompt,
                system_prompt=system_prompt,
                temperature=0.1  # Lower temperature for more consistent SQL generation
            )

            # Clean and extract query based on database type

            if database_type == "elasticsearch":
                query = clean_generated_elasticsearch_query(response, user_question=question)
            elif database_type == "neo4j":
                # For Neo4j, we can use the existing SQL cleaner as it handles Cypher
                query = clean_generated_sql(response)
            else:
                # For SQL databases
                query = clean_generated_sql(response)

            return query

        except Exception as e:
            raise

    async def explain_query(
            self,
            sql_query: str,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> str:
        """
        Explain what a SQL query does in plain English.
        
        Template method that uses shared prompt manager.
        Subclasses do NOT need to override this method.
        
        Args:
            sql_query (str): SQL query to explain
            schema (Dict[str, Any]): Database schema information
            database_type (str): Type of database
            
        Returns:
            str: Explanation of the query
            
        Raises:
            Exception: If explanation fails
        """
        try:
            # Get explanation prompt from shared template manager
            system_prompt = self.prompt_manager.get_query_explanation_system_prompt(database_type)
            user_prompt = self.prompt_manager.get_query_explanation_prompt(sql_query, schema, database_type)

            # Call API using subclass-specific implementation
            response = await self._call_api(
                user_prompt,
                system_prompt=system_prompt,
                temperature=0.3  # Lower temperature for explanations
            )

            return response.strip()

        except Exception as e:
            raise

    async def validate_query(
            self,
            sql_query: str,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> Dict[str, Any]:
        """
        Validate a SQL query for safety and correctness.
        
        Template method that uses shared prompt manager.
        Subclasses do NOT need to override this method.
        
        Args:
            sql_query (str): SQL query to validate
            schema (Dict[str, Any]): Database schema information
            database_type (str): Type of database
            
        Returns:
            Dict[str, Any]: Validation result with status and feedback
            
        Raises:
            Exception: If validation fails
        """
        try:
            # Get validation prompt from shared template manager
            system_prompt = self.prompt_manager.get_query_validation_system_prompt(database_type)
            user_prompt = self.prompt_manager.get_query_validation_prompt(sql_query, schema, database_type)

            # Call API using subclass-specific implementation
            response = await self._call_api(
                user_prompt,
                system_prompt=system_prompt,
                temperature=0.1  # Very low temperature for validation
            )

            # Parse validation response
            is_valid = "valid" in response.lower() and "not valid" not in response.lower()

            return {
                "is_valid": is_valid,
                "feedback": response.strip(),
                "metadata": {
                    "model": getattr(self, 'model', 'unknown'),
                    "provider": self.__class__.__name__.replace('Client', '').lower()
                }
            }

        except Exception as e:
            raise

    async def analyze_schema(
            self,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> Dict[str, Any]:
        """
        Analyze database schema and provide insights.
        
        Template method that uses shared prompt manager.
        Subclasses do NOT need to override this method.
        
        Args:
            schema (Dict[str, Any]): Database schema information
            database_type (str): Type of database
            
        Returns:
            Dict[str, Any]: Schema analysis results
            
        Raises:
            Exception: If analysis fails
        """
        try:
            # Get schema analysis prompt from shared template manager
            system_prompt = self.prompt_manager.get_schema_analysis_system_prompt(database_type)
            user_prompt = self.prompt_manager.get_schema_analysis_prompt(schema, database_type)

            # Call API using subclass-specific implementation
            response = await self._call_api(
                user_prompt,
                system_prompt=system_prompt,
                temperature=0.3
            )

            return {
                "analysis": response.strip(),
                "metadata": {
                    "model": getattr(self, 'model', 'unknown'),
                    "provider": self.__class__.__name__.replace('Client', '').lower()
                }
            }

        except Exception as e:
            raise
