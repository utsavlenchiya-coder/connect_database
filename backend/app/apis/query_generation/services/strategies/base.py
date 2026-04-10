"""
Base Strategy Interface

Abstract base class that all database execution strategies must implement.
This defines the contract between core workflow and database-specific logic.
"""

from abc import ABC, abstractmethod
from typing import Dict, Optional

from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.query_generation.schemas.internal import CoreWorkflowInput
from app.core.schemas import DetailedResponse


class BaseExecutionStrategy(ABC):
    """
    Abstract base class for database execution strategies.
    
    Each database type (SQL, Graph, Vector) implements this interface
    to handle database-specific execution, safety checks, and query formatting.
    """

    @abstractmethod
    def check_safety_flags(
            self,
            query: str,
            conn_request: DatabaseConnectionRequest,
            request_id: str
    ) -> Dict[str, bool]:
        """
        Check for dangerous operations and return safety flags.
        
        Args:
            query: Generated query string
            conn_request: Database connection request
            request_id: Request identifier for logging
            
        Returns:
            Dictionary with safety flags:
            - is_dangerous: True if query is dangerous
            - requires_confirmation: True if query requires user confirmation
            - blocks_execution: True if query should be blocked
            - Additional database-specific flags
        """
        pass

    @abstractmethod
    async def check_safety_restrictions(
            self,
            query: str,
            explanation: str,
            insert_warning: Optional[Dict],
            workflow_input: CoreWorkflowInput
    ) -> Optional[DetailedResponse]:
        """
        Check safety restrictions and handle violations.
        
        Args:
            query: Generated query string
            explanation: Query explanation
            insert_warning: Optional insert warning dictionary
            workflow_input: Standardized workflow input
            
        Returns:
            DetailedResponse if query is blocked/requires confirmation,
            None if query is safe to execute
        """
        pass

    @abstractmethod
    async def execute_query(
            self,
            query: str,
            explanation: str,
            workflow_input: CoreWorkflowInput
    ) -> DetailedResponse:
        """
        Execute the query and return results.
        
        Args:
            query: Generated query string
            explanation: Query explanation
            workflow_input: Standardized workflow input
            
        Returns:
            DetailedResponse with query results
            
        Raises:
            StrategyExecutionError: If execution fails
        """
        pass

    def fix_query_format(
            self,
            query: str,
            workflow_input: CoreWorkflowInput
    ) -> str:
        """
        Fix query format if needed (optional).
        
        Some databases (e.g., Elasticsearch) may need query format fixes
        before execution. This method allows strategies to fix format issues.
        
        Args:
            query: Generated query string
            workflow_input: Standardized workflow input
            
        Returns:
            Fixed query string (or original if no fixes needed)
        """
        return query  # Default: no fixes needed
