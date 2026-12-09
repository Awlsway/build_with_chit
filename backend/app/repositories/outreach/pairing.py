"""Repository for pairing code lifecycle."""
import sqlite3
from pathlib import Path
from typing import Optional
from .base import BaseRepository
from .constants import TableName, PairingCodeStatus


class PairingRepository(BaseRepository):
    """Repository for pairing code lifecycle."""

    def create_pairing_code(
        self,
        code_hash: str,
        issued_by: str,
        issued_at: str,
        expires_at: str
    ) -> int:
        """Create new pairing code.

        Args:
            code_hash: HMAC hash of pairing code
            issued_by: User ID who issued the code
            issued_at: ISO 8601 timestamp
            expires_at: ISO 8601 timestamp

        Returns:
            Pairing code ID (database autoincrement)
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                INSERT INTO {TableName.PAIRING_CODES} (
                    code_hash, device_id, worker_id, issued_by, issued_at,
                    expires_at, attempt_count, status, consumed_at
                ) VALUES (?, NULL, NULL, ?, ?, ?, 0, ?, NULL)
                """,
                (code_hash, issued_by, issued_at, expires_at, PairingCodeStatus.UNUSED.value)
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def get_code_by_hash(self, code_hash: str) -> Optional[dict]:
        """Get pairing code by hash.

        Args:
            code_hash: HMAC hash of pairing code

        Returns:
            Pairing code dict or None
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT id, code_hash, device_id, worker_id, issued_by, issued_at,
                       expires_at, attempt_count, status, consumed_at
                FROM {TableName.PAIRING_CODES}
                WHERE code_hash = ?
                """,
                (code_hash,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_code_by_id(self, code_id: int) -> Optional[dict]:
        """Get pairing code by ID.

        Args:
            code_id: Pairing code database ID

        Returns:
            Pairing code dict or None
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT id, code_hash, device_id, worker_id, issued_by, issued_at,
                       expires_at, attempt_count, status, consumed_at
                FROM {TableName.PAIRING_CODES}
                WHERE id = ?
                """,
                (code_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def increment_attempt(self, code_id: int) -> bool:
        """Increment attempt count.

        Args:
            code_id: Pairing code ID

        Returns:
            True if attempt was incremented, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.PAIRING_CODES}
                SET attempt_count = attempt_count + 1
                WHERE id = ?
                """,
                (code_id,)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def consume_code(
        self,
        code_id: int,
        device_id: str,
        worker_id: str,
        consumed_at: str
    ) -> bool:
        """Mark code as used.

        Args:
            code_id: Pairing code ID
            device_id: Device UUID that consumed the code
            worker_id: Worker UUID associated with the pairing
            consumed_at: ISO 8601 timestamp

        Returns:
            True if code was consumed, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.PAIRING_CODES}
                SET device_id = ?,
                    worker_id = ?,
                    status = ?,
                    consumed_at = ?
                WHERE id = ?
                """,
                (device_id, worker_id, PairingCodeStatus.USED.value, consumed_at, code_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def cancel_code(self, code_id: int) -> bool:
        """Mark code as cancelled.

        Args:
            code_id: Pairing code ID

        Returns:
            True if code was cancelled, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.PAIRING_CODES}
                SET status = ?
                WHERE id = ?
                """,
                (PairingCodeStatus.CANCELLED.value, code_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def expire_old_codes(self, now: str) -> int:
        """Expire unused codes past expiry time.

        Args:
            now: Current ISO 8601 timestamp

        Returns:
            Count of expired codes
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.PAIRING_CODES}
                SET status = ?
                WHERE status = ? AND expires_at < ?
                """,
                (PairingCodeStatus.EXPIRED.value, PairingCodeStatus.UNUSED.value, now)
            )
            conn.commit()
            return cursor.rowcount
        finally:
            conn.close()
