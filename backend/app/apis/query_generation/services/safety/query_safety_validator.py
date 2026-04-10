"""
Query Validator

This module provides SQL query validation functionality,
including syntax validation, security checks, and performance analysis.
"""

import logging
import re
from datetime import datetime, timezone
from typing import Dict, Any, List

from app.ai.llm.base import BaseNLPService
from app.core.constants import (
    ERROR_NO_SCHEMA,
    ERROR_TABLE_NOT_FOUND_IN_SCHEMA,
    ERROR_QUERY_VALIDATION_FAILED
)
from app.core.exceptions import DatabaseConnectionException


class QueryValidator:
    """SQL query validator.
    
    Provides comprehensive query validation including syntax validation,
    security checks, performance analysis, and schema compliance. Uses
    both rule-based and NLP-based validation for thorough checking.
    
    Attributes:
        nlp_service: NLP service instance for advanced validation.
        config: Configuration dictionary with validation settings.
        logger: Logger instance for this class.
        query_config: Query generation configuration from config dict.
        allowed_operations: List of allowed SQL operations.
        forbidden_operations: List of forbidden SQL operations.
        max_result_rows: Maximum number of result rows allowed.
        timeout_seconds: Query timeout in seconds.
    """

    def __init__(self, nlp_service: BaseNLPService, config: Dict[str, Any]):
        """Initialize query validator.
        
        Sets up the query validator with NLP service and configuration.
        Extracts validation settings from config dictionary.
        
        Args:
            nlp_service (BaseNLPService): NLP service instance for advanced validation.
            config (Dict[str, Any]): Configuration dictionary containing query generation
                settings under 'query_generation' key.
        """
        self.nlp_service = nlp_service
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)

        # Validation settings
        self.query_config = config.get('query_generation', {})
        self.allowed_operations = self.query_config.get(
            'allowed_operations',
            ['SELECT', 'WITH', 'CREATE', 'DROP']
        )
        self.forbidden_operations = self.query_config.get('forbidden_operations', [
            'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'TRUNCATE'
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

    async def validate_query(
            self,
            sql_query: str,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> Dict[str, Any]:
        """Validate SQL query comprehensively.
        
        Performs comprehensive validation including syntax, security, schema
        compliance, performance, and NLP-based validation. Combines all
        validation results into a single response.
        
        Args:
            sql_query (str): SQL query string to validate.
            schema (Dict[str, Any]): Database schema information for schema compliance checks.
            database_type (str): Type of database (default: "postgresql").
            
        Returns:
            Dictionary containing:
                - valid: Boolean indicating if query is valid overall
                - syntax: Syntax validation result
                - security: Security validation result
                - schema: Schema compliance validation result
                - performance: Performance validation result
                - nlp: NLP-based validation result
                - overall_score: Overall validation score (0.0-1.0)
                - validation_metadata: Dictionary with timestamp and metadata
            
        Raises:
            DatabaseConnectionException: If validation fails with error code
                "VALIDATION_ERROR".
        """
        self.logger.info(f"Validating SQL query: {sql_query[:100]}...")

        try:
            # Basic syntax validation
            syntax_result = self._validate_syntax(sql_query, database_type)

            # Security validation
            security_result = self._validate_security(sql_query)

            # Schema compliance validation
            schema_result = self._validate_schema_compliance(sql_query, schema)

            # Performance validation
            performance_result = self._validate_performance(sql_query)

            # NLP-based validation
            nlp_result = await self._validate_with_nlp(sql_query, schema, database_type)

            # Combine all validation results
            validation_result = {
                'valid': all([
                    syntax_result['valid'],
                    security_result['valid'],
                    schema_result['valid'],
                    performance_result['valid'],
                    nlp_result['valid']
                ]),
                'syntax': syntax_result,
                'security': security_result,
                'schema': schema_result,
                'performance': performance_result,
                'nlp': nlp_result,
                'overall_score': self._calculate_overall_score([
                    syntax_result, security_result, schema_result,
                    performance_result, nlp_result
                ]),
                'validation_metadata': {
                    'timestamp': datetime.now(timezone.utc).isoformat(),
                    'query_length': len(sql_query),
                    'database_type': database_type
                }
            }

            self.logger.info(f"Query validation completed. Valid: {validation_result['valid']}")
            return validation_result

        except Exception as e:
            self.logger.error(f"Query validation failed: {e}")
            raise DatabaseConnectionException(
                message=ERROR_QUERY_VALIDATION_FAILED.format(error=str(e)),
                error_code="VALIDATION_ERROR"
            )

    def _validate_syntax(self, sql_query: str, _database_type: str) -> Dict[str, Any]:
        """Validate SQL syntax.
        
        Validates basic SQL syntax including structure, balanced parentheses,
        balanced quotes, and operation checks.
        
        Args:
            sql_query (str): SQL query string to validate.
            _database_type (str): Type of database (unused, kept for signature
                compatibility).
            
        Returns:
            Dictionary containing:
                - valid: Boolean indicating if syntax is valid
                - issues: List of syntax issues found
                - suggestions: List of improvement suggestions
                - score: Syntax validation score (0.0-1.0)
        """
        result = {
            'valid': True,
            'issues': [],
            'suggestions': [],
            'score': 1.0
        }

        sql_upper = sql_query.upper().strip()

        # Check for basic SQL structure
        if not sql_upper:
            result['valid'] = False
            result['issues'].append("Empty query")
            result['score'] = 0.0
            return result

        # Check for forbidden operations
        for op in self.forbidden_operations:
            if op == "INSERT" and self._is_simple_insert_allowed(sql_query):
                continue
            if op in sql_upper:
                result['valid'] = False
                result['issues'].append(f"Forbidden operation: {op}")
                result['score'] = 0.0

        # Check for allowed operations
        allowed_operations = list(self.allowed_operations)
        if self._is_simple_insert_allowed(sql_query) and "INSERT" not in allowed_operations:
            allowed_operations.append("INSERT")

        if not any(op in sql_upper for op in allowed_operations):
            result['valid'] = False
            result['issues'].append(f"Query must contain one of: {', '.join(allowed_operations)}")
            result['score'] = 0.0

        # Check for balanced parentheses
        if sql_query.count('(') != sql_query.count(')'):
            result['valid'] = False
            result['issues'].append("Unbalanced parentheses")
            result['score'] = 0.0

        # Check for balanced quotes
        single_quotes = sql_query.count("'")
        double_quotes = sql_query.count('"')

        if single_quotes % 2 != 0:
            result['valid'] = False
            result['issues'].append("Unbalanced single quotes")
            result['score'] = 0.0

        if double_quotes % 2 != 0:
            result['valid'] = False
            result['issues'].append("Unbalanced double quotes")
            result['score'] = 0.0

        # Check for basic SELECT structure
        if sql_upper.startswith('SELECT') and 'FROM' not in sql_upper:
            result['valid'] = False
            result['issues'].append("SELECT query missing FROM clause")
            result['score'] = 0.0

        # Check for common syntax issues
        if 'SELECT *' in sql_upper:
            result['suggestions'].append("Consider specifying columns instead of using SELECT *")
            result['score'] = 0.8

        if 'LIMIT' not in sql_upper and 'SELECT' in sql_upper:
            result['suggestions'].append("Consider adding LIMIT clause to prevent large result sets")
            result['score'] = 0.9

        return result

    def _validate_security(self, sql_query: str) -> Dict[str, Any]:
        """Validate SQL query for security issues.
        
        Checks for SQL injection patterns, dangerous functions, and system
        table access that could pose security risks.
        
        Args:
            sql_query (str): SQL query string to validate for security issues.
            
        Returns:
            Dictionary containing:
                - valid: Boolean indicating if query is secure
                - issues: List of security issues found
                - suggestions: List of security-related suggestions
                - score: Security validation score (0.0-1.0)
        """
        result = {
            'valid': True,
            'issues': [],
            'suggestions': [],
            'score': 1.0
        }

        sql_upper = sql_query.upper()

        # Check for SQL injection patterns
        injection_patterns = [
            r';\s*DROP\s+TABLE',
            r';\s*DELETE\s+FROM',
            r';\s*UPDATE\s+.*\s+SET',
            r';\s*INSERT\s+INTO',
            r'UNION\s+SELECT',
            r'OR\s+1\s*=\s*1',
            r'AND\s+1\s*=\s*1',
            r'--\s*$',
            r'/\*.*\*/'
        ]

        for pattern in injection_patterns:
            if re.search(pattern, sql_upper, re.IGNORECASE):
                result['valid'] = False
                result['issues'].append(f"Potential SQL injection pattern detected: {pattern}")
                result['score'] = 0.0

        # Check for dangerous functions
        dangerous_functions = [
            'LOAD_FILE', 'INTO OUTFILE', 'INTO DUMPFILE',
            'EXEC', 'EXECUTE', 'SP_EXECUTESQL'
        ]

        for func in dangerous_functions:
            if func in sql_upper:
                result['valid'] = False
                result['issues'].append(f"Dangerous function detected: {func}")
                result['score'] = 0.0

        # Check for system table access
        system_tables = [
            'INFORMATION_SCHEMA', 'SYS', 'MYSQL', 'PG_',
            'SYSTEM', 'MASTER', 'MSDB'
        ]

        for table in system_tables:
            if table in sql_upper:
                result['suggestions'].append(f"Access to system table: {table}")
                result['score'] = 0.7

        return result

    def _check_tables_exist(self, table_names: set, schema_tables: set, result: Dict[str, Any]) -> None:
        """Check if all referenced tables exist in schema.
        
        Validates that all tables referenced in the query exist in the
        database schema. Updates the result dictionary with issues if
        tables are missing.
        
        Args:
            table_names (set): Set of table names referenced in the query.
            schema_tables (set): Set of table names available in the schema.
            result (Dict[str, Any]): Validation result dictionary to update with issues.
            
        Returns:
            None: Modifies result dictionary in-place
        """
        for table_name in table_names:
            if table_name not in schema_tables:
                result['valid'] = False
                result['issues'].append(ERROR_TABLE_NOT_FOUND_IN_SCHEMA.format(table_name=table_name))
                result['score'] = 0.0

    def _check_columns_in_table(self, column_names: set, table_name: str, table_schema: Dict[str, Any],
                                result: Dict[str, Any]) -> None:
        """Check if columns exist in a specific table.
        
        Validates that all columns referenced in the query exist in the
        specified table's schema. Adds suggestions to result if columns
        are missing.
        
        Args:
            column_names (set): Set of column names referenced in the query.
            table_name (str): Name of the table to check columns against.
            table_schema (Dict[str, Any]): Schema information for the table.
            result (Dict[str, Any]): Validation result dictionary to update with suggestions.
            
        Returns:
            None: Modifies result dictionary in-place
        """
        if 'columns' not in table_schema:
            return

        table_columns = set(table_schema['columns'].keys())
        for column_name in column_names:
            if column_name not in table_columns:
                result['suggestions'].append(
                    f"Column '{column_name}' not found in table '{table_name}'"
                )
                result['score'] = 0.8

    def _validate_columns_against_schema(self, sql_query: str, table_names: set, schema: Dict[str, Any],
                                         result: Dict[str, Any]) -> None:
        """Validate column names against schema for all tables.
        
        Validates that all columns referenced in the query exist in their
        respective tables' schemas.
        
        Args:
            sql_query (str): SQL query string to extract columns from.
            table_names (set): Set of table names referenced in the query.
            schema (Dict[str, Any]): Complete database schema dictionary.
            result (Dict[str, Any]): Validation result dictionary to update.
            
        Returns:
            None: Modifies result dictionary in-place
        """
        column_names = self._extract_column_names(sql_query)
        schema_tables = schema.get('tables', {})

        for table_name in table_names:
            if table_name in schema_tables:
                self._check_columns_in_table(column_names, table_name, schema_tables[table_name], result)

    def _validate_schema_compliance(self, sql_query: str, schema: Dict[str, Any]) -> Dict[str, Any]:
        """Validate SQL query against database schema.
        
        Validates that all tables and columns referenced in the query exist
        in the database schema.
        
        Args:
            sql_query (str): SQL query string to validate.
            schema (Dict[str, Any]): Database schema information containing 'tables' key.
            
        Returns:
            Dictionary containing:
                - valid: Boolean indicating if query is schema-compliant
                - issues: List of schema compliance issues found
                - suggestions: List of schema-related suggestions
                - score: Schema compliance score (0.0-1.0)
        """
        result = {
            'valid': True,
            'issues': [],
            'suggestions': [],
            'score': 1.0
        }

        if not schema or 'tables' not in schema:
            result['suggestions'].append(f"{ERROR_NO_SCHEMA} for validation")
            result['score'] = 0.8
            return result

        query_upper = sql_query.strip().upper()

        # CREATE/DROP operate on schema objects, so they should not fail
        # because a target table does not yet exist in the current schema.
        if query_upper.startswith(("CREATE", "DROP")):
            return result

        table_names = self._extract_table_names(sql_query)
        schema_tables = set(schema['tables'].keys())

        self._check_tables_exist(table_names, schema_tables, result)
        self._validate_columns_against_schema(sql_query, table_names, schema, result)

        return result

    def _validate_performance(self, sql_query: str) -> Dict[str, Any]:
        """Validate SQL query for performance issues.
        
        Analyzes the query for potential performance problems such as missing
        WHERE clauses, SELECT * without LIMIT, complex JOINs, and subqueries.
        
        Args:
            sql_query (str): SQL query string to validate for performance issues.
            
        Returns:
            Dictionary containing:
                - valid: Boolean (always True, performance issues are suggestions)
                - issues: List of performance issues found
                - suggestions: List of performance improvement suggestions
                - score: Performance score (0.0-1.0, lower indicates more issues)
        """
        result = {
            'valid': True,
            'issues': [],
            'suggestions': [],
            'score': 1.0
        }

        sql_upper = sql_query.upper()

        # Check for SELECT * without LIMIT
        if 'SELECT *' in sql_upper and 'LIMIT' not in sql_upper:
            result['suggestions'].append("SELECT * without LIMIT may return large result sets")
            result['score'] = 0.6

        # Check for missing WHERE clause on large tables
        if 'SELECT' in sql_upper and 'WHERE' not in sql_upper and 'LIMIT' not in sql_upper:
            result['suggestions'].append("Consider adding WHERE clause or LIMIT for better performance")
            result['score'] = 0.7

        # Check for complex JOINs without proper indexing hints
        join_count = sql_upper.count('JOIN')
        if join_count > 3:
            result['suggestions'].append(f"Query has {join_count} JOINs, consider query optimization")
            result['score'] = 0.8

        # Check for subqueries that might be inefficient
        if 'SELECT' in sql_upper and sql_upper.count('SELECT') > 2:
            result['suggestions'].append("Multiple SELECT statements detected, consider using JOINs")
            result['score'] = 0.8

        # Check for ORDER BY without LIMIT
        if 'ORDER BY' in sql_upper and 'LIMIT' not in sql_upper:
            result['suggestions'].append("ORDER BY without LIMIT may be expensive")
            result['score'] = 0.7

        return result

    async def _validate_with_nlp(
            self,
            sql_query: str,
            schema: Dict[str, Any],
            database_type: str
    ) -> Dict[str, Any]:
        """Validate SQL query using NLP service.
        
        Uses the NLP service to perform advanced validation that may catch
        semantic issues or logical problems not detected by rule-based checks.
        
        Args:
            sql_query (str): SQL query string to validate.
            schema (Dict[str, Any]): Database schema information for context.
            database_type (str): Type of database.
            
        Returns:
            Dictionary containing:
                - valid: Boolean indicating if NLP validation passed
                - issues: List of issues found by NLP
                - suggestions: List of suggestions from NLP
                - confidence: Confidence score from NLP (0.0-1.0)
                - score: Validation score (same as confidence)
        """
        try:
            nlp_result = await self.nlp_service.validate_query(sql_query, schema, database_type)

            return {
                'valid': nlp_result.get('valid', True),
                'issues': nlp_result.get('issues', []),
                'suggestions': nlp_result.get('suggestions', []),
                'confidence': nlp_result.get('confidence', 1.0),
                'score': nlp_result.get('confidence', 1.0)
            }

        except Exception as e:
            self.logger.warning(f"NLP validation failed: {e}")
            return {
                'valid': True,  # Don't fail validation if NLP is unavailable
                'issues': [],
                'suggestions': [f"NLP validation unavailable: {str(e)}"],
                'confidence': 0.5,
                'score': 0.5
            }

    def _calculate_overall_score(self, validation_results: List[Dict[str, Any]]) -> float:
        """Calculate overall validation score.
        
        Calculates the average score across all validation categories to
        produce an overall validation score.
        
        Args:
            validation_results (List[Dict[str, Any]]): List of validation result dictionaries,
                each containing a 'score' key.
            
        Returns:
            float: Average score across all validation categories (0.0 to 1.0),
            or 0.0 if no results provided.
        """
        if not validation_results:
            return 0.0

        scores = [result.get('score', 0.0) for result in validation_results]
        return sum(scores) / len(scores)

    def _extract_table_names(self, sql_query: str) -> List[str]:
        """Extract table names from SQL query.
        
        Extracts table names from FROM and JOIN clauses in the SQL query.
        
        Args:
            sql_query (str): SQL query string to extract table names from.
            
        Returns:
            List[str]: List of unique table names found in FROM and JOIN clauses.
        """
        # Simple regex to find table names after FROM and JOIN
        pattern = r'(?:FROM|JOIN)\s+(\w+)'
        matches = re.findall(pattern, sql_query, re.IGNORECASE)

        return list(set(matches))  # Remove duplicates

    def _extract_column_names(self, sql_query: str) -> List[str]:
        """Extract column names from SQL query.
        
        Extracts column names from the SELECT clause of the SQL query.
        
        Args:
            sql_query (str): SQL query string to extract column names from.
            
        Returns:
            List[str]: List of unique column names found in the SELECT clause.
        """
        # Simple regex to find column names in SELECT clause
        select_pattern = r'SELECT\s+(.*?)\s+FROM'
        match = re.search(select_pattern, sql_query, re.IGNORECASE | re.DOTALL)

        if not match:
            return []

        select_clause = match.group(1)

        # Remove functions and extract column names
        column_pattern = r'([a-zA-Z_]\w*)'
        matches = re.findall(column_pattern, select_clause)

        return list(set(matches))  # Remove duplicates

    def get_validation_summary(self, validation_result: Dict[str, Any]) -> Dict[str, Any]:
        """Get a summary of validation results.
        
        Creates a summary of validation results by collecting all issues and
        suggestions from different validation categories and categorizing them.
        
        Args:
            validation_result (Dict[str, Any]): Complete validation result dictionary containing
                results from syntax, security, schema, performance, and NLP
                validation categories.
            
        Returns:
            Dictionary containing:
                - overall_valid: Boolean indicating if query is valid overall
                - overall_score: Overall validation score
                - total_issues: Total number of issues found
                - total_suggestions: Total number of suggestions
                - critical_issues: List of critical issues (forbidden/dangerous)
                - performance_suggestions: List of performance suggestions
                - security_issues: List of security issues
                - schema_issues: List of schema-related issues
        """
        all_issues = []
        all_suggestions = []

        # Collect all issues and suggestions
        for category in ['syntax', 'security', 'schema', 'performance', 'nlp']:
            if category in validation_result:
                category_result = validation_result[category]
                all_issues.extend(category_result.get('issues', []))
                all_suggestions.extend(category_result.get('suggestions', []))

        return {
            'overall_valid': validation_result.get('valid', False),
            'overall_score': validation_result.get('overall_score', 0.0),
            'total_issues': len(all_issues),
            'total_suggestions': len(all_suggestions),
            'critical_issues': [issue for issue in all_issues if
                                'forbidden' in issue.lower() or 'dangerous' in issue.lower()],
            'performance_suggestions': [suggestion for suggestion in all_suggestions if
                                        'performance' in suggestion.lower() or 'optimization' in suggestion.lower()],
            'security_issues': [issue for issue in all_issues if
                                'injection' in issue.lower() or 'dangerous' in issue.lower()],
            'schema_issues': [issue for issue in all_issues if 'table' in issue.lower() or 'column' in issue.lower()]
        }
