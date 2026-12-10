"""Tests for backup job state management.

Tests job state tracking, persistence, and thread safety.
"""

import pytest
import tempfile
import threading
import time
from pathlib import Path
from datetime import datetime, timezone

from app.services.backup.job_state import (
    JobState,
    JobStatus,
    JobStateError,
    JOB_STATE_SCHEMA
)


@pytest.fixture
def temp_db():
    """Create temporary database for testing."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = Path(f.name)
    yield db_path
    # Cleanup
    if db_path.exists():
        db_path.unlink()


@pytest.fixture
def job_state(temp_db):
    """Create JobState instance with temp database."""
    state = JobState(temp_db)
    state.initialize()
    return state


class TestJobStateInitialization:
    """Test job state initialization."""

    def test_initialize_creates_database(self, temp_db):
        """Test that initialize creates database file."""
        state = JobState(temp_db)
        assert not temp_db.exists()

        state.initialize()
        assert temp_db.exists()

    def test_initialize_creates_tables(self, temp_db):
        """Test that initialize creates required tables."""
        state = JobState(temp_db)
        state.initialize()

        import sqlite3
        conn = sqlite3.connect(temp_db)
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
        tables = {row[0] for row in cursor.fetchall()}
        conn.close()

        assert 'current_job' in tables
        assert 'job_history' in tables

    def test_initialize_sets_idle_state(self, temp_db):
        """Test that initialize sets initial idle state."""
        state = JobState(temp_db)
        state.initialize()

        current = state.get_current_state()
        assert current['status'] == JobStatus.IDLE
        assert current['backup_id'] is None

    def test_initialize_is_idempotent(self, job_state):
        """Test that initialize can be called multiple times."""
        job_state.initialize()  # Call again
        job_state.initialize()  # And again

        # Should not raise, should still work
        current = job_state.get_current_state()
        assert current['status'] == JobStatus.IDLE

    def test_get_connection_before_init_raises(self, temp_db):
        """Test that accessing state before init raises error."""
        state = JobState(temp_db)
        with pytest.raises(JobStateError):
            state.get_current_state()


class TestJobStateTransitions:
    """Test job state transitions."""

    def test_start_job_manual(self, job_state):
        """Test starting a manual job."""
        backup_id = "test-backup-123"
        job_state.start_job(backup_id, is_manual=True)

        current = job_state.get_current_state()
        assert current['status'] == JobStatus.MANUAL_PENDING
        assert current['backup_id'] == backup_id
        assert current['started_at'] is not None
        assert current['progress_percent'] == 0

    def test_start_job_scheduled(self, job_state):
        """Test starting a scheduled job."""
        backup_id = "test-backup-456"
        job_state.start_job(backup_id, is_manual=False)

        current = job_state.get_current_state()
        assert current['status'] == JobStatus.SCHEDULED_PENDING
        assert current['backup_id'] == backup_id

    def test_start_job_when_already_running_raises(self, job_state):
        """Test that starting job when one is running raises error."""
        job_state.start_job("backup-1", is_manual=True)
        job_state.set_running()

        with pytest.raises(JobStateError):
            job_state.start_job("backup-2", is_manual=True)

    def test_set_running_from_pending(self, job_state):
        """Test transitioning from pending to running."""
        job_state.start_job("backup-1", is_manual=True)
        job_state.set_running()

        current = job_state.get_current_state()
        assert current['status'] == JobStatus.RUNNING

    def test_set_running_from_idle_raises(self, job_state):
        """Test that set_running from idle raises error."""
        with pytest.raises(JobStateError):
            job_state.set_running()

    def test_update_progress(self, job_state):
        """Test updating job progress."""
        job_state.start_job("backup-1", is_manual=True)
        job_state.set_running()

        job_state.update_progress(25)
        assert job_state.get_current_state()['progress_percent'] == 25

        job_state.update_progress(50)
        assert job_state.get_current_state()['progress_percent'] == 50

        job_state.update_progress(100)
        assert job_state.get_current_state()['progress_percent'] == 100

    def test_update_progress_clamps_to_range(self, job_state):
        """Test that progress is clamped to 0-100."""
        job_state.start_job("backup-1", is_manual=True)
        job_state.set_running()

        job_state.update_progress(-10)
        assert job_state.get_current_state()['progress_percent'] == 0

        job_state.update_progress(150)
        assert job_state.get_current_state()['progress_percent'] == 100

    def test_set_verifying(self, job_state):
        """Test transitioning to verifying state."""
        job_state.start_job("backup-1", is_manual=True)
        job_state.set_running()
        job_state.set_verifying()

        current = job_state.get_current_state()
        assert current['status'] == JobStatus.VERIFYING
        assert current['progress_percent'] == 90

    def test_complete_job(self, job_state):
        """Test completing a job successfully."""
        backup_id = "backup-complete-1"
        job_state.start_job(backup_id, is_manual=True)
        job_state.set_running()
        job_state.complete_job()

        # Should be back to idle
        current = job_state.get_current_state()
        assert current['status'] == JobStatus.IDLE
        assert current['backup_id'] is None

        # Should be in history
        history = job_state.get_job_history(limit=10)
        assert len(history) == 1
        assert history[0]['backup_id'] == backup_id
        assert history[0]['status'] == JobStatus.COMPLETED

    def test_fail_job(self, job_state):
        """Test failing a job with error message."""
        backup_id = "backup-fail-1"
        error_msg = "Network connection lost"

        job_state.start_job(backup_id, is_manual=True)
        job_state.set_running()
        job_state.update_progress(50)
        job_state.fail_job(error_msg)

        # Should be back to idle (ready for retry)
        current = job_state.get_current_state()
        assert current['status'] == JobStatus.IDLE
        assert current['error_message'] == error_msg

        # Should be in history with error
        history = job_state.get_job_history(limit=10)
        assert len(history) == 1
        assert history[0]['backup_id'] == backup_id
        assert history[0]['status'] == JobStatus.FAILED
        assert history[0]['error_message'] == error_msg
        assert history[0]['progress_percent'] == 50


class TestJobStateQueries:
    """Test job state query methods."""

    def test_is_job_running_idle(self, job_state):
        """Test is_job_running returns False when idle."""
        assert job_state.is_job_running() is False

    def test_is_job_running_pending(self, job_state):
        """Test is_job_running returns True when pending."""
        job_state.start_job("backup-1", is_manual=True)
        assert job_state.is_job_running() is True

    def test_is_job_running_active(self, job_state):
        """Test is_job_running returns True when running."""
        job_state.start_job("backup-1", is_manual=True)
        job_state.set_running()
        assert job_state.is_job_running() is True

    def test_is_job_running_verifying(self, job_state):
        """Test is_job_running returns True when verifying."""
        job_state.start_job("backup-1", is_manual=True)
        job_state.set_running()
        job_state.set_verifying()
        assert job_state.is_job_running() is True

    def test_is_job_running_completed(self, job_state):
        """Test is_job_running returns False after completion."""
        job_state.start_job("backup-1", is_manual=True)
        job_state.set_running()
        job_state.complete_job()
        assert job_state.is_job_running() is False

    def test_get_job_history_empty(self, job_state):
        """Test getting history when no jobs completed."""
        history = job_state.get_job_history()
        assert history == []

    def test_get_job_history_multiple(self, job_state):
        """Test getting history with multiple jobs."""
        # Complete 3 jobs
        for i in range(3):
            job_state.start_job(f"backup-{i}", is_manual=True)
            job_state.set_running()
            job_state.complete_job()

        history = job_state.get_job_history(limit=10)
        assert len(history) == 3

        # Should be in reverse chronological order (newest first)
        assert history[0]['backup_id'] == 'backup-2'
        assert history[1]['backup_id'] == 'backup-1'
        assert history[2]['backup_id'] == 'backup-0'

    def test_get_job_history_respects_limit(self, job_state):
        """Test that history limit is respected."""
        # Complete 5 jobs
        for i in range(5):
            job_state.start_job(f"backup-{i}", is_manual=True)
            job_state.set_running()
            job_state.complete_job()

        history = job_state.get_job_history(limit=3)
        assert len(history) == 3


class TestJobStatePersistence:
    """Test that job state persists across instances."""

    def test_state_persists_after_restart(self, temp_db):
        """Test that job state persists across JobState instances."""
        # Create first instance and start job
        state1 = JobState(temp_db)
        state1.initialize()
        state1.start_job("backup-persist", is_manual=True)
        state1.set_running()
        state1.update_progress(50)

        # Create new instance (simulates restart)
        state2 = JobState(temp_db)
        # Note: Don't call initialize() - database already exists

        # Should have same state
        current = state2.get_current_state()
        assert current['status'] == JobStatus.RUNNING
        assert current['backup_id'] == "backup-persist"
        assert current['progress_percent'] == 50

    def test_history_persists_after_restart(self, temp_db):
        """Test that job history persists across restarts."""
        # Create first instance and complete jobs
        state1 = JobState(temp_db)
        state1.initialize()

        for i in range(3):
            state1.start_job(f"backup-{i}", is_manual=True)
            state1.set_running()
            state1.complete_job()

        # Create new instance
        state2 = JobState(temp_db)

        # Should have same history
        history = state2.get_job_history()
        assert len(history) == 3


class TestJobStateThreadSafety:
    """Test thread safety of job state operations."""

    def test_concurrent_progress_updates(self, job_state):
        """Test that concurrent progress updates are thread-safe."""
        job_state.start_job("backup-1", is_manual=True)
        job_state.set_running()

        errors = []

        def update_progress(value):
            try:
                job_state.update_progress(value)
            except Exception as e:
                errors.append(e)

        # Update progress from multiple threads
        threads = []
        for i in range(10):
            t = threading.Thread(target=update_progress, args=(i * 10,))
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        # Should not have raised any errors
        assert len(errors) == 0

        # Final progress should be valid
        current = job_state.get_current_state()
        assert 0 <= current['progress_percent'] <= 100

    def test_concurrent_state_reads(self, job_state):
        """Test that concurrent state reads are safe."""
        job_state.start_job("backup-1", is_manual=True)
        job_state.set_running()

        results = []
        errors = []

        def read_state():
            try:
                state = job_state.get_current_state()
                results.append(state)
            except Exception as e:
                errors.append(e)

        # Read state from multiple threads
        threads = []
        for _ in range(20):
            t = threading.Thread(target=read_state)
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        # Should not have raised any errors
        assert len(errors) == 0
        assert len(results) == 20

        # All reads should have consistent status
        for state in results:
            assert state['status'] == JobStatus.RUNNING
            assert state['backup_id'] == "backup-1"
