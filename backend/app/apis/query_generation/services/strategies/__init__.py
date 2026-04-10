"""
Execution Strategies Package

Database-specific execution strategies following the Strategy Pattern.
Each strategy handles execution, safety checks, and query formatting for its database type.
"""

import logging

from .base import BaseExecutionStrategy
from .graph import GraphExecutionStrategy
from .sql import SqlExecutionStrategy
from .vector import VectorExecutionStrategy

logger = logging.getLogger(__name__)

# Simple dictionary-based strategy factory (pragmatic approach)
# Easy to read, easy to debug, easy for contributors to understand
STRATEGY_MAP = {
    "postgresql": SqlExecutionStrategy,
    "mysql": SqlExecutionStrategy,
    "sqlite": SqlExecutionStrategy,
    "neo4j": GraphExecutionStrategy,
    "elasticsearch": VectorExecutionStrategy,
}


def get_strategy(database_type: str) -> BaseExecutionStrategy:
    """
    Get execution strategy for the given database type.
    
    Uses simple dictionary lookup for O(1) performance.
    Falls back to SqlExecutionStrategy for unknown database types.
    
    Args:
        database_type: Database type string (e.g., "postgresql", "neo4j")
        
    Returns:
        BaseExecutionStrategy instance for the database type
    """
    database_type_lower = database_type.lower() if database_type else ""
    strategy_class = STRATEGY_MAP.get(database_type_lower, SqlExecutionStrategy)

    logger.debug(f"Selected strategy: {strategy_class.__name__} for database: {database_type}")
    return strategy_class()


__all__ = [
    'BaseExecutionStrategy',
    'SqlExecutionStrategy',
    'GraphExecutionStrategy',
    'VectorExecutionStrategy',
    'get_strategy',
    'STRATEGY_MAP',
]
