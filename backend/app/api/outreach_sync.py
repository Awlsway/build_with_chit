"""Outreach synchronization API - Phase 8 WP-08C.

Endpoints for device operation uploads and sync status.
"""

import json
from typing import Set
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse

from ..core.device_auth import get_authenticated_device, get_outreach_db_path
from ..schemas.outreach import (
    SyncBatchRequest,
    SyncBatchResponse,
    SyncStatusResponse,
    OperationResult,
)
from ..services.outreach.sync import SyncService
from ..services.outreach.record_handler import RecordHandlerService
from ..repositories.outreach.batches import BatchRepository
from ..repositories.outreach.operations import OperationRepository
from ..repositories.outreach.workers import WorkerRepository
from ..repositories.outreach.hotspots import HotspotRepository
from ..repositories.outreach.encounters import EncounterRepository
from ..repositories.outreach.devices import DeviceRepository
from ..repositories.outreach.base import BaseRepository


router = APIRouter()


# In-memory set for active device uploads (concurrency control)
active_uploads: Set[str] = set()


def get_sync_service() -> SyncService:
    """Dependency to get sync service with repositories."""
    db_path = get_outreach_db_path()

    # Create repositories
    batch_repo = BatchRepository(db_path)
    operation_repo = OperationRepository(db_path)
    worker_repo = WorkerRepository(db_path)
    hotspot_repo = HotspotRepository(db_path)
    encounter_repo = EncounterRepository(db_path)

    # Create record handler service
    record_handler = RecordHandlerService(
        operation_repo=operation_repo,
        worker_repo=worker_repo,
        hotspot_repo=hotspot_repo,
        encounter_repo=encounter_repo,
        batch_repo=batch_repo
    )

    # Create sync service
    sync_service = SyncService(
        record_handler=record_handler,
        batch_repo=batch_repo
    )

    return sync_service


# ============================================================================
# Synchronization Endpoints (Device Auth)
# ============================================================================

