# Ultralytics YOLO 🚀, AGPL-3.0 license
"""
Enterprise structured logging with JSON output for ELK, Splunk, etc.
"""

import logging
import sys
from pathlib import Path
from typing import Optional
import json
from datetime import datetime


class JSONFormatter(logging.Formatter):
    """Format logs as JSON for structured logging."""

    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # Add extra fields
        if hasattr(record, "correlation_id"):
            log_data["correlation_id"] = record.correlation_id
        if hasattr(record, "user_id"):
            log_data["user_id"] = record.user_id
        if hasattr(record, "request_id"):
            log_data["request_id"] = record.request_id

        return json.dumps(log_data)


def setup_enterprise_logging(
    log_level: str = "INFO",
    log_format: str = "json",
    log_file: Optional[str] = None,
    correlation_id: Optional[str] = None
) -> logging.Logger:
    """
    Setup enterprise-grade structured logging.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: Format type ('json' or 'text')
        log_file: Optional file path for logging
        correlation_id: Optional correlation ID for distributed tracing

    Returns:
        Configured logger instance

    Example:
        >>> logger = setup_enterprise_logging(log_level="INFO", log_format="json")
        >>> logger.info("Model loaded successfully", extra={"model_version": "v1.0"})
    """
    logger = logging.getLogger("yolov10")
    logger.setLevel(getattr(logging, log_level.upper()))

    # Remove existing handlers
    logger.handlers.clear()

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)

    if log_format == "json":
        console_handler.setFormatter(JSONFormatter())
    else:
        text_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        console_handler.setFormatter(logging.Formatter(text_format))

    logger.addHandler(console_handler)

    # File handler if specified
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(JSONFormatter() if log_format == "json" else logging.Formatter(text_format))
        logger.addHandler(file_handler)

    return logger


# Add correlation ID filter
class CorrelationIDFilter(logging.Filter):
    """Add correlation ID to log records."""

    def __init__(self, correlation_id: str):
        super().__init__()
        self.correlation_id = correlation_id

    def filter(self, record):
        record.correlation_id = self.correlation_id
        return True
