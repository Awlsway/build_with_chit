"""Backup setup API endpoints.

Provides REST API for backup password setup and configuration.
Admin-only endpoints for security.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional
import logging

from app.core.guards import get_current_user, require_admin
from app.services.backup.password_setup import (
    PasswordSetupService,
    PasswordSetupError,
    PasswordValidationError,
    DPAPINotAvailableError
)


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/backup/setup", tags=["backup-setup"])


# Request/Response Models
class PasswordSetupRequest(BaseModel):
    """Request to set up backup password."""
    password: str = Field(..., min_length=12, description="Backup password (min 12 characters)")


class PasswordSetupResponse(BaseModel):
    """Response from password setup."""
    success: bool
    message: str


class SetupStatusResponse(BaseModel):
    """Backup setup status."""
    is_configured: bool
    dpapi_available: bool
    validation_passed: bool
    validation_message: str


class SetupValidationResponse(BaseModel):
    """Detailed setup validation results."""
    is_valid: bool
    message: str
    details: dict


# Dependency: Password Setup Service
def get_password_service() -> PasswordSetupService:
    """Get password setup service instance."""
    return PasswordSetupService()


@router.post(
    "/password",
    response_model=PasswordSetupResponse,
    status_code=status.HTTP_200_OK,
    summary="Set up backup password",
    description="Configure backup password with DPAPI protection (admin only)"
)
async def setup_password(
    request: PasswordSetupRequest,
    _user=Depends(require_admin),
    service: PasswordSetupService = Depends(get_password_service)
) -> PasswordSetupResponse:
    """Set up or update backup password.

    Security:
    - Admin access required
    - Password validated for strength
    - Protected with Windows DPAPI
    - Password never logged or returned
    - Can be run multiple times to change password

    Args:
        request: Password setup request
        _user: Current admin user (from auth)
        service: Password setup service

    Returns:
        Setup response with success status

    Raises:
        HTTPException 400: If password is invalid
        HTTPException 503: If DPAPI is not available
        HTTPException 500: If setup fails
    """
    try:
        logger.info(f"Password setup requested by user {_user.get('username', 'unknown')}")

        result = service.setup_backup_password(request.password)

        logger.info("Password setup completed successfully")
        return PasswordSetupResponse(
            success=result.success,
            message=result.message
        )

    except PasswordValidationError as e:
        logger.warning(f"Password validation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    except DPAPINotAvailableError as e:
        logger.error(f"DPAPI not available: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"DPAPI not available: {e}"
        )

    except PasswordSetupError as e:
        logger.error(f"Password setup failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Password setup failed: {e}"
        )

    except Exception as e:
        logger.error(f"Unexpected error during password setup: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get(
    "/status",
    response_model=SetupStatusResponse,
    summary="Get backup setup status",
    description="Check if backup password is configured (admin only)"
)
async def get_setup_status(
    _user=Depends(require_admin),
    service: PasswordSetupService = Depends(get_password_service)
) -> SetupStatusResponse:
    """Get backup setup status.

    Returns:
        Setup status including configuration and validation state

    Raises:
        HTTPException 500: If status check fails
    """
    try:
        status_info = service.get_setup_status()

        return SetupStatusResponse(
            is_configured=status_info["is_configured"],
            dpapi_available=status_info["dpapi_available"],
            validation_passed=status_info["validation_passed"],
            validation_message=status_info["validation_message"]
        )

    except Exception as e:
        logger.error(f"Failed to get setup status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve setup status"
        )


@router.get(
    "/validate",
    response_model=SetupValidationResponse,
    summary="Validate backup setup",
    description="Run comprehensive validation of backup setup (admin only)"
)
async def validate_setup(
    _user=Depends(require_admin),
    service: PasswordSetupService = Depends(get_password_service)
) -> SetupValidationResponse:
    """Validate backup setup comprehensively.

    Checks:
    - DPAPI availability
    - Credential file exists and is readable
    - Password can be unprotected
    - Password meets strength requirements

    Returns:
        Validation results with detailed information

    Raises:
        HTTPException 500: If validation fails
    """
    try:
        is_valid, message = service.validate_setup()
        status_info = service.get_setup_status()

        return SetupValidationResponse(
            is_valid=is_valid,
            message=message,
            details=status_info
        )

    except Exception as e:
        logger.error(f"Validation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Validation failed"
        )


@router.delete(
    "/password",
    response_model=PasswordSetupResponse,
    summary="Remove backup password",
    description="Delete stored backup credential (admin only)"
)
async def remove_password(
    _user=Depends(require_admin),
    service: PasswordSetupService = Depends(get_password_service)
) -> PasswordSetupResponse:
    """Remove stored backup password.

    Warning: This does NOT affect existing backup archives.
    They remain encrypted with their original passwords.
    This only removes the ability to create new backups
    until a new password is configured.

    Returns:
        Response indicating if password was removed

    Raises:
        HTTPException 500: If removal fails
    """
    try:
        logger.warning(
            f"Password removal requested by user {_user.get('username', 'unknown')}"
        )

        removed = service.remove_password()

        if removed:
            logger.info("Backup credential removed")
            return PasswordSetupResponse(
                success=True,
                message="Backup credential removed successfully"
            )
        else:
            return PasswordSetupResponse(
                success=False,
                message="No credential found to remove"
            )

    except PasswordSetupError as e:
        logger.error(f"Failed to remove credential: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to remove credential: {e}"
        )

    except Exception as e:
        logger.error(f"Unexpected error removing credential: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )
