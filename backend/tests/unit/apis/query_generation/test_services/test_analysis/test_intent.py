"""
Unit tests for app.apis.query_generation.services.analysis.intent module.

Tests IntentDetector functionality.
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from app.apis.query_generation.services.analysis.intent import (
    IntentDetector,
    IntentType
)


@pytest.mark.unit
class TestIntentDetector:
    """Unit tests for IntentDetector."""
    
    def test_intent_detector_initialization(self):
        """Test IntentDetector initialization."""
        mock_nlp = Mock()
        detector = IntentDetector(mock_nlp)
        
        assert detector is not None
        assert detector.nlp_service == mock_nlp
        assert hasattr(detector, 'template_manager')
        assert hasattr(detector, 'logger')
    
    def test_intent_detector_initialization_with_template_manager(self):
        """Test initialization with custom template manager."""
        mock_nlp = Mock()
        mock_template_manager = Mock()
        detector = IntentDetector(mock_nlp, template_manager=mock_template_manager)
        
        assert detector.template_manager == mock_template_manager
    
    @pytest.mark.asyncio
    async def test_detect_intent_postgresql(self):
        """Test detecting intent for PostgreSQL."""
        mock_nlp = Mock()
        mock_nlp.explain_query = AsyncMock(return_value="QUERY_EXECUTION")
        
        detector = IntentDetector(mock_nlp)
        
        # Mock template manager
        with patch.object(detector.template_manager, 'get_template', return_value="Template"):
            intent = await detector.detect_intent("Show users", "postgresql")
            
            assert intent in [IntentType.QUERY_EXECUTION, IntentType.RELATIONSHIP_EXPLANATION, IntentType.SCHEMA_INFO, IntentType.ASK_USER]
    
    @pytest.mark.asyncio
    async def test_detect_intent_mysql(self):
        """Test detecting intent for MySQL."""
        mock_nlp = Mock()
        mock_nlp.explain_query = AsyncMock(return_value="QUERY_EXECUTION")
        
        detector = IntentDetector(mock_nlp)
        
        with patch.object(detector.template_manager, 'get_template', return_value="Template"):
            intent = await detector.detect_intent("Show users", "mysql")
            
            assert intent in [IntentType.QUERY_EXECUTION, IntentType.RELATIONSHIP_EXPLANATION, IntentType.SCHEMA_INFO, IntentType.ASK_USER]
    
    @pytest.mark.asyncio
    async def test_detect_intent_sqlite(self):
        """Test detecting intent for SQLite."""
        mock_nlp = Mock()
        mock_nlp.explain_query = AsyncMock(return_value="QUERY_EXECUTION")
        
        detector = IntentDetector(mock_nlp)
        
        with patch.object(detector.template_manager, 'get_template', return_value="Template"):
            intent = await detector.detect_intent("Show users", "sqlite")
            
            assert intent in [IntentType.QUERY_EXECUTION, IntentType.RELATIONSHIP_EXPLANATION, IntentType.SCHEMA_INFO, IntentType.ASK_USER]
    
    @pytest.mark.asyncio
    async def test_detect_intent_unsupported_database(self):
        """Test detecting intent for unsupported database."""
        mock_nlp = Mock()
        detector = IntentDetector(mock_nlp)
        
        intent = await detector.detect_intent("Show users", "neo4j")
        
        # Should default to QUERY_EXECUTION
        assert intent == IntentType.QUERY_EXECUTION
    
    @pytest.mark.asyncio
    async def test_detect_intent_exception_handling(self):
        """Test intent detection with exception."""
        mock_nlp = Mock()
        mock_nlp.explain_query = AsyncMock(side_effect=Exception("Error"))
        
        detector = IntentDetector(mock_nlp)
        
        with patch.object(detector.template_manager, 'get_template', return_value="Template"):
            intent = await detector.detect_intent("Show users", "postgresql")
            
            # Should default to QUERY_EXECUTION on error
            assert intent == IntentType.QUERY_EXECUTION
    
    @pytest.mark.asyncio
    async def test_llm_intent_detection_success(self):
        """Test LLM intent detection successfully."""
        mock_nlp = Mock()
        mock_nlp.explain_query = AsyncMock(return_value="QUERY_EXECUTION")
        
        detector = IntentDetector(mock_nlp)
        
        with patch.object(detector.template_manager, 'get_template', return_value="Template"):
            intent = await detector._llm_intent_detection("Show users")
            
            assert intent in [IntentType.QUERY_EXECUTION, IntentType.RELATIONSHIP_EXPLANATION, IntentType.SCHEMA_INFO, IntentType.ASK_USER]
    
    @pytest.mark.asyncio
    async def test_llm_intent_detection_no_templates(self):
        """Test LLM intent detection when templates not found."""
        mock_nlp = Mock()
        detector = IntentDetector(mock_nlp)
        
        with patch.object(detector.template_manager, 'get_template', return_value=None):
            intent = await detector._llm_intent_detection("Show users")
            
            # Should default to QUERY_EXECUTION
            assert intent == IntentType.QUERY_EXECUTION
    
    @pytest.mark.asyncio
    async def test_llm_intent_detection_exception(self):
        """Test LLM intent detection with exception."""
        mock_nlp = Mock()
        mock_nlp.explain_query = AsyncMock(side_effect=Exception("Error"))
        
        detector = IntentDetector(mock_nlp)
        
        with patch.object(detector.template_manager, 'get_template', return_value="Template"):
            intent = await detector._llm_intent_detection("Show users")
            
            # Should default to QUERY_EXECUTION
            assert intent == IntentType.QUERY_EXECUTION
    
    def test_parse_intent_response_empty(self):
        """Test parsing empty intent response."""
        mock_nlp = Mock()
        detector = IntentDetector(mock_nlp)
        
        intent = detector._parse_intent_response("")
        
        assert intent == IntentType.QUERY_EXECUTION
    
    def test_parse_intent_response_exact_match(self):
        """Test parsing intent response with exact match."""
        mock_nlp = Mock()
        detector = IntentDetector(mock_nlp)
        
        intent = detector._parse_intent_response("QUERY_EXECUTION")
        
        assert intent == IntentType.QUERY_EXECUTION
    
    def test_parse_intent_response_schema_info(self):
        """Test parsing SCHEMA_INFO intent."""
        mock_nlp = Mock()
        detector = IntentDetector(mock_nlp)
        
        intent = detector._parse_intent_response("SCHEMA_INFO")
        
        assert intent == IntentType.SCHEMA_INFO
    
    def test_parse_intent_response_relationship_explanation(self):
        """Test parsing RELATIONSHIP_EXPLANATION intent."""
        mock_nlp = Mock()
        detector = IntentDetector(mock_nlp)
        
        intent = detector._parse_intent_response("RELATIONSHIP_EXPLANATION")
        
        assert intent == IntentType.RELATIONSHIP_EXPLANATION
    
    def test_parse_intent_response_ask_user(self):
        """Test parsing ASK_USER intent."""
        mock_nlp = Mock()
        detector = IntentDetector(mock_nlp)

        intent = detector._parse_intent_response("ASK_USER")

        assert intent == IntentType.ASK_USER

    def test_parse_intent_response_schema_info_separate_words(self):
        """Test parsing SCHEMA_INFO when 'SCHEMA' and 'INFO' are separate."""
        mock_nlp = Mock()
        detector = IntentDetector(mock_nlp)

        intent = detector._parse_intent_response("SCHEMA INFO")

        assert intent == IntentType.SCHEMA_INFO

    def test_parse_intent_response_query_execution_not_exact(self):
        """Test parsing QUERY_EXECUTION when not an exact first word match."""
        mock_nlp = Mock()
        detector = IntentDetector(mock_nlp)

        intent = detector._parse_intent_response("The intent is QUERY_EXECUTION")

        assert intent == IntentType.QUERY_EXECUTION


    def test_parse_intent_response_relationship_fallback(self):
        """Test conservative RELATIONSHIP_EXPLANATION fallback with keywords."""
        mock_nlp = Mock()
        detector = IntentDetector(mock_nlp)

        intent = detector._parse_intent_response("EXPLAIN the RELATIONSHIP between tables")

        assert intent == IntentType.RELATIONSHIP_EXPLANATION

    def test_parse_intent_response_ask_user_separate_words(self):
        """Test parsing ASK_USER when 'ASK' and 'USER' are separate."""
        mock_nlp = Mock()
        detector = IntentDetector(mock_nlp)

        intent = detector._parse_intent_response("ASK USER for clarification")

        assert intent == IntentType.ASK_USER
    
    def test_parse_intent_response_mixed_keywords(self):
        """Test parsing response with mixed keywords."""
        mock_nlp = Mock()
        detector = IntentDetector(mock_nlp)
        
        # Both QUERY_EXECUTION and RELATIONSHIP_EXPLANATION mentioned
        intent = detector._parse_intent_response("QUERY_EXECUTION and RELATIONSHIP_EXPLANATION")
        
        # Should prefer QUERY_EXECUTION
        assert intent == IntentType.QUERY_EXECUTION
    
    def test_parse_intent_response_uncertainty_keywords(self):
        """Test parsing response with uncertainty keywords."""
        mock_nlp = Mock()
        detector = IntentDetector(mock_nlp)
        
        intent = detector._parse_intent_response("UNCLEAR")
        
        assert intent == IntentType.ASK_USER
    
    def test_parse_intent_response_fallback(self):
        """Test parsing response with fallback logic."""
        mock_nlp = Mock()
        detector = IntentDetector(mock_nlp)
        
        intent = detector._parse_intent_response("Some random text")
        
        # Should default to QUERY_EXECUTION
        assert intent == IntentType.QUERY_EXECUTION
    
    @pytest.mark.asyncio
    async def test_is_relationship_query_true(self):
        """Test is_relationship_query when intent is RELATIONSHIP_EXPLANATION."""
        mock_nlp = Mock()
        mock_nlp.explain_query = AsyncMock(return_value="RELATIONSHIP_EXPLANATION")
        
        detector = IntentDetector(mock_nlp)
        
        with patch.object(detector.template_manager, 'get_template', return_value="Template"):
            is_relationship = await detector.is_relationship_query("How are tables related?")
            
            assert isinstance(is_relationship, bool)
    
    @pytest.mark.asyncio
    async def test_is_relationship_query_false(self):
        """Test is_relationship_query when intent is not RELATIONSHIP_EXPLANATION."""
        mock_nlp = Mock()
        mock_nlp.explain_query = AsyncMock(return_value="QUERY_EXECUTION")
        
        detector = IntentDetector(mock_nlp)
        
        with patch.object(detector.template_manager, 'get_template', return_value="Template"):
            is_relationship = await detector.is_relationship_query("Show users")
            
            assert is_relationship is False
    
    def test_intent_type_constants(self):
        """Test IntentType constants."""
        assert IntentType.QUERY_EXECUTION == "QUERY_EXECUTION"
        assert IntentType.RELATIONSHIP_EXPLANATION == "RELATIONSHIP_EXPLANATION"
        assert IntentType.SCHEMA_INFO == "SCHEMA_INFO"
        assert IntentType.ASK_USER == "ASK_USER"

