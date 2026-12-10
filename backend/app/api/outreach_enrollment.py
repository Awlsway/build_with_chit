"""Outreach enrollment and pairing API - Phase 8 WP-08B.

Endpoints for QR pairing codes, device enrollment, and device management.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from fastapi.responses import JSONResponse

from ..core.guards import get_current_user, require_admin
from ..schemas.outreach import (
    PairingCodeRequest,
    PairingCodeResponse,
    PairingCodeStatusResponse,
    PairingCodeCancelResponse,
    DeviceEnrollmentRequest,
    DeviceEnrollmentResponse,
    DeviceListItem,
    DeviceListResponse,
)
from ..services.outreach.enrollment import EnrollmentService
from ..repositories.outreach import (
    get_pairing_repository,
    get_device_repository,
    get_worker_repository,
    get_certificate_repository,
)


router = APIRouter()


def get_enrollment_service(request: Request) -> EnrollmentService:
    """Dependency to get enrollment service with repositories."""
    pairing_repo = get_pairing_repository()
    device_repo = get_device_repository()
    worker_repo = get_worker_repository()
    cert_repo = get_certificate_repository()

    return EnrollmentService(
        pairing_repo=pairing_repo,
        device_repo=device_repo,
        worker_repo=worker_repo,
        certificate_repo=cert_repo
    )


def require_enrollment_access(user: dict = Depends(get_current_user)) -> dict:
    """Require admin or officer role for enrollment operations."""
    if user['role'] not in ('admin', 'officer'):
        raise HTTPException(
            status_code=403,
            detail="Enrollment operations require admin or officer role"
        )
    return user


def require_device_access(user: dict = Depends(get_current_user)) -> dict:
    """Require admin, officer, or assistant role for device viewing."""
    if user['role'] not in ('admin', 'officer', 'assistant'):
        raise HTTPException(
            status_code=403,
            detail="Device access requires admin, officer, or assistant role"
        )
    return user


# ============================================================================
# Pairing Code Endpoints (Browser Auth: admin/officer)
# ============================================================================

@router.post(
    "/api/outreach/pairing-codes",
    response_model=PairingCodeResponse,
    summary="Create QR pairing code"
)
async def create_pairing_code(
    request: PairingCodeRequest,
    user: dict = Depends(require_enrollment_access),
    service: EnrollmentService = Depends(get_enrollment_service)
) -> PairingCodeResponse:
    """Create QR pairing code with 5-minute expiry.

    Admin/officer only. Returns pairing code for QR generation.
    """
    result = service.create_pairing_code(
        office_id=request.office_id,
        created_by_user_id=user['username']
    )

    # Generate QR data payload (simple format for now)
    qr_data = f"pairing:{result['pairing_code']}:office:{result['office_id']}"

    return PairingCodeResponse(
        code_id=result['code_id'],
        pairing_code=result['pairing_code'],
        office_id=result['office_id'],
        issued_at=result['issued_at'],
        expires_at=result['expires_at'],
        qr_data=qr_data
    )


@router.get(
    "/api/outreach/pairing-codes/{code_id}",
    response_model=PairingCodeStatusResponse,
    summary="Get pairing code status"
)
async def get_pairing_code_status(
    code_id: int = Path(..., description="Pairing code ID"),
    user: dict = Depends(require_enrollment_access),
    service: EnrollmentService = Depends(get_enrollment_service)
) -> PairingCodeStatusResponse:
    """Get pairing code status and consumption details.

    Admin/officer only.
    """
    pairing_repo = get_pairing_repository()
    code_record = pairing_repo.get_code_by_id(code_id)

    if not code_record:
        raise HTTPException(
            status_code=404,
            detail=f"Pairing code {code_id} not found"
        )

    return PairingCodeStatusResponse(
        code_id=code_record['id'],
        status=code_record['status'],
        device_id=code_record.get('device_id'),
        worker_id=code_record.get('worker_id'),
        expires_at=code_record['expires_at']
    )


@router.post(
    "/api/outreach/pairing-codes/{code_id}/cancel",
    response_model=PairingCodeCancelResponse,
    summary="Cancel pairing code"
)
async def cancel_pairing_code(
    code_id: int = Path(..., description="Pairing code ID"),
    user: dict = Depends(require_enrollment_access),
    service: EnrollmentService = Depends(get_enrollment_service)
) -> PairingCodeCancelResponse:
    """Cancel unused pairing code.

    Admin/officer only. Only unused codes can be cancelled.
    """
    success = service.cancel_pairing_code(str(code_id))

    if not success:
        raise HTTPException(
            status_code=400,
            detail="Cannot cancel pairing code (not found or already consumed)"
        )

    return PairingCodeCancelResponse(success=True)


# ============================================================================
# Device Enrollment Endpoint (Pairing Code Auth)
# ============================================================================

@router.post(
    "/api/outreach/devices/enroll",
    response_model=DeviceEnrollmentResponse,
    summary="Enroll device via pairing"
)
async def enroll_device(
    request: DeviceEnrollmentRequest,
    service: EnrollmentService = Depends(get_enrollment_service)
) -> DeviceEnrollmentResponse:
    """Device enrollment endpoint called by phone via pairing code.

    No browser session required - pairing code serves as authentication.
    Returns device credential (bearer token) on success.
    """
    result = service.enroll_device(
        pairing_code=request.pairing_code,
        device_identity={
            'device_id': request.device_id,
            'device_name': request.device_name,
            'worker_id': request.worker_id,
            'worker_username': request.worker_username,
            'worker_display_name': request.worker_display_name
        }
    )

    return DeviceEnrollmentResponse(
        success=result['success'],
        error=result.get('error'),
        device_id=result.get('device_id'),
        worker_id=result.get('worker_id'),
        credential=result.get('credential')
    )


# ============================================================================
# Device Management Endpoints (Browser Auth: admin/officer/assistant)
# ============================================================================

@router.get(
    "/api/outreach/devices",
    response_model=DeviceListResponse,
    summary="List enrolled devices"
)
async def list_devices(
    status: Optional[str] = Query(None, description="Filter by status (active|revoked|retired)"),
    worker_id: Optional[str] = Query(None, description="Filter by worker ID"),
    user: dict = Depends(require_device_access),
    service: EnrollmentService = Depends(get_enrollment_service)
) -> DeviceListResponse:
    """List enrolled devices with status and trust information.

    Admin/officer/assistant can view devices.
    """
    device_repo = get_device_repository()

    # Get all devices or filter by status
    if status:
        devices = device_repo.get_devices_by_status(status)
    else:
        devices = device_repo.get_all_devices()

    # Filter by worker if specified
    if worker_id:
        devices = [d for d in devices if d['worker_id'] == worker_id]

    # Convert to response format
    device_items = [
        DeviceListItem(
            device_id=d['device_id'],
            device_name=d.get('device_name'),
            worker_id=d['worker_id'],
            status=d['status'],
            paired_at=d['paired_at'],
            trust_status=d['trust_status'],
            certificate_generation=d.get('certificate_generation')
        )
        for d in devices
    ]

    return DeviceListResponse(
        devices=device_items,
        total=len(device_items)
    )
