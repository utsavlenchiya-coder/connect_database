"""
Connection API Endpoints

This module exports all connection-related API routers organized by functionality.
"""

from app.apis.connection.endpoints.data import router as data_router
from app.apis.connection.endpoints.defaults import router as defaults_router
from app.apis.connection.endpoints.execution import router as execution_router
from app.apis.connection.endpoints.schema import router as schema_router
from app.apis.connection.endpoints.tables import router as tables_router
from app.apis.connection.endpoints.testing import router as testing_router

__all__ = [
    'testing_router',
    'tables_router',
    'schema_router',
    'data_router',
    'execution_router',
    'defaults_router',
]
