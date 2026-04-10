"""
SQL Execution Strategy

Handles execution, safety checks, and query formatting for SQL databases:
PostgreSQL, MySQL, SQLite
"""

import logging
import re
from typing import Dict, Optional, Set

from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.query_generation.schemas.internal import CoreWorkflowInput
from app.apis.query_generation.services.execution.sqlite_executor import (
    handle_sqlite_query_execution,
)
from app.apis.query_generation.services.generation.engine import (
    execute_and_return_results,
    query_generator_service,
)
from app.apis.query_generation.services.strategies.base import BaseExecutionStrategy
from app.apis.query_generation.services.strategies.exceptions import (
    SqlExecutionError,
    SqlConnectionError,
    SqlQueryError,
)
from app.core.constants import ERROR_QUERY_EXECUTION_FAILED_GENERIC
from app.core.schemas import DetailedResponse

logger = logging.getLogger(__name__)


class SqlExecutionStrategy(BaseExecutionStrategy):
    """
    Execution strategy for SQL databases (PostgreSQL, MySQL, SQLite).
    
    Handles:
    - Safety flag detection for SQL operations
    - Safety restriction handling (UPDATE warnings, dangerous operations)
    - Query execution for standard SQL and SQLite file-based databases
    """

    def __init__(self):
        """Initialize SQL execution strategy."""
        self.logger = logger

    @staticmethod
    def _is_simple_auto_executable_insert(query: str, insert_warning: Optional[Dict]) -> bool:
        """Return True for simple INSERT ... VALUES statements that are safe to auto-execute.

        This intentionally keeps the rule narrow:
        - single statement only
        - INSERT ... VALUES only
        - no INSERT ... SELECT
        - no backend insert warnings about missing required data
        """
        query_stripped = query.strip()
        query_upper = query_stripped.upper()

        if not query_upper.startswith("INSERT"):
            return False

        if insert_warning and insert_warning.get("has_warning"):
            return False

        query_without_trailing_semicolon = re.sub(r";\s*$", "", query_stripped)

        if ";" in query_without_trailing_semicolon:
            return False

        if not re.search(r"\bVALUES\s*\(", query_without_trailing_semicolon, re.IGNORECASE):
            return False

        if re.search(r"\bINSERT\s+INTO\b[\s\S]*\bSELECT\b", query_without_trailing_semicolon, re.IGNORECASE):
            return False

        return True

    def check_safety_flags(
            self,
            query: str,
            conn_request: DatabaseConnectionRequest,
            request_id: str
    ) -> Dict[str, bool]:
        """
        Check for dangerous SQL operations.
        
        Args:
            query: Generated SQL query
            conn_request: Database connection request
            request_id: Request identifier for logging
            
        Returns:
            Dictionary with safety flags
        """
        query_upper = query.strip().upper()

        # SQL dangerous operations
        dangerous_ops = ["DELETE", "UPDATE", "ALTER", "TRUNCATE"]
        is_dangerous = query_upper.startswith(tuple(dangerous_ops))

        # Check for UPDATE specifically (requires confirmation)
        is_update = query_upper.startswith("UPDATE")

        result = {
            "is_dangerous_sql": is_dangerous,
            "is_update_query": is_update,
            "requires_confirmation": is_update or is_dangerous,
            "blocks_execution": False,  # SQL queries are shown with warnings, not blocked
        }

        self.logger.info(
            f"[{request_id}] 🔍 SQL safety check - dangerous: {is_dangerous}, "
            f"update: {is_update}"
        )

        return result

    async def check_safety_restrictions(
            self,
            query: str,
            explanation: str,
            insert_warning: Optional[Dict],
            workflow_input: CoreWorkflowInput
    ) -> Optional[DetailedResponse]:
        """
        Check safety restrictions and handle violations for SQL databases.
        
        Args:
            query: Generated SQL query
            explanation: Query explanation
            insert_warning: Optional insert warning dictionary
            workflow_input: Standardized workflow input
            
        Returns:
            DetailedResponse if query requires confirmation/warning,
            None if query is safe to execute
        """
        request_id = workflow_input.request_id
        conn_request = workflow_input.conn_request
        db_type = str(conn_request.database_type).lower()

        if db_type in {"postgresql", "mysql"} and self._is_simple_auto_executable_insert(query, insert_warning):
            self.logger.info(
                f"[{request_id}] Simple INSERT detected with no required-column warnings - allowing direct execution"
            )
            return None

        safety_flags = self.check_safety_flags(query, conn_request, request_id)

        # Handle UPDATE queries with warning and confirmation
        if safety_flags["is_update_query"]:
            self.logger.info(f"[{request_id}] ⚠️ UPDATE query detected - showing warning with confirmation required")
            from app.apis.query_generation.schemas.requests import GenerateAndExecuteRequest
            # Build connection dict from conn_request to satisfy validation
            conn_dict = {
                "database_type": conn_request.database_type.value if hasattr(
                    conn_request.database_type, 'value'
                ) else str(conn_request.database_type),
                "host": conn_request.host,
                "username": conn_request.username,
                "database": conn_request.database
            }
            request = GenerateAndExecuteRequest(
                connection=conn_dict,  # Minimal connection dict for validation
                question=workflow_input.question,
                limit=workflow_input.limit,
                provider=workflow_input.provider,
                ai_model_config=workflow_input.model_config
            )
            return query_generator_service.handle_update_warning(
                query, conn_request, workflow_input.schema, explanation,
                request, workflow_input.start_time, insert_warning
            )

        # Handle other dangerous operations (DELETE, CREATE, DROP, etc.)
        if safety_flags["is_dangerous_sql"]:
            self.logger.info(f"[{request_id}] 🛡️ Safety restriction triggered for dangerous SQL query")
            from app.apis.query_generation.schemas.requests import GenerateAndExecuteRequest
            # Build connection dict from conn_request to satisfy validation
            conn_dict = {
                "database_type": conn_request.database_type.value if hasattr(
                    conn_request.database_type, 'value'
                ) else str(conn_request.database_type),
                "host": conn_request.host,
                "username": conn_request.username,
                "database": conn_request.database
            }
            request = GenerateAndExecuteRequest(
                connection=conn_dict,  # Minimal connection dict for validation
                question=workflow_input.question,
                limit=workflow_input.limit,
                provider=workflow_input.provider,
                ai_model_config=workflow_input.model_config
            )
            return await query_generator_service.handle_safety_block(
                query, conn_request, workflow_input.schema, explanation,
                request, workflow_input.start_time, insert_warning
            )

        return None

    async def execute_query(
            self,
            query: str,
            explanation: str,
            workflow_input: CoreWorkflowInput
    ) -> DetailedResponse:
        """
        Execute SQL query.
        
        Routes to appropriate execution method based on whether it's SQLite
        (file-based) or standard SQL (connection-based).
        
        Args:
            query: Generated SQL query
            explanation: Query explanation
            workflow_input: Standardized workflow input
            
        Returns:
            DetailedResponse with query results
            
        Raises:
            SqlExecutionError: If execution fails
        """
        request_id = workflow_input.request_id

        try:
            if workflow_input.temp_file_path:
                # SQLite file-based execution
                self.logger.info(f"[{request_id}] 🗄️ Executing SQLite query")
                model_config_dict = workflow_input.model_config.dict() if workflow_input.model_config else None
                return await handle_sqlite_query_execution(
                    generated_query=query,
                    explanation=explanation,
                    temp_file_path=workflow_input.temp_file_path,
                    provider=workflow_input.provider,
                    limit=workflow_input.limit,
                    schema=workflow_input.schema,
                    file_info=workflow_input.file_info,
                    start_time=workflow_input.start_time,
                    request_id=request_id,
                    logger=self.logger,
                    question=workflow_input.question,
                    model_config=model_config_dict
                )
            else:
                # Standard SQL execution (PostgreSQL, MySQL)
                self.logger.info(f"[{request_id}] ⚡ Executing SQL query")
                from app.apis.query_generation.schemas.requests import GenerateAndExecuteRequest
                # Build connection dict from conn_request to satisfy validation
                conn_dict = {
                    "database_type": workflow_input.conn_request.database_type.value if hasattr(
                        workflow_input.conn_request.database_type, 'value'
                    ) else str(workflow_input.conn_request.database_type),
                    "host": workflow_input.conn_request.host,
                    "username": workflow_input.conn_request.username,
                    "database": workflow_input.conn_request.database
                }
                request = GenerateAndExecuteRequest(
                    connection=conn_dict,  # Minimal connection dict for validation
                    question=workflow_input.question,
                    limit=workflow_input.limit,
                    provider=workflow_input.provider,
                    ai_model_config=workflow_input.model_config
                )
                return await execute_and_return_results(
                    request_id,
                    query,
                    explanation,
                    workflow_input.conn_request,
                    workflow_input.schema,
                    request,
                    workflow_input.start_time,
                    self.logger
                )

        except Exception as e:
            # Catch low-level database errors and re-raise as strategy exception
            self.logger.error(f"[{request_id}] SQL execution error: {e}", exc_info=True)
            raise SqlExecutionError(
                message=ERROR_QUERY_EXECUTION_FAILED_GENERIC.format(error=str(e)),
                original_error=e,
                details={"request_id": request_id, "query": query[:100]},
                error_code="SQL_EXECUTION_ERROR"
            )

    def fix_query_format(
            self,
            query: str,
            workflow_input: CoreWorkflowInput
    ) -> str:
        """
        Fix SQL query format if needed.
        
        For PostgreSQL, quotes case-sensitive table names (those with capital letters)
        to ensure they match the actual table names in the database.
        
        Args:
            query: Generated SQL query
            workflow_input: Standardized workflow input
            
        Returns:
            Fixed query string (or original if no fixes needed)
        """
        # Only fix PostgreSQL queries (case-sensitive identifiers)
        db_type = workflow_input.conn_request.database_type
        if isinstance(db_type, str):
            db_type_lower = db_type.lower()
        else:
            db_type_lower = str(db_type).lower()
        
        if db_type_lower != "postgresql":
            return query
        
        # Get schema to check for case-sensitive table names
        schema = workflow_input.schema
        if not schema or 'tables' not in schema:
            return query
        
        # Build a set of case-sensitive table names (those with capital letters)
        case_sensitive_tables: Set[str] = set()
        for table_name in schema.get('tables', {}).keys():
            # Check if table name has capital letters (case-sensitive)
            if table_name != table_name.lower():
                case_sensitive_tables.add(table_name.lower())  # Store lowercase for matching
                case_sensitive_tables.add(table_name)  # Store original for replacement
        
        if not case_sensitive_tables:
            return query
        
        # Extract and quote case-sensitive table names in the query
        fixed_query = self._quote_case_sensitive_tables(query, case_sensitive_tables, schema.get('tables', {}))
        
        if fixed_query != query:
            self.logger.info(
                f"[{workflow_input.request_id}] 🔧 Fixed PostgreSQL query: "
                f"quoted case-sensitive table names"
            )
        
        return fixed_query
    
    def _quote_case_sensitive_tables(
            self,
            query: str,
            case_sensitive_tables: Set[str],
            schema_tables: Dict
    ) -> str:
        """
        Quote case-sensitive table names in SQL query.
        
        Args:
            query: SQL query string
            case_sensitive_tables: Set of case-sensitive table names (both original and lowercase)
            schema_tables: Schema tables dictionary to get exact table names
            
        Returns:
            Query with quoted case-sensitive table names
        """
        # Build a mapping of lowercase table names to exact case-sensitive names
        table_name_map = {}
        for schema_table in schema_tables.keys():
            if schema_table != schema_table.lower():
                table_name_map[schema_table.lower()] = schema_table
        
        if not table_name_map:
            return query
        
        # Pattern to match unquoted table identifiers
        # Matches: FROM table, JOIN table, INSERT INTO table, UPDATE table, DELETE FROM table
        # Excludes already quoted identifiers (those starting with ")
        patterns = [
            # SELECT ... FROM table (with optional schema prefix)
            (r'\bFROM\s+(?:"[^"]+"\.)?([a-zA-Z_][a-zA-Z0-9_]*)', 'FROM'),
            # JOIN table (with optional schema prefix)
            (r'\bJOIN\s+(?:"[^"]+"\.)?([a-zA-Z_][a-zA-Z0-9_]*)', 'JOIN'),
            # INSERT INTO table
            (r'\bINTO\s+([a-zA-Z_][a-zA-Z0-9_]*)', 'INTO'),
            # UPDATE table
            (r'\bUPDATE\s+([a-zA-Z_][a-zA-Z0-9_]*)', 'UPDATE'),
            # DELETE FROM table
            (r'\bDELETE\s+FROM\s+([a-zA-Z_][a-zA-Z0-9_]*)', 'DELETE FROM'),
        ]
        
        fixed_query = query
        replacements = []
        
        for pattern, keyword in patterns:
            matches = list(re.finditer(pattern, fixed_query, re.IGNORECASE))
            # Process matches in reverse order to maintain positions
            for match in reversed(matches):
                table_name = match.group(1)
                table_lower = table_name.lower()
                
                # Check if this table name needs quoting
                if table_lower in table_name_map:
                    exact_table_name = table_name_map[table_lower]
                    
                    # Check if already quoted
                    start_pos = match.start(1)
                    if start_pos > 0 and fixed_query[start_pos - 1] == '"':
                        continue  # Already quoted
                    
                    # Check if followed by quote (shouldn't happen, but be safe)
                    end_pos = match.end(1)
                    if end_pos < len(fixed_query) and fixed_query[end_pos] == '"':
                        continue  # Already quoted
                    
                    # Quote the table name
                    quoted_name = f'"{exact_table_name}"'
                    replacements.append((match.start(1), match.end(1), quoted_name))
        
        # Apply replacements in reverse order to maintain positions
        for start, end, replacement in sorted(replacements, reverse=True):
            fixed_query = fixed_query[:start] + replacement + fixed_query[end:]
        
        return fixed_query
