"""
Unit tests for app.apis.query_generation.endpoints.configuration module.

Tests configuration endpoint functionality.
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from app.apis.query_generation.schemas import ModelConfigValidationRequest


@pytest.mark.unit
class TestConfigurationEndpoints:
    """Unit tests for configuration endpoints."""

    @pytest.mark.asyncio
    async def test_validate_model_config_success(self, client):
        """Test successful model config validation."""
        mock_validation_result = {
            "valid": True,
            "message": "Configuration is valid",
            "details": {"status_code": 400}
        }

        with patch('app.apis.query_generation.utils.validate_model_config') as mock_validate:
            mock_validate.return_value = mock_validation_result

            request_data = {
                "provider": "groq",
                "model_name": "llama-3.1-70b-versatile",
                "api_key": "test_key_long_enough_for_validation"
            }

            response = await client.post("/api/v1/query-generation/validate-model-config", json=request_data)

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["data"]["valid"] is True
            assert data["data"]["message"] == "Configuration is valid"

    @pytest.mark.asyncio
    async def test_validate_model_config_exception(self, client):
        """Test model config validation when exception occurs."""
        with patch('app.apis.query_generation.utils.validate_model_config') as mock_validate:
            mock_validate.side_effect = Exception("Validation failed")

            request_data = {
                "provider": "groq",
                "model_name": "llama-3.1-70b-versatile",
                "api_key": "test_key_long_enough_for_validation"
            }

            response = await client.post("/api/v1/query-generation/validate-model-config", json=request_data)

            assert response.status_code == 500
            data = response.json()
            assert "Validation failed" in data["detail"]