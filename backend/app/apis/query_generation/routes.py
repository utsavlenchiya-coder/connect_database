"""
Query Generation Module Routes

This module defines all query generation-related API endpoints by combining
endpoint routers organized by functionality.

Router: /api/v1/query-generation
"""

from fastapi import APIRouter

from app.apis.query_generation.endpoints import (
    generation_router,
    execution_router,
    validation_router,
    config_router,
)

# Create single consolidated router
router = APIRouter()

# Include all endpoint routers
router.include_router(generation_router, tags=["Query Generation"])
router.include_router(execution_router, tags=["Query Execution"])
router.include_router(validation_router, tags=["Query Validation"])
router.include_router(config_router, tags=["Configuration"])

# Export all routers
__all__ = ["router"]