@router.post(
    "/api/v1/sync/batches",
    response_model=SyncBatchResponse,
    summary="Upload sync batch"
)
async def sync_batches(
    request: Request,
    batch: SyncBatchRequest,
    device: dict = Depends(get_authenticated_device),
    sync_service: SyncService = Depends(get_sync_service)
) -> SyncBatchResponse:
    """Upload synchronization batch from device.

    Device bearer token authentication required.

    Validates:
    - Device worker ID matches batch worker ID
    - Maximum 100 operations per batch
    - Maximum 1 MiB body size
    - One active upload per device

    Returns per-operation acceptance/rejection with:
    - HTTP 200 for successful batch processing (even if some operations rejected)
    - HTTP 4xx for request-level errors (auth, validation, concurrency)
    - HTTP 5xx for server errors
    """
    device_id = device['device_id']
    device_worker_id = device['worker_id']
    batch_worker_id = batch.worker_id

    # Validate device worker ID matches batch worker ID
    if device_worker_id != batch_worker_id:
        raise HTTPException(
            status_code=403,
            detail=f"Worker ID mismatch: device bound to {device_worker_id}, batch from {batch_worker_id}"
        )

    # Check concurrency - one active upload per device
    if device_id in active_uploads:
        raise HTTPException(
            status_code=409,
            detail="Another upload in progress for this device"
        )

    # Check request size (FastAPI enforces max_body_size at middleware level,
    # but we also check here for explicit error message)
    try:
        body_bytes = await request.body()
        if len(body_bytes) > 1 * 1024 * 1024:  # 1 MiB
            raise HTTPException(
                status_code=413,
                detail="Request body exceeds 1 MiB limit"
            )
    except HTTPException:
        raise
    except Exception:
        # If body already consumed, that's OK - FastAPI middleware already checked
        pass

    # Validate operation count (Pydantic already enforces max_items=100)
    if len(batch.operations) == 0:
        raise HTTPException(
            status_code=400,
            detail="Empty batch not allowed"
        )

    # Acquire upload lock
    active_uploads.add(device_id)

    try:
        # Convert Pydantic model to dict for service layer
        batch_dict = {
            'batch_id': batch.batch_id,
            'worker_id': batch.worker_id,
            'operations': [
                {
                    'operation_id': op.operation_id,
                    'sequence': op.sequence,
                    'worker_id': op.worker_id,
                    'entity_type': op.entity_type,
                    'entity_id': op.entity_id,
                    'action': op.action,
                    'revision': op.revision,
                    'payload': op.payload
                }
                for op in batch.operations
            ]
        }

        # Process batch through sync service
        result = sync_service.process_batch(batch_dict, device_id)

        # Check if batch-level error
        if not result.get('ok', False):
            # Batch-level error (validation, duplicate batch ID conflict, etc.)
            error_code = result.get('error_code', 'unknown_error')
            error_message = result.get('error', 'Unknown error')

            # Map error codes to HTTP status
            if error_code in ('invalid_batch_structure', 'batch_too_large', 'too_many_operations'):
                status_code = 400
            elif error_code == 'conflicting_batch_id':
                status_code = 409
            else:
                status_code = 500

            raise HTTPException(
                status_code=status_code,
                detail=error_message
            )

        # Batch processed successfully - build response
        now = BaseRepository._utc_now()

        operation_results = []
        accepted_count = 0
        rejected_count = 0

        for op_result in result.get('operations', []):
            status_val = op_result.get('status', 'rejected')

            if status_val == 'accepted':
                accepted_count += 1
            else:
                rejected_count += 1

            operation_results.append(
                OperationResult(
                    operation_id=op_result['operation_id'],
                    status=status_val,
                    error=op_result.get('error'),
                    error_code=op_result.get('error_code'),
                    retryable=op_result.get('retryable'),
                    accepted_at=op_result.get('accepted_at'),
                    duplicate=op_result.get('duplicate')
                )
            )

        # Update device sync status with highest accepted sequence
        if accepted_count > 0:
            # Find highest accepted sequence
            accepted_ops = [
                op for op in batch.operations
                if any(r.operation_id == op.operation_id and r.status == 'accepted'
                       for r in operation_results)
            ]
            if accepted_ops:
                highest_seq_op = max(accepted_ops, key=lambda op: op.sequence)

                db_path = get_outreach_db_path()
                device_repo = DeviceRepository(db_path)
                device_repo.update_sync_status(
                    device_id=device_id,
                    last_sync_at=now,
                    last_accepted_sequence=highest_seq_op.sequence,
                    last_accepted_operation_id=highest_seq_op.operation_id
                )

        return SyncBatchResponse(
            ok=True,
            batch_id=batch.batch_id,
            processed_at=now,
            operations=operation_results,
            accepted_count=accepted_count,
            rejected_count=rejected_count
        )

    finally:
        # Release upload lock
        active_uploads.discard(device_id)


@router.get(
    "/api/v1/sync/status",
    response_model=SyncStatusResponse,
    summary="Get sync status"
)
async def sync_status(
    device: dict = Depends(get_authenticated_device)
) -> SyncStatusResponse:
    """Get synchronization status for authenticated device.

    Device bearer token authentication required.

    Returns:
    - Last sync timestamp
    - Last accepted sequence and operation ID
    - Device status and trust status
    - Pending operations count (always 0 - for client information only)
    """
    return SyncStatusResponse(
        device_id=device['device_id'],
        worker_id=device['worker_id'],
        last_sync_at=device.get('last_sync_at'),
        last_accepted_sequence=device.get('last_accepted_sequence', 0),
        last_accepted_operation_id=device.get('last_accepted_operation_id'),
        trust_status=device['trust_status'],
        device_status=device['status'],
        pending_operations=0  # Indicator only, not cleanup authority
    )
