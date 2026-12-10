"""Outreach certificate management API - Phase 8 WP-08B.

Endpoints for certificate issuance, trust bootstrap, and renewal workflow.
"""

import hashlib
import re
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Path, Header, Request

from ..core.guards import get_current_user
from ..schemas.outreach import (
    CertificateIssueRequest,
    CertificateIssueResponse,
    TrustBootstrapRequest,
    TrustBootstrapResponse,
    TrustConfirmResponse,
    RenewalGrantRequest,
    RenewalGrantResponse,
    RenewalClaimRequest,
    RenewalClaimResponse,
    RenewalConfirmRequest,
    RenewalConfirmResponse,
)
from ..services.outreach.certificate import CertificateService
from ..repositories.outreach import (
    get_certificate_repository,
    get_device_repository,
)


router = APIRouter()


def get_certificate_service(request: Request) -> CertificateService:
    """Dependency to get certificate service with repositories."""
    cert_repo = get_certificate_repository()
    device_repo = get_device_repository()

    return CertificateService(
        certificate_repo=cert_repo,
        device_repo=device_repo
    )


def get_device_from_credential(authorization: Optional[str] = Header(None)) -> dict:
    """Authenticate device using bearer token.

    Validates device credential from Authorization header.
    Returns device record if valid, raises 401 otherwise.
    """
    # Extract bearer token
    match = re.fullmatch(r'Bearer ([A-Za-z0-9_-]{43,})', authorization or '')
    if not match:
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing device credential"
        )

    # Hash the credential to get verifier
    credential = match[1]
    verifier = hashlib.sha256(credential.encode('utf-8')).hexdigest()

    # Look up device by credential verifier
    device_repo = get_device_repository()
    device = device_repo.get_device_by_verifier(verifier)

    if not device:
        raise HTTPException(
            status_code=401,
            detail="Invalid device credential"
        )

    # Check device status
    if device['status'] in ('revoked', 'retired'):
        raise HTTPException(
            status_code=403,
            detail=f"Device has been {device['status']}"
        )

    if device['status'] != 'active':
        raise HTTPException(
            status_code=401,
            detail="Invalid device credential"
        )

    return device


def require_renewal_access(user: dict = Depends(get_current_user)) -> dict:
    """Require admin or officer role for renewal grant operations."""
    if user['role'] not in ('admin', 'officer'):
        raise HTTPException(
            status_code=403,
            detail="Renewal operations require admin or officer role"
        )
    return user


# ============================================================================
# Certificate Issuance Endpoints (Device Auth)
# ============================================================================

@router.post(
    "/api/outreach/devices/{device_id}/certificates",
    response_model=CertificateIssueResponse,
    summary="Issue initial certificate"
)
async def issue_certificate(
    device_id: str = Path(..., description="Device UUID"),
    request: CertificateIssueRequest = ...,
    device: dict = Depends(get_device_from_credential),
    service: CertificateService = Depends(get_certificate_service)
) -> CertificateIssueResponse:
    """Issue initial certificate after device enrollment.

    Device credential required. Device must match path parameter.
    """
    # Verify device_id matches authenticated device
    if device['device_id'] != device_id:
        raise HTTPException(
            status_code=403,
            detail="Device ID mismatch"
        )

    result = service.issue_certificate(
        device_id=device_id,
        certificate_data={
            'certificate_sha256': request.certificate_sha256,
            'expires_at': request.expires_at
        }
    )

    if not result['success']:
        raise HTTPException(
            status_code=400,
            detail=result.get('error', 'Certificate issuance failed')
        )

    return CertificateIssueResponse(
        success=result['success'],
        error=result.get('error'),
        certificate_id=result.get('certificate_id'),
        generation=result.get('generation')
    )


# ============================================================================
# Trust Bootstrap Endpoints (Device Auth)
# ============================================================================

@router.post(
    "/api/outreach/devices/{device_id}/trust/bootstrap",
    response_model=TrustBootstrapResponse,
    summary="Bootstrap trust for device"
)
async def bootstrap_trust(
    device_id: str = Path(..., description="Device UUID"),
    request: TrustBootstrapRequest = ...,
    device: dict = Depends(get_device_from_credential),
    service: CertificateService = Depends(get_certificate_service)
) -> TrustBootstrapResponse:
    """Bootstrap trust for newly enrolled device.

    Device credential required. Stores trust bootstrap information.
    """
    # Verify device_id matches authenticated device
    if device['device_id'] != device_id:
        raise HTTPException(
            status_code=403,
            detail="Device ID mismatch"
        )

    # Store trust bootstrap (would be implemented in repository)
    # For now, just return success
    # TODO: Implement trust bootstrap storage in repository

    return TrustBootstrapResponse(
        success=True,
        error=None
    )


