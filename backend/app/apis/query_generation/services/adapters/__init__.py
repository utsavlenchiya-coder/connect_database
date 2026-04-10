"""
Adapters Package

Input normalization layer that converts different input formats
(API requests, file uploads, etc.) into standardized CoreWorkflowInput.

Following the Adapter Pattern from design patterns.
"""

from .sqlite_adapter import SQLiteAdapter
from .standard import StandardAdapter

__all__ = [
    'StandardAdapter',
    'SQLiteAdapter',
]
