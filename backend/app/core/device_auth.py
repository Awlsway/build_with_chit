"""Device authentication for Outreach API endpoints.

Provides bearer token authentication for device requests using credential verifiers.
"""
import hashlib
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from ..core.config import get_config
from ..repositories.outreach.devices import DeviceRepository
from ..repositories.outreach.constants import DeviceStatus, TrustStatus


security = HTTPBearer()


def get_outreach_db_path():
    """Get path to outreach.db from configuration.

    Returns:
        Path to outreach database
    """
    config = get_config()
    return config.storage.root / 'outreach.db'


def get_device_repository() -> DeviceRepository:
    """Get DeviceRepository instance.

    Returns:
        DeviceRepository configured with outreach.db path
    """
    db_path = get_outreach_db_path()
    return DeviceRepository(db_path)


async def get_authenticated_device(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """Authenticate device using bearer token.

    Validates:
    - Bearer token format
    - Device exists
    - Device is active (not revoked/retired)
    - Certificate trust is confirmed

    Args:
        credentials: HTTP bearer token from Authorization header

    Returns:
        Device dict with device_id, worker_id, status, trust_status, etc.

    Raises:
        HTTPException: 401 if invalid credentials, 403 if device not authorized
    """
    token = credentials.credentials

    # Hash token to get credential verifier
    verifier = hashlib.sha256(token.encode('utf-8')).hexdigest()

    # Look up device by verifier
    device_repo = get_device_repository()
    device = device_repo.get_device_by_verifier(verifier)

    if not device:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid device credentials"
        )

    # Check device status
    if device['status'] not in (DeviceStatus.ACTIVE.value,):
        # Device is revoked or retired
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Device {device['status']}"
        )

    # Check trust status - must be confirmed for sync operations
    if device['trust_status'] != TrustStatus.CONFIRMED.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Certificate trust not confirmed"
        )

    return device
