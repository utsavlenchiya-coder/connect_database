"""
SQLite Query Service

Handles SQLite-specific query generation and execution operations.
"""

import logging
import re
import sqlite3
import time
from datetime import datetime, timezone
from typing import Dict, Any, List, Tuple, Optional

from app.apis.connection import utils as conn_utils
from app.apis.connection.drivers.sqlite import SQLiteService
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.apis.query_executor import utils as qe_utils
from app.apis.query_executor.services.query_service import query_executor
from app.apis.query_generation.services.safety.insert_validator import generate_insert_warning
from app.apis.query_generation.services.generation.providers import get_nlp_client
from app.apis.query_generation.utils.messages import get_execution_error_message
from app.core.constants import (
    ERROR_NO_FILE_PROVIDED,
    ALLOWED_SQLITE_EXTENSIONS,
    SUCCESS_QUERY_GENERATED_BLOCKED,
    UNKNOWN_TABLE,
    ERROR_INTERNAL_SERVER_ERROR,
    ERROR_FAILED_TO_FETCH_SQLITE_DATABASE_SCHEMA,
    ERROR_INVALID_SQLITE_FILE_DETAILED,
    ERROR_FAILED_TO_GENERATE_SQL_REPHRASE,
    ERROR_LLM_API_KEY_NOT_CONFIGURED_ENV,
    ERROR_SQLITE_QUERY_EXECUTION,
    ERROR_ANALYZING_SQLITE_DDL_QUERY,
    ERROR_EXTRACTING_UPDATED_COLUMNS,
    ERROR_FAILED_TO_GENERATE_INSERT_WARNING,
    ERROR_FILE_VALIDATION_FAILED,
    WARNING_NO_TABLES_FOUND_SQLITE,
    ERROR_SQLITE_SCHEMA_FETCHING_FAILED,
    WARNING_EMPTY_SQL_QUERY_GENERATED_SQLITE,
    ERROR_SQLITE_SQL_GENERATION_FAILED,
    ERROR_SQLITE_QUERY_EXECUTION_FAILED,
    ERROR_CRITICAL_ERROR_SQLITE_GENERATE_EXECUTE,
    WARNING_DELETE_OPERATION_BLOCKED_SAFETY,
    WARNING_DELETE_OPERATION_ON_TABLE_BLOCKED,
    WARNING_UPDATE_OPERATION_BLOCKED_SAFETY,
    WARNING_UPDATE_OPERATION_ON_TABLE_BLOCKED,
    WARNING_DDL_OPERATION_BLOCKED_SAFETY,
    WARNING_OPERATION_ON_TABLE_BLOCKED,
    WARNING_UPDATE_WITHOUT_WHERE_AFFECTS_ALL_ROWS,
    WARNING_UPDATE_OPERATION_DATA_WILL_BE_MODIFIED,
    WARNING_DDL_OPERATION_DETECTED,
    WARNING_ANALYSIS_FAILED_PROCEED_CAUTION,
    WARNING_CRITICAL_WARNINGS_HEADER,
    WARNING_LEVEL_LABEL,
    LABEL_ESTIMATED_ROWS_AFFECTED,
    LABEL_HAS_WHERE_CLAUSE
)
from app.core.schemas import DetailedResponse
from fastapi import HTTPException, UploadFile, status

logger = logging.getLogger(__name__)


