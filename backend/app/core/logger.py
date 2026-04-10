"""
Logging Configuration

Sets up structured (JSON) logging so logs are machine-parsable for search and
observability tools (e.g., ELK, Datadog, CloudWatch). Falls back to a simple
text formatter in debug mode to keep local readability.
"""

import json
import logging
import logging.config
import sys
from pathlib import Path

from app.core.constants import LOG_DATE_FORMAT
from app.core.settings import settings


class JSONFormatter(logging.Formatter):
    """
    Structured JSON formatter for application logs.
    """

    def format(self, record: logging.LogRecord) -> str:
        log_payload = {
            "timestamp": self.formatTime(record, datefmt=LOG_DATE_FORMAT),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # Attach common context fields if provided via logger extra={}
        for key in (
            "request_id",
            "event",
            "db_type",
            "user",
            "latency_ms",
            "path",
            "method",
            "status_code",
        ):
            if hasattr(record, key):
                log_payload[key] = getattr(record, key)

        return json.dumps(log_payload, ensure_ascii=False)


def setup_logging() -> None:
    """
    Configure application logging with appropriate handlers and formatters.

    - Console/file handlers
    - JSON formatter for structured logs (production-ready)
    - Text formatter retained for local debug readability
    """

    # Create logs directory if it doesn't exist
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)

    console_formatter = "json" if not settings.DEBUG else "default"

    # Define logging configuration
    logging_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {
                "format": settings.LOG_FORMAT,
                "datefmt": LOG_DATE_FORMAT,
            },
            "detailed": {
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(module)s - %(funcName)s - %(lineno)d - %(message)s",
                "datefmt": LOG_DATE_FORMAT,
            },
            "json": {
                "()": JSONFormatter,
            },
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "level": "DEBUG" if settings.DEBUG else "INFO",
                "formatter": console_formatter,
                "stream": sys.stdout,
            },
            "file": {
                "class": "logging.handlers.RotatingFileHandler",
                "level": "INFO",
                "formatter": "json",
                "filename": logs_dir / "app.log",
                "maxBytes": 10485760,  # 10MB
                "backupCount": 5,
                "encoding": "utf8",
            },
            "error_file": {
                "class": "logging.handlers.RotatingFileHandler",
                "level": "ERROR",
                "formatter": "json",
                "filename": logs_dir / "error.log",
                "maxBytes": 10485760,  # 10MB
                "backupCount": 5,
                "encoding": "utf8",
            },
        },
        "loggers": {
            "": {  # Root logger
                "level": settings.LOG_LEVEL,
                "handlers": ["console", "file", "error_file"],
                "propagate": False,
            },
            "uvicorn": {
                "level": "INFO",
                "handlers": ["console", "file"],
                "propagate": False,
            },
            "uvicorn.error": {
                "level": "INFO",
                "handlers": ["console", "error_file"],
                "propagate": False,
            },
            "uvicorn.access": {
                "level": "INFO",
                "handlers": ["console", "file"],
                "propagate": False,
            },
            "fastapi": {
                "level": "INFO",
                "handlers": ["console", "file"],
                "propagate": False,
            },
        },
    }
    
    # Apply logging configuration
    logging.config.dictConfig(logging_config)  # NOSONAR
    
    # Get logger for this module
    logger = logging.getLogger(__name__)
    
    # Log configuration
    logger.info(f"Logging configured - Level: {settings.LOG_LEVEL}, Environment: {settings.ENVIRONMENT}")
    
    # Log different levels to verify configuration
    logger.debug("Debug logging is enabled")
    logger.info("Info logging is enabled")
    logger.warning("Warning logging is enabled")
    logger.error("Error logging is enabled")


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for the given name.
    
    Args:
        name (str): Logger name (typically __name__)
        
    Returns:
        logging.Logger: Configured logger instance
    """
    return logging.getLogger(name)


def get_performance_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for performance logging.
    
    Args:
        name (str): Logger name (typically __name__)
        
    Returns:
        logging.Logger: Configured logger instance for performance metrics
    """
    return logging.getLogger(f"{name}.performance")
