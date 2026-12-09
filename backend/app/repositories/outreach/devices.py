"""Repository for device authentication and lifecycle."""
import sqlite3
from pathlib import Path
from typing import Optional
from .base import BaseRepository
from .constants import TableName, DeviceStatus


class DeviceRepository(BaseRepository):
    """Repository for device authentication and lifecycle."""

    def create_device(self, device: dict) -> None:
        """Create new device (from pairing).

        Args:
            device: Dict with device_id, device_name, worker_id, credential_verifier,
                   status, paired_at, certificate_sha256, certificate_generation, trust_status
        """
        conn = self._get_connection()
        try:
            conn.execute(
                f"""
                INSERT INTO {TableName.DEVICES} (
                    device_id, device_name, worker_id, credential_verifier, status,
                    paired_at, last_sync_at, last_accepted_sequence, last_accepted_operation_id,
                    certificate_sha256, certificate_generation, trust_status
                ) VALUES (?, ?, ?, ?, ?, ?, NULL, 0, NULL, ?, ?, ?)
                """,
                (
                    device['device_id'],
                    device.get('device_name'),
                    device['worker_id'],
                    device['credential_verifier'],
                    device.get('status', DeviceStatus.ACTIVE.value),
                    device['paired_at'],
                    device.get('certificate_sha256'),
                    device.get('certificate_generation'),
                    device.get('trust_status')
                )
            )
            conn.commit()
        finally:
            conn.close()

    def get_device_by_id(self, device_id: str) -> Optional[dict]:
        """Get device by ID.

        Args:
            device_id: Device UUID

        Returns:
            Device dict or None
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT device_id, device_name, worker_id, credential_verifier, status,
                       paired_at, last_sync_at, last_accepted_sequence, last_accepted_operation_id,
                       certificate_sha256, certificate_generation, trust_status
                FROM {TableName.DEVICES}
                WHERE device_id = ?
                """,
                (device_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_device_by_verifier(self, verifier: str) -> Optional[dict]:
        """Get device by credential verifier (for auth).

        Args:
            verifier: SHA-256 hash of bearer token

        Returns:
            Device dict or None
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT device_id, device_name, worker_id, credential_verifier, status,
                       paired_at, last_sync_at, last_accepted_sequence, last_accepted_operation_id,
                       certificate_sha256, certificate_generation, trust_status
                FROM {TableName.DEVICES}
                WHERE credential_verifier = ?
                """,
                (verifier,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def update_sync_status(
        self,
        device_id: str,
        last_sync_at: str,
        last_accepted_sequence: int,
        last_accepted_operation_id: str
    ) -> bool:
        """Update device sync tracking.

        Args:
            device_id: Device UUID
            last_sync_at: ISO 8601 timestamp of last sync
            last_accepted_sequence: Highest accepted sequence number
            last_accepted_operation_id: Last accepted operation UUID

        Returns:
            True if device was updated, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.DEVICES}
                SET last_sync_at = ?,
                    last_accepted_sequence = ?,
                    last_accepted_operation_id = ?
                WHERE device_id = ?
                """,
                (last_sync_at, last_accepted_sequence, last_accepted_operation_id, device_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def update_certificate_info(
        self,
        device_id: str,
        certificate_sha256: str,
        certificate_generation: int,
        trust_status: Optional[str] = None
    ) -> bool:
        """Update device certificate information.

        Args:
            device_id: Device UUID
            certificate_sha256: SHA-256 hash of certificate
            certificate_generation: Certificate generation number
            trust_status: Optional trust status update

        Returns:
            True if device was updated, False if not found
        """
        conn = self._get_connection()
        try:
            if trust_status:
                cursor = conn.execute(
                    f"""
                    UPDATE {TableName.DEVICES}
                    SET certificate_sha256 = ?,
                        certificate_generation = ?,
                        trust_status = ?
                    WHERE device_id = ?
                    """,
                    (certificate_sha256, certificate_generation, trust_status, device_id)
                )
            else:
                cursor = conn.execute(
                    f"""
                    UPDATE {TableName.DEVICES}
                    SET certificate_sha256 = ?,
                        certificate_generation = ?
                    WHERE device_id = ?
                    """,
                    (certificate_sha256, certificate_generation, device_id)
                )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def revoke_device(self, device_id: str) -> bool:
        """Mark device as revoked.

        Args:
            device_id: Device UUID

        Returns:
            True if device was revoked, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.DEVICES}
                SET status = ?
                WHERE device_id = ?
                """,
                (DeviceStatus.REVOKED.value, device_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def retire_device(self, device_id: str) -> bool:
        """Mark device as retired.

        Args:
            device_id: Device UUID

        Returns:
            True if device was retired, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.DEVICES}
                SET status = ?
                WHERE device_id = ?
                """,
                (DeviceStatus.RETIRED.value, device_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def list_devices_for_worker(self, worker_id: str) -> list[dict]:
        """List all devices for worker.

        Args:
            worker_id: Worker UUID

        Returns:
            List of device dicts
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT device_id, device_name, worker_id, credential_verifier, status,
                       paired_at, last_sync_at, last_accepted_sequence, last_accepted_operation_id,
                       certificate_sha256, certificate_generation, trust_status
                FROM {TableName.DEVICES}
                WHERE worker_id = ?
                ORDER BY paired_at DESC
                """,
                (worker_id,)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_active_device_for_worker(self, worker_id: str) -> Optional[dict]:
        """Get active device for worker (one max).

        Args:
            worker_id: Worker UUID

        Returns:
            Active device dict or None
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT device_id, device_name, worker_id, credential_verifier, status,
                       paired_at, last_sync_at, last_accepted_sequence, last_accepted_operation_id,
                       certificate_sha256, certificate_generation, trust_status
                FROM {TableName.DEVICES}
                WHERE worker_id = ? AND status = ?
                ORDER BY paired_at DESC
                LIMIT 1
                """,
                (worker_id, DeviceStatus.ACTIVE.value)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_all_devices(self) -> list[dict]:
        """Get all devices.

        Returns:
            List of all device dicts
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT device_id, device_name, worker_id, credential_verifier, status,
                       paired_at, last_sync_at, last_accepted_sequence, last_accepted_operation_id,
                       certificate_sha256, certificate_generation, trust_status
                FROM {TableName.DEVICES}
                ORDER BY paired_at DESC
                """
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_devices_by_status(self, status: str) -> list[dict]:
        """Get devices filtered by status.

        Args:
            status: Device status (active, revoked, retired)

        Returns:
            List of device dicts matching status
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT device_id, device_name, worker_id, credential_verifier, status,
                       paired_at, last_sync_at, last_accepted_sequence, last_accepted_operation_id,
                       certificate_sha256, certificate_generation, trust_status
                FROM {TableName.DEVICES}
                WHERE status = ?
                ORDER BY paired_at DESC
                """,
                (status,)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def update_trust_status(self, device_id: str, trust_status: str) -> bool:
        """Update device trust status.

        Args:
            device_id: Device UUID
            trust_status: Trust status (pending_bootstrap, confirmed, etc.)

        Returns:
            True if device was updated, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.DEVICES}
                SET trust_status = ?
                WHERE device_id = ?
                """,
                (trust_status, device_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()
