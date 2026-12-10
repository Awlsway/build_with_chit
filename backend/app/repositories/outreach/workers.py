"""Repository for current worker state."""
import sqlite3
from pathlib import Path
from typing import Optional
from .base import BaseRepository
from .constants import TableName, WorkerStatus


class WorkerRepository(BaseRepository):
    """Repository for current worker state."""

    def create_worker(self, worker: dict) -> None:
        """Create new worker (from pairing or first operation).

        Args:
            worker: Dict with worker_id, username, display_name, status, current_revision
        """
        conn = self._get_connection()
        try:
            now = self._utc_now()
            conn.execute(
                f"""
                INSERT INTO {TableName.WORKERS} (
                    worker_id, username, display_name, status, current_revision,
                    created_at, updated_at, deleted_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL)
                """,
                (
                    worker['worker_id'],
                    worker['username'],
                    worker.get('display_name'),
                    worker.get('status', WorkerStatus.PROVISIONAL.value),
                    worker.get('current_revision', 0),
                    now,
                    now
                )
            )
            conn.commit()
        finally:
            conn.close()

    def get_worker(self, worker_id: str) -> Optional[dict]:
        """Get worker by ID (includes soft-deleted).

        Args:
            worker_id: Worker UUID

        Returns:
            Worker dict or None
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT worker_id, username, display_name, status, current_revision,
                       created_at, updated_at, deleted_at
                FROM {TableName.WORKERS}
                WHERE worker_id = ?
                """,
                (worker_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_active_worker(self, worker_id: str) -> Optional[dict]:
        """Get worker by ID (excludes soft-deleted).

        Args:
            worker_id: Worker UUID

        Returns:
            Worker dict or None if deleted or not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT worker_id, username, display_name, status, current_revision,
                       created_at, updated_at, deleted_at
                FROM {TableName.WORKERS}
                WHERE worker_id = ? AND deleted_at IS NULL
                """,
                (worker_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def update_worker(self, worker_id: str, updates: dict) -> bool:
        """Update worker state (from operation).

        Args:
            worker_id: Worker UUID
            updates: Fields to update (username, display_name, current_revision, updated_at)

        Returns:
            True if worker was updated, False if not found
        """
        conn = self._get_connection()
        try:
            # Build dynamic update statement
            set_clauses = []
            values = []

            if 'username' in updates:
                set_clauses.append('username = ?')
                values.append(updates['username'])
            if 'display_name' in updates:
                set_clauses.append('display_name = ?')
                values.append(updates['display_name'])
            if 'current_revision' in updates:
                set_clauses.append('current_revision = ?')
                values.append(updates['current_revision'])

            # Always update timestamp
            set_clauses.append('updated_at = ?')
            values.append(self._utc_now())

            values.append(worker_id)

            cursor = conn.execute(
                f"""
                UPDATE {TableName.WORKERS}
                SET {', '.join(set_clauses)}
                WHERE worker_id = ?
                """,
                values
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def confirm_worker(self, worker_id: str) -> bool:
        """Mark worker as confirmed (first operation received).

        Args:
            worker_id: Worker UUID

        Returns:
            True if worker was confirmed, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.WORKERS}
                SET status = ?, updated_at = ?
                WHERE worker_id = ?
                """,
                (WorkerStatus.CONFIRMED.value, self._utc_now(), worker_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def soft_delete_worker(self, worker_id: str, deleted_at: str) -> bool:
        """Soft delete worker (from delete operation).

        Args:
            worker_id: Worker UUID
            deleted_at: Deletion timestamp

        Returns:
            True if worker was deleted, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.WORKERS}
                SET deleted_at = ?, updated_at = ?
                WHERE worker_id = ?
                """,
                (deleted_at, self._utc_now(), worker_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def list_active_workers(self) -> list[dict]:
        """List all active workers (excludes soft-deleted).

        Returns:
            List of worker dicts
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT worker_id, username, display_name, status, current_revision,
                       created_at, updated_at, deleted_at
                FROM {TableName.WORKERS}
                WHERE deleted_at IS NULL
                ORDER BY username
                """
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()
