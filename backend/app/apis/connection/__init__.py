"""
Connection Module

This module handles all database connection-related functionality including:
- Database connection testing and validation
- Schema extraction and analysis
- Connection management
- Support for multiple database types (PostgreSQL, MySQL, SQLite, Neo4j, Elasticsearch)
"""

# Note: We do NOT import router here to avoid circular imports.
# Import router directly from routes module: from app.apis.connection.routes import router

__all__ = []
