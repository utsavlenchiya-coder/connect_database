"""
Integration tests for core workflow service.

Tests integration with intent detector, query generator, and strategies.
Following guidelines: Integration tests written SECOND.
"""

import pytest
from unittest.mock import Mock
from app.apis.query_generation.services.core_workflow import CoreWorkflow


@pytest.mark.integration
class TestCoreWorkflowIntegration:
    """Integration tests for core workflow service."""
    
    def test_core_workflow_integration_with_intent_detector(self):
        """Test integration with intent detector."""
        mock_intent_detector = Mock()
        
        workflow = CoreWorkflow(intent_detector=mock_intent_detector)
        
        # Should accept intent detector
        assert workflow is not None
        assert workflow._intent_detector_class == mock_intent_detector
    
    def test_core_workflow_integration_with_strategies(self):
        """Test integration with execution strategies."""
        workflow = CoreWorkflow()
        
        # Test workflow can be initialized
        assert workflow is not None
        assert hasattr(workflow, 'process')

