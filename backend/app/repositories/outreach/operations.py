"""Repository for immutable operation history."""
import sqlite3
from pathlib import Path
from typing import Optional
from .base import BaseRepository
from .constants import TableName


class OperationRepository(BaseRepository):
    """Repository for immutable operation history."""

    def find_by_canonical_hash(self, canonical_hash: str) -> Optional[dict]:
        """Check if operation with this canonical hash exists.

        Args:
            canonical_hash: SHA-256 hash of canonical operation payload

        Returns:
            Operation dict or None if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT operation_id, sequence, batch_id, device_id, worker_id,
                       entity_type, entity_id, action, revision, payload_json,
                       canonical_hash, received_at, accepted_at
                FROM {TableName.OPERATIONS}
                WHERE canonical_hash = ?
                """,
                (canonical_hash,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def insert_operation(self, operation: dict) -> None:
        """Insert new operation (immutable).

        Args:
            operation: Dict with operation_id, sequence, batch_id, device_id,
                      worker_id, entity_type, entity_id, action, revision,
                      payload_json, canonical_hash, received_at, accepted_at

        Raises:
            sqlite3.IntegrityError: If operation_id or canonical_hash exists
        """
        conn = self._get_connection()
        try:
            conn.execute(
                f"""
                INSERT INTO {TableName.OPERATIONS} (
                    operation_id, sequence, batch_id, device_id, worker_id,
                    entity_type, entity_id, action, revision, payload_json,
                    canonical_hash, received_at, accepted_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    operation['operation_id'],
                    operation['sequence'],
                    operation['batch_id'],
                    operation['device_id'],
                    operation['worker_id'],
                    operation['entity_type'],
                    operation['entity_id'],
                    operation['action'],
                    operation['revision'],
                    operation['payload_json'],
                    operation['canonical_hash'],
                    operation['received_at'],
                    operation['accepted_at']
                )
            )
            conn.commit()
        finally:
            conn.close()

    def get_operations_for_entity(
        self,
        entity_type: str,
        entity_id: str
    ) -> list[dict]:
        """Get all operations for an entity, ordered by revision.

        Args:
            entity_type: 'worker', 'hotspot', or 'encounter'
            entity_id: Entity UUID

        Returns:
            List of operation dicts ordered by revision ascending
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT operation_id, sequence, batch_id, device_id, worker_id,
                       entity_type, entity_id, action, revision, payload_json,
                       canonical_hash, received_at, accepted_at
                FROM {TableName.OPERATIONS}
                WHERE entity_type = ? AND entity_id = ?
                ORDER BY revision ASC
                """,
                (entity_type, entity_id)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_operations_for_device(
        self,
        device_id: str,
        since_sequence: int = 0,
        limit: int = 100
    ) -> list[dict]:
        """Get operations for a device since sequence.

        Args:
            device_id: Device UUID
            since_sequence: Get operations after this sequence number
            limit: Maximum number of operations to return

        Returns:
            List of operation dicts ordered by sequence ascending
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT operation_id, sequence, batch_id, device_id, worker_id,
                       entity_type, entity_id, action, revision, payload_json,
                       canonical_hash, received_at, accepted_at
                FROM {TableName.OPERATIONS}
                WHERE device_id = ? AND sequence > ?
                ORDER BY sequence ASC
                LIMIT ?
                """,
                (device_id, since_sequence, limit)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()
