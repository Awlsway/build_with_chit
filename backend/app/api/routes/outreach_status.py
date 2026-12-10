"""Outreach operational status and audit APIs.

Endpoints for system diagnostics and audit log access.
Status requires admin/officer/assistant, audit requires admin/officer only.
"""
import sqlite3
from typing import Optional
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, Depends, Query, HTTPException, Request

from ...core.guards import get_current_user
from ...core.errors import ErrorCode
from ...schemas.outreach_reports import (
    StatusResponse, StorageStatus, DeviceStats, SyncStats,
    WorkerStats, EncounterStats,
    AuditResponse, AuditEvent
)
from ...repositories.outreach.constants import (
    TableName, OutreachSchemaVersion,
    DeviceStatus, WorkerStatus
)


router = APIRouter()


def require_outreach_access(user: dict = Depends(get_current_user)) -> dict:
    """Require Outreach report access (admin/officer/assistant).

    Args:
        user: Current authenticated user

    Returns:
        User dict

    Raises:
        HTTPException: 403 if user lacks required role
    """
    if user['role'] not in ('admin', 'officer', 'assistant'):
        raise HTTPException(
            status_code=403,
            detail={
                'error': ErrorCode.ACCESS_DENIED,
                'message': 'Outreach access requires admin, officer or assistant role'
            }
        )
    return user


def require_audit_access(user: dict = Depends(get_current_user)) -> dict:
    """Require audit log access (admin/officer only).

    Args:
        user: Current authenticated user

    Returns:
        User dict

    Raises:
        HTTPException: 403 if user lacks required role
    """
    if user['role'] not in ('admin', 'officer'):
        raise HTTPException(
            status_code=403,
            detail={
                'error': ErrorCode.ACCESS_DENIED,
                'message': 'Audit log access requires admin or officer role'
            }
        )
    return user


def get_outreach_db_path(request: Request) -> Path:
    """Get Outreach database path from config.

    Args:
        request: FastAPI request object

    Returns:
        Path to Outreach database

    Raises:
        HTTPException: 500 if database not configured
    """
    config = request.app.state.config
    outreach_db = config.storage.root / 'outreach.db'

    if not outreach_db.exists():
        raise HTTPException(
            status_code=500,
            detail={
                'error': ErrorCode.STORAGE_ERROR,
                'message': 'Outreach database not initialized'
            }
        )

    return outreach_db


