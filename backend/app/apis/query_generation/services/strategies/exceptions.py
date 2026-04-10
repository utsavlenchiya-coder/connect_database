"""
Strategy Execution Exceptions

Unified exception hierarchy for strategy execution errors.
This allows core workflow to handle errors consistently without
knowing about database-specific exception types.
"""


class StrategyExecutionError(Exception):
    """Base exception for all strategy execution errors.
    
    All database-specific errors should be caught and re-raised
    as this exception (or a subclass) to maintain consistent
    error handling in the core workflow.
    
    Attributes:
        message: User-friendly error message.
        original_error: Original exception that caused this error.
        details: Additional error details dictionary.
        error_code: Error code for API responses.
    """

    def __init__(self, message: str, original_error: Exception = None, details: dict = None, error_code: str = None):
        """Initialize strategy execution error.
        
        Args:
            message: User-friendly error message.
            original_error: Original exception that caused this error.
            details: Additional error details.
            error_code: Optional error code for API responses.
        """
        super().__init__(message)
        self.message = message
        self.original_error = original_error
        self.details = details or {}
        self.error_code = error_code or "STRATEGY_EXECUTION_ERROR"

    def __str__(self):
        if self.original_error:
            return f"{self.message} (Original: {self.original_error})"
        return self.message


class SqlExecutionError(StrategyExecutionError):
    """Exception for SQL database execution errors."""
    pass


class SqlConnectionError(SqlExecutionError):
    """Exception for SQL database connection errors."""
    pass


class SqlQueryError(SqlExecutionError):
    """Exception for SQL query execution errors."""
    pass


class SqlSchemaError(SqlExecutionError):
    """Exception for SQL schema-related errors."""
    pass


class GraphExecutionError(StrategyExecutionError):
    """Exception for graph database (Neo4j) execution errors."""
    pass


class GraphConnectionError(GraphExecutionError):
    """Exception for Neo4j connection errors."""
    pass


class VectorExecutionError(StrategyExecutionError):
    """Exception for vector database (Elasticsearch) execution errors."""
    pass


class VectorConnectionError(VectorExecutionError):
    """Exception for Elasticsearch connection errors."""
    pass