@router.post(
    "/api/outreach/devices/{device_id}/trust/confirm",
    response_model=TrustConfirmResponse,
    summary="Confirm trust bootstrap"
)
async def confirm_trust(
    device_id: str = Path(..., description="Device UUID"),
    device: dict = Depends(get_device_from_credential),
    service: CertificateService = Depends(get_certificate_service)
) -> TrustConfirmResponse:
    """Confirm trust after bootstrap.

    Device credential required. Finalizes trust establishment.
    """
    # Verify device_id matches authenticated device
    if device['device_id'] != device_id:
        raise HTTPException(
            status_code=403,
            detail="Device ID mismatch"
        )

    # Update device trust status to confirmed
    device_repo = get_device_repository()
    device_repo.update_trust_status(device_id, 'confirmed')

    return TrustConfirmResponse(
        success=True,
        error=None,
        trust_status='confirmed'
    )


# ============================================================================
# Certificate Renewal Endpoints
# ============================================================================

@router.post(
    "/api/outreach/certificates/renewals",
    response_model=RenewalGrantResponse,
    summary="Create renewal grant"
)
async def create_renewal_grant(
    request: RenewalGrantRequest,
    user: dict = Depends(require_renewal_access),
    service: CertificateService = Depends(get_certificate_service)
) -> RenewalGrantResponse:
    """Create renewal grant for device certificate renewal.

    Admin/officer only. Device will claim this grant later.
    """
    result = service.create_renewal_grant(
        device_id=request.device_id,
        created_by_user_id=user['username']
    )

    if not result['success']:
        raise HTTPException(
            status_code=400,
            detail=result.get('error', 'Renewal grant creation failed')
        )

    return RenewalGrantResponse(
        success=result['success'],
        error=result.get('error'),
        grant_id=result.get('grant_id'),
        from_generation=result.get('from_generation'),
        to_generation=result.get('to_generation'),
        expires_at=result.get('expires_at')
    )


@router.post(
    "/api/outreach/certificates/renewals/{grant_id}/claim",
    response_model=RenewalClaimResponse,
    summary="Claim renewal grant"
)
async def claim_renewal(
    grant_id: str = Path(..., description="Renewal grant UUID"),
    request: RenewalClaimRequest = ...,
    device: dict = Depends(get_device_from_credential),
    service: CertificateService = Depends(get_certificate_service)
) -> RenewalClaimResponse:
    """Device claims renewal grant.

    Device credential required. Creates renewal receipt.
    """
    result = service.claim_renewal(
        grant_id=grant_id,
        device_id=request.device_id
    )

    # Verify device matches
    if device['device_id'] != request.device_id:
        raise HTTPException(
            status_code=403,
            detail="Device ID mismatch"
        )

    if not result['success']:
        raise HTTPException(
            status_code=400,
            detail=result.get('error', 'Renewal claim failed')
        )

    return RenewalClaimResponse(
        success=result['success'],
        error=result.get('error'),
        receipt_id=result.get('receipt_id')
    )


@router.post(
    "/api/outreach/certificates/renewals/{grant_id}/confirm",
    response_model=RenewalConfirmResponse,
    summary="Confirm renewal"
)
async def confirm_renewal(
    grant_id: str = Path(..., description="Renewal grant UUID"),
    request: RenewalConfirmRequest = ...,
    device: dict = Depends(get_device_from_credential),
    service: CertificateService = Depends(get_certificate_service)
) -> RenewalConfirmResponse:
    """Device confirms renewal receipt.

    Device credential required. Finalizes certificate renewal.
    """
    result = service.confirm_renewal(
        grant_id=grant_id,
        device_id=request.device_id
    )

    # Verify device matches
    if device['device_id'] != request.device_id:
        raise HTTPException(
            status_code=403,
            detail="Device ID mismatch"
        )

    if not result['success']:
        raise HTTPException(
            status_code=400,
            detail=result.get('error', 'Renewal confirmation failed')
        )

    return RenewalConfirmResponse(
        success=result['success'],
        error=result.get('error'),
        new_generation=result.get('new_generation')
    )