class SQLiteQueryService:
    """
    Service for handling SQLite-specific query operations.
    
    Provides comprehensive functionality for SQLite database operations including
    query generation, execution, schema fetching, and safety analysis for various
    query types (SELECT, INSERT, UPDATE, DELETE, DDL).
    """

    def __init__(self):
        """
        Initialize SQLite query service.
        
        Sets up the logger and SQLite service instance for handling database
        operations.
        """
        self.logger = logger
        self.sqlite_service = SQLiteService()

    async def validate_and_setup_sqlite_file(self, file: UploadFile) -> Tuple[str, str]:
        """
        Validate and setup SQLite file for processing.
        
        Args:
            file (UploadFile): The uploaded SQLite file to validate and process.
            
        Returns:
            Tuple[str, str]: A tuple containing:
                - temp_file_path (str): Path to the temporary file created
                - original_filename (str): Original filename of the uploaded file
                
        Raises:
            HTTPException: If no file is provided or file validation fails
        """
        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ERROR_NO_FILE_PROVIDED
            )

        # Validate file extension
        file_extension = conn_utils.validate_sqlite_file(file)

        # Create temporary file
        content = await file.read()
        temp_file_path = await conn_utils.create_temp_sqlite_file(content, file_extension)

        return temp_file_path, file.filename

    def fetch_sqlite_schema(self, conn_request: DatabaseConnectionRequest) -> Dict[str, Any]:
        """
        Fetch schema for SQLite database.
        
        Retrieves the complete schema information from a SQLite database file,
        including all tables and their column definitions. This method is
        synchronous but can be optimized with async/parallel fetching in the
        future. For now, SQLite is typically fast enough since it's local file access.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request
                containing the path to the SQLite database file.
            
        Returns:
            Dict[str, Any]: Schema dictionary with 'tables' key containing table schemas.
                Each table schema includes column definitions with data types,
                nullability, and other metadata.
        """
        try:
            tables = self.sqlite_service.get_tables(conn_request)
            all_schemas = {}

            # Sequential fetching for SQLite (usually fast, but can be parallelized if needed)
            for table in tables:
                table_name = table.get('name', table) if isinstance(table, dict) else table
                try:
                    table_schema = self.sqlite_service.get_table_schema(conn_request, table_name)
                    all_schemas[table_name] = table_schema
                except Exception as e:
                    self.logger.warning(f"Failed to fetch schema for table {table_name}: {str(e)}")

            return {"tables": all_schemas}
        except Exception as e:
            self.logger.error(f"Failed to fetch SQLite schema: {str(e)}")
            return {"tables": {}}

    async def generate_sqlite_query_with_explanation(
            self,
            question: str,
            schema: Dict[str, Any],
            database_type: str,
            nlp_client: Any
    ) -> Tuple[str, str]:
        """
        Generate SQL query and explanation for SQLite.
        
        Uses AI/NLP services to convert a natural language question into a SQL
        query optimized for SQLite databases. Also generates a human-readable
        explanation of what the query does.
        
        Args:
            question (str): Natural language question describing the desired query.
            schema (Dict[str, Any]): Database schema dictionary containing table
                and column information needed for query generation.
            database_type (str): Type of database (should be "sqlite").
            nlp_client (Any): NLP client instance used for query generation.
            
        Returns:
            Tuple[str, str]: A tuple containing:
                - generated_query (str): The generated SQL query string
                - explanation (str): Human-readable explanation of what the query does
                
        Raises:
            Exception: If query generation fails
        """
        try:
            # Generate SQL using AI
            generated_query = await nlp_client.generate_sql(
                question=question,
                schema=schema,
                database_type=database_type
            )

            # Generate explanation
            try:
                explanation = await nlp_client.explain_query(
                    sql_query=generated_query,
                    schema=schema,
                    database_type=database_type
                )
            except Exception as e:
                self.logger.warning(f"Failed to generate explanation: {str(e)}")
                explanation = f"Generated SQL query for: {question}"

            return generated_query, explanation
        except Exception as e:
            self.logger.error(f"Failed to generate SQLite query: {str(e)}")
            raise

    def execute_sqlite_select_query(
            self,
            temp_file_path: str,
            sql_query: str,
            limit: int = 100
    ) -> Dict[str, Any]:
        """Execute SELECT query on SQLite database.
        
        Args:
            temp_file_path (str): Path to temporary SQLite database file
            sql_query (str): SQL SELECT query to execute
            limit (int): Maximum number of rows to return (default: 100)
            
        Returns:
            Dict[str, Any]: Dictionary containing:
                - rows: List of result rows as dictionaries
                - columns: List of column names
                - total_count: Total number of rows (without limit)
                - execution_time_ms: Query execution time in milliseconds
                
        Raises:
            Exception: If query execution fails
        """
        start_time = time.time()

        try:
            conn = sqlite3.connect(temp_file_path)
            cursor = conn.cursor()

            # Add LIMIT to SELECT queries if not present
            query_to_execute = sql_query
            if 'LIMIT' not in sql_query.upper():
                query_to_execute = f"{sql_query.rstrip(';')} LIMIT {limit}"

            cursor.execute(query_to_execute)
            rows = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description] if cursor.description else []

            # Convert tuples to dictionaries
            formatted_rows = []
            for row in rows:
                row_dict = {}
                for i, value in enumerate(row):
                    row_dict[columns[i]] = value
                formatted_rows.append(row_dict)

            # Get total count without limit
            count_query = f"SELECT COUNT(*) FROM ({sql_query.rstrip(';')})"
            cursor.execute(count_query)
            total_count = cursor.fetchone()[0]

            execution_time_ms = int((time.time() - start_time) * 1000)

            conn.close()

            return {
                "rows": formatted_rows,
                "columns": columns,
                "total_count": total_count,
                "execution_time_ms": execution_time_ms
            }
        except Exception as e:
            self.logger.error(ERROR_SQLITE_QUERY_EXECUTION.format(error=str(e)))
            raise

    def execute_sqlite_insert_query(
            self,
            temp_file_path: str,
            sql_query: str
    ) -> Dict[str, Any]:
        """Execute an INSERT query on a SQLite database file."""
        start_time = time.time()
        conn = sqlite3.connect(temp_file_path)
        try:
            cursor = conn.cursor()
            cursor.execute(sql_query)
            conn.commit()

            return {
                "rows_inserted": cursor.rowcount if cursor.rowcount != -1 else 0,
                "execution_time_ms": int((time.time() - start_time) * 1000)
            }
        except Exception as e:
            self.logger.error(ERROR_SQLITE_QUERY_EXECUTION.format(error=str(e)))
            raise
        finally:
            conn.close()

    def build_sqlite_delete_response_data(
            self,
            generated_query: str,
            explanation: str,
            impact_analysis: Dict[str, Any],
            provider: str,
            processing_time_ms: int
    ) -> Dict[str, Any]:
        """
        Build response data for SQLite DELETE queries.
        
        Constructs a standardized response dictionary for DELETE queries that
        includes the generated query, explanation, comprehensive impact analysis,
        and safety warnings. DELETE queries are always blocked from execution
        to prevent accidental data loss.
        
        Args:
            generated_query (str): Generated DELETE query.
            explanation (str): Human-readable explanation of the DELETE operation.
            impact_analysis (Dict[str, Any]): Impact analysis dictionary containing:
                - target_table (str): Table name
                - estimated_rows_affected (int): Number of rows
                - warning_level (str): Warning level
                - has_where_clause (bool): Whether WHERE clause exists
                - related_tables (Dict[str, Any]): Related tables information
            provider (str): NLP provider used to generate the query.
            processing_time_ms (int): Processing time in milliseconds.
            
        Returns:
            Dict[str, Any]: Response data dictionary with query, warnings, and impact analysis.
                Includes generated_query, explanation, safety_warning, execution_blocked,
                warning_message, and impact_analysis.
        """
        # Generate warning message from impact analysis
        warning_message = self._generate_delete_warning_message(impact_analysis)

        return {
            "generated_query": generated_query,
            "explanation": explanation,
            "rows": [],
            "columns": [],
            "row_count": 0,
            "safety_warning": True,
            "execution_blocked": True,
            "warning_message": warning_message,
            "impact_analysis": impact_analysis,
            "provider": provider,
            "processing_time_ms": processing_time_ms,
            "database_type": "sqlite"
        }

    def _generate_delete_warning_message(self, impact_analysis: Dict[str, Any]) -> str:
        """
        Generate a warning message from impact analysis data.
        
        Creates a formatted warning message from DELETE query impact analysis
        data, including information about the target table, estimated rows
        affected, warning level, WHERE clause presence, and related tables.
        
        Args:
            impact_analysis (Dict[str, Any]): Impact analysis dictionary containing:
                - target_table (str): Table name
                - estimated_rows_affected (int): Number of rows
                - warning_level (str): Warning level
                - has_where_clause (bool): Whether WHERE clause exists
                - related_tables (Dict[str, Any]): Related tables information
                
        Returns:
            str: Formatted warning message string with all relevant safety information
        """
        if not impact_analysis:
            return WARNING_DELETE_OPERATION_BLOCKED_SAFETY

        target_table = impact_analysis.get("target_table", UNKNOWN_TABLE)
        estimated_rows = impact_analysis.get("estimated_rows_affected", 0)
        warning_level = impact_analysis.get("warning_level", "UNKNOWN")
        has_where = impact_analysis.get("has_where_clause", False)

        warning_parts = [
            WARNING_DELETE_OPERATION_ON_TABLE_BLOCKED.format(target_table=target_table),
            f"{LABEL_ESTIMATED_ROWS_AFFECTED} {estimated_rows}",
            f"{WARNING_LEVEL_LABEL} {warning_level}",
            f"{LABEL_HAS_WHERE_CLAUSE} {'Yes' if has_where else 'No'}"
        ]

        # Add relationship information
        related_tables = impact_analysis.get("related_tables", {})
        if related_tables:
            references = related_tables.get("references", [])
            referenced_by = related_tables.get("referenced_by", [])

            if references:
                warning_parts.append(f"Parent tables (References): {', '.join(references)}")
            else:
                warning_parts.append("Parent tables (References): None")

            if referenced_by:
                warning_parts.append(f"Child tables (Referenced by): {', '.join(referenced_by)}")
            else:
                warning_parts.append("Child tables (Referenced by): None")

        return "\n".join(warning_parts)

    def _generate_update_warning_message(self, impact_analysis: Dict[str, Any]) -> str:
        """
        Generate a warning message from impact analysis data for UPDATE operations.
        
        Creates a formatted warning message from UPDATE query impact analysis
        data, including information about the target table, estimated rows
        affected, warning level, WHERE clause presence, and related tables.
        
        Args:
            impact_analysis (Dict[str, Any]): Impact analysis dictionary containing:
                - target_table (str): Table name
                - estimated_rows_affected (int): Number of rows
                - warning_level (str): Warning level
                - has_where_clause (bool): Whether WHERE clause exists
                - related_tables (Dict[str, Any]): Related tables information
                
        Returns:
            str: Formatted warning message string with all relevant safety information
        """
        if not impact_analysis:
            return WARNING_UPDATE_OPERATION_BLOCKED_SAFETY

        target_table = impact_analysis.get("target_table", UNKNOWN_TABLE)
        estimated_rows = impact_analysis.get("estimated_rows_affected", 0)
        warning_level = impact_analysis.get("warning_level", "UNKNOWN")
        has_where = impact_analysis.get("has_where_clause", False)

        warning_parts = [
            WARNING_UPDATE_OPERATION_ON_TABLE_BLOCKED.format(target_table=target_table),
            f"{LABEL_ESTIMATED_ROWS_AFFECTED} {estimated_rows}",
            f"{WARNING_LEVEL_LABEL} {warning_level}",
            f"{LABEL_HAS_WHERE_CLAUSE} {'Yes' if has_where else 'No'}"
        ]

        # Add relationship information
        related_tables = impact_analysis.get("related_tables", {})
        if related_tables:
            references = related_tables.get("references", [])
            referenced_by = related_tables.get("referenced_by", [])

            if references:
                warning_parts.append(f"Parent tables (References): {', '.join(references)}")
            else:
                warning_parts.append("Parent tables (References): None")

            if referenced_by:
                warning_parts.append(f"Child tables (Referenced by): {', '.join(referenced_by)}")
            else:
                warning_parts.append("Child tables (Referenced by): None")

        return "\n".join(warning_parts)

    def execute_sqlite_ddl_query(
            self,
            temp_file_path: str,
            sql_query: str
    ) -> Dict[str, Any]:
        """Execute CREATE/DROP style DDL on a SQLite file."""
        start_time = time.time()
        conn = sqlite3.connect(temp_file_path)
        try:
            cursor = conn.cursor()
            cursor.execute(sql_query)
            conn.commit()

            query_upper = sql_query.strip().upper()
            operation = query_upper.split()[0] if query_upper else "DDL"

            return {
                "rows": [{
                    "status": "success",
                    "message": f"{operation} executed successfully",
                    "rows_affected": 0,
                    "operation": operation
                }],
                "columns": ["status", "message", "rows_affected", "operation"],
                "total_count": 1,
                "execution_time_ms": int((time.time() - start_time) * 1000)
            }
        finally:
            conn.close()

    def _generate_ddl_warning_message(self, impact_analysis: Dict[str, Any]) -> str:
        """
        Generate a warning message from DDL impact analysis data.
        
        Creates a formatted warning message from DDL query impact analysis
        data, including information about the operation type, target table,
        risk level, safety score, warnings, and recommendations.
        
        Args:
            impact_analysis (Dict[str, Any]): Impact analysis dictionary containing:
                - operation_type (str): Type of DDL operation
                - target_table (str): Table name
                - risk_level (str): Risk level
                - safety_score (float): Safety score
                - warnings (List[str]): List of warnings
                - recommendations (List[str]): List of recommendations
                
        Returns:
            str: Formatted warning message string with all relevant safety information
        """
        if not impact_analysis:
            return WARNING_DDL_OPERATION_BLOCKED_SAFETY

        operation = impact_analysis.get("operation_type", "DDL")
        target_table = impact_analysis.get("target_table", UNKNOWN_TABLE)
        risk_level = impact_analysis.get("risk_level", "UNKNOWN")
        safety_score = impact_analysis.get("safety_score", 0)

        warning_parts = [
            WARNING_OPERATION_ON_TABLE_BLOCKED.format(operation=operation, target_table=target_table),
            f"Risk level: {risk_level}",
            f"Safety score: {safety_score}/100"
        ]

        # Add warnings if present
        warnings = impact_analysis.get("warnings", [])
        if warnings:
            warning_parts.append(WARNING_CRITICAL_WARNINGS_HEADER)
            for warning in warnings:
                warning_parts.append(f"• {warning}")

        # Add recommendations if present
        recommendations = impact_analysis.get("recommendations", [])
        if recommendations:
            warning_parts.append("\nRecommendations:")
            for i, rec in enumerate(recommendations, 1):
                warning_parts.append(f"{i}. {rec}")

        return "\n".join(warning_parts)

    def _extract_updated_columns(self, sql_query: str) -> List[str]:
        """Extract column names from the SET clause of an UPDATE query.
        
        Parses the UPDATE SQL query to identify which columns are being
        modified in the SET clause. Uses regex pattern matching to extract
        column names before the assignment operator (=) in the SET clause.
        Stops parsing at the WHERE clause or end of query.
        
        Args:
            sql_query (str): SQL UPDATE query string to parse.
            
        Returns:
            List[str]: List of column names being updated. Returns empty
                list if parsing fails or no columns are found.
                
        Example:
            >>> service._extract_updated_columns("UPDATE users SET name = 'John', age = 30 WHERE id = 1")
            ['name', 'age']
        """
        try:
            # Match: SET col1 = val1, col2 = val2 (stop at WHERE or end)
            set_clause = re.search(r'SET\s+(.+)(?:\s+WHERE|$)', sql_query, re.IGNORECASE | re.DOTALL)
            if set_clause:
                assignments = set_clause.group(1).strip()
                # Extract column names from SET clause only
                columns = re.findall(r'(\w+)\s*=', assignments)
                return columns
        except Exception as e:
            self.logger.error(ERROR_EXTRACTING_UPDATED_COLUMNS.format(error=str(e)))
        return []

    def handle_sqlite_delete_query(
            self,
            generated_query: str,
            explanation: str,
            temp_file_path: str,
            provider: str,
            processing_time_ms: int,
            schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle DELETE query operations for SQLite database with safety analysis.
        
        Processes DELETE queries by performing comprehensive impact analysis
        before execution. Creates a connection request and uses the query executor's
        analyze_delete_query method to assess the potential impact, including
        estimated rows affected, foreign key relationships, and safety warnings.
        Returns a response with safety warnings and blocks execution to prevent
        accidental data loss.
        
        Args:
            generated_query (str): Generated SQL DELETE query to analyze.
            explanation (str): Human-readable explanation of what the query does.
            temp_file_path (str): Path to the temporary SQLite database file.
            provider (str): NLP provider used to generate the query.
            processing_time_ms (int): Time taken to generate the query in milliseconds.
            
        Returns:
            Dict[str, Any]: Response dictionary containing:
                - generated_query: The DELETE query
                - explanation: Query explanation
                - safety_warning: True (always blocked for safety)
                - execution_blocked: True (DELETE queries are never auto-executed)
                - warning_message: Detailed warning about potential data loss
                - impact_analysis: Comprehensive analysis of query impact
                - provider: NLP provider used
                - processing_time_ms: Query generation time
                - database_type: "sqlite"
        """
        # Use comprehensive DELETE analysis from executor
        # Create connection request for analysis
        connection_request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_file_path,
            port=0,
            username="",
            password="",
            database="",
            ssl=False,
            timeout=30
        )

        # Get comprehensive DELETE analysis
        from app.apis.query_generation.services.safety.impact import query_impact_analyzer
        impact_analysis = query_impact_analyzer.analyze_delete_impact(
            sql_query=generated_query,
            connection_request=connection_request,
            schema=schema
        )

        return self.build_sqlite_delete_response_data(
            generated_query, explanation, impact_analysis, provider, processing_time_ms
        )

    def build_sqlite_insert_response_data(
            self,
            generated_query: str,
            explanation: str,
            provider: str,
            processing_time_ms: int,
            insert_warning: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Build response data dictionary for SQLite INSERT query operations.
        
        Constructs a standardized response dictionary for INSERT queries that
        includes the generated query, explanation, safety information, and
        optional INSERT-specific warnings. INSERT queries are not automatically
        blocked but include safety warnings to inform users about data modifications.
        
        Args:
            generated_query (str): Generated SQL INSERT query.
            explanation (str): Human-readable explanation of the INSERT operation.
            provider (str): NLP provider used to generate the query.
            processing_time_ms (int): Time taken to generate the query in milliseconds.
            insert_warning (Optional[Dict[str, Any]]): Optional dictionary containing INSERT
                operation warnings, such as column mismatches or data type issues.
                If provided, will be included in the response.
                
        Returns:
            Dict[str, Any]: Response dictionary containing:
                - generated_query: The INSERT query
                - explanation: Query explanation
                - rows: Empty list (no results for INSERT)
                - columns: Empty list (no columns for INSERT)
                - row_count: 0 (no rows returned)
                - safety_warning: True (always shown for INSERT)
                - execution_blocked: False (INSERT queries can be executed)
                - provider: NLP provider used
                - processing_time_ms: Query generation time
                - database_type: "sqlite"
                - insert_warning: Optional INSERT-specific warnings
        """
        response_data = {
            "generated_query": generated_query,
            "explanation": explanation,
            "rows": [],
            "columns": [],
            "row_count": 0,
            "safety_warning": True,
            "execution_blocked": False,
            "provider": provider,
            "processing_time_ms": processing_time_ms,
            "database_type": "sqlite"
        }

        if insert_warning:
            response_data["insert_warning"] = insert_warning

        return response_data

    def handle_sqlite_insert_query(
            self,
            generated_query: str,
            explanation: str,
            provider: str,
            processing_time_ms: int,
            schema: Dict[str, Any],
            question: str,
            temp_file_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Handle INSERT query for SQLite database.
        
        Processes INSERT queries by generating safety warnings and validation
        information. Creates a connection request if a temporary file path is
        provided and generates INSERT-specific warnings using sample data from
        the database schema.
        
        Args:
            generated_query (str): Generated INSERT query.
            explanation (str): Human-readable explanation of the INSERT operation.
            provider (str): NLP provider used to generate the query.
            processing_time_ms (int): Time taken to generate the query in milliseconds.
            schema (Dict[str, Any]): Database schema information.
            question (str): Original user question that triggered the query generation.
            temp_file_path (Optional[str]): Path to SQLite file (optional, for sample data).
            
        Returns:
            Dict[str, Any]: Response data dictionary containing:
                - generated_query: The INSERT query
                - explanation: Query explanation
                - safety_warning: True (always shown for INSERT)
                - execution_blocked: False (INSERT queries can be executed)
                - insert_warning: Optional INSERT-specific warnings
        """
        # Generate INSERT warning with sample data
        insert_warning = None
        try:
            # Create temporary connection request for SQLite if we have file
            conn_request = None
            if temp_file_path:
                conn_request = DatabaseConnectionRequest(
                    database_type="sqlite",
                    host=temp_file_path,
                    port=0,
                    username="",
                    password="",
                    database=temp_file_path
                )

            insert_warning = generate_insert_warning(
                generated_query=generated_query,
                schema=schema,
                user_question=question,
                conn_request=conn_request
            )
        except Exception as e:
            self.logger.warning(
                ERROR_FAILED_TO_GENERATE_INSERT_WARNING.format(error=e)
            )

        return self.build_sqlite_insert_response_data(
            generated_query,
            explanation,
            provider,
            processing_time_ms,
            insert_warning
        )

    def build_sqlite_update_response_data(
            self,
            generated_query: str,
            explanation: str,
            impact_analysis: Dict[str, Any],
            provider: str,
            processing_time_ms: int
    ) -> Dict[str, Any]:
        """Build response data dictionary for SQLite UPDATE query operations.
        
        Constructs a standardized response dictionary for UPDATE queries that
        includes the generated query, explanation, comprehensive impact analysis,
        and safety warnings. UPDATE queries are automatically blocked from execution
        to prevent accidental data modifications, requiring explicit user confirmation.
        
        Args:
            generated_query (str): Generated SQL UPDATE query.
            explanation (str): Human-readable explanation of the UPDATE operation.
            impact_analysis (Dict[str, Any]): Comprehensive impact analysis dictionary containing:
                - target_table: Table being updated
                - estimated_rows_affected: Number of rows that would be modified
                - has_where_clause: Whether query includes WHERE clause
                - updated_columns: List of columns being modified
                - warnings: List of safety warnings
                - recommendations: List of safety recommendations
            provider (str): NLP provider used to generate the query.
            processing_time_ms (int): Time taken to generate the query in milliseconds.
            
        Returns:
            Dict[str, Any]: Response dictionary containing:
                - generated_query: The UPDATE query
                - explanation: Query explanation
                - rows: Empty list (no results for UPDATE)
                - columns: Empty list (no columns for UPDATE)
                - row_count: 0 (no rows returned)
                - safety_warning: True (always shown for UPDATE)
                - execution_blocked: True (UPDATE queries are never auto-executed)
                - warning_message: Detailed warning message from impact analysis
                - impact_analysis: Complete impact analysis dictionary
                - provider: NLP provider used
                - processing_time_ms: Query generation time
                - database_type: "sqlite"
        """
        # Generate warning message from impact analysis
        warning_message = self._generate_update_warning_message(impact_analysis)

        return {
            "generated_query": generated_query,
            "explanation": explanation,
            "rows": [],
            "columns": [],
            "row_count": 0,
            "safety_warning": True,
            "execution_blocked": True,
            "warning_message": warning_message,
            "impact_analysis": impact_analysis,
            "provider": provider,
            "processing_time_ms": processing_time_ms,
            "database_type": "sqlite"
        }

    def handle_sqlite_update_query(
            self,
            generated_query: str,
            explanation: str,
            temp_file_path: str,
            provider: str,
            processing_time_ms: int
    ) -> Dict[str, Any]:
        """Handle UPDATE query operations for SQLite database with comprehensive safety analysis.
        
        Processes UPDATE queries by performing detailed impact analysis before
        execution. Creates a connection request and uses the query executor's
        analyze_update_query method to assess potential impact, including estimated
        rows affected, column modifications, WHERE clause presence, and safety risks.
        Automatically adds warnings for UPDATE queries without WHERE clauses and
        provides safety recommendations. Blocks execution to prevent accidental
        data modifications.
        
        Args:
            generated_query (str): Generated SQL UPDATE query to analyze.
            explanation (str): Human-readable explanation of what the query does.
            temp_file_path (str): Path to the temporary SQLite database file.
            provider (str): NLP provider used to generate the query.
            processing_time_ms (int): Time taken to generate the query in milliseconds.
            
        Returns:
            Dict[str, Any]: Response dictionary containing:
                - generated_query: The UPDATE query
                - explanation: Query explanation
                - safety_warning: True (always blocked for safety)
                - execution_blocked: True (UPDATE queries are never auto-executed)
                - warning_message: Detailed warning about potential data modifications
                - impact_analysis: Comprehensive analysis including:
                    - updated_columns: List of columns being modified
                    - estimated_rows_affected: Number of rows that would change
                    - has_where_clause: Whether query includes WHERE clause
                    - warnings: Safety warnings (including WHERE clause warnings)
                    - recommendations: Safety recommendations
                - provider: NLP provider used
                - processing_time_ms: Query generation time
                - database_type: "sqlite"
        """
        # Use comprehensive UPDATE analysis from executor
        # Create connection request for analysis
        connection_request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_file_path,
            port=0,
            username="",
            password="",
            database="",
            ssl=False,
            timeout=30
        )

        # Get comprehensive UPDATE analysis
        impact_analysis = query_executor.analyze_update_query(
            sql_query=generated_query,
            database_type=DatabaseType.SQLITE,
            connection_request=connection_request
        )

        # Add updated columns information
        impact_analysis["updated_columns"] = self._extract_updated_columns(generated_query)

        # Add warnings
        if not impact_analysis["has_where_clause"]:
            impact_analysis["warnings"].append(WARNING_UPDATE_WITHOUT_WHERE_AFFECTS_ALL_ROWS)
            impact_analysis["warning_level"] = "HIGH"
        else:
            impact_analysis["warnings"].append(WARNING_UPDATE_OPERATION_DATA_WILL_BE_MODIFIED)

        impact_analysis["recommendations"].extend([
            "Preview affected rows with SELECT before UPDATE",
            "Use transactions for safety",
            "Create a backup before executing"
        ])

        return self.build_sqlite_update_response_data(
            generated_query, explanation, impact_analysis, provider, processing_time_ms
        )

    def _extract_table_name(self, sql_query: str) -> str:
        """Extract the target table name from various SQL query types.
        
        Parses SQL queries to identify the table name being operated on.
        Supports multiple query types including DELETE, UPDATE, and INSERT
        statements. Uses regex pattern matching to extract the table name
        that immediately follows the operation keyword.
        
        Args:
            sql_query (str): SQL query string to parse. Can be DELETE, UPDATE,
                or INSERT query.
                
        Returns:
            str: Table name extracted from the query. Returns "unknown" if the
                query type is not recognized or if table name cannot be extracted.
                
        Example:
            >>> service._extract_table_name("DELETE FROM users WHERE id = 1")
            'users'
            >>> service._extract_table_name("UPDATE products SET price = 100")
            'products'
            >>> service._extract_table_name("INSERT INTO orders VALUES (...)")
            'orders'
        """
        query_upper = sql_query.upper()

        if "DELETE FROM" in query_upper:
            match = re.search(r'DELETE\s+FROM\s+(\w+)', sql_query, re.IGNORECASE)
        elif "UPDATE" in query_upper:
            match = re.search(r'UPDATE\s+(\w+)', sql_query, re.IGNORECASE)
        elif "INSERT INTO" in query_upper:
            match = re.search(r'INSERT\s+INTO\s+(\w+)', sql_query, re.IGNORECASE)
        else:
            return "unknown"

        return match.group(1) if match else "unknown"


# ============ Helper Functions for Routes ============

async def setup_sqlite_file_and_connection(file: UploadFile, request_id: str, logger: logging.Logger) -> Tuple[
    str, Dict[str, Any], DatabaseConnectionRequest]:
    """
    Setup SQLite file validation and connection request.
    
    Validates the uploaded SQLite file, creates a temporary file, and constructs
    a database connection request. Handles file validation errors and provides
    detailed logging for troubleshooting.
    
    Args:
        file (UploadFile): Uploaded SQLite file to validate and process.
        request_id (str): Request identifier for logging and tracking.
        logger (logging.Logger): Logger instance for logging operations and errors.
        
    Returns:
        Tuple[str, Dict[str, Any], DatabaseConnectionRequest]: A tuple containing:
            - temp_file_path (str): Path to the temporary file created
            - file_info (Dict[str, Any]): Dictionary with original_filename and temp_path
            - conn_request (DatabaseConnectionRequest): Database connection request object
        
    Raises:
        HTTPException: If file validation fails or file is invalid
    """
    try:
        temp_file_path, original_filename = await sqlite_query_service.validate_and_setup_sqlite_file(file)
        logger.info(
            f"[{request_id}] ✅ SQLite file validated and setup: {temp_file_path} (original: {original_filename})")

        file_info = {
            "original_filename": original_filename,
            "temp_path": temp_file_path
        }

        conn_request = DatabaseConnectionRequest(
            database_type="sqlite",
            host=temp_file_path,
            port=0,
            username="",
            password="",
            database="",
            ssl=False,
            timeout=10
        )

        return temp_file_path, file_info, conn_request

    except Exception as file_error:
        logger.error(ERROR_FILE_VALIDATION_FAILED.format(request_id=request_id, error=str(file_error)))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ERROR_INVALID_SQLITE_FILE_DETAILED.format(error=str(file_error))
        )


async def fetch_sqlite_schema_helper(conn_request: DatabaseConnectionRequest, temp_file_path: str, request_id: str,
                                     logger: logging.Logger) -> Dict[str, Any]:
    """Fetch SQLite database schema with comprehensive error handling and validation.
    
    Retrieves the complete schema information from a SQLite database file,
    including all tables and their column definitions. Validates that the
    database contains at least one table before returning the schema. Handles
    errors gracefully and provides detailed error messages for troubleshooting.
    Automatically cleans up temporary files if schema fetching fails.
    
    Args:
        conn_request (DatabaseConnectionRequest): Database connection request
            containing the path to the SQLite database file.
        temp_file_path (str): Path to the temporary SQLite database file.
            Used for cleanup if schema fetching fails.
        request_id (str): Unique request identifier for logging and tracking.
        logger (logging.Logger): Logger instance for logging operations and errors.
        
    Returns:
        Dict[str, Any]: Schema dictionary containing:
            - tables: Dictionary mapping table names to their schema information
            Each table schema includes column definitions with data types,
            nullability, and other metadata.
            
    Raises:
        HTTPException: 
            - 400 Bad Request: If no tables are found in the database
            - 500 Internal Server Error: If schema fetching fails due to
                database errors, file corruption, or other issues
                
    Note:
        This function automatically cleans up the temporary file if schema
        fetching fails to prevent resource leaks.
    """
    try:
        schema = sqlite_query_service.fetch_sqlite_schema(conn_request)
        table_count = len(schema.get('tables', {}))
        logger.info(f"[{request_id}] 📊 SQLite schema fetched successfully: {table_count} tables available")

        if table_count == 0:
            logger.warning(WARNING_NO_TABLES_FOUND_SQLITE.format(request_id=request_id))
            conn_utils.cleanup_temp_file(temp_file_path)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No tables found in the SQLite database. Please check your database file and ensure it contains tables with data."
            )

        return schema

    except HTTPException:
        raise
    except Exception as schema_error:
        logger.error(ERROR_SQLITE_SCHEMA_FETCHING_FAILED.format(request_id=request_id, error=str(schema_error)))
        conn_utils.cleanup_temp_file(temp_file_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ERROR_FAILED_TO_FETCH_SQLITE_DATABASE_SCHEMA.format(error=str(schema_error))
        )


async def generate_sqlite_query_helper(question: str, schema: Dict[str, Any], provider: str, temp_file_path: str,
                                       request_id: str, logger: logging.Logger,
                                       model_config: Optional[Dict[str, Any]] = None) -> Tuple[str, str]:
    """Generate SQL query from natural language question for SQLite database.
    
    Uses AI/NLP services to convert a natural language question into a SQL
    query optimized for SQLite databases. Also generates a human-readable
    explanation of what the query does. Handles errors gracefully and
    provides user-friendly error messages. Automatically cleans up temporary
    files if query generation fails.
    
    Args:
        question (str): Natural language question describing the desired query.
            Example: "Show me all users who registered in the last 30 days"
        schema (Dict): Database schema dictionary containing table and column
            information needed for query generation.
        provider (str): NLP provider to use for query generation (groq, gemini, or openai).
        temp_file_path (str): Path to the temporary SQLite database file.
            Used for cleanup if query generation fails.
        request_id (str): Unique request identifier for logging and tracking.
        logger (logging.Logger): Logger instance for logging operations and errors.
        model_config (Optional[Dict]): Optional model configuration dictionary
            with provider, model_name, and api_key. If provided, overrides
            default .env settings.
            
    Returns:
        Tuple[str, str]: A tuple containing:
            - generated_query (str): The generated SQL query string
            - explanation (str): Human-readable explanation of what the query does
            
    Raises:
        HTTPException:
            - 400 Bad Request: If the generated query is empty or invalid
            - 500 Internal Server Error: If query generation fails due to
                AI service errors, API issues, or other problems
                
    Note:
        This function automatically cleans up the temporary file if query
        generation fails to prevent resource leaks. Error messages are
        converted to user-friendly format using get_execution_error_message.
    """
    try:
        nlp_client = get_nlp_client(provider, model_config=model_config)
        generated_query, explanation = await sqlite_query_service.generate_sqlite_query_with_explanation(
            question, schema, "sqlite", nlp_client
        )
        logger.info(f"[{request_id}] 🤖 SQLite SQL generated successfully: {generated_query[:100]}...")

        if not generated_query or generated_query.strip() == "":
            logger.warning(WARNING_EMPTY_SQL_QUERY_GENERATED_SQLITE.format(request_id=request_id))
            conn_utils.cleanup_temp_file(temp_file_path)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ERROR_FAILED_TO_GENERATE_SQL_REPHRASE
            )

        return generated_query, explanation

    except HTTPException:
        raise
    except Exception as gen_error:
        logger.error(ERROR_SQLITE_SQL_GENERATION_FAILED.format(request_id=request_id, error=str(gen_error)))
        conn_utils.cleanup_temp_file(temp_file_path)

        user_message, _ = get_execution_error_message(str(gen_error), schema)

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=user_message
        )


async def handle_sqlite_query_execution(
        generated_query: str,
        explanation: str,
        temp_file_path: str,
        provider: str,
        limit: int,
        schema: Dict[str, Any],
        file_info: Dict[str, Any],
        start_time: datetime,
        request_id: str,
        logger: logging.Logger,
        question: str = "",
        model_config: Optional[Dict[str, Any]] = None
) -> Any:
    """
    Handle SQLite query execution based on query type.
    
    Routes the generated SQL query to the appropriate handler based on the query
    type (DDL, DELETE, INSERT, UPDATE, or SELECT). Calculates processing time
    and ensures proper error handling for each query type.
    
    Args:
        generated_query (str): The generated SQL query to execute.
        explanation (str): Human-readable explanation of what the query does.
        temp_file_path (str): Path to the temporary SQLite database file.
        provider (str): NLP provider used to generate the query.
        limit (int): Row limit for SELECT queries.
        schema (Dict[str, Any]): Database schema information.
        file_info (Dict[str, Any]): File metadata including original filename.
        start_time (datetime): Request start timestamp for calculating processing time.
        request_id (str): Unique request identifier for logging and tracking.
        logger (logging.Logger): Logger instance for logging operations and errors.
        question (str, optional): Original user question (for INSERT warnings). Defaults to "".
        model_config (Optional[Dict[str, Any]]): Optional model configuration dictionary.
        
    Returns:
        DetailedResponse: Response object containing query results or warnings based on query type
    """
    query_upper = generated_query.strip().upper()
    processing_time_ms = int(
        (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
    )

    # Handle different query types
    if query_upper.startswith(("CREATE", "DROP")):
        return handle_ddl_query_helper(
            generated_query,
            explanation,
            temp_file_path,
            provider,
            processing_time_ms
        )
    elif query_upper.startswith("DELETE"):
        return handle_delete_query_helper(
            generated_query,
            explanation,
            temp_file_path,
            provider,
            processing_time_ms,
            schema
        )
    elif query_upper.startswith("INSERT"):
        return handle_insert_query_helper(
            generated_query,
            explanation,
            provider,
            processing_time_ms,
            schema,
            temp_file_path,
            question
        )
    elif query_upper.startswith("UPDATE"):
        return handle_update_query_helper(
            generated_query,
            explanation,
            temp_file_path,
            provider,
            processing_time_ms
        )
    else:
        return await execute_select_query_helper(
            generated_query, explanation, temp_file_path, provider, limit,
            schema, file_info, start_time, request_id, logger
        )


def handle_ddl_query_helper(generated_query: str, explanation: str, temp_file_path: str,
                            provider: str, processing_time_ms: int) -> DetailedResponse:
    """Handle Data Definition Language (DDL) queries for SQLite databases.
    
    Executes supported DDL queries (CREATE, DROP) against the temporary
    SQLite database file and returns an execution response.
    
    Args:
        generated_query (str): Generated DDL SQL query (CREATE, DROP, ALTER, or TRUNCATE).
        explanation (str): Human-readable explanation of what the DDL query does.
        temp_file_path (str): Path to the temporary SQLite database file.
            Will be cleaned up after processing.
        provider (str): NLP provider used to generate the query.
        processing_time_ms (int): Time taken to generate the query in milliseconds.
        
    Returns:
        DetailedResponse: Response object containing execution metadata.
    """
    result = sqlite_query_service.execute_sqlite_ddl_query(temp_file_path, generated_query)
    total_processing_time = processing_time_ms + result["execution_time_ms"]
    response_data = {
        "generated_query": generated_query,
        "explanation": explanation,
        "rows": result["rows"],
        "columns": result["columns"],
        "row_count": len(result["rows"]),
        "total_count": result["total_count"],
        "safety_warning": False,
        "execution_blocked": False,
        "provider": provider,
        "processing_time_ms": total_processing_time,
        "database_type": "sqlite"
    }
    conn_utils.cleanup_temp_file(temp_file_path)
    return DetailedResponse(
        success=True,
        message="SQLite schema query generated and executed successfully.",
        data=response_data
    )


def handle_delete_query_helper(generated_query: str, explanation: str, temp_file_path: str,
                               provider: str, processing_time_ms: int, schema: Dict[str, Any]) -> DetailedResponse:
    """Handle DELETE query operations for SQLite databases with safety analysis.
    
    Processes DELETE queries by performing comprehensive impact analysis
    to assess potential data loss. DELETE queries are never automatically
    executed and are always blocked for safety reasons. Automatically
    cleans up temporary files after processing.
    
    Args:
        generated_query (str): Generated SQL DELETE query to analyze.
        explanation (str): Human-readable explanation of what the DELETE query does.
        temp_file_path (str): Path to the temporary SQLite database file.
            Will be cleaned up after processing.
        provider (str): NLP provider used to generate the query.
        processing_time_ms (int): Time taken to generate the query in milliseconds.
        
    Returns:
        DetailedResponse: Response object containing:
            - success: True (query was generated successfully)
            - message: Success message indicating query was blocked for safety
            - data: Dictionary with query, explanation, safety warnings, and
                comprehensive impact analysis including estimated rows affected
    """
    response_data = sqlite_query_service.handle_sqlite_delete_query(
        generated_query, explanation, temp_file_path, provider, processing_time_ms, schema
    )
    conn_utils.cleanup_temp_file(temp_file_path)
    return DetailedResponse(
        success=True,
        message=SUCCESS_QUERY_GENERATED_BLOCKED,
        data=response_data
    )


def handle_insert_query_helper(
        generated_query: str,
        explanation: str,
        provider: str,
        processing_time_ms: int,
        schema: Dict[str, Any],
        temp_file_path: str,
        question: str = ""
) -> DetailedResponse:
    """
    Handle INSERT queries for SQLite.
    
    Executes INSERT queries directly on the temporary SQLite database file
    and returns a normal success response.
    
    Args:
        generated_query (str): The generated INSERT query.
        explanation (str): Human-readable explanation of the INSERT operation.
        provider (str): NLP provider used to generate the query.
        processing_time_ms (int): Processing time in milliseconds.
        schema (Dict[str, Any]): Database schema information.
        temp_file_path (str): Path to temporary SQLite file.
        question (str, optional): Original user question (for warnings). Defaults to "".
        
    Returns:
        DetailedResponse: Response object containing INSERT execution results.
    """
    response_data = sqlite_query_service.handle_sqlite_insert_query(
        generated_query=generated_query,
        explanation=explanation,
        provider=provider,
        processing_time_ms=processing_time_ms,
        schema=schema,
        question=question,
        temp_file_path=temp_file_path
    )
    execution_result = sqlite_query_service.execute_sqlite_insert_query(
        temp_file_path=temp_file_path,
        sql_query=generated_query
    )
    total_processing_time = processing_time_ms + execution_result["execution_time_ms"]

    response_data.update({
        "rows": [{
            "status": "success",
            "message": f"Inserted {execution_result['rows_inserted']} rows successfully",
            "rows_affected": execution_result["rows_inserted"],
            "operation": "INSERT"
        }],
        "columns": ["status", "message", "rows_affected", "operation"],
        "row_count": 1,
        "total_count": execution_result["rows_inserted"],
        "safety_warning": False,
        "execution_blocked": False,
        "processing_time_ms": total_processing_time,
    })
    conn_utils.cleanup_temp_file(temp_file_path)
    return DetailedResponse(
        success=True,
        message=f"SQLite insert query generated and executed successfully. Inserted {execution_result['rows_inserted']} rows.",
        data=response_data
    )


def handle_update_query_helper(generated_query: str, explanation: str, temp_file_path: str,
                               provider: str, processing_time_ms: int) -> DetailedResponse:
    """Handle UPDATE query operations for SQLite databases with safety analysis.
    
    Processes UPDATE queries by performing comprehensive impact analysis
    to assess potential data modifications. UPDATE queries are never
    automatically executed and are always blocked for safety reasons to
    prevent accidental data changes. Automatically cleans up temporary
    files after processing.
    
    Args:
        generated_query (str): Generated SQL UPDATE query to analyze.
        explanation (str): Human-readable explanation of what the UPDATE query does.
        temp_file_path (str): Path to the temporary SQLite database file.
            Will be cleaned up after processing.
        provider (str): NLP provider used to generate the query.
        processing_time_ms (int): Time taken to generate the query in milliseconds.
        
    Returns:
        DetailedResponse: Response object containing:
            - success: True (query was generated successfully)
            - message: Success message indicating query was blocked for safety
            - data: Dictionary with query, explanation, safety warnings, and
                comprehensive impact analysis including updated columns and
                estimated rows affected
    """
    response_data = sqlite_query_service.handle_sqlite_update_query(
        generated_query, explanation, temp_file_path, provider, processing_time_ms
    )
    conn_utils.cleanup_temp_file(temp_file_path)
    return DetailedResponse(
        success=True,
        message=SUCCESS_QUERY_GENERATED_BLOCKED,
        data=response_data
    )


async def execute_select_query_helper(generated_query: str, explanation: str, temp_file_path: str,
                                      provider: str, limit: int, schema: Dict[str, Any], file_info: Dict[str, Any],
                                      start_time: datetime, request_id: str,
                                      logger: logging.Logger) -> DetailedResponse:
    """Execute SELECT queries on SQLite database and return formatted results.
    
    Executes SELECT queries on a SQLite database file, formats the results
    for API response, and handles errors gracefully. SELECT queries are
    the only query type that is automatically executed as they are read-only
    and safe. Automatically cleans up temporary files after execution.
    
    Args:
        generated_query (str): Generated SQL SELECT query to execute.
        explanation (str): Human-readable explanation of what the query does.
        temp_file_path (str): Path to the temporary SQLite database file.
            Will be cleaned up after execution.
        provider (str): NLP provider used to generate the query.
        limit (int): Maximum number of rows to return in the result set.
        schema (Dict): Database schema information for error handling.
        file_info (Dict): File metadata including original filename.
        start_time: Request start timestamp for calculating total processing time.
        request_id (str): Unique request identifier for logging and tracking.
        logger (logging.Logger): Logger instance for logging operations and errors.
        
    Returns:
        DetailedResponse: Response object containing:
            - success: True if execution succeeded, False otherwise
            - message: Success or error message
            - data: Dictionary with:
                - generated_query: The executed query
                - explanation: Query explanation
                - rows: List of result rows as dictionaries
                - columns: List of column names
                - row_count: Number of rows returned (may be less than total_count)
                - total_count: Total number of rows matching the query
                - provider: NLP provider used
                - processing_time_ms: Total processing time
                - database_type: "sqlite"
                - limit: Row limit applied
                - schema: Database schema
                - file_info: File metadata
            - error_code: Error code if execution failed
            - details: Additional error details if execution failed
                
    Note:
        This function automatically cleans up the temporary file after execution
        to prevent resource leaks. Error messages are converted to user-friendly
        format for better user experience.
    """
    logger.info(f"[{request_id}] ⚡ Executing SQLite SELECT query...")
    try:
        result = sqlite_query_service.execute_sqlite_select_query(temp_file_path, generated_query, limit)

        processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
        total_processing_time = result["execution_time_ms"] + processing_time_ms
        logger.info(
            f"[{request_id}] ✅ SQLite query executed successfully: {len(result['rows'])} rows in {total_processing_time}ms")

        response_data = {
            "generated_query": generated_query,
            "explanation": explanation,
            "rows": qe_utils.format_query_results(result["rows"], result["columns"]),
            "columns": result["columns"],
            "row_count": len(result["rows"]),
            "total_count": result["total_count"],
            "provider": provider,
            "processing_time_ms": total_processing_time,
            "database_type": "sqlite",
            "limit": limit,
            "schema": schema,
            "file_info": file_info
        }

        conn_utils.cleanup_temp_file(temp_file_path)

        success_message = f"🎉 SQLite query generated and executed successfully! Retrieved {len(result['rows'])} rows from {len(result['columns'])} columns in {total_processing_time}ms."
        if result["total_count"] > len(result["rows"]):
            success_message += f" (Showing {len(result['rows'])} of {result['total_count']} total rows)"

        return DetailedResponse(
            success=True,
            message=success_message,
            data=response_data,
            details={"request_id": request_id, "processing_time_ms": total_processing_time}
        )

    except Exception as exec_error:
        logger.error(ERROR_SQLITE_QUERY_EXECUTION_FAILED.format(request_id=request_id, error=str(exec_error)))
        conn_utils.cleanup_temp_file(temp_file_path)

        error_message = str(exec_error)
        processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
        user_message, error_code = get_execution_error_message(error_message, schema)

        response_data = {
            "generated_query": generated_query,
            "explanation": explanation,
            "rows": [],
            "columns": [],
            "row_count": 0,
            "total_count": 0,
            "safety_warning": False,
            "execution_blocked": True,
            "provider": provider,
            "processing_time_ms": processing_time_ms,
            "database_type": "sqlite",
            "limit": limit,
            "schema": schema,
            "file_info": file_info,
            "error_details": {
                "original_error": error_message,
                "error_type": error_code
            }
        }

        logger.info(f"[{request_id}] 📝 User-friendly error message generated: {error_code}")

        return DetailedResponse(
            success=False,
            message=user_message,
            data=response_data,
            error_code=error_code,
            details={
                "request_id": request_id,
                "original_error": error_message,
                "processing_time_ms": processing_time_ms
            }
        )


async def handle_sqlite_critical_error_helper(
        e: Exception,
        temp_file_path: Optional[str],
        start_time: datetime,
        request_id: str,
        question: str,
        logger: logging.Logger
) -> DetailedResponse:
    """Handle critical errors that occur during SQLite query processing.
    
    Centralized error handler for critical failures in the SQLite query
    generation and execution workflow. Categorizes errors (API key issues
    vs. general processing errors) and generates user-friendly error messages.
    Automatically cleans up temporary files to prevent resource leaks.
    Logs detailed error information for debugging purposes.
    
    Args:
        e (Exception): The exception that was raised during processing.
            Can be any type of exception from query generation, schema
            fetching, or query execution.
        temp_file_path (str): Path to the temporary SQLite database file.
            Will be cleaned up if provided. Can be None if file setup failed.
        start_time: Request start timestamp for calculating total processing time.
        request_id (str): Unique request identifier for logging and error tracking.
        question (str): Original user question that triggered the query generation.
            Included in error details for context.
        logger (logging.Logger): Logger instance for logging critical errors with full stack traces.
        
    Returns:
        DetailedResponse: Error response object containing:
            - success: False (operation failed)
            - message: User-friendly error message explaining what went wrong
            - data: None (no data available due to error)
            - error_code: Machine-readable error code ("API_KEY_ERROR" or
                "QUERY_PROCESSING_ERROR")
            - details: Dictionary with:
                - request_id: Request identifier for support tracking
                - original_error: Original exception message
                - processing_time_ms: Time spent before error occurred
                - question: Original user question
                
    Note:
        This function automatically cleans up temporary files to prevent
        resource leaks. Error messages are categorized to provide specific
        guidance for API key configuration issues vs. general processing errors.
    """
    processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
    logger.error(ERROR_CRITICAL_ERROR_SQLITE_GENERATE_EXECUTE.format(request_id=request_id, error=str(e)),
                 exc_info=True)

    if temp_file_path:
        conn_utils.cleanup_temp_file(temp_file_path)

    error_message = str(e)
    if "model name format" in error_message.lower() or "api key" in error_message.lower() or "GenerateContentRequest.model" in error_message:
        user_message = ERROR_LLM_API_KEY_NOT_CONFIGURED_ENV
        error_code = "API_KEY_ERROR"
    else:
        user_message = f"{ERROR_INTERNAL_SERVER_ERROR} while processing your SQLite query. Request ID: {request_id}. Please try again or contact support if the issue persists."
        error_code = "QUERY_PROCESSING_ERROR"

    return DetailedResponse(
        success=False,
        message=user_message,
        data=None,
        error_code=error_code,
        details={
            "request_id": request_id,
            "original_error": error_message,
            "processing_time_ms": processing_time_ms,
            "question": question
        }
    )


# Service instance
sqlite_query_service = SQLiteQueryService()

__all__ = [
    'SQLiteQueryService',
    'sqlite_query_service',
    'setup_sqlite_file_and_connection',
    'fetch_sqlite_schema_helper',
    'generate_sqlite_query_helper',
    'handle_sqlite_query_execution',
    'handle_ddl_query_helper',
    'handle_delete_query_helper',
    'handle_insert_query_helper',
    'handle_update_query_helper',
    'execute_select_query_helper',
    'handle_sqlite_critical_error_helper'
]
