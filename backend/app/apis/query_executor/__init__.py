"""
Query Executor Module

This module handles SQL query execution including:
- Query execution and result retrieval
- Safety analysis for DELETE/UPDATE operations
- Result formatting and data export
- Query history and logging
"""

from app.apis.query_executor.routes import router

__all__ = ['router']
