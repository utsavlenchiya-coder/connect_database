"""
Graph Database Execution Strategy

Handles execution, safety checks, and query formatting for Neo4j graph database.
"""

import logging
import re
from typing import Dict, Optional

from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.query_generation.schemas.internal import CoreWorkflowInput
from app.apis.query_generation.services.generation.engine import (
    query_generator_service,
    execute_and_return_results,
)
from app.apis.query_generation.services.strategies.base import BaseExecutionStrategy
from app.apis.query_generation.services.strategies.exceptions import (
    GraphExecutionError,
    GraphConnectionError,
)
from app.core.constants import (
    ERROR_NEO4J_QUERY_EXECUTION_FAILED,
    WARNING_NEO4J_WRITE_OPERATION_DETECTED
)
from app.core.schemas import DetailedResponse

logger = logging.getLogger(__name__)


class GraphExecutionStrategy(BaseExecutionStrategy):
    """
    Execution strategy for Neo4j graph database.
    
    Handles:
    - Safety flag detection for Neo4j write operations
    - Neo4j-specific safety warnings (no WHERE clause, relationship deletion)
    - Neo4j query execution
    """

    def __init__(self):
        """Initialize graph execution strategy."""
        self.logger = logger

    def check_safety_flags(
            self,
            query: str,
            conn_request: DatabaseConnectionRequest,
            request_id: str
    ) -> Dict[str, bool]:
        """
        Check for dangerous Neo4j operations.
        
        Args:
            query: Generated Cypher query
            conn_request: Database connection request
            request_id: Request identifier for logging
            
        Returns:
            Dictionary with safety flags
        """
        query_upper = query.strip().upper()

        # Neo4j write operations
        neo4j_write_ops = ["CREATE", "DELETE", "MERGE", "SET", "REMOVE", "DETACH"]
        starts_with_write = any(query_upper.startswith(op) for op in neo4j_write_ops)
        contains_write = any(
            re.search(rf'\b{re.escape(op)}\b', query_upper) is not None
            for op in neo4j_write_ops
        )
        is_write_op = starts_with_write or contains_write

        result = {
            "is_neo4j_write_op": is_write_op,
            "requires_confirmation": is_write_op,
            "blocks_execution": False,  # Neo4j write ops require confirmation, not blocking
        }

        self.logger.info(
            f"[{request_id}] 🔍 Neo4j query check - is_write_operation: {is_write_op}"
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
        Check safety restrictions and handle violations for Neo4j.
        
        Args:
            query: Generated Cypher query
            explanation: Query explanation
            insert_warning: Optional insert warning dictionary
            workflow_input: Standardized workflow input
            
        Returns:
            DetailedResponse if query requires confirmation,
            None if query is safe to execute
        """
        request_id = workflow_input.request_id
        conn_request = workflow_input.conn_request
        safety_flags = self.check_safety_flags(query, conn_request, request_id)

        # Handle Neo4j write operations
        if safety_flags["is_neo4j_write_op"]:
            self.logger.info(
                WARNING_NEO4J_WRITE_OPERATION_DETECTED.format(request_id=request_id)
            )
            return query_generator_service.handle_neo4j_write_warning(
                query, explanation, workflow_input.start_time,
                insert_warning, workflow_input.schema, conn_request
            )

        return None

    async def execute_query(
            self,
            query: str,
            explanation: str,
            workflow_input: CoreWorkflowInput
    ) -> DetailedResponse:
        """
        Execute Neo4j query.
        
        Args:
            query: Generated Cypher query
            explanation: Query explanation
            workflow_input: Standardized workflow input
            
        Returns:
            DetailedResponse with query results
            
        Raises:
            GraphExecutionError: If execution fails
        """
        request_id = workflow_input.request_id

        try:
            self.logger.info(f"[{request_id}] 🔷 Executing Neo4j query")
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
            # Catch low-level Neo4j errors and re-raise as strategy exception
            self.logger.error(f"[{request_id}] Neo4j execution error: {e}", exc_info=True)
            raise GraphExecutionError(
                message=ERROR_NEO4J_QUERY_EXECUTION_FAILED.format(error=str(e)),
                original_error=e,
                details={"request_id": request_id, "query": query[:100]},
                error_code="GRAPH_EXECUTION_ERROR"
            )

    def fix_query_format(
            self,
            query: str,
            workflow_input: CoreWorkflowInput
    ) -> str:
        """
        Fix Neo4j query format if needed.
        
        Neo4j queries (Cypher) typically don't need format fixes,
        but this method allows for future Cypher-specific formatting if needed.
        
        Args:
            query: Generated Cypher query
            workflow_input: Standardized workflow input
            
        Returns:
            Fixed query string (or original if no fixes needed)
        """
        # Cypher queries don't typically need format fixes
        return query
