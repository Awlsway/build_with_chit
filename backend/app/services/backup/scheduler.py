"""Backup scheduler service.

Schedules automatic daily backups at 17:00 local time using APScheduler.
Ensures only one backup runs at a time and coordinates with job state management.
"""

from datetime import datetime, timezone
from typing import Optional, Callable, Any
import logging
import uuid

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR

from .job_state import JobState, JobStatus

logger = logging.getLogger(__name__)


class BackupScheduler:
    """Manages scheduled backup execution.

    Runs in background thread and triggers backups at configured times.
    Coordinates with JobState to ensure single-job execution.
    """

    def __init__(
        self,
        job_state: JobState,
        backup_callback: Optional[Callable[[str], Any]] = None
    ):
        """Initialize backup scheduler.

        Args:
            job_state: JobState instance for tracking job status
            backup_callback: Async function to call for backup execution
                           Signature: async def callback(backup_id: str) -> None
                           If None, scheduler will only log (useful for testing)
        """
        self.job_state = job_state
        self.backup_callback = backup_callback
        self._scheduler: Optional[BackgroundScheduler] = None
        self._running = False

    def start(self, schedule_hour: int = 17, schedule_minute: int = 0) -> None:
        """Start the scheduler.

        Args:
            schedule_hour: Hour to run backup (0-23, default: 17 for 5 PM)
            schedule_minute: Minute to run backup (0-59, default: 0)

        Raises:
            ValueError: If already running or invalid time
        """
        if self._running:
            logger.warning("Scheduler already running")
            return

        if not (0 <= schedule_hour <= 23):
            raise ValueError(f"Invalid hour: {schedule_hour} (must be 0-23)")

        if not (0 <= schedule_minute <= 59):
            raise ValueError(f"Invalid minute: {schedule_minute} (must be 0-59)")

        # Create scheduler with daemon thread (won't block shutdown)
        self._scheduler = BackgroundScheduler(daemon=True)

        # Add job with cron trigger (daily at specified time in local timezone)
        trigger = CronTrigger(
            hour=schedule_hour,
            minute=schedule_minute
            # Uses system local timezone by default when timezone not specified
        )

        self._scheduler.add_job(
            func=self._execute_scheduled_backup,
            trigger=trigger,
            id='daily_backup',
            name='Daily Backup',
            replace_existing=True,
            misfire_grace_time=3600  # Allow 1 hour grace period for missed jobs
        )

        # Add event listeners for logging
        self._scheduler.add_listener(
            self._job_executed_listener,
            EVENT_JOB_EXECUTED | EVENT_JOB_ERROR
        )

        # Start scheduler
        self._scheduler.start()
        self._running = True

        next_run = self.get_next_run_time()
        logger.info(
            f"Backup scheduler started: daily at {schedule_hour:02d}:{schedule_minute:02d} local time"
        )
        if next_run:
            logger.info(f"Next scheduled backup: {next_run.isoformat()}")

    def stop(self, wait: bool = True) -> None:
        """Stop the scheduler.

        Args:
            wait: If True, wait for running jobs to complete
        """
        if not self._running:
            logger.warning("Scheduler not running")
            return

        if self._scheduler:
            self._scheduler.shutdown(wait=wait)
            self._scheduler = None

        self._running = False
        logger.info("Backup scheduler stopped")

    def is_running(self) -> bool:
        """Check if scheduler is running.

        Returns:
            True if scheduler is active
        """
        return self._running

    def get_next_run_time(self) -> Optional[datetime]:
        """Get next scheduled backup time.

        Returns:
            Next run time as datetime, or None if not scheduled
        """
        if not self._scheduler:
            return None

        job = self._scheduler.get_job('daily_backup')
        if job and job.next_run_time:
            return job.next_run_time

        return None

    def trigger_manual_backup(self) -> str:
        """Trigger immediate manual backup.

        Returns:
            Backup ID for the triggered job

        Raises:
            RuntimeError: If a backup is already running
        """
        # Check if job already running
        if self.job_state.is_job_running():
            raise RuntimeError("Backup already in progress")

        # Generate backup ID
        backup_id = self._generate_backup_id()

        # Mark job as started (manual)
        self.job_state.start_job(backup_id, is_manual=True)

        # Execute backup in background
        if self._scheduler:
            self._scheduler.add_job(
                func=self._execute_backup,
                args=[backup_id],
                id=f'manual_backup_{backup_id}',
                name='Manual Backup',
                misfire_grace_time=None  # No grace period for manual
            )
        # Note: If scheduler not running, job stays in pending state
        # This allows tests to verify state without actual execution

        logger.info(f"Manual backup triggered: {backup_id}")
        return backup_id

    def _execute_scheduled_backup(self) -> None:
        """Execute scheduled backup.

        Called by APScheduler at scheduled time.
        Checks job state and skips if backup already running.
        """
        logger.info("Scheduled backup triggered")

        # Check if job already running
        if self.job_state.is_job_running():
            logger.warning("Skipping scheduled backup: job already running")
            return

        # Generate backup ID
        backup_id = self._generate_backup_id()

        # Mark job as started (scheduled)
        try:
            self.job_state.start_job(backup_id, is_manual=False)
        except Exception as e:
            logger.error(f"Failed to start scheduled backup: {e}")
            return

        # Execute backup
        self._execute_backup(backup_id)

    def _execute_backup(self, backup_id: str) -> None:
        """Execute backup with given ID.

        Args:
            backup_id: Unique backup identifier
        """
        try:
            # Mark as running
            self.job_state.set_running()

            # Call backup callback if provided
            if self.backup_callback:
                logger.info(f"Executing backup: {backup_id}")
                self.backup_callback(backup_id)
            else:
                # No callback provided - this is a stub for testing
                logger.warning(f"No backup callback configured for {backup_id}")
                # Simulate successful backup for testing
                self.job_state.update_progress(50)
                self.job_state.set_verifying()
                self.job_state.update_progress(100)
                self.job_state.complete_job()

        except Exception as e:
            logger.error(f"Backup execution failed: {e}")
            self.job_state.fail_job(str(e))

    def _job_executed_listener(self, event) -> None:
        """Listen to scheduler job events for logging.

        Args:
            event: APScheduler event
        """
        if event.exception:
            logger.error(f"Scheduler job failed: {event.exception}")
        else:
            logger.debug(f"Scheduler job completed: {event.job_id}")

    @staticmethod
    def _generate_backup_id() -> str:
        """Generate unique backup identifier.

        Returns:
            UUID string
        """
        return str(uuid.uuid4())


