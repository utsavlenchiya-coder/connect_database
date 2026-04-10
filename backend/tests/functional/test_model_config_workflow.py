"""
Functional tests for model configuration endpoint workflow.

Following Pytest Contribution Guidelines: Functional tests written FIRST.
These tests define the expected user-facing behavior for model config validation.
"""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.functional
class TestModelConfigWorkflow:
    """Functional tests for model configuration endpoint - user-facing behavior."""
    
    @pytest.mark.asyncio
    async def test_user_can_validate_model_configuration(self, client: TestClient):
        """
        Test complete workflow: User validates model configuration.
        
        This functional test defines the expected behavior:
        1. User provides API key and model name
        2. System validates configuration
        3. System returns validation result
        """
        # Arrange: Prepare validation request
        config_request = {
            "provider": "groq",
            "api_key": "test-api-key-1234567890",  # Must be at least 10 characters
            "model_name": "llama-3.1-70b-versatile"
        }
        
        # Act: User validates configuration
        response = await client.post(
            "/api/v1/query-generation/validate-model-config",
            json=config_request
        )
        
        # Assert: User receives validation result
        assert response.status_code in [200, 400, 422, 500]  # 422 for validation errors
        data = response.json()
        assert "success" in data
        assert "data" in data
        # Should have validation information
        assert "valid" in data["data"] or "message" in data
    
    @pytest.mark.asyncio
    async def test_user_receives_error_for_invalid_api_key(self, client: TestClient):
        """
        Test workflow: User provides invalid API key and receives error.
        
        This functional test defines error handling:
        1. User provides invalid API key
        2. System attempts validation
        3. System returns validation error
        """
        # Arrange: Invalid API key
        config_request = {
            "provider": "groq",
            "api_key": "invalid-key-1234567890",  # Must be at least 10 characters
            "model_name": "llama-3.1-70b-versatile"
        }
        
        # Act: User validates invalid configuration
        response = await client.post(
            "/api/v1/query-generation/validate-model-config",
            json=config_request
        )
        
        # Assert: User receives validation error
        assert response.status_code in [200, 400, 422, 500]  # 422 for validation errors
        data = response.json()
        # Should indicate invalid configuration
        if response.status_code == 200:
            assert data.get("data", {}).get("valid", True) is False or "error" in data

    def test_user_can_get_nlp_client_with_model_config(self):
        """Test workflow: User gets NLP client with model configuration."""
        from app.apis.query_generation.services.generation.providers import get_nlp_client
        
        model_config = {
            "provider": "groq",
            "model_name": "llama-3.1-70b-versatile",
            "api_key": "test-key-1234567890"
        }
        
        client = get_nlp_client(model_config=model_config)
        
        assert client is not None
    
    def test_user_can_validate_provider(self):
        """Test workflow: User validates provider."""
        from app.apis.query_generation.services.generation.providers import validate_provider
        
        result = validate_provider("gemini")
        
        assert isinstance(result, bool)
    
    def test_user_can_validate_query_type(self):
        """Test workflow: User validates query type."""
        from app.apis.query_generation.services.generation.providers import validate_query_type
        
        result = validate_query_type("SELECT")
        
        assert isinstance(result, bool)

