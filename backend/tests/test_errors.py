"""Tests for error handling utilities."""
import pytest
from fastapi import HTTPException

from backend.app.core.errors import (
    ErrorCode, api_error,
    authentication_required, invalid_credentials,
    access_denied, clinical_access_denied,
    source_unavailable, not_found, invalid_request
)


def test_error_code_enum():
    """Test error code enum values."""
    assert ErrorCode.AUTHENTICATION_REQUIRED == "authentication_required"
    assert ErrorCode.CLINICAL_ACCESS_DENIED == "clinical_access_denied"
    assert ErrorCode.SOURCE_NOT_CONFIGURED == "source_not_configured"


def test_api_error_basic():
    """Test basic API error creation."""
    error = api_error(400, ErrorCode.INVALID_REQUEST)

    assert isinstance(error, HTTPException)
    assert error.status_code == 400
    assert error.detail['code'] == 'invalid_request'


def test_api_error_with_message():
    """Test API error with message."""
    error = api_error(400, ErrorCode.INVALID_REQUEST, message="Bad input")

    assert error.status_code == 400
    assert error.detail['code'] == 'invalid_request'
    assert error.detail['message'] == "Bad input"


def test_api_error_with_details():
    """Test API error with additional details."""
    error = api_error(
        400,
        ErrorCode.INVALID_FIELD_VALUE,
        message="Invalid period",
        details={'field': 'period', 'allowed': ['annual', 'jan-jun', 'jul-dec']}
    )

    assert error.detail['code'] == 'invalid_field_value'
    assert error.detail['message'] == "Invalid period"
    assert error.detail['field'] == 'period'
    assert 'allowed' in error.detail


def test_authentication_required_helper():
    """Test authentication_required helper."""
    error = authentication_required()

    assert error.status_code == 401
    assert error.detail['code'] == 'authentication_required'


def test_invalid_credentials_helper():
    """Test invalid_credentials helper."""
    error = invalid_credentials()

    assert error.status_code == 401
    assert error.detail['code'] == 'invalid_credentials'


def test_access_denied_helper():
    """Test access_denied helper."""
    error = access_denied("Insufficient permissions")

    assert error.status_code == 403
    assert error.detail['code'] == 'insufficient_permissions'
    assert error.detail['message'] == "Insufficient permissions"


def test_clinical_access_denied_helper():
    """Test clinical_access_denied helper (Phase 1 preserved)."""
    error = clinical_access_denied()

    assert error.status_code == 403
    assert error.detail['code'] == 'clinical_access_denied'


def test_source_unavailable_not_configured():
    """Test source_unavailable when not configured."""
    error = source_unavailable(configured=False)

    assert error.status_code == 503
    assert error.detail['code'] == 'source_not_configured'
    assert 'not configured' in error.detail['message']


def test_source_unavailable_read_error():
    """Test source_unavailable when configured but read fails."""
    error = source_unavailable(configured=True)

    assert error.status_code == 503
    assert error.detail['code'] == 'source_pair_unavailable'


def test_not_found_helper():
    """Test not_found helper."""
    error = not_found("User")

    assert error.status_code == 404
    assert error.detail['code'] == 'resource_not_found'
    assert 'User not found' in error.detail['message']


def test_invalid_request_helper():
    """Test invalid_request helper."""
    error = invalid_request("Period must be annual, jan-jun, or jul-dec", field="period")

    assert error.status_code == 400
    assert error.detail['code'] == 'invalid_request'
    assert 'Period must be' in error.detail['message']
    assert error.detail['field'] == 'period'


def test_invalid_request_without_field():
    """Test invalid_request without specific field."""
    error = invalid_request("Invalid request body")

    assert error.status_code == 400
    assert error.detail['code'] == 'invalid_request'
    assert 'field' not in error.detail
