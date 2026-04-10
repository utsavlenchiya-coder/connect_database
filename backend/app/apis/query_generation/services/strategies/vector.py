"""
Vector Database Execution Strategy

Handles execution, safety checks, and query formatting for Elasticsearch.
"""

import logging
from typing import Dict, Optional

from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.query_generation.schemas.internal import CoreWorkflowInput
from app.apis.query_generation.services.generation.engine import (
    query_generator_service,
    execute_and_return_results,
    fix_elasticsearch_query_format,
    check_elasticsearch_operations,
    check_elasticsearch_create_index,
)
from app.apis.query_generation.services.strategies.base import BaseExecutionStrategy
from app.apis.query_generation.services.strategies.exceptions import (
    VectorExecutionError,
    VectorConnectionError,
)
from app.core.constants import ERROR_ELASTICSEARCH_QUERY_EXECUTION_FAILED
from app.core.schemas import DetailedResponse

logger = logging.getLogger(__name__)


class VectorExecutionStrategy(BaseExecutionStrategy):
    """
    Execution strategy for Elasticsearch vector database.
    
    Handles:
    - Safety flag detection for Elasticsearch operations
    - Elasticsearch query format fixing
    - Elasticsearch-specific safety warnings (CREATE INDEX, DELETE, UPDATE, INSERT)
    - Elasticsearch query execution
    """

    def __init__(self):
        """Initialize vector execution strategy."""
        self.logger = logger

    def check_safety_flags(
            self,
            query: str,
            conn_request: DatabaseConnectionRequest,
            request_id: str
    ) -> Dict[str, bool]:
        """
        Check for dangerous Elasticsearch operations.
        
        Args:
            query: Generated Elasticsearch query (JSON string)
            conn_request: Database connection request
            request_id: Request identifier for logging
            
        Returns:
            Dictionary with safety flags
        """
        # Check Elasticsearch operations
        is_delete, is_update, is_insert = check_elasticsearch_operations(
            query, request_id, self.logger
        )
        is_create_index = check_elasticsearch_create_index(conn_request, query)

        result = {
            "is_elasticsearch_delete": is_delete,
            "is_elasticsearch_update": is_update,
            "is_elasticsearch_insert": is_insert,
            "is_elasticsearch_create_index": is_create_index,
            "requires_confirmation": is_delete or is_update or is_insert or is_create_index,
            "blocks_execution": is_delete or is_update or is_insert or is_create_index,
        }

        self.logger.info(
            f"[{request_id}] 🔍 Elasticsearch operation checks - "
            f"DELETE: {is_delete}, UPDATE: {is_update}, "
            f"INSERT: {is_insert}, CREATE_INDEX: {is_create_index}"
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
        Check safety restrictions and handle violations for Elasticsearch.
        
        Args:
            query: Generated Elasticsearch query
            explanation: Query explanation
            insert_warning: Optional insert warning dictionary
            workflow_input: Standardized workflow input
            
        Returns:
            DetailedResponse if query is blocked/requires confirmation,
            None if query is safe to execute
        """
        request_id = workflow_input.request_id
        conn_request = workflow_input.conn_request
        safety_flags = self.check_safety_flags(query, conn_request, request_id)

        # Handle Elasticsearch CREATE INDEX
        if safety_flags["is_elasticsearch_create_index"]:
            self.logger.info(
                f"[{request_id}] 📝 CREATE INDEX query detected - "
                f"showing query with warnings and blocking execution"
            )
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

        # Handle other dangerous Elasticsearch operations
        # Note: INSERT operations are now auto-executed, so we don't block them here
        if (safety_flags["is_elasticsearch_delete"] or
                safety_flags["is_elasticsearch_update"]):
            self.logger.info(
                f"[{request_id}] 🛡️ Safety restriction triggered for dangerous Elasticsearch query"
            )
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
        Execute Elasticsearch query.
        
        Args:
            query: Generated Elasticsearch query (JSON string)
            explanation: Query explanation
            workflow_input: Standardized workflow input
            
        Returns:
            DetailedResponse with query results
            
        Raises:
            VectorExecutionError: If execution fails
        """
        request_id = workflow_input.request_id

        try:
            self.logger.info(f"[{request_id}] 🔍 Executing Elasticsearch query")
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
            # Catch low-level Elasticsearch errors and re-raise as strategy exception
            self.logger.error(f"[{request_id}] Elasticsearch execution error: {e}", exc_info=True)
            raise VectorExecutionError(
                message=ERROR_ELASTICSEARCH_QUERY_EXECUTION_FAILED.format(error=str(e)),
                original_error=e,
                details={"request_id": request_id, "query": query[:100]},
                error_code="VECTOR_EXECUTION_ERROR"
            )

    def fix_query_format(
            self,
            query: str,
            workflow_input: CoreWorkflowInput
    ) -> str:
        """
        Fix Elasticsearch query format if needed.
        
        Elasticsearch queries are JSON strings that may need format fixes
        before execution.
        
        Args:
            query: Generated Elasticsearch query
            workflow_input: Standardized workflow input
            
        Returns:
            Fixed query string
        """
        request_id = workflow_input.request_id

        original_query = query
        fixed_query = fix_elasticsearch_query_format(
            query,
            workflow_input.question,
            request_id,
            self.logger
        )

        if original_query != fixed_query:
            self.logger.info(f"[{request_id}] 🔧 Applied Elasticsearch query format fix")

        return fixed_query
