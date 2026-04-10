"""
Cost Service

Pure calculation logic for billing and cost estimation.
Handles pricing calculations for different AI providers.
"""

from typing import Optional

from app.apis.query_generation.schemas.enums import NLPProvider


def estimate_cost(
        provider: NLPProvider,
        prompt_tokens: int,
        completion_tokens: int,
        model: Optional[str] = None
) -> float:
    """
    Estimate API cost based on token usage.
    
    Args:
        provider (NLPProvider): NLP provider
        prompt_tokens (int): Number of prompt tokens
        completion_tokens (int): Number of completion tokens
        model (Optional[str]): Specific model name (optional)
        
    Returns:
        float: Estimated cost in USD
        
    Note:
        These are approximate costs and may not reflect actual pricing.
        Update these values based on current provider pricing.
    """
    # Pricing per 1M tokens (approximate as of 2024-2025)
    pricing = {
        NLPProvider.GROQ: {
            "meta-llama/llama-4-maverick-17b-128e-instruct": {"prompt": 0.00059, "completion": 0.00079},
            "llama-3.1-70b-versatile": {"prompt": 0.00059, "completion": 0.00079},
            "mixtral-8x7b-32768": {"prompt": 0.00024, "completion": 0.00024},
            "default": {"prompt": 0.00059, "completion": 0.00079}
        },
        NLPProvider.GEMINI: {
            "gemini-pro": {"prompt": 0.00025, "completion": 0.0005},
            "gemini-2.5-flash": {"prompt": 0.000075, "completion": 0.0003},
            "default": {"prompt": 0.00025, "completion": 0.0005}
        }
    }

    # Get pricing for provider and model (default to GROQ)
    provider_pricing = pricing.get(provider, pricing[NLPProvider.GROQ])
    model_pricing = provider_pricing.get(model or "default", provider_pricing["default"])

    # Calculate cost
    prompt_cost = (prompt_tokens / 1000) * model_pricing["prompt"]
    completion_cost = (completion_tokens / 1000) * model_pricing["completion"]

    return round(prompt_cost + completion_cost, 6)


def count_tokens(text: str) -> int:
    """
    Estimate token count for text.
    
    Args:
        text (str): Text to count tokens for
        
    Returns:
        int: Estimated token count
        
    Note:
        This is a rough estimate (~4 characters per token).
        For accurate counts, use provider-specific tokenizers.
    """
    # Rough estimate: ~4 characters per token
    # This varies by language and provider
    return len(text) // 4
