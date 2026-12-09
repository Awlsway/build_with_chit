"""Outreach backup management API - Phase 8 WP-08E.

Endpoints for backup status and manual backup creation.
"""

from pathlib import Path
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request

from ..core.guards import get_current_user
from ..core.config import get_config
from ..schemas.outreach import (
    BackupStatusItem,
    BackupStatusResponse,
    BackupCreateRequest,
    BackupCreateResponse,
)
from ..services.outreach.backup import BackupService
from ..repositories.outreach import (
    get_backup_repository,
    get_storage_repository,
)


router = APIRouter()


def get_backup_service(request: Request) -> BackupService:
    """Dependency to get backup service with repositories."""
    storage_repo = get_storage_repository()
    backup_repo = get_backup_repository()

    return BackupService(
        storage_repo=storage_repo,
        backup_repo=backup_repo
    )


def require_backup_access(user: dict = Depends(get_current_user)) -> dict:
    """Require admin, officer, or assistant role for backup viewing."""
    if user['role'] not in ('admin', 'officer', 'assistant'):
        raise HTTPException(
            status_code=403,
            detail="Backup access requires admin, officer, or assistant role"
        )
    return user


def require_backup_create(user: dict = Depends(get_current_user)) -> dict:
    """Require admin or officer role for backup creation."""
    if user['role'] not in ('admin', 'officer'):
        raise HTTPException(
            status_code=403,
            detail="Backup creation requires admin or officer role"
        )
    return user


# ============================================================================
# Backup Status Endpoint (Browser Auth: admin/officer/assistant)
# ============================================================================

@router.get(
    "/api/outreach/backups/status",
    response_model=BackupStatusResponse,
    summary="Get backup status and history"
)
async def get_backup_status(
    limit: int = 10,
    user: dict = Depends(require_backup_access),
    service: BackupService = Depends(get_backup_service)
) -> BackupStatusResponse:
    """Get backup status and history.

    Admin/officer/assistant can view backup status.
    Returns most recent backup and history list.
    """
    backup_repo = get_backup_repository()

    # Get all backups, sorted by creation time descending
    all_backups = backup_repo.get_all_backups()

    # Sort by created_at descending (most recent first)
    all_backups.sort(key=lambda x: x['created_at'], reverse=True)

    # Get most recent backup
    most_recent = None
    if all_backups:
        recent = all_backups[0]
        most_recent = BackupStatusItem(
            backup_id=recent['backup_id'],
            created_at=recent['created_at'],
            reason=recent['reason'],
            file_size=recent['file_size'],
            sha256=recent['sha256_checksum'],
            verified=bool(recent['verified'])
        )

    # Get history (limit to specified number)
    history_items = [
        BackupStatusItem(
            backup_id=b['backup_id'],
            created_at=b['created_at'],
            reason=b['reason'],
            file_size=b['file_size'],
            sha256=b['sha256_checksum'],
            verified=bool(b['verified'])
        )
        for b in all_backups[:limit]
    ]

    return BackupStatusResponse(
        most_recent=most_recent,
        history=history_items,
        total_backups=len(all_backups)
    )


# ============================================================================
# Backup Creation Endpoint (Browser Auth: admin/officer)
# ============================================================================

@router.post(
    "/api/outreach/backups",
    response_model=BackupCreateResponse,
    summary="Manually trigger backup"
)
async def create_backup(
    request: BackupCreateRequest,
    user: dict = Depends(require_backup_create),
    service: BackupService = Depends(get_backup_service)
) -> BackupCreateResponse:
    """Manually trigger backup creation.

    Admin/officer only. Creates WAL-consistent backup with verification.
    """
    # Get backup directory from config
    config = get_config()
    backup_dir = config.storage.root / 'outreach_backups'

    try:
        result = service.create_backup(
            reason=request.reason,
            backup_dir=Path(backup_dir),
            created_by_user_id=user['username']
        )

        if result['status'] == 'success':
            return BackupCreateResponse(
                success=True,
                error=None,
                backup_id=result['backup_id'],
                filename=result['path'],
                created_at=datetime.now(timezone.utc).isoformat(),
                file_size=result['total_size'],
                sha256=None  # Would be in backup metadata
            )
        else:
            # Backup created with warnings
            return BackupCreateResponse(
                success=False,
                error=result.get('verification_message', 'Backup created with warnings'),
                backup_id=result['backup_id'],
                filename=result['path'],
                created_at=datetime.now(timezone.utc).isoformat(),
                file_size=None,
                sha256=None
            )

    except RuntimeError as e:
        raise HTTPException(
            status_code=500,
            detail=f"Backup creation failed: {str(e)}"
        )