# Stub interface for WP-09B integration
# This will be replaced with actual capture orchestrator in WP-09B

class CaptureResult:
    """Result of backup capture operation."""

    def __init__(self, success: bool, backup_id: str, error_message: Optional[str] = None):
        """Initialize capture result.

        Args:
            success: True if capture succeeded
            backup_id: Backup identifier
            error_message: Error message if failed
        """
        self.success = success
        self.backup_id = backup_id
        self.error_message = error_message


async def capture_backup_stub(backup_id: str, job_state: JobState) -> CaptureResult:
    """Stub for backup capture orchestrator.

    This is a placeholder for WP-09B's capture_orchestrator.capture_backup().
    Will be replaced during Phase 9 integration.

    Args:
        backup_id: Backup identifier
        job_state: JobState for progress tracking

    Returns:
        CaptureResult with success/failure status

    Note:
        WP-09B will implement the actual multi-store capture logic:
        - Coordinate write barriers across all stores
        - Capture MIS/LMIS, Accounts, Documents, Supervision, Registry, Outreach
        - Create encrypted archive
        - Verify archive integrity
        - Publish to backup catalog
    """
    logger.info(f"[STUB] Capturing backup: {backup_id}")

    # Simulate capture process
    job_state.update_progress(25)
    logger.info("[STUB] Capturing data stores...")

    job_state.update_progress(50)
    logger.info("[STUB] Creating encrypted archive...")

    job_state.update_progress(75)
    logger.info("[STUB] Verifying archive...")

    job_state.set_verifying()
    job_state.update_progress(90)

    # Simulate successful completion
    job_state.update_progress(100)
    job_state.complete_job()

    return CaptureResult(
        success=True,
        backup_id=backup_id,
        error_message=None
    )
