"""
SQLite Response Builder Service

Provides a service class for building SQLite query responses.
Refactored from procedural functions to a proper service class following
open-source best practices.

Implements QueryResponseBuilder protocol for polymorphism.
"""

import logging
import re
import sqlite3
import time
from typing import Dict, Any, Optional

from app.apis.connection import utils as conn_utils
from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.connection.services.sqlite.validator import SQLiteQueryValidator
from app.apis.query_generation.services.analysis.cache import schema_cache
# Lazy import to avoid circular dependency
# from app.apis.query_generation.services.safety.impact import query_impact_analyzer
from app.apis.query_generation.services.execution.response import response_builder
from app.apis.query_generation.services.safety.insert_validator import (
    generate_insert_warning
)
from app.core.constants import (
    ERROR_QUERY_VALIDATION_ERROR,
    ERROR_QUERY_EXECUTION_ERROR,
    ERROR_QUERY_EXECUTION_FAILED,
    SUCCESS_QUERY_GENERATED,
    SUCCESS_QUERY_GENERATED_BLOCKED,
    WARNING_DELETE_BLOCKED_SAFETY_TABLE,
    WARNING_INSERT_REQUIRES_MANUAL,
    WARNING_UPDATE_BLOCKED_SAFETY,
    ERROR_QUERY_VALIDATION_ERROR_FORMATTED,
    ERROR_WITH_COLUMN_SUGGESTIONS_TEMPLATE,
    LOG_CACHE_HIT_SQLITE_SCHEMA,
    LOG_CACHE_MISS_SQLITE_SCHEMA,
)
from app.core.schemas import DetailedResponse


