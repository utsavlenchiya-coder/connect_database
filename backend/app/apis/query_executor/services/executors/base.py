"""
Base Executor Interface

Abstract base class defining the contract for all database-specific executors.
This follows the Strategy Pattern to enable easy extension and testing.
"""

import logging
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Tuple

from app.apis.connection.schemas import DatabaseConnectionRequest


class ExecutorError(Exception):
    """Custom exception for query execution errors."""

    def __init__(self, message, extra_data=None):
        """
        Initialize ExecutorError exception.
        
        Args:
            message (str): Error message.
            extra_data (Optional[dict]): Additional error data.
        """
        super().__init__(message)
        self.extra_data = extra_data or {}


class BaseExecutor(ABC):
    """
    Abstract base class for database-specific query executors.
    
    All database executors must implement this interface to ensure
    consistent behavior across different database types.
    """

    def __init__(self):
        """Initialize the executor with logging."""
        self.logger = logging.getLogger(self.__class__.__name__)

    @abstractmethod
    def execute(
            self,
            request: DatabaseConnectionRequest,
            sql_query: str,
            limit: int = 100,
            bypass_safety_checks: bool = False,
            dry_run: bool = False
    ) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """
        Execute a query on the database and return formatted results.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request.
            sql_query (str): SQL query to execute.
            limit (int): Maximum number of rows to return.
            bypass_safety_checks (bool): If True, bypass safety checks.
            dry_run (bool): If True, execute in sandbox mode without committing changes.
            
        Returns:
            Tuple containing:
                - List of rows as dictionaries
                - List of column names
                - Total row count
                
        Raises:
            DatabaseConnectionException: If query execution fails
            ExecutorError: If query violates safety restrictions
        """
        pass

    def validate_query_safety(
            self,
            sql_query: str,
            database_type,
            bypass_safety_checks: bool = False
    ) -> None:
        """
        Validate query safety and enforce restrictions.
        
        This is a default implementation that can be overridden
        by specific executors for database-specific validation.
        
        Args:
            sql_query (str): SQL query to validate.
            database_type: Type of database.
            bypass_safety_checks (bool): If True, bypass safety checks.
    
        Returns:
            None: Validates query safety, raises exception if validation fails.
    
        Raises:
            ExecutorError: If query violates safety restrictions.
        """
        from app.apis.connection.schemas import DatabaseType
        from app.core.constants import (
            ERROR_UPDATE_RESTRICTED_DISPLAY_SAFETY,
            WARNING_INSERT_ONLY_ALLOWED_DATABASES,
        )

        query_upper = sql_query.strip().upper()

        # Check for DELETE operations - DISPLAY ONLY, NO EXECUTION
        if query_upper.startswith("DELETE") and not bypass_safety_checks:
            raise ExecutorError(
                "DELETE_ANALYSIS_REQUIRED",
                extra_data={"query": sql_query, "database_type": database_type}
            )

        # Check for UPDATE operations - DISPLAY ONLY, NO EXECUTION  
        if query_upper.startswith("UPDATE") and not bypass_safety_checks:
            raise ExecutorError(ERROR_UPDATE_RESTRICTED_DISPLAY_SAFETY)

        # Check for INSERT operations - ALLOWED FOR POSTGRESQL, MYSQL, AND ELASTICSEARCH
        if query_upper.startswith("INSERT"):
            if database_type not in [DatabaseType.POSTGRESQL, DatabaseType.MYSQL, DatabaseType.ELASTICSEARCH]:
                raise ExecutorError(
                    WARNING_INSERT_ONLY_ALLOWED_DATABASES.format(database_type=database_type.value)
                )

        # Allow CREATE/DROP execution, but keep heavier schema-destructive
        # operations behind the existing safety gate.
        ddl_operations = ["ALTER", "TRUNCATE"]
        if any(query_upper.startswith(op) for op in ddl_operations) and not bypass_safety_checks:
            raise ExecutorError(
                "DDL_ANALYSIS_REQUIRED",
                extra_data={"query": sql_query, "database_type": database_type}
            )
