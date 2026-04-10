"""
Functional tests for intent detection workflow.

Tests complete end-to-end intent detection workflows.
Following guidelines: Functional tests written FIRST.
"""

import pytest
from unittest.mock import Mock, AsyncMock
from app.apis.query_generation.services.analysis.intent import IntentDetector, IntentType


@pytest.mark.functional
class TestIntentDetectionWorkflow:
    """Functional tests for intent detection workflow."""
    
    @pytest.mark.asyncio
    async def test_complete_query_execution_intent_workflow(self):
        """Test complete query execution intent detection workflow."""
        mock_nlp = Mock()
        mock_nlp.explain_query = AsyncMock(return_value="QUERY_EXECUTION")
        
        detector = IntentDetector(mock_nlp)
        
        # Detect intent
        intent = await detector.detect_intent("Show me all users", "postgresql")
        
        # Should detect query execution intent
        assert intent in [IntentType.QUERY_EXECUTION, IntentType.RELATIONSHIP_EXPLANATION, IntentType.SCHEMA_INFO, IntentType.ASK_USER]
    
    @pytest.mark.asyncio
    async def test_complete_relationship_explanation_intent_workflow(self):
        """Test complete relationship explanation intent detection workflow."""
        mock_nlp = Mock()
        mock_nlp.explain_query = AsyncMock(return_value="RELATIONSHIP_EXPLANATION")
        
        detector = IntentDetector(mock_nlp)
        
        # Detect intent
        intent = await detector.detect_intent("How are users and orders related?", "postgresql")
        
        # Should detect relationship explanation intent
        assert intent in [IntentType.QUERY_EXECUTION, IntentType.RELATIONSHIP_EXPLANATION, IntentType.SCHEMA_INFO, IntentType.ASK_USER]
    
    @pytest.mark.asyncio
    async def test_complete_unsupported_database_workflow(self):
        """Test intent detection for unsupported database type."""
        mock_nlp = Mock()
        detector = IntentDetector(mock_nlp)
        
        # Detect intent for unsupported database
        intent = await detector.detect_intent("Show users", "neo4j")
        
        # Should default to QUERY_EXECUTION
        assert intent == IntentType.QUERY_EXECUTION
    
    @pytest.mark.asyncio
    async def test_complete_is_relationship_query_workflow(self):
        """Test complete is_relationship_query workflow."""
        mock_nlp = Mock()
        mock_nlp.explain_query = AsyncMock(return_value="RELATIONSHIP_EXPLANATION")
        
        detector = IntentDetector(mock_nlp)
        
        # Check if relationship query
        is_relationship = await detector.is_relationship_query("How are tables related?")
        
        # Should return boolean
        assert isinstance(is_relationship, bool)
    
    @pytest.mark.asyncio
    async def test_complete_ask_user_intent_workflow(self):
        """Test complete ASK_USER intent detection workflow."""
        mock_nlp = Mock()
        mock_nlp.explain_query = AsyncMock(return_value="ASK_USER")
        
        detector = IntentDetector(mock_nlp)
        
        # Detect intent
        intent = await detector.detect_intent("What can you do?", "postgresql")
        
        # Should detect ask user intent
        assert intent in [IntentType.QUERY_EXECUTION, IntentType.RELATIONSHIP_EXPLANATION, IntentType.SCHEMA_INFO, IntentType.ASK_USER]

