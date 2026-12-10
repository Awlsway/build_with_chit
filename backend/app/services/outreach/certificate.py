"""Service for certificate management and renewal workflow."""
import uuid
import hashlib
from datetime import datetime, timezone, timedelta
from typing import Optional

from ...repositories.outreach.certificates import CertificateRepository
from ...repositories.outreach.devices import DeviceRepository
from ...repositories.outreach.constants import (
    CertificateStatus,
    TrustStatus,
    RenewalStatus
)


class CertificateService:
    """Service for certificate management and renewal workflow."""

    def __init__(
        self,
        certificate_repo: CertificateRepository,
        device_repo: DeviceRepository
    ):
        """Initialize certificate service.

        Args:
            certificate_repo: Repository for certificates and renewals
            device_repo: Repository for device records
        """
        self.certificate_repo = certificate_repo
        self.device_repo = device_repo

    def issue_certificate(
        self,
        device_id: str,
        certificate_data: dict
    ) -> dict:
        """Issue initial certificate for newly enrolled device.

        Args:
            device_id: Device UUID
            certificate_data: Dict with certificate_sha256 and optional expires_at

        Returns:
            Dict with certificate details:
            {
                'success': bool,
                'error': Optional[str],
                'certificate_id': Optional[int],
                'generation': Optional[int],
                'certificate_sha256': Optional[str]
            }
        """
        # Check device exists
        device = self.device_repo.get_device_by_id(device_id)
        if not device:
            return {
                'success': False,
                'error': 'device_not_found',
                'certificate_id': None,
                'generation': None,
                'certificate_sha256': None
            }

        # Check if device already has a certificate
        existing_cert = self.certificate_repo.get_active_certificate(device_id)
        if existing_cert:
            return {
                'success': False,
                'error': 'device_already_has_certificate',
                'certificate_id': existing_cert['id'],
                'generation': existing_cert['generation'],
                'certificate_sha256': existing_cert['certificate_sha256']
            }

        # Create initial certificate (generation 1)
        now = self._utc_now()
        certificate_sha256 = certificate_data['certificate_sha256']

        cert_id = self.certificate_repo.create_certificate({
            'device_id': device_id,
            'generation': 1,
            'certificate_sha256': certificate_sha256,
            'issued_at': now,
            'expires_at': certificate_data.get('expires_at'),
            'status': CertificateStatus.ACTIVE.value
        })

        # Update device certificate info
        self.device_repo.update_certificate_info(
            device_id=device_id,
            certificate_sha256=certificate_sha256,
            certificate_generation=1,
            trust_status=TrustStatus.PENDING_BOOTSTRAP.value
        )

        return {
            'success': True,
            'error': None,
            'certificate_id': cert_id,
            'generation': 1,
            'certificate_sha256': certificate_sha256
        }

    def create_renewal_grant(
        self,
        device_id: str,
        created_by_user_id: str
    ) -> dict:
        """Create renewal grant for device certificate renewal.

        Args:
            device_id: Device UUID
            created_by_user_id: User ID who created the grant

        Returns:
            Dict with renewal grant details:
            {
                'success': bool,
                'error': Optional[str],
                'grant_id': Optional[str],
                'from_generation': Optional[int],
                'to_generation': Optional[int],
                'expires_at': Optional[str]
            }
        """
        # Check device exists
        device = self.device_repo.get_device_by_id(device_id)
        if not device:
            return {
                'success': False,
                'error': 'device_not_found',
                'grant_id': None,
                'from_generation': None,
                'to_generation': None,
                'expires_at': None
            }

        # Get active certificate
        active_cert = self.certificate_repo.get_active_certificate(device_id)
        if not active_cert:
            return {
                'success': False,
                'error': 'no_active_certificate',
                'grant_id': None,
                'from_generation': None,
                'to_generation': None,
                'expires_at': None
            }

        # Check device is in renewable state (trust confirmed)
        if device['trust_status'] != TrustStatus.CONFIRMED.value:
            return {
                'success': False,
                'error': 'device_not_renewable',
                'grant_id': None,
                'from_generation': active_cert['generation'],
                'to_generation': None,
                'expires_at': None
            }

        # Generate renewal grant
        grant_id = str(uuid.uuid4())
        to_generation = active_cert['generation'] + 1

        # Generate new certificate SHA256 (placeholder - actual cert generated by device)
        to_certificate_sha256 = hashlib.sha256(
            f"{device_id}-gen{to_generation}".encode('utf-8')
        ).hexdigest()

        # Create grant digest (placeholder - actual JWS created by API layer)
        grant_digest = hashlib.sha256(
            f"{grant_id}-{device_id}".encode('utf-8')
        ).hexdigest()

        now = self._utc_now()
        expires_at = self._add_minutes(now, 10)  # 10-minute expiry for renewal grant

        # Store renewal grant
        self.certificate_repo.create_renewal_grant({
            'grant_id': grant_id,
            'device_id': device_id,
            'from_certificate_sha256': active_cert['certificate_sha256'],
            'from_generation': active_cert['generation'],
            'to_certificate_sha256': to_certificate_sha256,
            'to_generation': to_generation,
            'grant_digest': grant_digest,
            'issued_by': created_by_user_id,
            'issued_at': now,
            'expires_at': expires_at,
            'status': RenewalStatus.UNUSED.value
        })

        return {
            'success': True,
            'error': None,
            'grant_id': grant_id,
            'from_generation': active_cert['generation'],
            'to_generation': to_generation,
            'expires_at': expires_at
        }

    def claim_renewal(
        self,
        grant_id: str,
        device_id: str
    ) -> dict:
        """Device claims a renewal grant.

        Args:
            grant_id: Renewal grant UUID
            device_id: Device UUID claiming the renewal

        Returns:
            Dict with claim result:
            {
                'success': bool,
                'error': Optional[str],
                'receipt_id': Optional[str]
            }
        """
        # Get renewal grant
        renewal = self.certificate_repo.get_renewal_by_grant_id(grant_id)
        if not renewal:
            return {
                'success': False,
                'error': 'grant_not_found',
                'receipt_id': None
            }

        # Verify device matches
        if renewal['device_id'] != device_id:
            return {
                'success': False,
                'error': 'device_mismatch',
                'receipt_id': None
            }

        # Check grant status
        if renewal['status'] != RenewalStatus.UNUSED.value:
            return {
                'success': False,
                'error': f"grant_already_{renewal['status']}",
                'receipt_id': None
            }

        # Check expiry
        now = self._utc_now()
        if now > renewal['expires_at']:
            return {
                'success': False,
                'error': 'grant_expired',
                'receipt_id': None
            }

        # Generate receipt ID
        receipt_id = str(uuid.uuid4())

        # Mark renewal as claimed
        self.certificate_repo.claim_renewal(
            grant_id=grant_id,
            receipt_id=receipt_id,
            claimed_at=now
        )

        return {
            'success': True,
            'error': None,
            'receipt_id': receipt_id
        }

    def confirm_renewal(
        self,
        grant_id: str,
        device_id: str
    ) -> dict:
        """Device confirms renewal receipt and activates new certificate.

        Args:
            grant_id: Renewal grant UUID
            device_id: Device UUID confirming the renewal

        Returns:
            Dict with confirmation result:
            {
                'success': bool,
                'error': Optional[str],
                'new_generation': Optional[int],
                'certificate_sha256': Optional[str]
            }
        """
        # Get renewal grant
        renewal = self.certificate_repo.get_renewal_by_grant_id(grant_id)
        if not renewal:
            return {
                'success': False,
                'error': 'grant_not_found',
                'new_generation': None,
                'certificate_sha256': None
            }

        # Verify device matches
        if renewal['device_id'] != device_id:
            return {
                'success': False,
                'error': 'device_mismatch',
                'new_generation': None,
                'certificate_sha256': None
            }

        # Check grant status (must be claimed)
        if renewal['status'] != RenewalStatus.CLAIMED.value:
            return {
                'success': False,
                'error': f"grant_not_claimed_status_{renewal['status']}",
                'new_generation': None,
                'certificate_sha256': None
            }

        # Get current active certificate
        old_cert = self.certificate_repo.get_active_certificate(device_id)
        if not old_cert:
            return {
                'success': False,
                'error': 'no_active_certificate',
                'new_generation': None,
                'certificate_sha256': None
            }

        # Create new certificate
        now = self._utc_now()
        new_cert_id = self.certificate_repo.create_certificate({
            'device_id': device_id,
            'generation': renewal['to_generation'],
            'certificate_sha256': renewal['to_certificate_sha256'],
            'issued_at': now,
            'expires_at': None,
            'status': CertificateStatus.ACTIVE.value
        })

        # Supersede old certificate
        self.certificate_repo.supersede_certificate(old_cert['id'])

        # Update device certificate info
        self.device_repo.update_certificate_info(
            device_id=device_id,
            certificate_sha256=renewal['to_certificate_sha256'],
            certificate_generation=renewal['to_generation']
        )

        # Mark renewal as confirmed
        self.certificate_repo.confirm_renewal(
            grant_id=grant_id,
            confirmed_at=now
        )

        return {
            'success': True,
            'error': None,
            'new_generation': renewal['to_generation'],
            'certificate_sha256': renewal['to_certificate_sha256']
        }

    def get_certificate_status(self, device_id: str) -> dict:
        """Get current certificate status for device.

        Args:
            device_id: Device UUID

        Returns:
            Dict with certificate status:
            {
                'device_id': str,
                'has_certificate': bool,
                'generation': Optional[int],
                'certificate_sha256': Optional[str],
                'trust_status': Optional[str],
                'is_renewable': bool
            }
        """
        # Get device
        device = self.device_repo.get_device_by_id(device_id)
        if not device:
            return {
                'device_id': device_id,
                'has_certificate': False,
                'generation': None,
                'certificate_sha256': None,
                'trust_status': None,
                'is_renewable': False
            }

        # Get active certificate
        active_cert = self.certificate_repo.get_active_certificate(device_id)

        has_certificate = active_cert is not None
        is_renewable = (
            has_certificate and
            device.get('trust_status') == TrustStatus.CONFIRMED.value
        )

        return {
            'device_id': device_id,
            'has_certificate': has_certificate,
            'generation': active_cert['generation'] if active_cert else None,
            'certificate_sha256': active_cert['certificate_sha256'] if active_cert else None,
            'trust_status': device.get('trust_status'),
            'is_renewable': is_renewable
        }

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
