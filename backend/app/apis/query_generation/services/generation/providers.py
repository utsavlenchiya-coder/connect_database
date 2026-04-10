"""
LLM Factory Service

Client creation and validation for AI providers.
Centralizes how we connect to AI providers (Groq, Gemini, OpenAI).
"""

import logging
from typing import Optional, Dict, Any, Union

import httpx
from app.ai.llm.gemini_client import GeminiClient
from app.ai.llm.groq_client import GroqClient
from app.ai.llm.openai_client import OpenAIClient
from app.apis.query_generation.schemas.enums import NLPProvider, QueryType
from app.core.constants import (
    ERROR_INVALID_API_KEY_CHECK,
    ERROR_INVALID_MODEL_NAME,
    ERROR_INVALID_MODEL_NAME_REASON,
    ERROR_INVALID_ENDPOINT_MODEL,
    ERROR_FAILED_TO_CONNECT_API,
    ERROR_VALIDATING_MODEL_CONFIG,
    REASON_VALID_API_KEY_MISSING_CONTENTS_FIELD,
    REASON_VALID_API_KEY_400_ENDPOINT_EXISTS,
    REASON_VALID_API_KEY_MISSING_MODEL_FIELD,
    REASON_VALID_API_KEY_ENDPOINT_EXISTS,
    REASON_UNAUTHORIZED_INVALID_API_KEY,
    SUCCESS_API_KEY_VALIDATED_SUCCESS,
    WARNING_COULD_NOT_PARSE_ERROR_RESPONSE,
)
from app.core.settings import settings

logger = logging.getLogger(__name__)


def get_nlp_client(provider: Union[NLPProvider, str] = None, model_config: Optional[Dict[str, Any]] = None):
    """
    Get NLP client instance based on provider.
    
    Args:
        provider (Union[NLPProvider, str], optional): NLP provider (groq, gemini, or openai). If None, uses settings.AI_PROVIDER
        model_config (Optional[Dict[str, Any]]): Optional model configuration dict with keys:
            - provider (str): groq/gemini/openai
            - model_name (str): Model name
            - api_key (str): API key
            If provided, overrides .env settings. Temperature fixed at 0.7, max_tokens fixed at 8000.
        
    Returns:
        Union[GroqClient, GeminiClient, OpenAIClient]: NLP client instance (GroqClient, GeminiClient, or OpenAIClient)
        
    Raises:
        ValueError: If provider is not supported
        
    Example:
        >>> client = get_nlp_client(NLPProvider.GROQ)
        >>> client = get_nlp_client("groq")
        >>> client = get_nlp_client("openai")
        >>> client = get_nlp_client()  # Uses settings.AI_PROVIDER (defaults to Groq)
        >>> # With model_config (overrides .env)
        >>> config = {"provider": "groq", "model_name": "llama-3.3-70b-versatile", "api_key": "key"}
        >>> client = get_nlp_client(model_config=config)
    """
    # If model_config is provided, use it (takes precedence over provider parameter)
    if model_config:
        provider_str = model_config.get("provider", "").lower() if model_config.get("provider") else ""
        model_name = model_config.get("model_name", "") or model_config.get("modelName",
                                                                            "")  # Support both snake_case and camelCase
        api_key = model_config.get("api_key", "") or model_config.get("apiKey",
                                                                      "")  # Support both snake_case and camelCase

        # Log for debugging
        logger.debug(
            f"get_nlp_client: Extracted from model_config - provider={provider_str}, model_name={model_name}, api_key_length={len(api_key) if api_key else 0}")

        if not provider_str or not model_name or not api_key:
            error_msg = f"model_config must contain provider, model_name, and api_key. Got: provider={provider_str}, model_name={model_name}, api_key={'***' if api_key else 'MISSING'}"
            logger.error(f"get_nlp_client validation failed: {error_msg}")
            logger.error(
                f"model_config keys: {list(model_config.keys()) if isinstance(model_config, dict) else 'not a dict'}")
            raise ValueError(error_msg)

        if provider_str not in ["groq", "gemini", "openai"]:
            raise ValueError(f"Unsupported provider in model_config: {provider_str}. Supported: groq, gemini, openai")

        # Build config dict with fixed temperature and max_tokens
        config = {
            'models': {
                provider_str: {
                    'api_key': api_key,
                    'model': model_name,
                    'max_tokens': 8000,  # Fixed value
                    'temperature': 0.7,  # Fixed value
                    'max_retries': settings.DEFAULT_MAX_RETRIES
                }
            }
        }

        # Initialize client with provided config
        if provider_str == "groq":
            return GroqClient(config=config)
        elif provider_str == "gemini":
            return GeminiClient(config=config)
        elif provider_str == "openai":
            return OpenAIClient(config=config)
        else:
            raise ValueError(f"Unsupported provider: {provider_str}")

    # Fallback to .env-based configuration (legacy)
    # Use configured provider if none specified
    if provider is None:
        provider = settings.AI_PROVIDER.lower()

    # Convert string to lowercase if needed
    if isinstance(provider, str):
        provider = provider.lower()
        if provider not in ["gemini", "groq", "openai", "chatgpt"]:
            raise ValueError(f"Unsupported provider: {provider}. Supported providers: gemini, groq, openai")
    else:
        # Convert enum to string
        provider = provider.value.lower()

    # Get client based on provider (uses .env settings)
    if provider == "groq":
        return GroqClient()
    elif provider == "gemini":
        return GeminiClient()
    elif provider in ["openai", "chatgpt"]:
        return OpenAIClient()
    else:
        raise ValueError(f"Unsupported provider: {provider}. Supported providers: gemini, groq, openai")