class SQLiteResponseBuilder:
    """
    Service for building SQLite query responses.
    
    Handles response construction for various SQLite query types including
    safe queries (SELECT), unsafe queries (DELETE, INSERT, UPDATE), and
    validation errors.
    
    Implements QueryResponseBuilder protocol for polymorphism.
    """

    def __init__(self, validator: Optional[SQLiteQueryValidator] = None):
        """
        Initialize the SQLite response builder.
        
        Args:
            validator (Optional[SQLiteQueryValidator]): Optional validator instance.
                If not provided, a new instance will be created.
        """
        self.logger = logging.getLogger(__name__)
        self.validator = validator or SQLiteQueryValidator()

    async def get_schema_cached(self, connection_request: DatabaseConnectionRequest) -> Dict[str, Any]:
        """
        Get SQLite schema from cache or fetch if cache miss.
        
        Args:
            connection_request (DatabaseConnectionRequest): Database connection request
            
        Returns:
            Dict[str, Any]: Dict containing schema with 'tables' key
        """
        # Check cache first
        cached_schema = schema_cache.get(connection_request)
        if cached_schema is not None:
            self.logger.info(LOG_CACHE_HIT_SQLITE_SCHEMA)
            return cached_schema

        # Cache miss - fetch schema (will be cached automatically)
        self.logger.info(LOG_CACHE_MISS_SQLITE_SCHEMA)
        schema = await response_builder.fetch_database_schema(
            connection_request,
            use_cache=True,
            wait_for_prefetch=True
        )

        # Extract tables from schema
        if "tables" in schema:
            return schema

        # If schema doesn't have 'tables', convert format
        return {"tables": schema}

    def build_delete_response(
            self,
            question: str,
            generated_sql: str,
            delete_analysis: Dict,
            filename: str,
            content: bytes,
            execution_time: float,
            schema_for_analysis: Dict
    ) -> DetailedResponse:
        """
        Build response for DELETE queries.
        
        Args:
            question (str): User's question
            generated_sql (str): Generated SQL query
            delete_analysis (Dict): DELETE impact analysis
            filename (str): SQLite filename
            content (bytes): File content bytes
            execution_time (float): Execution time in milliseconds
            schema_for_analysis (Dict): Schema used for analysis
            
        Returns:
            DetailedResponse: Response object for DELETE query
        """
        return DetailedResponse(
            success=True,
            message=SUCCESS_QUERY_GENERATED_BLOCKED,
            data={
                "question": question,
                "generated_sql": generated_sql,
                "results": [],
                "row_count": 0,
                "execution_time_ms": execution_time,
                "database_type": "sqlite",
                "filename": filename,
                "file_size": len(content),
                "tables_used": conn_utils.extract_tables_from_sql(generated_sql),
                "safety_warning": True,
                "execution_blocked": True,
                "delete_analysis": delete_analysis,
                "warning_message": WARNING_DELETE_BLOCKED_SAFETY_TABLE.format(
                    table_name=delete_analysis.get('target_table', 'unknown')
                ),
                "schema": schema_for_analysis
            }
        )

    def build_insert_response(
            self,
            question: str,
            generated_sql: str,
            insert_analysis: Dict,
            filename: str,
            content: bytes,
            execution_time: float,
            schema_for_analysis: Dict
    ) -> DetailedResponse:
        """
        Build response for INSERT queries.
        
        Args:
            question (str): User's question
            generated_sql (str): Generated SQL query
            insert_analysis (Dict): INSERT impact analysis (includes related_tables)
            filename (str): SQLite filename
            content (bytes): File content bytes
            execution_time (float): Execution time in milliseconds
            schema_for_analysis (Dict): Schema used for analysis
            
        Returns:
            DetailedResponse: Response object for INSERT query with detailed impact analysis
        """
        return DetailedResponse(
            success=True,
            message=SUCCESS_QUERY_GENERATED,
            data={
                "question": question,
                "generated_sql": generated_sql,
                "results": [],
                "row_count": 0,
                "execution_time_ms": execution_time,
                "database_type": "sqlite",
                "filename": filename,
                "file_size": len(content),
                "tables_used": conn_utils.extract_tables_from_sql(generated_sql),
                "safety_warning": True,
                "execution_blocked": True,
                "insert_warning": insert_analysis,
                "impact_analysis": insert_analysis,  # Add this for frontend formatting
                "warning_message": WARNING_INSERT_REQUIRES_MANUAL,
                "schema": schema_for_analysis
            }
        )

    def build_update_response(
            self,
            question: str,
            generated_sql: str,
            update_analysis: Dict,
            filename: str,
            content: bytes,
            execution_time: float,
            schema_for_analysis: Dict
    ) -> DetailedResponse:
        """
        Build response for UPDATE queries.
        
        Args:
            question (str): User's question
            generated_sql (str): Generated SQL query
            update_analysis (Dict): UPDATE impact analysis
            filename (str): SQLite filename
            content (bytes): File content bytes
            execution_time (float): Execution time in milliseconds
            schema_for_analysis (Dict): Schema used for analysis
            
        Returns:
            DetailedResponse: Response object for UPDATE query
        """
        return DetailedResponse(
            success=True,
            message="UPDATE query generated but blocked for safety",
            data={
                "question": question,
                "generated_sql": generated_sql,
                "results": [],
                "row_count": 0,
                "execution_time_ms": execution_time,
                "database_type": "sqlite",
                "filename": filename,
                "file_size": len(content),
                "tables_used": conn_utils.extract_tables_from_sql(generated_sql),
                "safety_warning": True,
                "execution_blocked": True,
                "impact_analysis": update_analysis,
                "warning_message": WARNING_UPDATE_BLOCKED_SAFETY,
                "schema": schema_for_analysis
            }
        )

    def handle_unsafe_query(
            self,
            query_upper: str,
            generated_sql: str,
            question: str,
            connection_request: DatabaseConnectionRequest,
            schema_for_analysis: Dict,
            filename: str,
            content: bytes,
            start_time: float
    ) -> Optional[DetailedResponse]:
        """
        Handle unsafe queries (DELETE, INSERT, UPDATE).
        
        Args:
            query_upper (str): Uppercase SQL query
            generated_sql (str): Generated SQL query
            question (str): User's question
            connection_request (DatabaseConnectionRequest): Database connection request
            schema_for_analysis (Dict): Schema for analysis
            filename (str): SQLite filename
            content (bytes): File content bytes
            start_time (float): Start time for execution timing
            
        Returns:
            Optional[DetailedResponse]: DetailedResponse if unsafe query detected, None otherwise
        """
        if query_upper.startswith("DELETE"):
            self.logger.warning("DELETE query generated for SQLite - analyzing impact...")
            # Lazy import to avoid circular dependency
            from app.apis.query_generation.services.safety.impact import query_impact_analyzer
            delete_analysis = query_impact_analyzer.analyze_delete_impact(
                sql_query=generated_sql,
                connection_request=connection_request,
                schema=schema_for_analysis
            )
            execution_time = (time.time() - start_time) * 1000
            return self.build_delete_response(
                question, generated_sql, delete_analysis, filename, content, execution_time, schema_for_analysis
            )

        if query_upper.startswith("INSERT"):
            self.logger.warning("INSERT query generated for SQLite - analyzing impact...")

            # Get impact analysis (related_tables, warnings, recommendations)
            # Lazy import to avoid circular dependency
            from app.apis.query_generation.services.safety.impact import query_impact_analyzer
            insert_analysis = query_impact_analyzer.analyze_insert_impact(
                sql_query=generated_sql,
                schema=schema_for_analysis
            )

            # Get INSERT warning with all_columns
            insert_warning = generate_insert_warning(
                generated_query=generated_sql,
                schema=schema_for_analysis,
                user_question=question,
                conn_request=connection_request
            )

            # Merge results: impact_analysis has related_tables, insert_warning has all_columns
            if insert_warning:
                insert_analysis.update(insert_warning)

            execution_time = (time.time() - start_time) * 1000
            return self.build_insert_response(
                question, generated_sql, insert_analysis, filename, content, execution_time, schema_for_analysis
            )

        if query_upper.startswith("UPDATE"):
            self.logger.warning("UPDATE query generated for SQLite - analyzing impact...")
            # Lazy import to avoid circular dependency
            from app.apis.query_generation.services.safety.impact import query_impact_analyzer
            update_analysis = query_impact_analyzer.analyze_update_impact(
                sql_query=generated_sql,
                connection_request=connection_request,
                schema=schema_for_analysis
            )
            execution_time = (time.time() - start_time) * 1000
            return self.build_update_response(
                question, generated_sql, update_analysis, filename, content, execution_time, schema_for_analysis
            )

        return None

    def _build_validation_error_message(
            self,
            validation_error: str,
            suggestions: Optional[Dict]
    ) -> str:
        """
        Build validation error message with suggestions.
        
        Args:
            validation_error (str): Base error message
            suggestions (Optional[Dict]): Dict of table suggestions
            
        Returns:
            str: Formatted error message
        """
        error_message = ERROR_QUERY_VALIDATION_ERROR_FORMATTED.format(validation_error=validation_error)

        if not suggestions:
            return error_message

        suggestion_parts = []
        for table, cols in suggestions.items():
            if cols:
                cols_str = ', '.join(cols[:10])
                suggestion_parts.append(f"Table '{table}' has columns: {cols_str}")

        if suggestion_parts:
            error_message += "\n\n💡 Available columns:\n" + "\n".join(suggestion_parts)

        return error_message

    def _build_validation_error_response(
            self,
            question: str,
            generated_sql: str,
            filename: str,
            content: bytes,
            execution_time: float,
            error_message: str,
            validation_error: str,
            suggestions: Optional[Dict]
    ) -> DetailedResponse:
        """
        Build detailed response for validation errors.
        
        Args:
            question (str): User's question
            generated_sql (str): Generated SQL
            filename (str): File name
            content (bytes): File content
            execution_time (float): Execution time in ms
            error_message (str): Formatted error message
            validation_error (str): Base validation error
            suggestions (Optional[Dict]): Column suggestions
            
        Returns:
            DetailedResponse: Response object with validation error details
        """
        return DetailedResponse(
            success=False,
            message="Query validation failed",
            data={
                "question": question,
                "generated_sql": generated_sql,
                "results": [],
                "row_count": 0,
                "execution_time_ms": execution_time,
                "database_type": "sqlite",
                "filename": filename,
                "file_size": len(content),
                "tables_used": conn_utils.extract_tables_from_sql(generated_sql),
                "safety_warning": False,
                "execution_blocked": False,
                "validation_error": True,
                "error_message": error_message
            },
            error_code=ERROR_QUERY_VALIDATION_ERROR,
            details={"validation_error": validation_error, "suggestions": suggestions}
        )

    def _build_helpful_error_message(self, error_msg: str, schema_for_analysis: Optional[Dict]) -> str:
        """
        Build helpful error message with column suggestions.
        
        Args:
            error_msg (str): Original error message
            schema_for_analysis (Optional[Dict]): Optional schema for suggestions
            
        Returns:
            str: Enhanced error message with suggestions
        """
        column_match = re.search(r"no such column:\s*(\w+)", error_msg, re.IGNORECASE)

        if not column_match or not schema_for_analysis:
            return error_msg

        suggestions_parts = []
        for table_name, table_schema in schema_for_analysis.get("tables", {}).items():
            columns = self.validator.get_table_columns(table_name, schema_for_analysis)
            if columns:
                suggestions_parts.append(f"Table '{table_name}' has columns: {', '.join(columns[:10])}")

        if suggestions_parts:
            return ERROR_WITH_COLUMN_SUGGESTIONS_TEMPLATE.format(
                error_msg=error_msg,
                columns="\n".join(suggestions_parts)
            )

        return error_msg

    def execute_safe_query(
            self,
            generated_sql: str,
            temp_file_path: str,
            question: str,
            filename: str,
            content: bytes,
            start_time: float,
            schema_for_analysis: Optional[Dict] = None
    ) -> DetailedResponse:
        """
        Execute safe queries (SELECT, etc.).
        
        Args:
            generated_sql (str): Generated SQL query
            temp_file_path (str): Path to temporary SQLite file
            question (str): User's question
            filename (str): SQLite filename
            content (bytes): File content bytes
            start_time (float): Start time for execution timing
            schema_for_analysis (Optional[Dict]): Optional schema for validation
            
        Returns:
            DetailedResponse: Response object with query results
        """
        # Validate query against schema if schema is provided
        if schema_for_analysis:
            is_valid, validation_error, suggestions = self.validator.validate_query_against_schema(
                generated_sql, schema_for_analysis
            )
            if not is_valid and validation_error:
                execution_time = (time.time() - start_time) * 1000
                error_message = self._build_validation_error_message(validation_error, suggestions)

                return self._build_validation_error_response(
                    question, generated_sql, filename, content,
                    execution_time, error_message, validation_error, suggestions
                )

        conn = sqlite3.connect(temp_file_path)
        conn.row_factory = sqlite3.Row

        try:
            cursor = conn.cursor()
            cursor.execute(generated_sql)

            if generated_sql.strip().upper().startswith('SELECT'):
                results = [dict(row) for row in cursor.fetchall()]
                row_count = len(results)
            else:
                results = []
                row_count = cursor.rowcount

            conn.commit()
            execution_time = (time.time() - start_time) * 1000

            return DetailedResponse(
                success=True,
                message="Query generated and executed successfully",
                data={
                    "question": question,
                    "generated_sql": generated_sql,
                    "results": results,
                    "row_count": row_count,
                    "execution_time_ms": execution_time,
                    "database_type": "sqlite",
                    "filename": filename,
                    "file_size": len(content),
                    "tables_used": conn_utils.extract_tables_from_sql(generated_sql),
                    "safety_warning": False,
                    "execution_blocked": False
                }
            )
        except sqlite3.OperationalError as e:
            # Database error - provide helpful error message
            error_msg = str(e)
            execution_time = (time.time() - start_time) * 1000
            helpful_message = self._build_helpful_error_message(error_msg, schema_for_analysis)

            return DetailedResponse(
                success=False,
                message=ERROR_QUERY_EXECUTION_FAILED,
                data={
                    "question": question,
                    "generated_sql": generated_sql,
                    "results": [],
                    "row_count": 0,
                    "execution_time_ms": execution_time,
                    "database_type": "sqlite",
                    "filename": filename,
                    "file_size": len(content),
                    "tables_used": conn_utils.extract_tables_from_sql(generated_sql),
                    "safety_warning": False,
                    "execution_blocked": False,
                    "error_message": helpful_message
                },
                error_code=ERROR_QUERY_EXECUTION_ERROR,
                details={"error": error_msg}
            )
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            return DetailedResponse(
                success=False,
                message=f"{ERROR_QUERY_EXECUTION_FAILED}: {str(e)}",
                data={
                    "question": question,
                    "generated_sql": generated_sql,
                    "results": [],
                    "row_count": 0,
                    "execution_time_ms": execution_time,
                    "database_type": "sqlite",
                    "filename": filename,
                    "file_size": len(content),
                    "tables_used": conn_utils.extract_tables_from_sql(generated_sql),
                    "safety_warning": False,
                    "execution_blocked": False
                },
                error_code=ERROR_QUERY_EXECUTION_ERROR,
                details={"error": str(e)}
            )
        finally:
            conn.close()


__all__ = ['SQLiteResponseBuilder']
