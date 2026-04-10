"""
SQL Query Generator

This module provides SQL query generation functionality,
including query construction, optimization, and validation.
"""

import logging
import re
from datetime import datetime, timezone
from typing import Dict, Any, List

from app.ai.llm.base import BaseNLPService
from app.ai.prompts.few_shot import FewShotManager
from app.ai.prompts.templates import PromptTemplateManager
from app.core.constants import (
    ERROR_NO_SCHEMA,
    ERROR_TABLE_NOT_FOUND_IN_SCHEMA,
    ERROR_SQL_VALIDATION_FAILED,
    ERROR_FAILED_TO_GENERATE_VALID_SQL,
    ERROR_SQL_GENERATION_FAILED,
    ERROR_SQL_REFINEMENT_FAILED,
    ERROR_SQL_EXPLANATION_FAILED,
    ERROR_QUESTION_CANNOT_BE_EMPTY
)
from app.core.exceptions import DatabaseConnectionException


class SQLGenerator:
    """SQL query generator with NLP integration.
    
    Provides comprehensive SQL generation functionality using NLP services
    and prompt engineering for natural language to SQL conversion. Supports
    multiple database types, query refinement, and explanation generation.
    
    Attributes:
        nlp_service: NLP service instance for query generation.
        template_manager: Template manager for prompt templates.
        few_shot_manager: Few-shot manager for example selection.
        config: Configuration dictionary with query generation settings.
        logger: Logger instance for this class.
        query_config: Query generation configuration from config dict.
        max_query_length: Maximum allowed query length in characters.
        allowed_operations: List of allowed SQL operations.
        forbidden_operations: List of forbidden SQL operations.
        max_result_rows: Maximum number of result rows.
        timeout_seconds: Query timeout in seconds.
    """

    def __init__(
            self,
            nlp_service: BaseNLPService,
            template_manager: PromptTemplateManager,
            few_shot_manager: FewShotManager,
            config: Dict[str, Any]
    ):
        """Initialize SQL generator.
        
        Sets up the SQL generator with NLP service, template manager, and
        configuration. Extracts query generation settings from config.
        
        Args:
            nlp_service (BaseNLPService): NLP service instance for query generation.
            template_manager (PromptTemplateManager): Template manager for prompt templates.
            few_shot_manager (FewShotManager): Few-shot manager for example selection.
            config (Dict[str, Any]): Configuration dictionary containing query generation
                settings under 'query_generation' key.
        """
        self.nlp_service = nlp_service
        self.template_manager = template_manager
        self.few_shot_manager = few_shot_manager
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)

        # Query generation settings
        self.query_config = config.get('query_generation', {})
        self.max_query_length = self.query_config.get('max_query_length', 5000)
        self.allowed_operations = self.query_config.get('allowed_operations', ['SELECT', 'WITH'])
        self.forbidden_operations = self.query_config.get('forbidden_operations', [
            'DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'CREATE', 'TRUNCATE'
        ])
        self.max_result_rows = self.query_config.get('max_result_rows', 1000)
        self.timeout_seconds = self.query_config.get('timeout_seconds', 30)

    @staticmethod
    def _is_simple_insert_allowed(sql_query: str) -> bool:
        """Allow only narrow, single-statement INSERT ... VALUES queries."""
        sql_stripped = sql_query.strip()
        sql_upper = sql_stripped.upper()

        if not sql_upper.startswith("INSERT"):
            return False

        sql_without_trailing_semicolon = re.sub(r";\s*$", "", sql_stripped)

        if ";" in sql_without_trailing_semicolon:
            return False

        if not re.search(r"\bVALUES\s*\(", sql_without_trailing_semicolon, re.IGNORECASE):
            return False

        if re.search(r"\bINSERT\s+INTO\b[\s\S]*\bSELECT\b", sql_without_trailing_semicolon, re.IGNORECASE):
            return False

        return True

    async def generate_sql(
            self,
            question: str,
            schema: Dict[str, Any],
            database_type: str = "postgresql",
            use_few_shot: bool = True,
            max_retries: int = 3
    ) -> Dict[str, Any]:
        """Generate SQL query from natural language question.
        
        Generates a SQL query from a natural language question using NLP
        services. Includes validation, retry logic, and metadata tracking.
        
        Args:
            question (str): Natural language question to convert to SQL.
            schema (Dict[str, Any]): Database schema information containing tables and columns.
            database_type (str): Type of database (default: "postgresql").
            use_few_shot (bool): Whether to use few-shot examples for better accuracy
                (default: True).
            max_retries (int): Maximum number of retry attempts if validation fails
                (default: 3).
            
        Returns:
            Dictionary containing:
                - sql_query: Generated SQL query string
                - question: Original question
                - schema: Database schema used
                - database_type: Database type used
                - generation_metadata: Dictionary with:
                    - timestamp: ISO timestamp of generation
                    - attempts: Number of attempts made
                    - used_few_shot: Whether few-shot was used
                    - context_size: Size of generation context
            
        Raises:
            DatabaseConnectionException: If SQL generation fails after all
                retries or if validation consistently fails.
        """
        self.logger.info(f"Generating SQL for question: {question}")

        try:
            # Validate inputs
            self._validate_inputs(question, schema, database_type)

            # Prepare generation context
            context = self._prepare_generation_context(question, schema, database_type, use_few_shot)

            # Generate SQL with retries
            sql_query = None
            last_error = None

            for attempt in range(max_retries):
                try:
                    sql_query = await self._generate_sql_with_context(context)

                    # Validate generated SQL
                    validation_result = self._validate_generated_sql(sql_query, schema, database_type)

                    if validation_result['valid']:
                        break
                    else:
                        self.logger.warning(
                            f"Generated SQL failed validation on attempt {attempt + 1}: {validation_result['issues']}")
                        if attempt == max_retries - 1:
                            raise DatabaseConnectionException(
                                message=ERROR_SQL_VALIDATION_FAILED,
                                error_code="SQL_VALIDATION_FAILED",
                                details=validation_result
                            )

                except Exception as e:
                    last_error = e
                    self.logger.warning(f"SQL generation attempt {attempt + 1} failed: {e}")

                    if attempt == max_retries - 1:
                        raise e

            if not sql_query:
                raise DatabaseConnectionException(
                    message=ERROR_FAILED_TO_GENERATE_VALID_SQL,
                    error_code="SQL_GENERATION_FAILED",
                    details={"last_error": str(last_error)}
                )

            # Create result
            result = {
                'sql_query': sql_query,
                'question': question,
                'schema': schema,
                'database_type': database_type,
                'generation_metadata': {
                    'timestamp': datetime.now(timezone.utc).isoformat(),
                    'attempts': max_retries,
                    'used_few_shot': use_few_shot,
                    'context_size': len(str(context))
                }
            }

            self.logger.info(f"Successfully generated SQL query: {sql_query}")
            return result

        except Exception as e:
            self.logger.error(f"SQL generation failed: {e}")
            raise DatabaseConnectionException(
                message=ERROR_SQL_GENERATION_FAILED.format(error=str(e)),
                error_code="SQL_GENERATION_FAILED",
                details={"question": question, "error": str(e)}
            )

    async def refine_sql(
            self,
            original_sql: str,
            refinement_request: str,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> Dict[str, Any]:
        """Refine an existing SQL query based on feedback.
        
        Refines a SQL query based on user feedback or refinement requests
        using NLP services. Validates the refined query before returning.
        
        Args:
            original_sql (str): Original SQL query to refine.
            refinement_request (str): Natural language request describing desired
                changes to the query.
            schema (Dict[str, Any]): Database schema information containing tables and columns.
            database_type (str): Type of database (default: "postgresql").
            
        Returns:
            Dictionary containing:
                - original_sql: Original SQL query
                - refined_sql: Refined SQL query
                - refinement_request: User's refinement request
                - validation_result: Validation result for refined query
                - schema: Database schema used
                - database_type: Database type used
                - refinement_metadata: Dictionary with:
                    - timestamp: ISO timestamp of refinement
                    - success: Whether refinement was successful
            
        Raises:
            DatabaseConnectionException: If SQL refinement fails or refined
                query validation fails.
        """
        self.logger.info(f"Refining SQL query: {original_sql}")

        try:
            # Create refinement prompt
            refinement_prompt = self._create_refinement_prompt(
                original_sql, refinement_request, schema, database_type
            )

            # Generate refined SQL
            refined_sql = await self.nlp_service.generate_sql(
                refinement_prompt, schema, database_type
            )

            # Validate refined SQL
            validation_result = self._validate_generated_sql(refined_sql, schema, database_type)

            result = {
                'original_sql': original_sql,
                'refined_sql': refined_sql,
                'refinement_request': refinement_request,
                'validation_result': validation_result,
                'schema': schema,
                'database_type': database_type,
                'refinement_metadata': {
                    'timestamp': datetime.now(timezone.utc).isoformat(),
                    'success': validation_result['valid']
                }
            }

            self.logger.info(f"Successfully refined SQL query: {refined_sql}")
            return result

        except Exception as e:
            self.logger.error(f"SQL refinement failed: {e}")
            raise DatabaseConnectionException(
                message=ERROR_SQL_REFINEMENT_FAILED.format(error=str(e)),
                error_code="SQL_REFINEMENT_FAILED",
                details={"original_sql": original_sql, "error": str(e)}
            )

    async def explain_sql(
            self,
            sql_query: str,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> Dict[str, Any]:
        """Explain what a SQL query does.
        
        Generates a human-readable explanation of a SQL query using NLP
        services. Includes query component analysis.
        
        Args:
            sql_query (str): SQL query string to explain.
            schema (Dict[str, Any]): Database schema information containing tables and columns.
            database_type (str): Type of database (default: "postgresql").
            
        Returns:
            Dictionary containing:
                - sql_query: Original SQL query
                - explanation: Human-readable explanation text
                - components: Dictionary with query component analysis:
                    - tables: List of table names
                    - columns: List of column names
                    - operations: List of SQL operations
                    - conditions: List of WHERE conditions
                    - aggregations: List of aggregation functions
                - schema: Database schema used
                - database_type: Database type used
                - explanation_metadata: Dictionary with:
                    - timestamp: ISO timestamp of explanation
                    - query_length: Length of SQL query
                    - component_count: Number of components identified
            
        Raises:
            DatabaseConnectionException: If SQL explanation fails.
        """
        self.logger.info(f"Explaining SQL query: {sql_query}")

        try:
            # Generate explanation
            explanation = await self.nlp_service.explain_query(sql_query, schema, database_type)

            # Extract query components
            components = self._analyze_query_components(sql_query)

            result = {
                'sql_query': sql_query,
                'explanation': explanation,
                'components': components,
                'schema': schema,
                'database_type': database_type,
                'explanation_metadata': {
                    'timestamp': datetime.now(timezone.utc).isoformat(),
                    'query_length': len(sql_query),
                    'component_count': len(components)
                }
            }

            self.logger.info("Successfully explained SQL query")
            return result

        except Exception as e:
            self.logger.error(f"SQL explanation failed: {e}")
            raise DatabaseConnectionException(
                message=ERROR_SQL_EXPLANATION_FAILED.format(error=str(e)),
                error_code="SQL_EXPLANATION_FAILED",
                details={"sql_query": sql_query, "error": str(e)}
            )

    def _validate_inputs(self, question: str, schema: Dict[str, Any], database_type: str) -> None:
        """Validate input parameters.
        
        Validates that all required input parameters are present and valid
        before proceeding with SQL generation.
        
        Args:
            question (str): Natural language question to validate.
            schema (Dict[str, Any]): Database schema information to validate.
            database_type (str): Database type string to validate.
            
        Returns:
            None: This method validates inputs and raises exception if invalid
            
        Raises:
            ValueError: If question is empty, schema is invalid, database_type
                is missing, or question exceeds maximum length.
        """
        if not question or not question.strip():
            raise ValueError(ERROR_QUESTION_CANNOT_BE_EMPTY)

        if not schema or 'tables' not in schema:
            raise ValueError("Schema must contain tables information")

        if not database_type:
            raise ValueError("Database type must be specified")

        if len(question) > self.max_query_length:
            raise ValueError(f"Question too long (max {self.max_query_length} characters)")

    def _prepare_generation_context(
            self,
            question: str,
            schema: Dict[str, Any],
            database_type: str,
            use_few_shot: bool
    ) -> Dict[str, Any]:
        """Prepare context for SQL generation.
        
        Prepares the generation context dictionary with question, schema,
        database type, and optionally few-shot examples.
        
        Args:
            question (str): Natural language question.
            schema (Dict[str, Any]): Database schema information.
            database_type (str): Type of database.
            use_few_shot (bool): Whether to include few-shot examples in context.
            
        Returns:
            Dictionary containing:
                - question: Natural language question
                - schema: Database schema information
                - database_type: Database type
                - use_few_shot: Whether few-shot is enabled
                - few_shot_examples: List of similar examples (if enabled)
        """
        context = {
            'question': question,
            'schema': schema,
            'database_type': database_type,
            'use_few_shot': use_few_shot
        }

        if use_few_shot:
            # Select relevant few-shot examples
            similar_examples = self.few_shot_manager.get_similar_examples(question, count=3)
            context['few_shot_examples'] = similar_examples

        return context

    async def _generate_sql_with_context(self, context: Dict[str, Any]) -> str:
        """Generate SQL query using the provided context.
        
        Generates a SQL query using the NLP service with the provided
        generation context. Post-processes the generated SQL before returning.
        
        Args:
            context (Dict[str, Any]): Generation context dictionary containing question,
                schema, database_type, and optionally few_shot_examples.
            
        Returns:
            Generated SQL query string after post-processing.
        """
        question = context['question']
        schema = context['schema']
        database_type = context['database_type']

        # Generate SQL using NLP service
        sql_query = await self.nlp_service.generate_sql(question, schema, database_type)

        # Post-process the generated SQL
        sql_query = self._post_process_sql(sql_query, database_type)

        return sql_query

    def _post_process_sql(self, sql_query: str, _database_type: str) -> str:
        """Post-process generated SQL query.
        
        Cleans up the generated SQL query by removing markdown formatting
        and adding LIMIT clause if needed for SELECT queries.
        
        Args:
            sql_query (str): Generated SQL query string to process.
            _database_type (str): Type of database (unused, kept for signature
                compatibility).
            
        Returns:
            str: Post-processed SQL query string with markdown removed and
            LIMIT clause added if needed.
        """
        # Clean up the query
        sql_query = sql_query.strip()

        # Remove markdown code blocks if present
        if sql_query.startswith('```sql'):
            sql_query = sql_query[6:]
        elif sql_query.startswith('```'):
            sql_query = sql_query[3:]

        if sql_query.endswith('```'):
            sql_query = sql_query[:-3]

        sql_query = sql_query.strip()

        # Add LIMIT clause if not present and query is a SELECT
        if sql_query.upper().startswith('SELECT') and 'LIMIT' not in sql_query.upper():
            sql_query += f" LIMIT {self.max_result_rows}"

        return sql_query

    def _validate_generated_sql(self, sql_query: str, schema: Dict[str, Any], _database_type: str) -> Dict[str, Any]:
        """Validate generated SQL query.
        
        Validates the generated SQL query against schema and checks for
        forbidden operations, syntax issues, and schema compliance.
        
        Args:
            sql_query (str): SQL query string to validate.
            schema (Dict[str, Any]): Database schema information for validation.
            _database_type (str): Type of database (unused, kept for signature
                compatibility).
            
        Returns:
            Dictionary containing:
                - valid: Boolean indicating if query is valid
                - issues: List of validation issues found
                - suggestions: List of improvement suggestions
        """
        result = {
            'valid': True,
            'issues': [],
            'suggestions': []
        }

        sql_upper = sql_query.upper().strip()

        # Check for forbidden operations
        for op in self.forbidden_operations:
            if op == "INSERT" and self._is_simple_insert_allowed(sql_query):
                continue
            if op in sql_upper:
                result['valid'] = False
                result['issues'].append(f"Forbidden operation: {op}")

        # Check for allowed operations
        allowed_operations = list(self.allowed_operations)
        if self._is_simple_insert_allowed(sql_query) and "INSERT" not in allowed_operations:
            allowed_operations.append("INSERT")

        if not any(op in sql_upper for op in allowed_operations):
            result['valid'] = False
            result['issues'].append(f"Query must contain one of: {', '.join(allowed_operations)}")

        # Check for balanced parentheses
        if sql_query.count('(') != sql_query.count(')'):
            result['valid'] = False
            result['issues'].append("Unbalanced parentheses")

        # Check for balanced quotes
        single_quotes = sql_query.count("'")
        double_quotes = sql_query.count('"')

        if single_quotes % 2 != 0:
            result['valid'] = False
            result['issues'].append("Unbalanced single quotes")

        if double_quotes % 2 != 0:
            result['valid'] = False
            result['issues'].append("Unbalanced double quotes")

        # Check table names against schema
        table_names = self._extract_table_names(sql_query)
        schema_tables = set(schema.get('tables', {}).keys())

        for table_name in table_names:
            if table_name not in schema_tables:
                result['suggestions'].append(ERROR_TABLE_NOT_FOUND_IN_SCHEMA.format(table_name=table_name))

        # Add performance suggestions
        if 'SELECT *' in sql_upper:
            result['suggestions'].append("Consider specifying columns instead of using SELECT *")

        if 'LIMIT' not in sql_upper and 'SELECT' in sql_upper:
            result['suggestions'].append("Consider adding LIMIT clause to prevent large result sets")

        return result

    def _create_refinement_prompt(
            self,
            original_sql: str,
            refinement_request: str,
            schema: Dict[str, Any],
            database_type: str
    ) -> str:
        """Create a prompt for SQL refinement.
        
        Creates a formatted prompt for the NLP service to refine an existing
        SQL query based on user feedback.
        
        Args:
            original_sql (str): Original SQL query to refine.
            refinement_request (str): Natural language request describing desired
                changes.
            schema (str): Database schema information formatted for prompt.
            database_type (str): Type of database.
            
        Returns:
            str: Formatted refinement prompt string.
        """
        formatted_schema = self._format_schema_for_prompt(schema)

        prompt = f"""Please refine the following SQL query based on the refinement request:

Original SQL Query:
{original_sql}

Refinement Request:
{refinement_request}

Database Schema:
{formatted_schema}

Database Type: {database_type}

Please provide a refined SQL query that addresses the refinement request while maintaining the original intent. Only return the SQL query, no explanations."""

        return prompt

    def _analyze_query_components(self, sql_query: str) -> Dict[str, Any]:
        """Analyze SQL query components.
        
        Extracts and analyzes components from a SQL query including tables,
        columns, operations, conditions, and aggregations.
        
        Args:
            sql_query (str): SQL query string to analyze.
            
        Returns:
            Dictionary containing:
                - tables: List of table names used
                - columns: List of column names used
                - operations: List of SQL operations (SELECT, FROM, etc.)
                - conditions: List of WHERE conditions
                - aggregations: List of aggregation functions (COUNT, SUM, etc.)
        """
        components = {
            'tables': self._extract_table_names(sql_query),
            'columns': self._extract_column_names(sql_query),
            'operations': self._extract_operations(sql_query),
            'conditions': self._extract_conditions(sql_query),
            'aggregations': self._extract_aggregations(sql_query)
        }

        return components

    def _extract_table_names(self, sql_query: str) -> List[str]:
        """Extract table names from SQL query.
        
        Extracts table names from FROM and JOIN clauses in the SQL query.
        
        Args:
            sql_query (str): SQL query string to extract table names from.
            
        Returns:
            List[str]: List of unique table names found in the query.
        """
        pattern = r'(?:FROM|JOIN)\s+(\w+)'
        matches = re.findall(pattern, sql_query, re.IGNORECASE)
        return list(set(matches))

    def _extract_column_names(self, sql_query: str) -> List[str]:
        """Extract column names from SQL query.
        
        Extracts column names from the SELECT clause of the SQL query.
        
        Args:
            sql_query (str): SQL query string to extract column names from.
            
        Returns:
            List[str]: List of unique column names found in the SELECT clause.
        """
        select_pattern = r'SELECT\s+(.*?)\s+FROM'
        match = re.search(select_pattern, sql_query, re.IGNORECASE | re.DOTALL)

        if not match:
            return []

        select_clause = match.group(1)
        column_pattern = r'([a-zA-Z_]\w*)'
        matches = re.findall(column_pattern, select_clause)

        return list(set(matches))

    def _extract_operations(self, sql_query: str) -> List[str]:
        """Extract SQL operations from query.
        
        Identifies SQL operations present in the query (SELECT, FROM, WHERE,
        JOIN, GROUP BY, ORDER BY, HAVING, LIMIT).
        
        Args:
            sql_query (str): SQL query string to analyze.
            
        Returns:
            List[str]: List of SQL operation keywords found in the query.
        """
        operations = []
        sql_upper = sql_query.upper()

        if 'SELECT' in sql_upper:
            operations.append('SELECT')
        if 'FROM' in sql_upper:
            operations.append('FROM')
        if 'WHERE' in sql_upper:
            operations.append('WHERE')
        if 'JOIN' in sql_upper:
            operations.append('JOIN')
        if 'GROUP BY' in sql_upper:
            operations.append('GROUP BY')
        if 'ORDER BY' in sql_upper:
            operations.append('ORDER BY')
        if 'HAVING' in sql_upper:
            operations.append('HAVING')
        if 'LIMIT' in sql_upper:
            operations.append('LIMIT')

        return operations

    def _extract_conditions(self, sql_query: str) -> List[str]:
        """Extract WHERE conditions from SQL query.
        
        Extracts individual conditions from the WHERE clause, splitting on
        AND/OR operators.
        
        Args:
            sql_query (str): SQL query string to extract conditions from.
            
        Returns:
            List[str]: List of condition strings from the WHERE clause.
        """
        where_pattern = r'WHERE\s+(.+)(?:\s+(?:GROUP\s+BY|ORDER\s+BY|HAVING|LIMIT)|$)'
        match = re.search(where_pattern, sql_query, re.IGNORECASE | re.DOTALL)

        if not match:
            return []

        where_clause = match.group(1).strip()
        # Split by AND/OR to get individual conditions
        conditions = re.split(r'\s+(?:AND|OR)\s+', where_clause, flags=re.IGNORECASE)

        return [condition.strip() for condition in conditions if condition.strip()]

    def _extract_aggregations(self, sql_query: str) -> List[str]:
        """Extract aggregation functions from SQL query.
        
        Identifies aggregation functions (COUNT, SUM, AVG, MAX, MIN) used
        in the SQL query.
        
        Args:
            sql_query (str): SQL query string to analyze.
            
        Returns:
            List[str]: List of aggregation function names found in the query.
        """
        aggregations = []
        sql_upper = sql_query.upper()

        if 'COUNT(' in sql_upper:
            aggregations.append('COUNT')
        if 'SUM(' in sql_upper:
            aggregations.append('SUM')
        if 'AVG(' in sql_upper:
            aggregations.append('AVG')
        if 'MAX(' in sql_upper:
            aggregations.append('MAX')
        if 'MIN(' in sql_upper:
            aggregations.append('MIN')

        return aggregations

    def _format_column_line(self, column_name: str, column_info: Dict[str, Any]) -> str:
        """Format a single column line for schema display.
        
        Args:
            column_name (str): Name of the column.
            column_info (Dict[str, Any]): Dictionary containing column metadata.
            
        Returns:
            str: Formatted column line string with data type and nullable info.
        """
        data_type = column_info.get('data_type', 'unknown')
        nullable = "NULL" if column_info.get('is_nullable', True) else "NOT NULL"
        return f"  - {column_name}: {data_type} ({nullable})\n"

    def _format_table_columns(self, table_info: Dict[str, Any]) -> str:
        """Format columns section for a table.
        
        Args:
            table_info (Dict[str, Any]): Dictionary containing table information with 'columns' key.
            
        Returns:
            str: Formatted string containing all columns for the table, or empty
            string if no columns found.
        """
        if 'columns' not in table_info:
            return ""

        result = "Columns:\n"
        for column_name, column_info in table_info['columns'].items():
            result += self._format_column_line(column_name, column_info)
        return result

    def _format_table_constraints(self, table_info: Dict[str, Any]) -> str:
        """Format constraints section for a table.
        
        Args:
            table_info (Dict[str, Any]): Dictionary containing table information with 'constraints' key.
            
        Returns:
            str: Formatted string containing all constraints for the table, or empty
            string if no constraints found.
        """
        if 'constraints' not in table_info:
            return ""

        result = "Constraints:\n"
        for constraint in table_info['constraints']:
            result += f"  - {constraint}\n"
        return result

    def _format_table_info(self, table_name: str, table_info: Dict[str, Any]) -> str:
        """Format complete information for a single table.
        
        Args:
            table_name (str): Name of the table.
            table_info (Dict[str, Any]): Dictionary containing table information.
            
        Returns:
            str: Formatted string containing table name, columns, and constraints.
        """
        result = f"\nTable: {table_name}\n"
        result += self._format_table_columns(table_info)
        result += self._format_table_constraints(table_info)
        return result

    def _format_schema_for_prompt(self, schema: Dict[str, Any]) -> str:
        """Format database schema for use in prompts.
        
        Formats the database schema into a human-readable string suitable
        for inclusion in NLP prompts.
        
        Args:
            schema (Dict[str, Any]): Database schema information dictionary containing 'tables' key.
            
        Returns:
            str: Formatted schema string with table names, columns, and constraints,
            or error message if schema is invalid.
        """
        if not schema or 'tables' not in schema:
            return ERROR_NO_SCHEMA

        formatted_schema = "Database Schema:\n"
        for table_name, table_info in schema['tables'].items():
            formatted_schema += self._format_table_info(table_name, table_info)

        return formatted_schema
