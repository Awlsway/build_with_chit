"""Backup job state management.

Tracks current backup job state and history using SQLite for persistence.
Thread-safe operations for concurrent access.
"""

import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Dict, Any, List
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class JobStatus(str, Enum):
    """Backup job status values."""
    IDLE = "idle"
    MANUAL_PENDING = "manual_pending"
    SCHEDULED_PENDING = "scheduled_pending"
    RUNNING = "running"
    VERIFYING = "verifying"
    COMPLETED = "completed"
    FAILED = "failed"


class JobStateError(Exception):
    """Error in job state management."""
    pass


# Database schema
JOB_STATE_SCHEMA = """
CREATE TABLE IF NOT EXISTS current_job (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    status TEXT NOT NULL,
    backup_id TEXT,
    started_at TEXT,
    progress_percent INTEGER DEFAULT 0,
    error_message TEXT
);

CREATE TABLE IF NOT EXISTS job_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    backup_id TEXT NOT NULL,
    status TEXT NOT NULL,
    started_at TEXT NOT NULL,
    completed_at TEXT NOT NULL,
    progress_percent INTEGER DEFAULT 0,
    error_message TEXT
);

-- Initialize with idle state
INSERT OR IGNORE INTO current_job (id, status) VALUES (1, 'idle');
"""


