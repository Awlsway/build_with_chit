"""Backup operations API endpoints.

Provides browser API for backup management:
- Manual backup triggering
- Job status and progress
- Backup listing and metadata
- Retention status
- Backup deletion
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pathlib import Path
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from ..core.guards import require_admin
from ..services.backup.job_state import JobState, JobStatus
from ..services.backup.catalog import BackupCatalog
from ..services.backup.scheduler import BackupScheduler
from ..services.backup.retention import RetentionPolicy

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/backup", tags=["backup"])


# Response models

class BackupMetadata(BaseModel):
    """Metadata for a single backup."""
    backup_id: str
    filename: str
    created_at: str
    file_size: int
    sha256_checksum: str
    verified: bool
    verification_result: Optional[str] = None
    retention_bucket: Optional[str] = None  # 'daily', 'weekly', 'monthly', or 'prunable'

    # Entity counts
    mis_present: bool = False
    lmis_present: bool = False
    accounts_count: int = 0
    documents_count: int = 0
    supervision_count: int = 0
    registry_count: int = 0
    outreach_count: int = 0


class JobStatusResponse(BaseModel):
    """Current backup job status."""
    status: str
    backup_id: Optional[str] = None
    started_at: Optional[str] = None
    progress_percent: int = 0
    error_message: Optional[str] = None
    is_running: bool = False


class BackupStatusResponse(BaseModel):
    """Complete backup system status."""
    current_job: JobStatusResponse
    latest_backup: Optional[BackupMetadata] = None
    next_scheduled: Optional[str] = None  # ISO timestamp
    total_backups: int = 0
    setup_required: bool = False


class TriggerResponse(BaseModel):
    """Response for manual backup trigger."""
    success: bool
    backup_id: str
    message: str


class BackupListResponse(BaseModel):
    """List of backups with metadata."""
    backups: List[BackupMetadata]
    total: int
    daily_count: int = 0
    weekly_count: int = 0
    monthly_count: int = 0
    prunable_count: int = 0


class ScheduleResponse(BaseModel):
    """Next scheduled backup time."""
    next_scheduled: Optional[str] = None
    schedule_hour: int = 17
    schedule_minute: int = 0
    timezone: str = "local"


class DeleteResponse(BaseModel):
    """Response for backup deletion."""
    success: bool
    message: str
    deleted_backup_id: str


# Dependency injection helpers
# These will be set at app startup

_job_state: Optional[JobState] = None
_catalog: Optional[BackupCatalog] = None
_scheduler: Optional[BackupScheduler] = None
_retention_policy: Optional[RetentionPolicy] = None


def set_backup_services(
    job_state: JobState,
    catalog: BackupCatalog,
    scheduler: BackupScheduler,
    retention_policy: Optional[RetentionPolicy] = None
):
    """Configure backup services for API endpoints.

    Should be called once at application startup.

    Args:
        job_state: JobState instance
        catalog: BackupCatalog instance
        scheduler: BackupScheduler instance
        retention_policy: RetentionPolicy instance (optional)
    """
    global _job_state, _catalog, _scheduler, _retention_policy
    _job_state = job_state
    _catalog = catalog
    _scheduler = scheduler
    _retention_policy = retention_policy or RetentionPolicy()


def get_job_state() -> JobState:
    """Get job state dependency."""
    if _job_state is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Backup services not initialized"
        )
    return _job_state


def get_catalog() -> BackupCatalog:
    """Get catalog dependency."""
    if _catalog is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Backup catalog not initialized"
        )
    return _catalog


def get_scheduler() -> BackupScheduler:
    """Get scheduler dependency."""
    if _scheduler is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Backup scheduler not initialized"
        )
    return _scheduler


def get_retention_policy() -> RetentionPolicy:
    """Get retention policy dependency."""
    if _retention_policy is None:
        return RetentionPolicy()  # Use default if not configured
    return _retention_policy


# API endpoints

@router.post("/trigger", response_model=TriggerResponse)
def trigger_manual_backup(
    user: dict = Depends(require_admin),
    scheduler: BackupScheduler = Depends(get_scheduler)
) -> TriggerResponse:
    """Trigger immediate manual backup.

    Admin only. Returns 202 Accepted with job ID.
    Returns 409 Conflict if backup already running.
    """
    try:
        backup_id = scheduler.trigger_manual_backup()

        logger.info(f"Manual backup triggered by {user['username']}: {backup_id}")

        return TriggerResponse(
            success=True,
            backup_id=backup_id,
            message="Backup started successfully"
        )

    except RuntimeError as e:
        # Backup already running
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Failed to trigger backup: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start backup"
        )


@router.get("/status", response_model=BackupStatusResponse)
def get_backup_status(
    user: dict = Depends(require_admin),
    job_state: JobState = Depends(get_job_state),
    catalog: BackupCatalog = Depends(get_catalog),
    scheduler: BackupScheduler = Depends(get_scheduler)
) -> BackupStatusResponse:
    """Get current backup system status.

    Returns current job status, latest backup, and next scheduled time.
    Admin only.
    """
    try:
        # Get current job state
        current_state = job_state.get_current_state()

        current_job = JobStatusResponse(
            status=current_state.get("status", JobStatus.IDLE),
            backup_id=current_state.get("backup_id"),
            started_at=current_state.get("started_at"),
            progress_percent=current_state.get("progress_percent", 0),
            error_message=current_state.get("error_message"),
            is_running=job_state.is_job_running()
        )

        # Get latest backup from catalog
        latest_backup_data = catalog.get_latest_backup()
        latest_backup = None

        if latest_backup_data:
            latest_backup = BackupMetadata(
                backup_id=latest_backup_data["backup_id"],
                filename=latest_backup_data["filename"],
                created_at=latest_backup_data["created_at"],
                file_size=latest_backup_data["file_size"],
                sha256_checksum=latest_backup_data["sha256_checksum"],
                verified=bool(latest_backup_data.get("verified", 0)),
                verification_result=latest_backup_data.get("verification_result"),
                mis_present=bool(latest_backup_data.get("mis_present", 0)),
                lmis_present=bool(latest_backup_data.get("lmis_present", 0)),
                accounts_count=latest_backup_data.get("accounts_count", 0),
                documents_count=latest_backup_data.get("documents_count", 0),
                supervision_count=latest_backup_data.get("supervision_count", 0),
                registry_count=latest_backup_data.get("registry_count", 0),
                outreach_count=latest_backup_data.get("outreach_count", 0)
            )

        # Get next scheduled time
        next_run = scheduler.get_next_run_time()
        next_scheduled = next_run.isoformat() if next_run else None

        # Get total backup count
        total_backups = catalog.count_backups()

        return BackupStatusResponse(
            current_job=current_job,
            latest_backup=latest_backup,
            next_scheduled=next_scheduled,
            total_backups=total_backups,
            setup_required=False  # TODO: Check if password is configured
        )

    except Exception as e:
        logger.error(f"Failed to get backup status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve backup status"
        )


@router.get("/list", response_model=BackupListResponse)
def list_backups(
    user: dict = Depends(require_admin),
    catalog: BackupCatalog = Depends(get_catalog),
    retention: RetentionPolicy = Depends(get_retention_policy),
    limit: int = 50,
    offset: int = 0
) -> BackupListResponse:
    """List all backups with retention status.

    Returns backups ordered by creation date (newest first).
    Admin only.
    """
    try:
        # Get all backups from catalog
        all_backups = catalog.list_backups(limit=1000)  # Get all for retention calculation

        # Calculate retention status
        retention_status = retention.get_retention_status(all_backups)

        # Get summary
        summary = retention.get_bucket_summary(all_backups)

        # Apply pagination
        paginated_backups = all_backups[offset:offset + limit]

        # Build response with retention info
        backup_list = []
        for backup_data in paginated_backups:
            backup_id = backup_data["backup_id"]

            backup = BackupMetadata(
                backup_id=backup_id,
                filename=backup_data["filename"],
                created_at=backup_data["created_at"],
                file_size=backup_data["file_size"],
                sha256_checksum=backup_data["sha256_checksum"],
                verified=bool(backup_data.get("verified", 0)),
                verification_result=backup_data.get("verification_result"),
                retention_bucket=retention_status.get(backup_id, "unknown"),
                mis_present=bool(backup_data.get("mis_present", 0)),
                lmis_present=bool(backup_data.get("lmis_present", 0)),
                accounts_count=backup_data.get("accounts_count", 0),
                documents_count=backup_data.get("documents_count", 0),
                supervision_count=backup_data.get("supervision_count", 0),
                registry_count=backup_data.get("registry_count", 0),
                outreach_count=backup_data.get("outreach_count", 0)
            )
            backup_list.append(backup)

        return BackupListResponse(
            backups=backup_list,
            total=len(all_backups),
            daily_count=summary.get("daily", 0),
            weekly_count=summary.get("weekly", 0),
            monthly_count=summary.get("monthly", 0),
            prunable_count=summary.get("prunable", 0)
        )

    except Exception as e:
        logger.error(f"Failed to list backups: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve backup list"
        )


@router.get("/schedule", response_model=ScheduleResponse)
def get_schedule(
    user: dict = Depends(require_admin),
    scheduler: BackupScheduler = Depends(get_scheduler)
) -> ScheduleResponse:
    """Get next scheduled backup time.

    Admin only.
    """
    try:
        next_run = scheduler.get_next_run_time()
        next_scheduled = next_run.isoformat() if next_run else None

        return ScheduleResponse(
            next_scheduled=next_scheduled,
            schedule_hour=17,
            schedule_minute=0,
            timezone="local"
        )

    except Exception as e:
        logger.error(f"Failed to get schedule: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve schedule"
        )


@router.delete("/{backup_id}", response_model=DeleteResponse)
def delete_backup(
    backup_id: str,
    user: dict = Depends(require_admin),
    catalog: BackupCatalog = Depends(get_catalog)
) -> DeleteResponse:
    """Delete specific backup.

    Removes backup from catalog and deletes archive file from disk.
    Admin only.

    Args:
        backup_id: Backup identifier to delete
    """
    try:
        # Get backup info first
        backup_data = catalog.get_backup(backup_id)

        if not backup_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Backup not found: {backup_id}"
            )

        # Delete archive file from disk
        archive_path = Path(backup_data["filename"])
        if archive_path.exists():
            try:
                archive_path.unlink()
                logger.info(f"Deleted archive file: {archive_path}")
            except Exception as e:
                logger.error(f"Failed to delete archive file: {e}")
                # Continue with catalog deletion even if file deletion fails

        # Remove from catalog
        deleted = catalog.delete_backup(backup_id)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Backup not found in catalog: {backup_id}"
            )

        logger.info(f"Backup deleted by {user['username']}: {backup_id}")

        return DeleteResponse(
            success=True,
            message="Backup deleted successfully",
            deleted_backup_id=backup_id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete backup: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete backup"
        )
