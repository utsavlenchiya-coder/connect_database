"""
Database Connection Routes

This module defines all connection-related API endpoints by combining
endpoint routers organized by functionality.

Router: /api/v1/connection
"""

from app.apis.connection.endpoints import (
    testing_router,
    tables_router,
    schema_router,
    data_router,
    execution_router,
    defaults_router,
)
from fastapi import APIRouter

# Create main router
router = APIRouter()

# Include all endpoint routers
router.include_router(testing_router, tags=["Connection Testing"])
router.include_router(tables_router, tags=["Tables"])
router.include_router(schema_router, tags=["Schema"])
router.include_router(data_router, tags=["Data"])
router.include_router(execution_router, tags=["Query Execution"])
router.include_router(defaults_router, tags=["Configuration"])

__all__ = ['router']
