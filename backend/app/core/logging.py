"""Diagnostic logging utilities.

Provides structured logging with secret redaction.
Never logs passwords, tokens, keys, or sensitive client data.
"""
import logging
import sys
from pathlib import Path
from typing import Any, Dict, Optional


# Fields that should never appear in logs
SENSITIVE_FIELDS = {
    'password', 'password_hash', 'hash', 'token', 'secret', 'key',
    'api_key', 'access_token', 'refresh_token', 'session_token',
    'mis_password', 'lmis_password', 'credential', 'credentials'
}


def redact_sensitive(data: Any) -> Any:
    """Recursively redact sensitive fields from data structure.

    Args:
        data: Dict, list, or other data structure

    Returns:
        Copy with sensitive fields redacted
    """
    if isinstance(data, dict):
        return {
            key: '***' if key.lower() in SENSITIVE_FIELDS else redact_sensitive(value)
            for key, value in data.items()
        }
    elif isinstance(data, (list, tuple)):
        return type(data)(redact_sensitive(item) for item in data)
    else:
        return data


def setup_logging(
    level: str = 'INFO',
    log_file: Optional[Path] = None,
    format_string: Optional[str] = None
) -> None:
    """Configure application logging.

    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR)
        log_file: Optional file path for log output
        format_string: Optional custom format string
    """
    if format_string is None:
        format_string = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

    handlers = [logging.StreamHandler(sys.stdout)]

    if log_file:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_file))

    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format=format_string,
        handlers=handlers
    )


def get_logger(name: str) -> logging.Logger:
    """Get logger for module.

    Args:
        name: Module name (typically __name__)

    Returns:
        Configured logger

    Usage:
        logger = get_logger(__name__)
        logger.info("Operation completed", extra={"user": username})
    """
    return logging.getLogger(name)


class LogContext:
    """Context manager for structured logging with automatic redaction.

    Usage:
        with LogContext(logger, "load_sources", mis_path=path, user=user):
            # Sensitive fields automatically redacted
            # Exceptions logged with context
            result = load_sources()
    """

    def __init__(self, logger: logging.Logger, operation: str, **context):
        self.logger = logger
        self.operation = operation
        self.context = redact_sensitive(context)

    def __enter__(self):
        self.logger.info(f"Starting {self.operation}", extra=self.context)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type:
            self.logger.error(
                f"Failed {self.operation}: {exc_type.__name__}",
                extra=self.context,
                exc_info=False  # Don't include full traceback (may contain paths)
            )
        else:
            self.logger.info(f"Completed {self.operation}", extra=self.context)
        return False  # Don't suppress exceptions


def log_api_request(logger: logging.Logger, method: str, path: str, user: Optional[dict] = None):
    """Log API request with user context.

    Args:
        logger: Logger instance
        method: HTTP method
        path: Request path
        user: Optional authenticated user dict
    """
    context = {
        'method': method,
        'path': path,
        'username': user['username'] if user else 'anonymous'
    }
    logger.info("API request", extra=context)


def log_config_loaded(logger: logging.Logger, config: Dict[str, Any]):
    """Log configuration loaded (with secrets redacted).

    Args:
        logger: Logger instance
        config: Configuration dict
    """
    safe_config = redact_sensitive(config)
    logger.info("Configuration loaded", extra=safe_config)
