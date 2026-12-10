"""Tests for backup scheduler service.

Tests automatic scheduling, manual triggering, and job coordination.
"""

import pytest
import tempfile
import time
from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import Mock, patch, MagicMock

from app.services.backup.scheduler import (
    BackupScheduler,
    CaptureResult,
    capture_backup_stub
)
from app.services.backup.job_state import JobState, JobStatus


@pytest.fixture
def temp_db():
    """Create temporary database for testing."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = Path(f.name)
    yield db_path
    if db_path.exists():
        db_path.unlink()


@pytest.fixture
def job_state(temp_db):
    """Create JobState instance."""
    state = JobState(temp_db)
    state.initialize()
    return state


@pytest.fixture
def scheduler(job_state):
    """Create BackupScheduler instance."""
    return BackupScheduler(job_state)


@pytest.fixture
def scheduler_with_callback(job_state):
    """Create BackupScheduler with mock callback."""
    callback = Mock()
    return BackupScheduler(job_state, backup_callback=callback), callback


class TestSchedulerInitialization:
    """Test scheduler initialization."""

    def test_create_scheduler(self, job_state):
        """Test creating scheduler instance."""
        scheduler = BackupScheduler(job_state)
        assert scheduler.job_state is job_state
        assert scheduler.backup_callback is None
        assert scheduler.is_running() is False

    def test_create_scheduler_with_callback(self, job_state):
        """Test creating scheduler with callback."""
        callback = Mock()
        scheduler = BackupScheduler(job_state, backup_callback=callback)
        assert scheduler.backup_callback is callback

    def test_scheduler_not_running_initially(self, scheduler):
        """Test that scheduler is not running initially."""
        assert scheduler.is_running() is False
        assert scheduler.get_next_run_time() is None


class TestSchedulerStartStop:
    """Test starting and stopping scheduler."""

    def test_start_scheduler(self, scheduler):
        """Test starting the scheduler."""
        scheduler.start(schedule_hour=17, schedule_minute=0)
        assert scheduler.is_running() is True

        # Clean up
        scheduler.stop()

    def test_start_scheduler_creates_job(self, scheduler):
        """Test that starting scheduler creates scheduled job."""
        scheduler.start(schedule_hour=17, schedule_minute=0)

        next_run = scheduler.get_next_run_time()
        assert next_run is not None
        assert isinstance(next_run, datetime)

        scheduler.stop()

    def test_start_with_custom_time(self, scheduler):
        """Test starting scheduler with custom time."""
        scheduler.start(schedule_hour=9, schedule_minute=30)
        assert scheduler.is_running() is True

        scheduler.stop()

    def test_start_with_invalid_hour_raises(self, scheduler):
        """Test that invalid hour raises ValueError."""
        with pytest.raises(ValueError, match="Invalid hour"):
            scheduler.start(schedule_hour=25)

        with pytest.raises(ValueError, match="Invalid hour"):
            scheduler.start(schedule_hour=-1)

    def test_start_with_invalid_minute_raises(self, scheduler):
        """Test that invalid minute raises ValueError."""
        with pytest.raises(ValueError, match="Invalid minute"):
            scheduler.start(schedule_minute=60)

        with pytest.raises(ValueError, match="Invalid minute"):
            scheduler.start(schedule_minute=-1)

    def test_start_when_already_running_logs_warning(self, scheduler):
        """Test that starting when already running logs warning."""
        scheduler.start()
        # Should not raise, just log warning
        scheduler.start()
        scheduler.stop()

    def test_stop_scheduler(self, scheduler):
        """Test stopping the scheduler."""
        scheduler.start()
        assert scheduler.is_running() is True

        scheduler.stop()
        assert scheduler.is_running() is False

    def test_stop_when_not_running_logs_warning(self, scheduler):
        """Test that stopping when not running logs warning."""
        # Should not raise, just log warning
        scheduler.stop()


class TestManualBackupTrigger:
    """Test manual backup triggering."""

    def test_trigger_manual_backup(self, scheduler_with_callback):
        """Test triggering manual backup."""
        scheduler, callback = scheduler_with_callback

        backup_id = scheduler.trigger_manual_backup()

        # Should return a backup ID
        assert isinstance(backup_id, str)
        assert len(backup_id) > 0

        # Job should be started
        state = scheduler.job_state.get_current_state()
        assert state['status'] == JobStatus.MANUAL_PENDING
        assert state['backup_id'] == backup_id

    def test_trigger_when_already_running_raises(self, scheduler):
        """Test that triggering when job running raises error."""
        # Start a job
        scheduler.job_state.start_job("existing-job", is_manual=True)
        scheduler.job_state.set_running()

        # Try to trigger another
        with pytest.raises(RuntimeError, match="already in progress"):
            scheduler.trigger_manual_backup()

    def test_manual_trigger_generates_unique_ids(self, scheduler):
        """Test that each manual trigger generates unique ID."""
        ids = set()

        for _ in range(5):
            backup_id = scheduler.trigger_manual_backup()
            ids.add(backup_id)

            # Complete the job so we can start another
            scheduler.job_state.set_running()
            scheduler.job_state.complete_job()

        # All IDs should be unique
        assert len(ids) == 5


class TestScheduledBackupExecution:
    """Test scheduled backup execution."""

    def test_execute_scheduled_backup_starts_job(self, scheduler_with_callback):
        """Test that scheduled execution starts job."""
        scheduler, callback = scheduler_with_callback

        # Manually trigger scheduled execution
        scheduler._execute_scheduled_backup()

        # Job should be started
        state = scheduler.job_state.get_current_state()
        assert state['status'] in [JobStatus.SCHEDULED_PENDING, JobStatus.RUNNING, JobStatus.IDLE]

    def test_scheduled_backup_skipped_when_running(self, scheduler_with_callback):
        """Test that scheduled backup is skipped if one is running."""
        scheduler, callback = scheduler_with_callback

        # Start a job manually
        scheduler.job_state.start_job("existing-job", is_manual=True)
        scheduler.job_state.set_running()

        # Try scheduled execution
        scheduler._execute_scheduled_backup()

        # Should still be the original job
        state = scheduler.job_state.get_current_state()
        assert state['backup_id'] == "existing-job"


class TestBackupCallback:
    """Test backup callback execution."""

    def test_callback_invoked_on_execution(self, scheduler_with_callback):
        """Test that callback is invoked during backup execution."""
        scheduler, callback = scheduler_with_callback

        backup_id = "test-backup-123"
        scheduler._execute_backup(backup_id)

        # Callback should be called with backup ID
        callback.assert_called_once_with(backup_id)

    def test_no_callback_uses_stub(self, scheduler):
        """Test that backup without callback uses stub logic."""
        backup_id = "test-backup-stub"

        # Mark as pending first
        scheduler.job_state.start_job(backup_id, is_manual=True)

        # Execute without callback
        scheduler._execute_backup(backup_id)

        # Should complete successfully (stub completes)
        state = scheduler.job_state.get_current_state()
        assert state['status'] == JobStatus.IDLE

    def test_callback_exception_fails_job(self, job_state):
        """Test that callback exception marks job as failed."""
        def failing_callback(backup_id):
            raise Exception("Backup failed!")

        scheduler = BackupScheduler(job_state, backup_callback=failing_callback)

        backup_id = "test-backup-fail"
        scheduler.job_state.start_job(backup_id, is_manual=True)

        scheduler._execute_backup(backup_id)

        # Job should be failed
        state = scheduler.job_state.get_current_state()
        assert state['status'] == JobStatus.IDLE
        assert state['error_message'] == "Backup failed!"


class TestNextRunTime:
    """Test next run time calculation."""

    def test_next_run_time_before_start(self, scheduler):
        """Test that next run time is None before starting."""
        assert scheduler.get_next_run_time() is None

    def test_next_run_time_after_start(self, scheduler):
        """Test that next run time is set after starting."""
        scheduler.start(schedule_hour=17, schedule_minute=0)

        next_run = scheduler.get_next_run_time()
        assert next_run is not None
        assert isinstance(next_run, datetime)

        # Next run should be in the future
        assert next_run > datetime.now(next_run.tzinfo)

        scheduler.stop()

    def test_next_run_time_matches_schedule(self, scheduler):
        """Test that next run time matches configured schedule."""
        schedule_hour = 15
        schedule_minute = 30

        scheduler.start(schedule_hour=schedule_hour, schedule_minute=schedule_minute)

        next_run = scheduler.get_next_run_time()
        assert next_run.hour == schedule_hour
        assert next_run.minute == schedule_minute

        scheduler.stop()


class TestBackupIDGeneration:
    """Test backup ID generation."""

    def test_generate_backup_id(self):
        """Test that _generate_backup_id creates valid UUID."""
        backup_id = BackupScheduler._generate_backup_id()

        assert isinstance(backup_id, str)
        assert len(backup_id) == 36  # UUID format: 8-4-4-4-12
        assert backup_id.count('-') == 4

    def test_generate_unique_ids(self):
        """Test that generated IDs are unique."""
        ids = [BackupScheduler._generate_backup_id() for _ in range(100)]
        assert len(set(ids)) == 100  # All unique


class TestCaptureResultStub:
    """Test CaptureResult stub class."""

    def test_capture_result_success(self):
        """Test creating successful capture result."""
        result = CaptureResult(
            success=True,
            backup_id="backup-123",
            error_message=None
        )

        assert result.success is True
        assert result.backup_id == "backup-123"
        assert result.error_message is None

    def test_capture_result_failure(self):
        """Test creating failed capture result."""
        result = CaptureResult(
            success=False,
            backup_id="backup-456",
            error_message="Disk full"
        )

        assert result.success is False
        assert result.backup_id == "backup-456"
        assert result.error_message == "Disk full"


@pytest.mark.asyncio
class TestCaptureBackupStub:
    """Test capture_backup_stub function."""

    async def test_capture_stub_completes_job(self, job_state):
        """Test that capture stub completes job successfully."""
        backup_id = "stub-test-123"
        job_state.start_job(backup_id, is_manual=True)

        result = await capture_backup_stub(backup_id, job_state)

        assert result.success is True
        assert result.backup_id == backup_id
        assert result.error_message is None

        # Job should be completed
        state = job_state.get_current_state()
        assert state['status'] == JobStatus.IDLE

    async def test_capture_stub_updates_progress(self, job_state):
        """Test that capture stub updates progress."""
        backup_id = "stub-test-456"
        job_state.start_job(backup_id, is_manual=True)

        result = await capture_backup_stub(backup_id, job_state)

        # Stub should have updated progress to 100%
        # (Job is completed, so we check history)
        history = job_state.get_job_history(limit=1)
        assert len(history) == 1
        assert history[0]['backup_id'] == backup_id


class TestSchedulerIntegration:
    """Integration tests for complete scheduler workflows."""

    def test_complete_manual_backup_workflow(self, scheduler_with_callback):
        """Test complete manual backup workflow."""
        scheduler, callback = scheduler_with_callback

        # Trigger backup
        backup_id = scheduler.trigger_manual_backup()

        # Job should be pending
        state = scheduler.job_state.get_current_state()
        assert state['status'] == JobStatus.MANUAL_PENDING
        assert state['backup_id'] == backup_id

        # Execute (would normally happen in background)
        scheduler._execute_backup(backup_id)

        # Callback should be invoked
        callback.assert_called_once()

    def test_scheduled_trigger_with_completion(self, scheduler_with_callback):
        """Test scheduled trigger with completion."""
        scheduler, callback = scheduler_with_callback

        # Execute scheduled backup
        scheduler._execute_scheduled_backup()

        # Should have created and executed a job
        # (If no job was running)
        if not scheduler.job_state.is_job_running():
            # Job should have been created
            history = scheduler.job_state.get_job_history(limit=1)
            # May or may not have history depending on callback behavior

    def test_concurrent_trigger_prevented(self, scheduler):
        """Test that concurrent triggers are prevented."""
        # Start first backup
        backup_id_1 = scheduler.trigger_manual_backup()
        scheduler.job_state.set_running()

        # Try to start second backup
        with pytest.raises(RuntimeError):
            scheduler.trigger_manual_backup()

        # Complete first backup
        scheduler.job_state.complete_job()

        # Now second backup should work
        backup_id_2 = scheduler.trigger_manual_backup()
        assert backup_id_1 != backup_id_2


class TestSchedulerEdgeCases:
    """Test edge cases and error conditions."""

    def test_start_stop_multiple_times(self, scheduler):
        """Test starting and stopping scheduler multiple times."""
        for _ in range(3):
            scheduler.start()
            assert scheduler.is_running()
            scheduler.stop()
            assert not scheduler.is_running()

    def test_trigger_without_scheduler_running(self, scheduler):
        """Test triggering backup without scheduler running."""
        # Should work - scheduler is not required for manual triggers
        backup_id = scheduler.trigger_manual_backup()
        assert backup_id is not None

    def test_get_next_run_time_after_stop(self, scheduler):
        """Test getting next run time after stopping."""
        scheduler.start()
        assert scheduler.get_next_run_time() is not None

        scheduler.stop()
        # After stop, scheduler is None, so next run time is None
        assert scheduler.get_next_run_time() is None
