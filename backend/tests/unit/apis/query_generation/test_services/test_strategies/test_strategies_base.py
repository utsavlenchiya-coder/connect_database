"""
Unit tests for app.apis.query_generation.services.strategies.base module.

Tests BaseExecutionStrategy functionality.
"""

import pytest
from app.apis.query_generation.services.strategies.base import BaseExecutionStrategy


@pytest.mark.unit
class TestBaseExecutionStrategy:
    """Unit tests for BaseExecutionStrategy."""
    
    def test_base_strategy_is_abstract(self):
        """Test that BaseExecutionStrategy is an abstract class."""
        # Should not be able to instantiate directly
        with pytest.raises(TypeError):
            BaseExecutionStrategy()
    
    def test_base_strategy_has_required_methods(self):
        """Test that BaseExecutionStrategy defines required abstract methods."""
        # Check for abstract methods
        assert hasattr(BaseExecutionStrategy, 'execute_query')
        assert hasattr(BaseExecutionStrategy, 'check_safety_flags')
        assert hasattr(BaseExecutionStrategy, 'check_safety_restrictions')
        assert hasattr(BaseExecutionStrategy, 'fix_query_format')
    
    def test_base_strategy_fix_query_format_default(self):
        """Test default fix_query_format implementation."""
        # Create a concrete implementation for testing
        class ConcreteStrategy(BaseExecutionStrategy):
            async def execute_query(self, *args, **kwargs):
                pass
            
            def check_safety_flags(self, *args, **kwargs):
                return {}
            
            def check_safety_restrictions(self, *args, **kwargs):
                return None
        
        strategy = ConcreteStrategy()
        
        # Default implementation should return query as-is
        query = "SELECT * FROM users"
        result = strategy.fix_query_format(query, None)
        
        assert result == query

    def test_get_strategy_known_types(self):
        """Test get_strategy for known database types."""
        from app.apis.query_generation.services.strategies import get_strategy, SqlExecutionStrategy, GraphExecutionStrategy, VectorExecutionStrategy

        # Test known types
        assert isinstance(get_strategy("postgresql"), SqlExecutionStrategy)
        assert isinstance(get_strategy("mysql"), SqlExecutionStrategy)
        assert isinstance(get_strategy("sqlite"), SqlExecutionStrategy)
        assert isinstance(get_strategy("neo4j"), GraphExecutionStrategy)
        assert isinstance(get_strategy("elasticsearch"), VectorExecutionStrategy)

    def test_get_strategy_unknown_type(self):
        """Test get_strategy for unknown database type falls back to SqlExecutionStrategy."""
        from app.apis.query_generation.services.strategies import get_strategy, SqlExecutionStrategy

        strategy = get_strategy("unknown")
        assert isinstance(strategy, SqlExecutionStrategy)

    def test_get_strategy_none_input(self):
        """Test get_strategy with None input."""
        from app.apis.query_generation.services.strategies import get_strategy, SqlExecutionStrategy

        strategy = get_strategy(None)
        assert isinstance(strategy, SqlExecutionStrategy)

    def test_get_strategy_case_insensitive(self):
        """Test get_strategy is case insensitive."""
        from app.apis.query_generation.services.strategies import get_strategy, SqlExecutionStrategy

        strategy = get_strategy("PostgreSQL")
        assert isinstance(strategy, SqlExecutionStrategy)

