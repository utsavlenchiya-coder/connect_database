"""
Unit tests for app.apis.query_generation.utils.model_config module.

Tests model configuration utilities.
"""

import pytest
from unittest.mock import Mock
from pydantic import BaseModel
from app.apis.query_generation.utils.model_config import (
    model_config_extractor,
    ModelConfigExtractor,
    AIModelConfig
)


@pytest.mark.unit
class TestModelConfig:
    """Unit tests for model configuration utilities."""
    
    def test_model_config_extractor_exists(self):
        """Test that model_config_extractor exists."""
        assert model_config_extractor is not None
        assert isinstance(model_config_extractor, ModelConfigExtractor)
    
    def test_model_config_extractor_extract(self):
        """Test extracting model config from request."""
        # Mock request
        request = Mock()
        request.provider = "groq"
        request.model_config = {}
        
        # Act: Extract config
        config = model_config_extractor.extract_from_request(request, "test-id")
        
        # Assert: Should return AIModelConfig or None
        assert config is None or isinstance(config, AIModelConfig)
    
    def test_aimodel_config_initialization(self):
        """Test AIModelConfig initialization."""
        config = AIModelConfig(
            provider="groq",
            model_name="llama-3.1-70b-versatile",
            api_key="test-key"
        )
        
        assert config.provider == "groq"
        assert config.model_name == "llama-3.1-70b-versatile"
        assert config.api_key == "test-key"
    
    def test_model_config_extractor_get_provider_with_fallback(self):
        """Test getting provider with fallback."""
        provider = ModelConfigExtractor.get_provider_with_fallback(
            "groq",
            None
        )

        assert provider is not None
        assert isinstance(provider, str)

    def test_extract_from_request_no_config(self):
        """Test extract_from_request when no config attributes present."""
        request = Mock()
        # No ai_model_config or model_config attributes
        config = model_config_extractor.extract_from_request(request, "test-id")
        assert config is None

    def test_extract_from_json_string_invalid_json(self):
        """Test extract_from_json_string with invalid JSON."""
        config = model_config_extractor.extract_from_json_string(
            '{"invalid": json}', "test-id"
        )
        assert config is None

    def test_extract_from_json_string_empty_string(self):
        """Test extract_from_json_string with empty string."""
        config = model_config_extractor.extract_from_json_string("", "test-id")
        assert config is None

    def test_normalize_config_invalid_basemodel(self):
        """Test _normalize_config with BaseModel missing attributes."""
        class InvalidModel(BaseModel):
            pass  # Missing required fields

        config = ModelConfigExtractor._normalize_config(InvalidModel())
        assert config is None

    def test_normalize_config_dict_invalid_values(self):
        """Test _normalize_config with dict having invalid values."""
        invalid_dict = {"provider": "", "model_name": "test", "api_key": "key"}
        config = ModelConfigExtractor._normalize_config(invalid_dict)
        assert config is None

    def test_normalize_config_dict_camelcase(self):
        """Test _normalize_config with dict using camelCase keys."""
        camel_dict = {"Provider": "groq", "modelName": "llama", "apiKey": "key"}
        config = ModelConfigExtractor._normalize_config(camel_dict)
        assert config is not None
        assert config.provider == "groq"
        assert config.model_name == "llama"
        assert config.api_key == "key"

    def test_get_provider_with_fallback_model_config(self):
        """Test get_provider_with_fallback with model_config provided."""
        model_config = AIModelConfig(
            provider="openai",
            model_name="gpt-4",
            api_key="key"
        )
        provider = ModelConfigExtractor.get_provider_with_fallback(
            None, model_config
        )
        assert provider == "openai"

    def test_get_provider_with_fallback_default(self):
        """Test get_provider_with_fallback with no provider or model_config."""
        provider = ModelConfigExtractor.get_provider_with_fallback(
            None, None
        )
        # Should fall back to settings.AI_PROVIDER
        assert provider is not None
        assert isinstance(provider, str)

