"""
Query Executor Services

Business logic for query execution and result processing.
"""

from app.apis.query_executor.services.query_service import QueryService, query_executor

# Backward compatibility alias
QueryExecutor = QueryService

__all__ = [
    'QueryExecutor',
    'query_executor',
]
