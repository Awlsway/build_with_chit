"""Tests for logging utilities."""
import logging
import pytest

from backend.app.core.logging import (
    redact_sensitive, SENSITIVE_FIELDS,
    setup_logging, get_logger, LogContext
)


def test_redact_sensitive_dict():
    """Test redaction of sensitive fields in dict."""
    data = {
        'username': 'testuser',
        'password': 'secret123',
        'token': 'abc123',
        'api_key': 'key456'
    }

    redacted = redact_sensitive(data)

    assert redacted['username'] == 'testuser'
    assert redacted['password'] == '***'
    assert redacted['token'] == '***'
    assert redacted['api_key'] == '***'


def test_redact_sensitive_nested():
    """Test redaction of nested structures."""
    data = {
        'user': {
            'username': 'testuser',
            'password_hash': 'hashed'
        },
        'config': {
            'mis_password': 'secret',
            'reporting_year': 2026
        }
    }

    redacted = redact_sensitive(data)

    assert redacted['user']['username'] == 'testuser'
    assert redacted['user']['password_hash'] == '***'
    assert redacted['config']['mis_password'] == '***'
    assert redacted['config']['reporting_year'] == 2026


def test_redact_sensitive_list():
    """Test redaction in lists."""
    data = [
        {'username': 'user1', 'password': 'pass1'},
        {'username': 'user2', 'secret': 'secret2'}
    ]

    redacted = redact_sensitive(data)

    assert redacted[0]['username'] == 'user1'
    assert redacted[0]['password'] == '***'
    assert redacted[1]['secret'] == '***'


def test_redact_sensitive_primitives():
    """Test redaction preserves non-dict/list types."""
    assert redact_sensitive('string') == 'string'
    assert redact_sensitive(123) == 123
    assert redact_sensitive(None) is None
    assert redact_sensitive(True) is True


def test_setup_logging():
    """Test setup_logging configures logging correctly."""
    setup_logging(level='DEBUG')

    logger = logging.getLogger('test')
    assert logger.getEffectiveLevel() <= logging.DEBUG


def test_get_logger():
    """Test get_logger returns configured logger."""
    logger = get_logger('test.module')

    assert isinstance(logger, logging.Logger)
    assert logger.name == 'test.module'


def test_log_context_success(caplog):
    """Test LogContext logs operation success."""
    logger = get_logger('test')

    with caplog.at_level(logging.INFO):
        with LogContext(logger, "test_operation", user="testuser"):
            pass

    assert "Starting test_operation" in caplog.text
    assert "Completed test_operation" in caplog.text


def test_log_context_failure(caplog):
    """Test LogContext logs operation failure."""
    logger = get_logger('test')

    with caplog.at_level(logging.ERROR):
        try:
            with LogContext(logger, "failing_operation"):
                raise ValueError("Test error")
        except ValueError:
            pass

    assert "Failed failing_operation" in caplog.text
    assert "ValueError" in caplog.text


def test_log_context_redacts_sensitive(caplog):
    """Test LogContext redacts sensitive fields."""
    logger = get_logger('test')

    with caplog.at_level(logging.INFO):
        with LogContext(logger, "load_config", password="secret123", user="testuser"):
            pass

    assert "testuser" in caplog.text
    assert "secret123" not in caplog.text
    assert "***" in caplog.text


def test_sensitive_fields_comprehensive():
    """Test comprehensive list of sensitive fields."""
    # Verify key sensitive fields are covered
    assert 'password' in SENSITIVE_FIELDS
    assert 'token' in SENSITIVE_FIELDS
    assert 'secret' in SENSITIVE_FIELDS
    assert 'api_key' in SENSITIVE_FIELDS
    assert 'mis_password' in SENSITIVE_FIELDS
    assert 'lmis_password' in SENSITIVE_FIELDS