@router.get('/api/outreach/status', response_model=StatusResponse)
def get_operational_status(
    request: Request,
    user: dict = Depends(require_outreach_access)
):
    """Get operational status and diagnostics.

    Privacy-safe: No credentials, QR codes, JWS secrets, raw payloads, device IDs

    Returns:
        StatusResponse with operational metrics

    Requires:
        Authentication: admin/officer/assistant
    """
    db_path = get_outreach_db_path(request)

    # Get database file size
    file_size_bytes = db_path.stat().st_size
    file_size_mb = round(file_size_bytes / (1024 * 1024), 2)

    # Connect to database
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        # Check schema version
        try:
            cursor = conn.execute("SELECT version FROM outreach_schema_version ORDER BY version DESC LIMIT 1")
            row = cursor.fetchone()
            schema_version = row['version'] if row else 0
        except sqlite3.OperationalError:
            schema_version = 0

        # Check WAL mode
        cursor = conn.execute("PRAGMA journal_mode")
        row = cursor.fetchone()
        wal_enabled = row[0].upper() == 'WAL' if row else False

        # Device stats
        cursor = conn.execute(f"""
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN status = ? THEN 1 ELSE 0 END) as active,
                SUM(CASE WHEN status = ? THEN 1 ELSE 0 END) as pending,
                SUM(CASE WHEN status = ? THEN 1 ELSE 0 END) as revoked
            FROM {TableName.DEVICES}
            WHERE deleted_at IS NULL
        """, (DeviceStatus.ACTIVE.value, DeviceStatus.PENDING_BOOTSTRAP.value, DeviceStatus.REVOKED.value))
        device_row = cursor.fetchone()

        device_stats = DeviceStats(
            total=device_row['total'] or 0,
            active=device_row['active'] or 0,
            pending_bootstrap=device_row['pending'] or 0,
            revoked=device_row['revoked'] or 0
        )

        # Sync stats
        cursor = conn.execute(f"SELECT COUNT(*) as count FROM {TableName.OPERATIONS}")
        operations_count = cursor.fetchone()['count'] or 0

        cursor = conn.execute(f"SELECT COUNT(*) as count FROM {TableName.BATCHES}")
        batches_count = cursor.fetchone()['count'] or 0

        cursor = conn.execute(f"""
            SELECT MAX(received_at) as last_sync
            FROM {TableName.BATCHES}
        """)
        last_sync_row = cursor.fetchone()
        last_sync_at = last_sync_row['last_sync'] if last_sync_row and last_sync_row['last_sync'] else None

        sync_stats = SyncStats(
            total_operations=operations_count,
            total_batches=batches_count,
            last_sync_at=last_sync_at
        )

        # Worker stats
        cursor = conn.execute(f"""
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN status = ? THEN 1 ELSE 0 END) as confirmed,
                SUM(CASE WHEN status = ? THEN 1 ELSE 0 END) as provisional
            FROM {TableName.WORKERS}
            WHERE deleted_at IS NULL
        """, (WorkerStatus.CONFIRMED.value, WorkerStatus.PROVISIONAL.value))
        worker_row = cursor.fetchone()

        worker_stats = WorkerStats(
            total=worker_row['total'] or 0,
            confirmed=worker_row['confirmed'] or 0,
            provisional=worker_row['provisional'] or 0
        )

        # Encounter stats
        cursor = conn.execute(f"""
            SELECT COUNT(*) as total
            FROM {TableName.ENCOUNTERS}
            WHERE deleted_at IS NULL
        """)
        total_encounters = cursor.fetchone()['count'] or 0

        # Current month encounters
        now = datetime.utcnow()
        current_month_start = f"{now.year}-{now.month:02d}-01"
        if now.month == 12:
            next_month_start = f"{now.year + 1}-01-01"
        else:
            next_month_start = f"{now.year}-{now.month + 1:02d}-01"

        cursor = conn.execute(f"""
            SELECT COUNT(*) as count
            FROM {TableName.ENCOUNTERS}
            WHERE deleted_at IS NULL
              AND visit_date >= ?
              AND visit_date < ?
        """, (current_month_start, next_month_start))
        current_month_encounters = cursor.fetchone()['count'] or 0

        encounter_stats = EncounterStats(
            total=total_encounters,
            current_month=current_month_encounters
        )

        storage_status = StorageStatus(
            initialized=True,
            schema_version=schema_version,
            database_size_mb=file_size_mb,
            wal_enabled=wal_enabled
        )

        return StatusResponse(
            storage=storage_status,
            devices=device_stats,
            sync=sync_stats,
            workers=worker_stats,
            encounters=encounter_stats
        )

    finally:
        conn.close()


@router.get('/api/outreach/audit', response_model=AuditResponse)
def get_audit_log(
    request: Request,
    limit: int = Query(100, ge=1, le=1000, description="Max entries (max 1000)"),
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    actor: Optional[str] = Query(None, description="Filter by actor username"),
    user: dict = Depends(require_audit_access)
):
    """Get audit log entries.

    Privacy-safe: No credentials or secrets in details

    Args:
        limit: Max entries to return (default 100, max 1000)
        event_type: Optional event type filter
        actor: Optional actor username filter

    Returns:
        AuditResponse with audit events

    Requires:
        Authentication: admin/officer only (more restricted than reports)
    """
    db_path = get_outreach_db_path(request)

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        # Build query with optional filters
        query = f"""
            SELECT id, event_type, actor, device_id, worker_id,
                   occurred_at, details_json
            FROM {TableName.AUDIT_EVENTS}
            WHERE 1=1
        """
        params = []

        if event_type:
            query += " AND event_type = ?"
            params.append(event_type)

        if actor:
            query += " AND actor = ?"
            params.append(actor)

        query += " ORDER BY occurred_at DESC LIMIT ?"
        params.append(limit)

        cursor = conn.execute(query, params)
        rows = cursor.fetchall()

        # Get total count (without limit)
        count_query = f"""
            SELECT COUNT(*) as count
            FROM {TableName.AUDIT_EVENTS}
            WHERE 1=1
        """
        count_params = []

        if event_type:
            count_query += " AND event_type = ?"
            count_params.append(event_type)

        if actor:
            count_query += " AND actor = ?"
            count_params.append(actor)

        cursor = conn.execute(count_query, count_params)
        total = cursor.fetchone()['count'] or 0

        # Format events
        events = []
        for row in rows:
            # Parse details JSON (if present)
            import json
            details = {}
            if row['details_json']:
                try:
                    details = json.loads(row['details_json'])
                except:
                    details = {'raw': row['details_json']}

            events.append(AuditEvent(
                id=row['id'],
                event_type=row['event_type'],
                actor=row['actor'],
                device_id=row['device_id'],
                worker_id=row['worker_id'],
                occurred_at=row['occurred_at'],
                details=details
            ))

        return AuditResponse(events=events, total=total)

    finally:
        conn.close()
