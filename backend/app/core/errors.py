"""API error codes and HTTP exception utilities.

Maps application errors to HTTP responses with structured diagnostic codes.
Preserves Phase 1 behavior: 401/403 separation, specific error codes.
"""
from enum import Enum
from typing import Optional, Dict, Any
from fastapi import HTTPException


class ErrorCode(str, Enum):
    """Structured error codes for API responses.

    Maps to 08 Cross-Cutting Behaviors findings where applicable.
    """
    # Authentication (401)
    AUTHENTICATION_REQUIRED = "authentication_required"
    INVALID_CREDENTIALS = "invalid_credentials"
    SESSION_EXPIRED = "session_expired"

    # Authorization (403)
    CLINICAL_ACCESS_DENIED = "clinical_access_denied"  # Phase 1 preserved
    INSUFFICIENT_PERMISSIONS = "insufficient_permissions"

    # Configuration/Setup (503)
    SOURCE_NOT_CONFIGURED = "source_not_configured"
    SOURCE_PAIR_UNAVAILABLE = "source_pair_unavailable"  # Phase 1 preserved
    STORAGE_UNAVAILABLE = "storage_unavailable"

    # Request Validation (400)
    INVALID_REQUEST = "invalid_request"
    MISSING_REQUIRED_FIELD = "missing_required_field"
    INVALID_FIELD_VALUE = "invalid_field_value"

    # Resource (404)
    RESOURCE_NOT_FOUND = "resource_not_found"

    # Server Error (500)
    INTERNAL_ERROR = "internal_error"


def api_error(
    status_code: int,
    code: ErrorCode,
    message: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None
) -> HTTPException:
    """Create API error with structured response.

    Args:
        status_code: HTTP status code
        code: ErrorCode enum value
        message: Optional human-readable message
        details: Optional additional error details

    Returns:
        HTTPException with structured detail

    Example:
        raise api_error(401, ErrorCode.AUTHENTICATION_REQUIRED)
        raise api_error(400, ErrorCode.INVALID_FIELD_VALUE,
                       message="Invalid period", details={"field": "period"})
    """
    detail: Dict[str, Any] = {"code": code.value}

    if message:
        detail["message"] = message

    if details:
        detail.update(details)

    return HTTPException(status_code=status_code, detail=detail)


def authentication_required() -> HTTPException:
    """Standard 401 authentication required error."""
    return api_error(401, ErrorCode.AUTHENTICATION_REQUIRED)


def invalid_credentials() -> HTTPException:
    """Standard 401 invalid credentials error."""
    return api_error(401, ErrorCode.INVALID_CREDENTIALS)


def access_denied(message: str = "Access denied") -> HTTPException:
    """Standard 403 access denied error."""
    return api_error(403, ErrorCode.INSUFFICIENT_PERMISSIONS, message=message)


def clinical_access_denied() -> HTTPException:
    """Standard 403 clinical access denied (Phase 1 preserved)."""
    return api_error(403, ErrorCode.CLINICAL_ACCESS_DENIED)


def source_unavailable(configured: bool = True) -> HTTPException:
    """Standard 503 source unavailable error.

    Args:
        configured: If False, returns source_not_configured error
                   If True, returns source_pair_unavailable (read/parse error)
    """
    if not configured:
        return api_error(
            503,
            ErrorCode.SOURCE_NOT_CONFIGURED,
            message="MIS/LMIS source paths not configured"
        )
    return api_error(503, ErrorCode.SOURCE_PAIR_UNAVAILABLE)


def not_found(resource: str = "Resource") -> HTTPException:
    """Standard 404 not found error."""
    return api_error(404, ErrorCode.RESOURCE_NOT_FOUND, message=f"{resource} not found")


def invalid_request(message: str, field: Optional[str] = None) -> HTTPException:
    """Standard 400 invalid request error."""
    details = {"field": field} if field else None
    return api_error(400, ErrorCode.INVALID_REQUEST, message=message, details=details)
