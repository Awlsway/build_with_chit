"""Pydantic schemas for Outreach API endpoints.

Phase 8 WP-08B and WP-08E: Request/response models for enrollment, certificates, and backup.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


# ============================================================================
# Pairing Code Schemas (WP-08B)
# ============================================================================

class PairingCodeRequest(BaseModel):
    """Request to create QR pairing code."""
    office_id: str = Field(..., description="Office/facility ID for binding")


class PairingCodeResponse(BaseModel):
    """Response with pairing code details."""
    code_id: int = Field(..., description="Database ID of pairing code")
    pairing_code: str = Field(..., description="Plaintext pairing code (UUID)")
    office_id: str = Field(..., description="Office ID")
    issued_at: str = Field(..., description="Issue timestamp (ISO 8601)")
    expires_at: str = Field(..., description="Expiry timestamp (ISO 8601)")
    qr_data: Optional[str] = Field(None, description="QR code data payload")


class PairingCodeStatusResponse(BaseModel):
    """Pairing code status response."""
    code_id: int
    status: str = Field(..., description="unused|used|cancelled|expired")
    device_id: Optional[str] = Field(None, description="Device ID if consumed")
    worker_id: Optional[str] = Field(None, description="Worker ID if consumed")
    expires_at: str = Field(..., description="Expiry timestamp")


class PairingCodeCancelResponse(BaseModel):
    """Pairing code cancellation response."""
    success: bool


# ============================================================================
# Device Enrollment Schemas (WP-08B)
# ============================================================================

class DeviceEnrollmentRequest(BaseModel):
    """Device enrollment request (from phone via pairing)."""
    pairing_code: str = Field(..., description="Pairing code from QR")
    device_id: str = Field(..., description="Device UUID")
    device_name: str = Field(..., description="Device name/model")
    worker_id: str = Field(..., description="Worker UUID")
    worker_username: str = Field(..., description="Worker username")
    worker_display_name: Optional[str] = Field(None, description="Worker display name")


class DeviceEnrollmentResponse(BaseModel):
    """Device enrollment response."""
    success: bool
    error: Optional[str] = Field(None, description="Error code if failed")
    device_id: Optional[str] = Field(None, description="Enrolled device ID")
    worker_id: Optional[str] = Field(None, description="Worker ID")
    credential: Optional[str] = Field(None, description="Bearer token for device auth")


# ============================================================================
# Certificate Schemas (WP-08B)
# ============================================================================

class CertificateIssueRequest(BaseModel):
    """Request to issue initial certificate."""
    certificate_sha256: str = Field(..., description="SHA256 hash of certificate")
    expires_at: Optional[str] = Field(None, description="Certificate expiry (ISO 8601)")


class CertificateIssueResponse(BaseModel):
    """Certificate issue response."""
    success: bool
    error: Optional[str] = Field(None, description="Error code if failed")
    certificate_id: Optional[int] = Field(None, description="Certificate database ID")
    generation: Optional[int] = Field(None, description="Certificate generation number")


class TrustBootstrapRequest(BaseModel):
    """Bootstrap trust request from device."""
    bootstrap_id: str = Field(..., description="Bootstrap UUID")
    authority_jwk: Dict[str, Any] = Field(..., description="Authority JWK public key")
    not_before: int = Field(..., description="Trust valid from (Unix timestamp)")
    expires_at: int = Field(..., description="Trust expires at (Unix timestamp)")


class TrustBootstrapResponse(BaseModel):
    """Trust bootstrap response."""
    success: bool
    error: Optional[str] = Field(None, description="Error code if failed")


class TrustConfirmResponse(BaseModel):
    """Trust confirmation response."""
    success: bool
    error: Optional[str] = Field(None, description="Error code if failed")
    trust_status: Optional[str] = Field(None, description="confirmed|pending_bootstrap")


# ============================================================================
# Certificate Renewal Schemas (WP-08B)
# ============================================================================

class RenewalGrantRequest(BaseModel):
    """Request to create renewal grant."""
    device_id: str = Field(..., description="Device UUID to renew")


class RenewalGrantResponse(BaseModel):
    """Renewal grant creation response."""
    success: bool
    error: Optional[str] = Field(None, description="Error code if failed")
    grant_id: Optional[str] = Field(None, description="Renewal grant UUID")
    from_generation: Optional[int] = Field(None, description="Current certificate generation")
    to_generation: Optional[int] = Field(None, description="New certificate generation")
    expires_at: Optional[str] = Field(None, description="Grant expiry (ISO 8601)")


class RenewalClaimRequest(BaseModel):
    """Request to claim renewal grant."""
    device_id: str = Field(..., description="Device UUID claiming renewal")


class RenewalClaimResponse(BaseModel):
    """Renewal claim response."""
    success: bool
    error: Optional[str] = Field(None, description="Error code if failed")
    receipt_id: Optional[str] = Field(None, description="Renewal receipt UUID")


class RenewalConfirmRequest(BaseModel):
    """Request to confirm renewal."""
    device_id: str = Field(..., description="Device UUID confirming renewal")


class RenewalConfirmResponse(BaseModel):
    """Renewal confirmation response."""
    success: bool
    error: Optional[str] = Field(None, description="Error code if failed")
    new_generation: Optional[int] = Field(None, description="New certificate generation")


# ============================================================================
# Device Management Schemas (WP-08B)
# ============================================================================

class DeviceListItem(BaseModel):
    """Single device in list."""
    device_id: str = Field(..., description="Device UUID")
    device_name: Optional[str] = Field(None, description="Device name/model")
    worker_id: str = Field(..., description="Worker UUID")
    status: str = Field(..., description="active|revoked|retired")
    paired_at: str = Field(..., description="Pairing timestamp (ISO 8601)")
    trust_status: str = Field(..., description="Trust status")
    certificate_generation: Optional[int] = Field(None, description="Current certificate generation")


class DeviceListResponse(BaseModel):
    """Device list response."""
    devices: List[DeviceListItem] = Field(..., description="List of devices")
    total: int = Field(..., description="Total number of devices")


# ============================================================================
# Backup Schemas (WP-08E)
# ============================================================================

class BackupStatusItem(BaseModel):
    """Single backup item."""
    backup_id: str = Field(..., description="Backup UUID")
    created_at: str = Field(..., description="Creation timestamp (ISO 8601)")
    reason: str = Field(..., description="Backup reason")
    file_size: int = Field(..., description="Backup file size (bytes)")
    sha256: str = Field(..., description="SHA256 checksum")
    verified: bool = Field(..., description="Verification status")


class BackupStatusResponse(BaseModel):
    """Backup status and history response."""
    most_recent: Optional[BackupStatusItem] = Field(None, description="Most recent backup")
    history: List[BackupStatusItem] = Field(..., description="Backup history")
    total_backups: int = Field(..., description="Total number of backups")


class BackupCreateRequest(BaseModel):
    """Request to create backup."""
    reason: str = Field(..., description="Backup reason (manual, pre_migration, etc.)")


class BackupCreateResponse(BaseModel):
    """Backup creation response."""
    success: bool
    error: Optional[str] = Field(None, description="Error code if failed")
    backup_id: Optional[str] = Field(None, description="Backup UUID")
    filename: Optional[str] = Field(None, description="Backup filename")
    created_at: Optional[str] = Field(None, description="Creation timestamp")
    file_size: Optional[int] = Field(None, description="Backup size (bytes)")
    sha256: Optional[str] = Field(None, description="SHA256 checksum")


# ============================================================================
# Synchronization Schemas (WP-08C)
# ============================================================================

class SyncOperation(BaseModel):
    """Single operation in sync batch."""
    operation_id: str = Field(..., description="Operation UUID")
    sequence: int = Field(..., description="Sequence number")
    worker_id: str = Field(..., description="Worker UUID")
    entity_type: str = Field(..., description="worker|hotspot|encounter")
    entity_id: str = Field(..., description="Entity UUID")
    action: str = Field(..., description="create|update|delete")
    revision: int = Field(..., ge=1, description="Revision number (≥1)")
    payload: dict = Field(..., description="Entity payload")


class SyncBatchRequest(BaseModel):
    """Batch synchronization request."""
    batch_id: str = Field(..., description="Batch UUID")
    worker_id: str = Field(..., description="Worker UUID")
    operations: List[SyncOperation] = Field(..., min_length=1, max_length=100, description="Operations (1-100)")


class OperationResult(BaseModel):
    """Result for single operation."""
    operation_id: str = Field(..., description="Operation UUID")
    status: str = Field(..., description="accepted|rejected")
    error: Optional[str] = Field(None, description="Error message if rejected")
    error_code: Optional[str] = Field(None, description="Error code if rejected")
    retryable: Optional[bool] = Field(None, description="Whether error is retryable")
    accepted_at: Optional[str] = Field(None, description="Acceptance timestamp (ISO 8601)")
    duplicate: Optional[bool] = Field(None, description="Whether operation was duplicate")


class SyncBatchResponse(BaseModel):
    """Batch synchronization response."""
    ok: bool = Field(..., description="Overall batch success")
    batch_id: str = Field(..., description="Batch UUID")
    processed_at: str = Field(..., description="Processing timestamp (ISO 8601)")
    operations: List[OperationResult] = Field(..., description="Per-operation results")
    accepted_count: int = Field(..., description="Number of accepted operations")
    rejected_count: int = Field(..., description="Number of rejected operations")


class SyncStatusResponse(BaseModel):
    """Sync status response."""
    device_id: str = Field(..., description="Device UUID")
    worker_id: str = Field(..., description="Worker UUID")
    last_sync_at: Optional[str] = Field(None, description="Last sync timestamp (ISO 8601)")
    last_accepted_sequence: int = Field(..., description="Last accepted sequence number")
    last_accepted_operation_id: Optional[str] = Field(None, description="Last accepted operation UUID")
    trust_status: str = Field(..., description="Certificate trust status")
    device_status: str = Field(..., description="Device status (active|revoked|retired)")
    pending_operations: int = Field(..., description="Pending operations count (always 0)")
