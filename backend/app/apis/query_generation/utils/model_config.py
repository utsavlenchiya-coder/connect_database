"""
Model Configuration Utilities

Centralized utilities for extracting, validating, and normalizing
AI model configuration from various request formats.
"""

import json
import logging
from typing import Optional, Dict, Any, Union
from pydantic import BaseModel

from app.core.settings import settings
from app.core.constants import (
    WARNING_ERROR_EXTRACTING_MODEL_CONFIG,
    WARNING_FAILED_TO_PARSE_MODEL_CONFIG_JSON,
    WARNING_INVALID_MODEL_CONFIG_STRUCTURE,
    WARNING_INVALID_MODEL_CONFIG_VALUES,
    WARNING_UNSUPPORTED_MODEL_CONFIG_TYPE
)

logger = logging.getLogger(__name__)


class AIModelConfig(BaseModel):
    """Standardized AI model configuration.
    
    This model represents a clean, validated configuration that the rest
    of the application can trust without additional parsing.
    
    Attributes:
        provider: AI provider name (e.g., 'groq', 'gemini', 'openai').
        model_name: Model name for the provider.
        api_key: API key for authentication.
    """
    provider: str
    model_name: str
    api_key: str
    
    class Config:
        """Pydantic model configuration.
        
        Attributes:
            frozen: Makes the model immutable after creation.
        """
        frozen = True  # Immutable after creation


class ModelConfigExtractor:
    """Extracts and normalizes AI model configuration from various input formats.
    
    Handles:
    - Pydantic model objects (ModelConfig)
    - Dictionary objects (from JSON)
    - JSON strings (from form data)
    - Environment variable fallbacks
    """
    
    @staticmethod
    def extract_from_request(
        request: Any,
        request_id: Optional[str] = None
    ) -> Optional[AIModelConfig]:
        """
        Extract model configuration from a request object.
        
        Supports requests with:
        - `ai_model_config` attribute (Pydantic model or dict)
        - `model_config` attribute (alias)
        
        Args:
            request: Request object (Pydantic model or dict-like)
            request_id: Optional request ID for logging
            
        Returns:
            AIModelConfig if valid config found, None otherwise
        """
        log_prefix = f"[{request_id}]" if request_id else ""
        
        # Check for ai_model_config attribute (primary)
        if hasattr(request, 'ai_model_config') and request.ai_model_config is not None:
            config = request.ai_model_config
            return ModelConfigExtractor._normalize_config(
                config, log_prefix
            )
        
        # Check for model_config attribute (alias)
        if hasattr(request, 'model_config') and request.model_config is not None:
            config = request.model_config
            return ModelConfigExtractor._normalize_config(
                config, log_prefix
            )
        
        return None
    
    @staticmethod
    def extract_from_json_string(
        json_str: str,
        request_id: Optional[str] = None
    ) -> Optional[AIModelConfig]:
        """
        Extract model configuration from a JSON string.
        
        Used for form data where model_config is passed as a string.
        
        Args:
            json_str: JSON string containing model config
            request_id: Optional request ID for logging
            
        Returns:
            AIModelConfig if valid config found, None otherwise
        """
        log_prefix = f"[{request_id}]" if request_id else ""
        
        if not json_str or not json_str.strip():
            return None
        
        try:
            cleaned_config = json_str.strip()
            config_data = json.loads(cleaned_config)
            return ModelConfigExtractor._normalize_config(
                config_data, log_prefix
            )
        except (json.JSONDecodeError, Exception) as e:
            logger.warning(
                WARNING_FAILED_TO_PARSE_MODEL_CONFIG_JSON.format(
                    request_id=request_id or "unknown",
                    error=e
                )
            )
            if json_str:
                logger.warning(
                    WARNING_ERROR_EXTRACTING_MODEL_CONFIG.format(
                        request_id=request_id or "unknown",
                        error=e
                    )
                )
            return None
    
    @staticmethod
    def _normalize_config(
        config: Union[Dict[str, Any], BaseModel, Any],
        log_prefix: str = ""
    ) -> Optional[AIModelConfig]:
        """
        Normalize configuration from various formats to AIModelConfig.
        
        Args:
            config: Configuration in any supported format
            log_prefix: Prefix for log messages
            
        Returns:
            AIModelConfig if valid, None otherwise
        """
        # Handle Pydantic model
        if isinstance(config, BaseModel):
            try:
                return AIModelConfig(
                    provider=config.provider,
                    model_name=config.model_name,
                    api_key=config.api_key
                )
            except (AttributeError, ValueError) as e:
                logger.warning(
                    WARNING_INVALID_MODEL_CONFIG_STRUCTURE.format(
                        log_prefix=log_prefix,
                        error=e
                    )
                )
                return None
        
        # Handle dictionary
        if isinstance(config, dict):
            # Try multiple key formats (camelCase, snake_case)
            provider = (
                config.get("provider") or
                config.get("Provider") or
                ""
            )
            model_name = (
                config.get("model_name") or
                config.get("modelName") or
                ""
            )
            api_key = (
                config.get("api_key") or
                config.get("apiKey") or
                ""
            )
            
            # Validate all fields are present
            if provider and model_name and api_key:
                try:
                    return AIModelConfig(
                        provider=provider.lower(),
                        model_name=model_name,
                        api_key=api_key
                    )
                except ValueError as e:
                    logger.warning(
                        WARNING_INVALID_MODEL_CONFIG_VALUES.format(
                            log_prefix=log_prefix,
                            error=e
                        )
                    )
                    return None
        
        logger.warning(
            WARNING_UNSUPPORTED_MODEL_CONFIG_TYPE.format(
                log_prefix=log_prefix,
                config_type=type(config)
            )
        )
        return None
    
    @staticmethod
    def get_provider_with_fallback(
        provider: Optional[str],
        model_config: Optional[AIModelConfig] = None
    ) -> str:
        """
        Get provider name with fallback logic.
        
        Priority:
        1. model_config.provider (if provided)
        2. provider parameter
        3. settings.AI_PROVIDER (environment default)
        
        Args:
            provider: Provider string from request
            model_config: Optional extracted model config
            
        Returns:
            Provider name (lowercase)
        """
        if model_config:
            return model_config.provider
        
        if provider and provider.strip():
            return provider.lower()
        
        return "groq"


# Create singleton instance for convenience
model_config_extractor = ModelConfigExtractor()

