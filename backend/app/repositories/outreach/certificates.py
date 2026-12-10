"""Repository for certificate tracking and renewals."""
import sqlite3
from pathlib import Path
from typing import Optional
from .base import BaseRepository
from .constants import TableName, CertificateStatus, CertificateTrustState, RenewalStatus


class CertificateRepository(BaseRepository):
    """Repository for certificate tracking and renewals."""

    # Certificate lifecycle methods

    def create_certificate(self, cert: dict) -> int:
        """Create certificate record.

        Args:
            cert: Dict with device_id, generation, certificate_sha256,
                 issued_at, expires_at, status

        Returns:
            Certificate ID (database autoincrement)
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                INSERT INTO {TableName.CERTIFICATES} (
                    device_id, generation, certificate_sha256, issued_at,
                    expires_at, status
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    cert['device_id'],
                    cert['generation'],
                    cert['certificate_sha256'],
                    cert['issued_at'],
                    cert.get('expires_at'),
                    cert.get('status', CertificateStatus.ACTIVE.value)
                )
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def get_active_certificate(self, device_id: str) -> Optional[dict]:
        """Get active certificate for device.

        Args:
            device_id: Device UUID

        Returns:
            Certificate dict or None
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT id, device_id, generation, certificate_sha256, issued_at,
                       expires_at, status
                FROM {TableName.CERTIFICATES}
                WHERE device_id = ? AND status = ?
                ORDER BY generation DESC
                LIMIT 1
                """,
                (device_id, CertificateStatus.ACTIVE.value)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_certificate_by_generation(self, device_id: str, generation: int) -> Optional[dict]:
        """Get certificate by device and generation.

        Args:
            device_id: Device UUID
            generation: Certificate generation number

        Returns:
            Certificate dict or None
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT id, device_id, generation, certificate_sha256, issued_at,
                       expires_at, status
                FROM {TableName.CERTIFICATES}
                WHERE device_id = ? AND generation = ?
                """,
                (device_id, generation)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def supersede_certificate(self, cert_id: int) -> bool:
        """Mark certificate as superseded.

        Args:
            cert_id: Certificate ID

        Returns:
            True if certificate was superseded, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.CERTIFICATES}
                SET status = ?
                WHERE id = ?
                """,
                (CertificateStatus.SUPERSEDED.value, cert_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    # Trust bootstrap methods

    def create_trust_bootstrap(self, trust: dict) -> int:
        """Create trust bootstrap record.

        Args:
            trust: Dict with device_id, bootstrap_id, authority_id, authority_kid,
                  authority_jwk, not_before, expires_at, status

        Returns:
            Trust record ID (database autoincrement)
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                INSERT INTO {TableName.CERTIFICATE_TRUST} (
                    device_id, bootstrap_id, authority_id, authority_kid,
                    authority_jwk, not_before, expires_at, status, confirmed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL)
                """,
                (
                    trust['device_id'],
                    trust['bootstrap_id'],
                    trust['authority_id'],
                    trust['authority_kid'],
                    trust['authority_jwk'],
                    trust['not_before'],
                    trust['expires_at'],
                    trust.get('status', CertificateTrustState.PENDING.value)
                )
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def get_trust_by_bootstrap_id(self, bootstrap_id: str) -> Optional[dict]:
        """Get trust by bootstrap_id.

        Args:
            bootstrap_id: Bootstrap UUID

        Returns:
            Trust dict or None
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT id, device_id, bootstrap_id, authority_id, authority_kid,
                       authority_jwk, not_before, expires_at, status, confirmed_at
                FROM {TableName.CERTIFICATE_TRUST}
                WHERE bootstrap_id = ?
                """,
                (bootstrap_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_confirmed_trust_for_device(self, device_id: str) -> Optional[dict]:
        """Get confirmed trust for device.

        Args:
            device_id: Device UUID

        Returns:
            Trust dict or None
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT id, device_id, bootstrap_id, authority_id, authority_kid,
                       authority_jwk, not_before, expires_at, status, confirmed_at
                FROM {TableName.CERTIFICATE_TRUST}
                WHERE device_id = ? AND status = ?
                ORDER BY confirmed_at DESC
                LIMIT 1
                """,
                (device_id, CertificateTrustState.CONFIRMED.value)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def confirm_trust_bootstrap(self, bootstrap_id: str, confirmed_at: str) -> bool:
        """Mark trust as confirmed.

        Args:
            bootstrap_id: Bootstrap UUID
            confirmed_at: ISO 8601 timestamp

        Returns:
            True if trust was confirmed, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.CERTIFICATE_TRUST}
                SET status = ?, confirmed_at = ?
                WHERE bootstrap_id = ?
                """,
                (CertificateTrustState.CONFIRMED.value, confirmed_at, bootstrap_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    # Renewal grant methods

    def create_renewal_grant(self, renewal: dict) -> None:
        """Create renewal grant.

        Args:
            renewal: Dict with grant_id, device_id, from_certificate_sha256,
                    from_generation, to_certificate_sha256, to_generation,
                    grant_digest, issued_by, issued_at, expires_at, status
        """
        conn = self._get_connection()
        try:
            conn.execute(
                f"""
                INSERT INTO {TableName.CERTIFICATE_RENEWALS} (
                    grant_id, device_id, from_certificate_sha256, from_generation,
                    to_certificate_sha256, to_generation, grant_digest, issued_by,
                    issued_at, expires_at, status, claimed_at, confirmed_at, receipt_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, NULL)
                """,
                (
                    renewal['grant_id'],
                    renewal['device_id'],
                    renewal['from_certificate_sha256'],
                    renewal['from_generation'],
                    renewal['to_certificate_sha256'],
                    renewal['to_generation'],
                    renewal['grant_digest'],
                    renewal['issued_by'],
                    renewal['issued_at'],
                    renewal['expires_at'],
                    renewal.get('status', RenewalStatus.UNUSED.value)
                )
            )
            conn.commit()
        finally:
            conn.close()

    def get_renewal_by_grant_id(self, grant_id: str) -> Optional[dict]:
        """Get renewal by grant_id.

        Args:
            grant_id: Grant UUID

        Returns:
            Renewal dict or None
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT grant_id, device_id, from_certificate_sha256, from_generation,
                       to_certificate_sha256, to_generation, grant_digest, issued_by,
                       issued_at, expires_at, status, claimed_at, confirmed_at, receipt_id
                FROM {TableName.CERTIFICATE_RENEWALS}
                WHERE grant_id = ?
                """,
                (grant_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_renewal_by_digest(self, grant_digest: str) -> Optional[dict]:
        """Get renewal by grant digest.

        Args:
            grant_digest: SHA-256 hash of JWS Compact

        Returns:
            Renewal dict or None
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT grant_id, device_id, from_certificate_sha256, from_generation,
                       to_certificate_sha256, to_generation, grant_digest, issued_by,
                       issued_at, expires_at, status, claimed_at, confirmed_at, receipt_id
                FROM {TableName.CERTIFICATE_RENEWALS}
                WHERE grant_digest = ?
                """,
                (grant_digest,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def claim_renewal(
        self,
        grant_id: str,
        receipt_id: str,
        claimed_at: str
    ) -> bool:
        """Mark renewal as claimed.

        Args:
            grant_id: Grant UUID
            receipt_id: Receipt UUID
            claimed_at: ISO 8601 timestamp

        Returns:
            True if renewal was claimed, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.CERTIFICATE_RENEWALS}
                SET status = ?, receipt_id = ?, claimed_at = ?
                WHERE grant_id = ?
                """,
                (RenewalStatus.CLAIMED.value, receipt_id, claimed_at, grant_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def confirm_renewal(self, grant_id: str, confirmed_at: str) -> bool:
        """Mark renewal as confirmed.

        Args:
            grant_id: Grant UUID
            confirmed_at: ISO 8601 timestamp

        Returns:
            True if renewal was confirmed, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.CERTIFICATE_RENEWALS}
                SET status = ?, confirmed_at = ?
                WHERE grant_id = ?
                """,
                (RenewalStatus.CONFIRMED.value, confirmed_at, grant_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def cancel_renewal(self, grant_id: str) -> bool:
        """Mark renewal as cancelled.

        Args:
            grant_id: Grant UUID

        Returns:
            True if renewal was cancelled, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.CERTIFICATE_RENEWALS}
                SET status = ?
                WHERE grant_id = ?
                """,
                (RenewalStatus.CANCELLED.value, grant_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()
