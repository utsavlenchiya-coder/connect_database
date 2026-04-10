"""
Application main module wrapper.

This module re-exports the main application components from the root-level main.py
to allow imports from app.main as expected by the test suite.
"""

import sys
from pathlib import Path

# Add parent directory to path to import from root-level main.py
backend_dir = Path(__file__).parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

# Import from root-level main.py
from main import create_application, app

__all__ = ["create_application", "app"]

