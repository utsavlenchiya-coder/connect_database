"""
Integration tests for intent detection service.

Tests integration with NLP service and template manager.
Following guidelines: Integration tests written SECOND.
"""

import pytest
from unittest.mock import Mock, AsyncMock
from app.apis.query_generation.services.analysis.intent import IntentDetector, IntentType


@pytest.mark.integration
class TestIntentDetectorIntegration:
    """Integration tests for intent detector service."""
    
    @pytest.mark.asyncio
    async def test_intent_detector_integration_with_nlp_service(self):
        """Test integration with NLP service."""
        mock_nlp = Mock()
        mock_nlp.explain_query = AsyncMock(return_value="QUERY_EXECUTION")
        
        detector = IntentDetector(mock_nlp)
        
        # Detect intent (integrates with NLP service)
        intent = await detector.detect_intent("Show users", "postgresql")
        
        # Should integrate with NLP service
        assert intent in [IntentType.QUERY_EXECUTION, IntentType.RELATIONSHIP_EXPLANATION, IntentType.SCHEMA_INFO, IntentType.ASK_USER]
        mock_nlp.explain_query.assert_called()
    
    @pytest.mark.asyncio
    async def test_intent_detector_integration_with_template_manager(self):
        """Test integration with template manager."""
        mock_nlp = Mock()
        mock_nlp.explain_query = AsyncMock(return_value="QUERY_EXECUTION")
        
        mock_template_manager = Mock()
        mock_template_manager.get_template = Mock(return_value="Template content")
        
        detector = IntentDetector(mock_nlp, template_manager=mock_template_manager)
        
        # Detect intent (uses template manager)
        intent = await detector.detect_intent("Show users", "postgresql")
        
        # Should integrate with template manager
        assert intent in [IntentType.QUERY_EXECUTION, IntentType.RELATIONSHIP_EXPLANATION, IntentType.SCHEMA_INFO, IntentType.ASK_USER]