def validate_provider(provider: str) -> bool:
    """Validate if provider is supported.
    
    Checks if the provided provider name is in the list of supported
    NLP providers.
    
    Args:
        provider (str): Provider name string to validate.
        
    Returns:
        bool: True if provider is supported, False otherwise.
        
    Note:
        Currently only validates against a hardcoded list. Consider updating
        to use NLPProvider enum for consistency.
    """
    supported = ["gemini"]
    return provider.lower() in supported


def validate_query_type(query_type: str) -> bool:
    """Validate if query type is supported.
    
    Validates that the query type string is a valid QueryType enum value.
    
    Args:
        query_type (str): Query type name string to validate.
        
    Returns:
        bool: True if query_type is a valid QueryType enum value, False otherwise.
    """
    try:
        QueryType(query_type)
        return True
    except ValueError:
        return False


async def validate_model_config(provider: str, model_name: str, api_key: str) -> Dict[str, Any]:
    """
    Validate API key and model name without sending any prompts or consuming tokens.
    
    Uses POST with empty body {} to trigger validation. This method consumes 0 tokens
    because no actual completion is generated - the API returns an error before the model runs.
    
    Args:
        provider (str): AI provider (groq, gemini, or openai)
        model_name (str): Model name for the selected provider
        api_key (str): API key for the selected provider
        
    Returns:
        Dict[str, Any]: Dict with validation results:
        - valid: bool - Whether the API key and model are valid
        - message: str - Human-readable message
        - details: dict - Additional details (status_code, reason, etc.)
        
    Raises:
        HTTPException: If validation request fails
    """
    provider_lower = provider.lower()

    # Build provider-specific URL and headers
    CONTENT_TYPE_JSON = "application/json"

    if provider_lower == "openai":
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Content-Type": CONTENT_TYPE_JSON,
            "Authorization": f"Bearer {api_key}"
        }
    elif provider_lower == "groq":
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Content-Type": CONTENT_TYPE_JSON,
            "Authorization": f"Bearer {api_key}"
        }
    elif provider_lower == "gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        headers = {
            "Content-Type": CONTENT_TYPE_JSON
        }
    else:
        return {
            "valid": False,
            "message": f"Unsupported provider: {provider}",
            "details": {
                "provider": provider,
                "reason": "Provider not supported"
            }
        }

    try:
        # Send POST with empty body {} - this triggers validation without consuming tokens
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(url, json={}, headers=headers)

            status_code = response.status_code

            # Interpret status codes
            if status_code == 401:
                return {
                    "valid": False,
                    "message": ERROR_INVALID_API_KEY_CHECK,
                    "details": {
                        "provider": provider,
                        "model_name": model_name,
                        "status_code": status_code,
                        "reason": REASON_UNAUTHORIZED_INVALID_API_KEY
                    }
                }
            elif status_code == 400:
                # 400 Bad Request usually means "missing required field" 
                # This is actually GOOD - it means the API key is valid and endpoint exists
                # We need to check the error message to distinguish between missing field vs invalid model
                try:
                    error_data = response.json()
                    error_message = error_data.get("error", {}).get("message", "").lower()
                    error_text = str(error_data).lower()

                    # Check for Gemini-specific errors (contents field)
                    if provider_lower == "gemini":
                        # Check error details structure for more reliable detection
                        error_details = error_data.get("error", {}).get("details", [])
                        error_reason = None
                        for detail in error_details:
                            if isinstance(detail, dict) and detail.get("reason"):
                                error_reason = detail.get("reason", "").upper()
                                break

                        # Check for invalid API key using multiple indicators
                        is_invalid_key = (
                                error_reason == "API_KEY_INVALID" or
                                ("api key" in error_message and "not valid" in error_message) or
                                (
                                            "api key" in error_message and "invalid" in error_message and "contents" not in error_message)
                        )

                        if is_invalid_key:
                            # Invalid API key
                            return {
                                "valid": False,
                                "message": ERROR_INVALID_API_KEY_CHECK,
                                "details": {
                                    "provider": provider,
                                    "model_name": model_name,
                                    "status_code": status_code,
                                    "reason": ERROR_INVALID_API_KEY_CHECK,
                                    "error_reason": error_reason
                                }
                            }
                        elif "contents" in error_message or "contents" in error_text:
                            # Missing contents field = API key is valid, model exists
                            return {
                                "valid": True,
                                "message": "API key and model validated successfully",
                                "details": {
                                    "provider": provider,
                                    "model_name": model_name,
                                    "status_code": status_code,
                                    "reason": REASON_VALID_API_KEY_MISSING_CONTENTS_FIELD
                                }
                            }
                        elif "model" in error_message and "not found" in error_message:
                            # Model not found = API key valid but model doesn't exist
                            return {
                                "valid": False,
                                "message": ERROR_INVALID_MODEL_NAME.format(model_name=model_name),
                                "details": {
                                    "provider": provider,
                                    "model_name": model_name,
                                    "status_code": status_code,
                                    "reason": ERROR_INVALID_MODEL_NAME_REASON
                                }
                            }
                        else:
                            # Other 400 error for Gemini - likely valid (endpoint exists, key might be valid)
                            # Default to valid since 400 usually means missing required field, not invalid key
                            return {
                                "valid": True,
                                "message": SUCCESS_API_KEY_VALIDATED_SUCCESS,
                                "details": {
                                    "provider": provider,
                                    "model_name": model_name,
                                    "status_code": status_code,
                                    "reason": REASON_VALID_API_KEY_400_ENDPOINT_EXISTS,
                                    "error_reason": error_reason
                                }
                            }
                    else:
                        # OpenAI/Groq - check for model field errors
                        if "model" in error_message and ("missing" in error_message or "required" in error_message):
                            # Missing model field = API key is valid, model exists
                            return {
                                "valid": True,
                                "message": "API key and model validated successfully",
                                "details": {
                                    "provider": provider,
                                    "model_name": model_name,
                                    "status_code": status_code,
                                    "reason": REASON_VALID_API_KEY_MISSING_MODEL_FIELD
                                }
                            }
                        elif "model" in error_message and ("invalid" in error_message or "not found" in error_message):
                            # Invalid model = API key valid but model doesn't exist
                            return {
                                "valid": False,
                                "message": ERROR_INVALID_MODEL_NAME.format(model_name=model_name),
                                "details": {
                                    "provider": provider,
                                    "model_name": model_name,
                                    "status_code": status_code,
                                    "reason": ERROR_INVALID_MODEL_NAME_REASON
                                }
                            }
                        else:
                            # Other 400 error - likely valid but need to check
                            return {
                                "valid": True,
                                "message": "API key validated successfully",
                                "details": {
                                    "provider": provider,
                                    "model_name": model_name,
                                    "status_code": status_code,
                                    "reason": REASON_VALID_API_KEY_ENDPOINT_EXISTS
                                }
                            }
                except Exception as e:
                    # Can't parse JSON, but 400 usually means endpoint exists
                    logger.warning(WARNING_COULD_NOT_PARSE_ERROR_RESPONSE.format(provider=provider, error=str(e)))
                    return {
                        "valid": True,
                        "message": "API key validated successfully",
                        "details": {
                            "provider": provider,
                            "model_name": model_name,
                            "status_code": status_code,
                            "reason": "Valid API key (400 error indicates endpoint exists)"
                        }
                    }
            elif status_code == 403:
                return {
                    "valid": False,
                    "message": "API key exists but has insufficient permissions. Please check your API key permissions.",
                    "details": {
                        "provider": provider,
                        "model_name": model_name,
                        "status_code": status_code,
                        "reason": "Forbidden - Insufficient permissions"
                    }
                }
            elif status_code == 404:
                return {
                    "valid": False,
                    "message": ERROR_INVALID_ENDPOINT_MODEL.format(model_name=model_name),
                    "details": {
                        "provider": provider,
                        "model_name": model_name,
                        "status_code": status_code,
                        "reason": "Not Found - Invalid endpoint or model"
                    }
                }
            else:
                # Unexpected status code
                return {
                    "valid": False,
                    "message": f"Unexpected error during validation (status: {status_code}). Please try again.",
                    "details": {
                        "provider": provider,
                        "model_name": model_name,
                        "status_code": status_code,
                        "reason": f"Unexpected status code: {status_code}"
                    }
                }

    except httpx.TimeoutException:
        return {
            "valid": False,
            "message": "Validation request timed out. Please check your internet connection and try again.",
            "details": {
                "provider": provider,
                "model_name": model_name,
                "reason": "Request timeout"
            }
        }
    except httpx.RequestError as e:
        return {
            "valid": False,
            "message": ERROR_FAILED_TO_CONNECT_API.format(provider=provider),
            "details": {
                "provider": provider,
                "model_name": model_name,
                "reason": f"Connection error: {str(e)}"
            }
        }
    except Exception as e:
        logger.error(ERROR_VALIDATING_MODEL_CONFIG.format(error=str(e)), exc_info=True)
        return {
            "valid": False,
            "message": f"Validation failed: {str(e)}",
            "details": {
                "provider": provider,
                "model_name": model_name,
                "reason": f"Unexpected error: {str(e)}"
            }
        }
