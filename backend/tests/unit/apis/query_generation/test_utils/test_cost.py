"""
Unit tests for app.apis.query_generation.services.analytics.cost module.

Tests cost estimation utilities.
"""

import pytest
from app.apis.query_generation.services.analytics.cost import (
    estimate_cost,
    count_tokens
)
from app.apis.query_generation.schemas.enums import NLPProvider


@pytest.mark.unit
class TestCostEstimation:
    """Unit tests for cost estimation utilities."""
    
    def test_estimate_cost_groq(self):
        """Test estimating cost for Groq provider."""
        cost = estimate_cost(
            provider=NLPProvider.GROQ,
            prompt_tokens=1000,
            completion_tokens=500
        )
        
        assert isinstance(cost, float)
        assert cost >= 0
    
    def test_estimate_cost_gemini(self):
        """Test estimating cost for Gemini provider."""
        cost = estimate_cost(
            provider=NLPProvider.GEMINI,
            prompt_tokens=1000,
            completion_tokens=500
        )
        
        assert isinstance(cost, float)
        assert cost >= 0
    
    def test_estimate_cost_with_model(self):
        """Test estimating cost with specific model."""
        cost = estimate_cost(
            provider=NLPProvider.GROQ,
            prompt_tokens=1000,
            completion_tokens=500,
            model="llama-3.1-70b-versatile"
        )
        
        assert isinstance(cost, float)
        assert cost >= 0
    
    def test_count_tokens_basic(self):
        """Test counting tokens in text."""
        text = "This is a test query for token counting"
        token_count = count_tokens(text)
        
        assert isinstance(token_count, int)
        assert token_count > 0
    
    def test_count_tokens_empty(self):
        """Test counting tokens in empty text."""
        token_count = count_tokens("")
        
        assert isinstance(token_count, int)
        assert token_count == 0
    
    def test_count_tokens_long_text(self):
        """Test counting tokens in long text."""
        text = "A" * 1000  # 1000 characters
        token_count = count_tokens(text)
        
        assert isinstance(token_count, int)
        assert token_count > 0

