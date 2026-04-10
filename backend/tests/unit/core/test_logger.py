"""
Unit tests for app.core.logger module.

Tests logging configuration and logger functions.
"""

import pytest
import logging
from unittest.mock import patch
from app.core.logger import setup_logging, get_logger, get_performance_logger


@pytest.mark.unit
class TestLoggerSetup:
    """Unit tests for logger setup."""
    
    def test_setup_logging_function_exists(self):
        """Test that setup_logging function exists."""
        assert callable(setup_logging)
    
    @patch('app.core.logger.logging.config.dictConfig')
    @patch('app.core.logger.Path.mkdir')
    def test_setup_logging_creates_logs_directory(self, mock_mkdir, mock_dict_config):
        """Test that setup_logging creates logs directory."""
        setup_logging()
        
        # Should create logs directory
        mock_mkdir.assert_called()
    
    @patch('app.core.logger.logging.config.dictConfig')
    def test_setup_logging_configures_logging(self, mock_dict_config):
        """Test that setup_logging configures logging."""
        setup_logging()
        
        # Should call dictConfig
        mock_dict_config.assert_called_once()
    
    def test_get_logger_returns_logger(self):
        """Test that get_logger returns a logger instance."""
        logger = get_logger("test_module")
        
        assert isinstance(logger, logging.Logger)
        assert logger.name == "test_module"
    
    def test_get_performance_logger_returns_logger(self):
        """Test that get_performance_logger returns a logger instance."""
        logger = get_performance_logger("test_module")
        
        assert isinstance(logger, logging.Logger)
        assert "performance" in logger.name
    
    def test_logger_levels(self):
        """Test that logger supports different log levels."""
        logger = get_logger("test_module")
        
        # Should be able to call different log levels
        logger.debug("Debug message")
        logger.info("Info message")
        logger.warning("Warning message")
        logger.error("Error message")
        
        # If we get here without exception, levels work
        assert True

