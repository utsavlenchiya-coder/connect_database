"""
Driver registry utilities for the connection module.

Provides a lightweight plugin mechanism so database drivers can
self-register without requiring changes to the connection manager.
"""

from typing import Dict, Type

from app.apis.connection.drivers.driver_base import BaseDatabaseService
from app.apis.connection.schemas import DatabaseType

# Internal registry mapping DatabaseType -> driver class
_DRIVER_REGISTRY: Dict[DatabaseType, Type[BaseDatabaseService]] = {}


def register_driver(database_type: DatabaseType):
    """
    Class decorator to register a database driver for a specific database type.

    Args:
        database_type (DatabaseType): The database type this driver supports.
    """

    def decorator(cls: Type[BaseDatabaseService]):
        _DRIVER_REGISTRY[database_type] = cls
        return cls

    return decorator


def get_registered_driver_classes() -> Dict[DatabaseType, Type[BaseDatabaseService]]:
    """
    Get a copy of the registered driver classes keyed by database type.

    Returns:
        Dict[DatabaseType, Type[BaseDatabaseService]]: Registered driver classes.
    """
    return dict(_DRIVER_REGISTRY)


__all__ = ["register_driver", "get_registered_driver_classes"]

