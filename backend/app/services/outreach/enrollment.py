"""Service for device enrollment and pairing workflow."""
import uuid
import secrets
import hashlib
import hmac
import os
from datetime import datetime, timezone, timedelta
from typing import Optional
from pathlib import Path

from ...repositories.outreach.pairing import PairingRepository
from ...repositories.outreach.devices import DeviceRepository
from ...repositories.outreach.workers import WorkerRepository
from ...repositories.outreach.certificates import CertificateRepository
from ...repositories.outreach.constants import (
    PairingCodeStatus,
    DeviceStatus,
    WorkerStatus,
    TrustStatus
)


class EnrollmentService:
    """Service for device enrollment and pairing workflow."""

    def __init__(
        self,
        pairing_repo: PairingRepository,
        device_repo: DeviceRepository,
        worker_repo: WorkerRepository,
        certificate_repo: CertificateRepository
    ):
        """Initialize enrollment service.

        Args:
            pairing_repo: Repository for pairing codes
            device_repo: Repository for device records
            worker_repo: Repository for worker records
            certificate_repo: Repository for certificates
        """
        self.pairing_repo = pairing_repo
        self.device_repo = device_repo
        self.worker_repo = worker_repo
        self.certificate_repo = certificate_repo

    def create_pairing_code(
        self,
        office_id: str,
        created_by_user_id: str
    ) -> dict:
        """Generate QR pairing code with 5-minute expiry.

        Args:
            office_id: Office/facility ID for binding
            created_by_user_id: User ID who created the code

        Returns:
            Dict with pairing code details:
            {
                'code_id': int,
                'pairing_code': str,  # Plaintext code for QR
                'office_id': str,
                'issued_at': str,
                'expires_at': str
            }
        """
        # Generate secure random pairing code (UUID4)
        pairing_code = str(uuid.uuid4())

        # Get pepper from environment
        pepper = os.getenv('OUTREACH_PAIRING_PEPPER', 'default-pepper-change-in-production')

        # Compute HMAC hash of pairing code
        code_hash = hmac.new(
            pepper.encode('utf-8'),
            pairing_code.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        # Calculate timestamps
        now = self._utc_now()
        expires_at = self._add_minutes(now, 5)

        # Store pairing code
        code_id = self.pairing_repo.create_pairing_code(
            code_hash=code_hash,
            issued_by=created_by_user_id,
            issued_at=now,
            expires_at=expires_at
        )

        return {
            'code_id': code_id,
            'pairing_code': pairing_code,
            'office_id': office_id,
            'issued_at': now,
            'expires_at': expires_at
        }

    def validate_pairing(
        self,
        pairing_code: str,
        device_identity: dict
    ) -> dict:
        """Validate pairing code and device identity.

        Args:
            pairing_code: Plaintext pairing code from QR
            device_identity: Dict with device details (device_id, device_name, etc.)

        Returns:
            Dict with validation result:
            {
                'valid': bool,
                'error': Optional[str],
                'code_id': Optional[int]
            }
        """
        # Validate device identity structure
        if not device_identity.get('device_id'):
            return {
                'valid': False,
                'error': 'missing_device_id',
                'code_id': None
            }

        if not device_identity.get('worker_id'):
            return {
                'valid': False,
                'error': 'missing_worker_id',
                'code_id': None
            }

        # Compute code hash
        pepper = os.getenv('OUTREACH_PAIRING_PEPPER', 'default-pepper-change-in-production')
        code_hash = hmac.new(
            pepper.encode('utf-8'),
            pairing_code.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        # Look up pairing code
        code_record = self.pairing_repo.get_code_by_hash(code_hash)
        if not code_record:
            return {
                'valid': False,
                'error': 'code_not_found',
                'code_id': None
            }

        # Check status
        if code_record['status'] != PairingCodeStatus.UNUSED.value:
            return {
                'valid': False,
                'error': f"code_already_{code_record['status']}",
                'code_id': code_record['id']
            }

        # Check expiry
        now = self._utc_now()
        if now > code_record['expires_at']:
            # Mark as expired
            self.pairing_repo.expire_old_codes(now)
            return {
                'valid': False,
                'error': 'code_expired',
                'code_id': code_record['id']
            }

        # All validation checks passed
        return {
            'valid': True,
            'error': None,
            'code_id': code_record['id']
        }

    def enroll_device(
        self,
        pairing_code: str,
        device_identity: dict
    ) -> dict:
        """Complete device enrollment using validated pairing code.

        Args:
            pairing_code: Plaintext pairing code
            device_identity: Dict with device_id, device_name, worker_id, worker_username

        Returns:
            Dict with enrollment result:
            {
                'success': bool,
                'error': Optional[str],
                'device_id': Optional[str],
                'worker_id': Optional[str],
                'credential': Optional[str]  # Bearer token for device auth
            }
        """
        # Validate pairing code
        validation = self.validate_pairing(pairing_code, device_identity)
        if not validation['valid']:
            return {
                'success': False,
                'error': validation['error'],
                'device_id': None,
                'worker_id': None,
                'credential': None
            }

        code_id = validation['code_id']
        device_id = device_identity['device_id']
        worker_id = device_identity['worker_id']

        # Check if device already exists
        existing_device = self.device_repo.get_device_by_id(device_id)
        if existing_device:
            return {
                'success': False,
                'error': 'device_already_enrolled',
                'device_id': device_id,
                'worker_id': None,
                'credential': None
            }

        # Check if worker already has an active device
        active_device = self.device_repo.get_active_device_for_worker(worker_id)
        if active_device:
            return {
                'success': False,
                'error': 'worker_already_has_device',
                'device_id': None,
                'worker_id': worker_id,
                'credential': None
            }

        # Generate credential (bearer token)
        credential = secrets.token_urlsafe(32)
        credential_verifier = hashlib.sha256(credential.encode('utf-8')).hexdigest()

        # Create provisional worker if doesn't exist
        worker = self.worker_repo.get_worker(worker_id)
        if not worker:
            self.worker_repo.create_worker({
                'worker_id': worker_id,
                'username': device_identity.get('worker_username', 'unknown'),
                'display_name': device_identity.get('worker_display_name'),
                'status': WorkerStatus.PROVISIONAL.value,
                'current_revision': 0
            })

        # Create device record
        now = self._utc_now()
        self.device_repo.create_device({
            'device_id': device_id,
            'device_name': device_identity.get('device_name'),
            'worker_id': worker_id,
            'credential_verifier': credential_verifier,
            'status': DeviceStatus.ACTIVE.value,
            'paired_at': now,
            'certificate_sha256': None,
            'certificate_generation': None,
            'trust_status': TrustStatus.PENDING_BOOTSTRAP.value
        })

        # Mark pairing code as consumed
        self.pairing_repo.consume_code(
            code_id=code_id,
            device_id=device_id,
            worker_id=worker_id,
            consumed_at=now
        )

        # Return enrollment success with credential
        return {
            'success': True,
            'error': None,
            'device_id': device_id,
            'worker_id': worker_id,
            'credential': credential  # Return plaintext credential for device to store
        }

    def cancel_pairing_code(self, pairing_code_id: str) -> bool:
        """Cancel an unused pairing code.

        Args:
            pairing_code_id: Pairing code ID (database ID)

        Returns:
            True if code was cancelled, False otherwise
        """
        return self.pairing_repo.cancel_code(int(pairing_code_id))

    @staticmethod
    def _utc_now() -> str:
        """Generate ISO 8601 UTC timestamp.

        Returns:
            ISO 8601 timestamp string
        """
        return datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')

    @staticmethod
    def _add_minutes(iso_timestamp: str, minutes: int) -> str:
        """Add minutes to ISO 8601 timestamp.

        Args:
            iso_timestamp: ISO 8601 timestamp string
            minutes: Minutes to add

        Returns:
            New ISO 8601 timestamp string
        """
        dt = datetime.fromisoformat(iso_timestamp.replace('Z', '+00:00'))
        new_dt = dt + timedelta(minutes=minutes)
        return new_dt.isoformat(timespec='milliseconds').replace('+00:00', 'Z')
