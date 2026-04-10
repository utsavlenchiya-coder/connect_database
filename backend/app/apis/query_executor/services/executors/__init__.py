"""
Query Executors Package

This package contains database-specific query executor implementations
following the Strategy Pattern for extensibility and maintainability.
"""

from app.apis.query_executor.services.executors.base import BaseExecutor, ExecutorError
from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
from app.apis.query_executor.services.executors.mysql import MySQLExecutor
from app.apis.query_executor.services.executors.neo4j import Neo4jExecutor
from app.apis.query_executor.services.executors.postgres import PostgresExecutor
from app.apis.query_executor.services.executors.sqlite import SQLiteExecutor

__all__ = [
    'BaseExecutor',
    'ExecutorError',
    'PostgresExecutor',
    'MySQLExecutor',
    'SQLiteExecutor',
    'Neo4jExecutor',
    'ElasticsearchExecutor',
]
