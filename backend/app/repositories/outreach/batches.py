"""Repository for sync batch metadata."""
import sqlite3
from pathlib import Path
from typing import Optional
from .base import BaseRepository
from .constants import TableName, BatchStatus


class BatchRepository(BaseRepository):
    """Repository for sync batch metadata."""

    def create_batch(self, batch: dict) -> None:
        """Create new batch record.

        Args:
            batch: Dict with batch_id, device_id, worker_id, received_at,
                  operation_count
        """
        conn = self._get_connection()
        try:
            conn.execute(
                f"""
                INSERT INTO {TableName.SYNC_BATCHES} (
                    batch_id, device_id, worker_id, received_at, processed_at,
                    operation_count, accepted_count, rejected_count, status
                ) VALUES (?, ?, ?, ?, NULL, ?, 0, 0, ?)
                """,
                (
                    batch['batch_id'],
                    batch['device_id'],
                    batch['worker_id'],
                    batch['received_at'],
                    batch['operation_count'],
                    BatchStatus.PROCESSING.value
                )
            )
            conn.commit()
        finally:
            conn.close()

    def get_batch(self, batch_id: str) -> Optional[dict]:
        """Get batch by ID.

        Args:
            batch_id: Batch UUID

        Returns:
            Batch dict or None
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT batch_id, device_id, worker_id, received_at, processed_at,
                       operation_count, accepted_count, rejected_count, status
                FROM {TableName.SYNC_BATCHES}
                WHERE batch_id = ?
                """,
                (batch_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def increment_accepted(self, batch_id: str) -> bool:
        """Increment accepted_count.

        Args:
            batch_id: Batch UUID

        Returns:
            True if batch was updated, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.SYNC_BATCHES}
                SET accepted_count = accepted_count + 1
                WHERE batch_id = ?
                """,
                (batch_id,)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def increment_rejected(self, batch_id: str) -> bool:
        """Increment rejected_count.

        Args:
            batch_id: Batch UUID

        Returns:
            True if batch was updated, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.SYNC_BATCHES}
                SET rejected_count = rejected_count + 1
                WHERE batch_id = ?
                """,
                (batch_id,)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def complete_batch(self, batch_id: str, processed_at: str) -> bool:
        """Mark batch as completed.

        Args:
            batch_id: Batch UUID
            processed_at: Completion timestamp

        Returns:
            True if batch was completed, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.SYNC_BATCHES}
                SET status = ?, processed_at = ?
                WHERE batch_id = ?
                """,
                (BatchStatus.COMPLETED.value, processed_at, batch_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def fail_batch(self, batch_id: str, processed_at: str) -> bool:
        """Mark batch as failed.

        Args:
            batch_id: Batch UUID
            processed_at: Failure timestamp

        Returns:
            True if batch was failed, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.SYNC_BATCHES}
                SET status = ?, processed_at = ?
                WHERE batch_id = ?
                """,
                (BatchStatus.FAILED.value, processed_at, batch_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()
