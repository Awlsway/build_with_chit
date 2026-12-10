"""Repository for backup metadata."""
import sqlite3
from pathlib import Path
from typing import Optional
from .base import BaseRepository
from .constants import TableName


class BackupRepository(BaseRepository):
    """Repository for backup metadata operations."""

    def create_backup_record(self, backup: dict) -> None:
        """Create backup metadata record.

        Args:
            backup: Dict with backup_id, filename, reason, file_size, sha256_checksum,
                   schema_version, verified, verification_result, entity counts
        """
        conn = self._get_connection()
        try:
            now = self._utc_now()
            conn.execute(
                f"""
                INSERT INTO {TableName.BACKUPS} (
                    backup_id, filename, created_at, reason, file_size, sha256_checksum,
                    schema_version, verified, verification_result,
                    worker_count, device_count, operation_count, hotspot_count, encounter_count
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    backup['backup_id'],
                    backup['filename'],
                    now,
                    backup['reason'],
                    backup['file_size'],
                    backup['sha256_checksum'],
                    backup['schema_version'],
                    backup.get('verified', 0),
                    backup.get('verification_result'),
                    backup.get('worker_count'),
                    backup.get('device_count'),
                    backup.get('operation_count'),
                    backup.get('hotspot_count'),
                    backup.get('encounter_count')
                )
            )
            conn.commit()
        finally:
            conn.close()

    def get_backup(self, backup_id: str) -> Optional[dict]:
        """Get backup metadata by ID.

        Args:
            backup_id: Backup UUID

        Returns:
            Backup dict or None
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT backup_id, filename, created_at, reason, file_size, sha256_checksum,
                       schema_version, verified, verification_result,
                       worker_count, device_count, operation_count, hotspot_count, encounter_count
                FROM {TableName.BACKUPS}
                WHERE backup_id = ?
                """,
                (backup_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def update_verification(self, backup_id: str, verified: bool, result: str) -> bool:
        """Update backup verification status.

        Args:
            backup_id: Backup UUID
            verified: Whether backup passed verification
            result: Verification result message

        Returns:
            True if backup was updated, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.BACKUPS}
                SET verified = ?, verification_result = ?
                WHERE backup_id = ?
                """,
                (1 if verified else 0, result, backup_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def list_backups(self, limit: int = 10) -> list[dict]:
        """List recent backups.

        Args:
            limit: Maximum number of backups to return

        Returns:
            List of backup dicts, most recent first
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT backup_id, filename, created_at, reason, file_size, sha256_checksum,
                       schema_version, verified, verification_result,
                       worker_count, device_count, operation_count, hotspot_count, encounter_count
                FROM {TableName.BACKUPS}
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_all_backups(self) -> list[dict]:
        """Get all backups.

        Returns:
            List of all backup dicts
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT backup_id, filename, created_at, reason, file_size, sha256_checksum,
                       schema_version, verified, verification_result,
                       worker_count, device_count, operation_count, hotspot_count, encounter_count
                FROM {TableName.BACKUPS}
                ORDER BY created_at DESC
                """
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def count_entity(self, table_name: str, include_deleted: bool = False) -> int:
        """Count entities in a table.

        Args:
            table_name: Name of the table to count
            include_deleted: Whether to include soft-deleted records

        Returns:
            Count of records
        """
        conn = self._get_connection()
        try:
            # Build query based on whether table has deleted_at column
            if include_deleted or table_name in ['outreach_devices', 'outreach_operations']:
                query = f"SELECT COUNT(*) as count FROM {table_name}"
            else:
                query = f"SELECT COUNT(*) as count FROM {table_name} WHERE deleted_at IS NULL"

            cursor = conn.execute(query)
            row = cursor.fetchone()
            return row['count'] if row else 0
        finally:
            conn.close()