class JobState:
    """Manages backup job state with SQLite persistence.

    Provides thread-safe operations for tracking current job status,
    progress, and history. State persists across application restarts.
    """

    def __init__(self, db_path: Path):
        """Initialize job state manager.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)

        # Clean up empty temp file if it exists (from test fixtures)
        if self.db_path.exists() and self.db_path.stat().st_size == 0:
            self.db_path.unlink()

        self._lock = threading.RLock()  # Use reentrant lock to allow nested locking
        self._initialized = False

    def initialize(self) -> None:
        """Initialize database and tables.

        Creates database file and tables if they don't exist.
        Idempotent - can be called multiple times safely.
        """
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            try:
                conn.executescript(JOB_STATE_SCHEMA)
                conn.commit()
                self._initialized = True
                logger.info(f"Job state database initialized: {self.db_path}")
            finally:
                conn.close()

    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection.

        Automatically reconnects to existing database if available.
        This supports persistence across application restarts.

        Returns:
            SQLite connection with row factory

        Raises:
            JobStateError: If database not properly initialized
        """
        if not self._initialized:
            # Check if database exists with proper schema (supports restart)
            if not self.db_path.exists():
                raise JobStateError("Job state not initialized. Call initialize() first.")

            # Verify schema by checking for required table
            try:
                test_conn = sqlite3.connect(self.db_path, check_same_thread=False)
                cursor = test_conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='current_job'"
                )
                has_schema = cursor.fetchone() is not None
                test_conn.close()

                if not has_schema:
                    raise JobStateError("Database exists but schema not initialized. Call initialize() first.")

                # Mark as initialized so we don't check again
                self._initialized = True
            except sqlite3.Error as e:
                raise JobStateError(f"Database error: {e}")

        # Create connection
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def get_current_state(self) -> Dict[str, Any]:
        """Get current job state.

        Returns:
            Dictionary with keys: status, backup_id, started_at,
            progress_percent, error_message
        """
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.execute(
                    "SELECT status, backup_id, started_at, progress_percent, error_message "
                    "FROM current_job WHERE id = 1"
                )
                row = cursor.fetchone()

                if not row:
                    # Should not happen, but handle gracefully
                    return {
                        'status': JobStatus.IDLE,
                        'backup_id': None,
                        'started_at': None,
                        'progress_percent': 0,
                        'error_message': None
                    }

                return {
                    'status': row['status'],
                    'backup_id': row['backup_id'],
                    'started_at': row['started_at'],
                    'progress_percent': row['progress_percent'] or 0,
                    'error_message': row['error_message']
                }
            finally:
                conn.close()

    def start_job(self, backup_id: str, is_manual: bool) -> None:
        """Start a new backup job.

        Args:
            backup_id: Unique backup identifier
            is_manual: True for manual trigger, False for scheduled

        Raises:
            JobStateError: If a job is already running
        """
        with self._lock:
            # Check if job already running
            if self.is_job_running():
                raise JobStateError("Cannot start job: backup already in progress")

            status = JobStatus.MANUAL_PENDING if is_manual else JobStatus.SCHEDULED_PENDING
            started_at = datetime.now(timezone.utc).isoformat()

            conn = self._get_connection()
            try:
                conn.execute(
                    "UPDATE current_job SET status = ?, backup_id = ?, "
                    "started_at = ?, progress_percent = 0, error_message = NULL "
                    "WHERE id = 1",
                    (status, backup_id, started_at)
                )
                conn.commit()
                logger.info(f"Job started: {backup_id} ({'manual' if is_manual else 'scheduled'})")
            finally:
                conn.close()

    def set_running(self) -> None:
        """Transition job to running state.

        Raises:
            JobStateError: If not in pending state
        """
        with self._lock:
            current = self.get_current_state()

            if current['status'] not in (JobStatus.MANUAL_PENDING, JobStatus.SCHEDULED_PENDING):
                raise JobStateError(
                    f"Cannot transition to running from state: {current['status']}"
                )

            conn = self._get_connection()
            try:
                conn.execute(
                    "UPDATE current_job SET status = ? WHERE id = 1",
                    (JobStatus.RUNNING,)
                )
                conn.commit()
                logger.debug(f"Job running: {current['backup_id']}")
            finally:
                conn.close()

    def update_progress(self, percent: int) -> None:
        """Update job progress.

        Args:
            percent: Progress percentage (clamped to 0-100)
        """
        # Clamp to valid range
        percent = max(0, min(100, percent))

        with self._lock:
            conn = self._get_connection()
            try:
                conn.execute(
                    "UPDATE current_job SET progress_percent = ? WHERE id = 1",
                    (percent,)
                )
                conn.commit()
            finally:
                conn.close()

    def set_verifying(self) -> None:
        """Transition job to verifying state.

        Sets progress to 90%.
        """
        with self._lock:
            conn = self._get_connection()
            try:
                conn.execute(
                    "UPDATE current_job SET status = ?, progress_percent = 90 WHERE id = 1",
                    (JobStatus.VERIFYING,)
                )
                conn.commit()
                logger.debug("Job verifying")
            finally:
                conn.close()

    def complete_job(self) -> None:
        """Mark job as completed successfully.

        Moves job to history and resets to idle state.
        """
        with self._lock:
            current = self.get_current_state()

            if not current['backup_id']:
                logger.warning("Attempted to complete job with no backup_id")
                return

            conn = self._get_connection()
            try:
                # Add to history
                completed_at = datetime.now(timezone.utc).isoformat()
                conn.execute(
                    "INSERT INTO job_history (backup_id, status, started_at, completed_at, progress_percent) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (
                        current['backup_id'],
                        JobStatus.COMPLETED,
                        current['started_at'],
                        completed_at,
                        100
                    )
                )

                # Reset to idle
                conn.execute(
                    "UPDATE current_job SET status = ?, backup_id = NULL, "
                    "started_at = NULL, progress_percent = 0, error_message = NULL "
                    "WHERE id = 1",
                    (JobStatus.IDLE,)
                )

                conn.commit()
                logger.info(f"Job completed: {current['backup_id']}")
            finally:
                conn.close()

    def fail_job(self, error_message: str) -> None:
        """Mark job as failed with error message.

        Args:
            error_message: Description of failure
        """
        with self._lock:
            current = self.get_current_state()

            if not current['backup_id']:
                logger.warning("Attempted to fail job with no backup_id")
                return

            conn = self._get_connection()
            try:
                # Add to history
                completed_at = datetime.now(timezone.utc).isoformat()
                conn.execute(
                    "INSERT INTO job_history (backup_id, status, started_at, completed_at, "
                    "progress_percent, error_message) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        current['backup_id'],
                        JobStatus.FAILED,
                        current['started_at'],
                        completed_at,
                        current['progress_percent'],
                        error_message
                    )
                )

                # Reset to idle with error message preserved
                conn.execute(
                    "UPDATE current_job SET status = ?, backup_id = NULL, "
                    "started_at = NULL, progress_percent = 0, error_message = ? "
                    "WHERE id = 1",
                    (JobStatus.IDLE, error_message)
                )

                conn.commit()
                logger.error(f"Job failed: {current['backup_id']}: {error_message}")
            finally:
                conn.close()

    def is_job_running(self) -> bool:
        """Check if a job is currently running.

        Returns:
            True if job is pending, running, or verifying
        """
        current = self.get_current_state()
        return current['status'] in (
            JobStatus.MANUAL_PENDING,
            JobStatus.SCHEDULED_PENDING,
            JobStatus.RUNNING,
            JobStatus.VERIFYING
        )

    def get_job_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get job history.

        Args:
            limit: Maximum number of jobs to return (newest first)

        Returns:
            List of job history records
        """
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.execute(
                    "SELECT backup_id, status, started_at, completed_at, "
                    "progress_percent, error_message "
                    "FROM job_history "
                    "ORDER BY id DESC "
                    "LIMIT ?",
                    (limit,)
                )

                history = []
                for row in cursor.fetchall():
                    history.append({
                        'backup_id': row['backup_id'],
                        'status': row['status'],
                        'started_at': row['started_at'],
                        'completed_at': row['completed_at'],
                        'progress_percent': row['progress_percent'],
                        'error_message': row['error_message']
                    })

                return history
            finally:
                conn.close()
