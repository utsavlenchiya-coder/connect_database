"""
Unit tests for app.apis.query_generation.dependencies module.

Tests dependency injection functions.
"""

import pytest
from app.apis.query_generation.dependencies import get_orchestrator


@pytest.mark.unit
class TestDependencies:
    """Unit tests for dependency injection functions."""

    def test_get_orchestrator(self):
        """Test get_orchestrator returns the orchestration service."""
        orchestrator = get_orchestrator()

        assert orchestrator is not None
        # Should return the singleton instance
        assert orchestrator is get_orchestrator()