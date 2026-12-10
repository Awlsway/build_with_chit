"""Service for operation acceptance and record handling."""
import hashlib
import json
import sqlite3
from typing import Optional
from pathlib import Path

from app.repositories.outreach.operations import OperationRepository
from app.repositories.outreach.workers import WorkerRepository
from app.repositories.outreach.hotspots import HotspotRepository
from app.repositories.outreach.encounters import EncounterRepository
from app.repositories.outreach.batches import BatchRepository
from app.repositories.outreach.constants import EntityType, OperationAction, WorkerStatus
from app.repositories.outreach.base import BaseRepository


class RecordHandlerService:
    """Service for operation acceptance and record handling."""

    def __init__(
        self,
        operation_repo: OperationRepository,
        worker_repo: WorkerRepository,
        hotspot_repo: HotspotRepository,
        encounter_repo: EncounterRepository,
        batch_repo: BatchRepository
    ):
        """Initialize RecordHandlerService.

        Args:
            operation_repo: Repository for operation history
            worker_repo: Repository for worker state
            hotspot_repo: Repository for hotspot state
            encounter_repo: Repository for encounter state
            batch_repo: Repository for batch metadata
        """
        self.operation_repo = operation_repo
        self.worker_repo = worker_repo
        self.hotspot_repo = hotspot_repo
        self.encounter_repo = encounter_repo
        self.batch_repo = batch_repo

    def accept_operation(
        self,
        operation: dict,
        batch_id: str,
        device_id: str
    ) -> dict:
        """Accept or reject operation.

        Args:
            operation: Operation dict from phone with structure:
                {
                    "operation_id": "uuid",
                    "sequence": int,
                    "worker_id": "uuid",
                    "entity_type": "worker"|"hotspot"|"encounter",
                    "entity_id": "uuid",
                    "action": "create"|"update"|"delete",
                    "revision": int,
                    "payload": {...}
                }
            batch_id: Current batch ID
            device_id: Authenticated device ID

        Returns:
            Result dict with:
            - If accepted: {"status": "accepted", "operation_id": "...", "duplicate": bool, "accepted_at": "..."}
            - If rejected: {"status": "rejected", "operation_id": "...", "error": "...", "error_code": "..."}
        """
        # Validate envelope
        error = self._validate_envelope(operation)
        if error:
            return {
                'status': 'rejected',
                'operation_id': operation.get('operation_id', 'unknown'),
                'error': error,
                'error_code': 'invalid_envelope'
            }

        operation_id = operation['operation_id']
        entity_type = operation['entity_type']
        entity_id = operation['entity_id']
        action = operation['action']
        revision = operation['revision']
        payload = operation['payload']
        worker_id = operation['worker_id']
        sequence = operation['sequence']

        # Compute canonical hash
        canonical_hash = self._compute_canonical_hash(payload)

        # Check for duplicates
        existing = self.operation_repo.find_by_canonical_hash(canonical_hash)
        if existing:
            if existing['operation_id'] == operation_id:
                # Identical retry - return original acknowledgement
                return {
                    'status': 'accepted',
                    'operation_id': operation_id,
                    'duplicate': True,
                    'accepted_at': existing['accepted_at']
                }
            else:
                # Conflicting retry - same content, different operation_id
                return {
                    'status': 'rejected',
                    'operation_id': operation_id,
                    'error': f'Operation with identical content already exists: {existing["operation_id"]}',
                    'error_code': 'duplicate_conflict'
                }

        # Validate prerequisites
        error = self._check_prerequisites(entity_type, payload)
        if error:
            self.batch_repo.increment_rejected(batch_id)
            return {
                'status': 'rejected',
                'operation_id': operation_id,
                'error': error,
                'error_code': 'missing_prerequisite'
            }

        # Validate revision
        error = self._validate_revision(entity_type, entity_id, action, revision)
        if error:
            self.batch_repo.increment_rejected(batch_id)
            return {
                'status': 'rejected',
                'operation_id': operation_id,
                'error': error,
                'error_code': 'revision_conflict'
            }

        # Begin transaction: insert operation + apply to projection
        try:
            now = BaseRepository._utc_now()
            payload_json = json.dumps(payload, sort_keys=True)

            # Get connection for transaction
            conn = self.operation_repo._get_connection()
            try:
                # Insert operation
                conn.execute(
                    f"""
                    INSERT INTO outreach_operations (
                        operation_id, sequence, batch_id, device_id, worker_id,
                        entity_type, entity_id, action, revision, payload_json,
                        canonical_hash, received_at, accepted_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        operation_id,
                        sequence,
                        batch_id,
                        device_id,
                        worker_id,
                        entity_type,
                        entity_id,
                        action,
                        revision,
                        payload_json,
                        canonical_hash,
                        now,
                        now
                    )
                )

                # Apply to projection
                self._apply_to_projection(conn, entity_type, entity_id, action, revision, payload, now)

                # Update batch accepted count
                conn.execute(
                    "UPDATE outreach_sync_batches SET accepted_count = accepted_count + 1 WHERE batch_id = ?",
                    (batch_id,)
                )

                conn.commit()

                return {
                    'status': 'accepted',
                    'operation_id': operation_id,
                    'duplicate': False,
                    'accepted_at': now
                }

            except Exception as e:
                conn.rollback()
                raise
            finally:
                conn.close()

        except sqlite3.Error as e:
            # Storage error - retryable
            self.batch_repo.increment_rejected(batch_id)
            return {
                'status': 'rejected',
                'operation_id': operation_id,
                'error': f'Storage error: {str(e)}',
                'error_code': 'storage_error',
                'retryable': True
            }
        except Exception as e:
            # Other error
            self.batch_repo.increment_rejected(batch_id)
            return {
                'status': 'rejected',
                'operation_id': operation_id,
                'error': f'Internal error: {str(e)}',
                'error_code': 'internal_error'
            }

    def _validate_envelope(self, operation: dict) -> Optional[str]:
        """Validate operation structure.

        Args:
            operation: Operation dict

        Returns:
            Error message or None if valid
        """
        required_fields = ['operation_id', 'sequence', 'worker_id', 'entity_type',
                          'entity_id', 'action', 'revision', 'payload']

        for field in required_fields:
            if field not in operation:
                return f'Missing required field: {field}'

        # Validate entity_type
        if operation['entity_type'] not in [e.value for e in EntityType]:
            return f'Invalid entity_type: {operation["entity_type"]}'

        # Validate action
        if operation['action'] not in [a.value for a in OperationAction]:
            return f'Invalid action: {operation["action"]}'

        # Validate revision is positive
        if not isinstance(operation['revision'], int) or operation['revision'] <= 0:
            return f'Invalid revision: must be positive integer'

        # Validate payload is dict
        if not isinstance(operation['payload'], dict):
            return 'Payload must be a dictionary'

        return None

    def _compute_canonical_hash(self, payload: dict) -> str:
        """Compute canonical SHA-256 hash of operation payload.

        Args:
            payload: Operation payload dict

        Returns:
            64-character lowercase hex SHA-256 digest
        """
        # Sort keys recursively, no whitespace
        canonical_json = json.dumps(payload, sort_keys=True, separators=(',', ':'))
        return hashlib.sha256(canonical_json.encode('utf-8')).hexdigest()

    def _check_prerequisites(self, entity_type: str, payload: dict) -> Optional[str]:
        """Check parent entities exist.

        For encounter: worker and hotspot must exist
        For hotspot: worker must exist
        For worker: no prerequisites

        Args:
            entity_type: 'worker', 'hotspot', or 'encounter'
            payload: Entity payload

        Returns:
            Error message or None if prerequisites met
        """
        if entity_type == EntityType.WORKER.value:
            # No prerequisites for worker
            return None

        elif entity_type == EntityType.HOTSPOT.value:
            # Hotspot requires worker to exist
            worker_id = payload.get('worker_id')
            if not worker_id:
                return 'Hotspot payload missing worker_id'

            worker = self.worker_repo.get_active_worker(worker_id)
            if not worker:
                return f'Worker not found or deleted: {worker_id}'

            # Worker must be confirmed (not just provisional)
            if worker['status'] == WorkerStatus.PROVISIONAL.value:
                return f'Worker {worker_id} is still provisional - awaiting first worker operation'

            return None

        elif entity_type == EntityType.ENCOUNTER.value:
            # Encounter requires worker and hotspot to exist
            worker_id = payload.get('worker_id')
            if not worker_id:
                return 'Encounter payload missing worker_id'

            hotspot_id = payload.get('hotspot_id')
            if not hotspot_id:
                return 'Encounter payload missing hotspot_id'

            worker = self.worker_repo.get_active_worker(worker_id)
            if not worker:
                return f'Worker not found or deleted: {worker_id}'

            hotspot = self.hotspot_repo.get_active_hotspot(hotspot_id)
            if not hotspot:
                return f'Hotspot not found or deleted: {hotspot_id}'

            return None

        return f'Unknown entity_type: {entity_type}'

    def _validate_revision(
        self,
        entity_type: str,
        entity_id: str,
        action: str,
        expected_revision: int
    ) -> Optional[str]:
        """Validate revision number.

        - create: revision=1, entity must not exist
        - update/delete: revision = current_revision + 1

        Args:
            entity_type: 'worker', 'hotspot', or 'encounter'
            entity_id: Entity UUID
            action: 'create', 'update', or 'delete'
            expected_revision: Revision from operation

        Returns:
            Error message or None if valid
        """
        # Get current entity
        if entity_type == EntityType.WORKER.value:
            entity = self.worker_repo.get_worker(entity_id)
        elif entity_type == EntityType.HOTSPOT.value:
            entity = self.hotspot_repo.get_hotspot(entity_id)
        elif entity_type == EntityType.ENCOUNTER.value:
            entity = self.encounter_repo.get_encounter(entity_id)
        else:
            return f'Unknown entity_type: {entity_type}'

        if action == OperationAction.CREATE.value:
            # Create: revision must be 1, entity must not exist
            if expected_revision != 1:
                return f'Create operation must have revision=1, got {expected_revision}'
            if entity is not None:
                return f'Entity {entity_id} already exists (current revision {entity["current_revision"]})'
            return None

        elif action in [OperationAction.UPDATE.value, OperationAction.DELETE.value]:
            # Update/delete: entity must exist, revision must be current + 1
            if entity is None:
                return f'Entity {entity_id} not found'

            current_revision = entity['current_revision']
            if expected_revision != current_revision + 1:
                return f'Revision conflict: expected {current_revision + 1}, got {expected_revision}'

            # Check if entity is already soft-deleted
            if entity.get('deleted_at') is not None:
                return f'Entity {entity_id} is already deleted'

            return None

        return f'Unknown action: {action}'

    def _apply_to_projection(
        self,
        conn: sqlite3.Connection,
        entity_type: str,
        entity_id: str,
        action: str,
        revision: int,
        payload: dict,
        occurred_at: str
    ) -> None:
        """Apply operation to projection table.

        Args:
            conn: Active transaction connection
            entity_type: 'worker', 'hotspot', or 'encounter'
            entity_id: Entity UUID
            action: 'create', 'update', or 'delete'
            revision: Operation revision
            payload: Entity payload
            occurred_at: Operation timestamp

        Raises:
            ValueError: If operation cannot be applied
        """
        if entity_type == EntityType.WORKER.value:
            if action == OperationAction.CREATE.value:
                conn.execute(
                    """
                    INSERT INTO outreach_workers (
                        worker_id, username, display_name, status, current_revision,
                        created_at, updated_at, deleted_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL)
                    """,
                    (
                        entity_id,
                        payload['username'],
                        payload.get('display_name'),
                        WorkerStatus.CONFIRMED.value,  # First worker operation confirms the worker
                        revision,
                        occurred_at,
                        occurred_at
                    )
                )
            elif action == OperationAction.UPDATE.value:
                conn.execute(
                    """
                    UPDATE outreach_workers
                    SET username = ?, display_name = ?, current_revision = ?, updated_at = ?
                    WHERE worker_id = ?
                    """,
                    (
                        payload['username'],
                        payload.get('display_name'),
                        revision,
                        occurred_at,
                        entity_id
                    )
                )
            elif action == OperationAction.DELETE.value:
                conn.execute(
                    """
                    UPDATE outreach_workers
                    SET deleted_at = ?, updated_at = ?, current_revision = ?
                    WHERE worker_id = ?
                    """,
                    (occurred_at, occurred_at, revision, entity_id)
                )

        elif entity_type == EntityType.HOTSPOT.value:
            if action == OperationAction.CREATE.value:
                has_coords = 1 if payload.get('latitude') is not None and payload.get('longitude') is not None else 0
                conn.execute(
                    """
                    INSERT INTO outreach_hotspots (
                        hotspot_id, worker_id, name, township, latitude, longitude,
                        has_coordinates, current_revision, created_at, updated_at, deleted_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)
                    """,
                    (
                        entity_id,
                        payload['worker_id'],
                        payload['name'],
                        payload.get('township'),
                        payload.get('latitude'),
                        payload.get('longitude'),
                        has_coords,
                        revision,
                        occurred_at,
                        occurred_at
                    )
                )
                # Insert peers
                if 'peers' in payload and payload['peers']:
                    for idx, peer_label in enumerate(payload['peers']):
                        conn.execute(
                            """
                            INSERT INTO outreach_hotspot_peers (hotspot_id, peer_label, display_order)
                            VALUES (?, ?, ?)
                            """,
                            (entity_id, peer_label, idx)
                        )
            elif action == OperationAction.UPDATE.value:
                has_coords = 1 if payload.get('latitude') is not None and payload.get('longitude') is not None else 0
                conn.execute(
                    """
                    UPDATE outreach_hotspots
                    SET name = ?, township = ?, latitude = ?, longitude = ?,
                        has_coordinates = ?, current_revision = ?, updated_at = ?
                    WHERE hotspot_id = ?
                    """,
                    (
                        payload['name'],
                        payload.get('township'),
                        payload.get('latitude'),
                        payload.get('longitude'),
                        has_coords,
                        revision,
                        occurred_at,
                        entity_id
                    )
                )
                # Replace peers
                conn.execute("DELETE FROM outreach_hotspot_peers WHERE hotspot_id = ?", (entity_id,))
                if 'peers' in payload and payload['peers']:
                    for idx, peer_label in enumerate(payload['peers']):
                        conn.execute(
                            """
                            INSERT INTO outreach_hotspot_peers (hotspot_id, peer_label, display_order)
                            VALUES (?, ?, ?)
                            """,
                            (entity_id, peer_label, idx)
                        )
            elif action == OperationAction.DELETE.value:
                conn.execute(
                    """
                    UPDATE outreach_hotspots
                    SET deleted_at = ?, updated_at = ?, current_revision = ?
                    WHERE hotspot_id = ?
                    """,
                    (occurred_at, occurred_at, revision, entity_id)
                )
                # Peers cascade via foreign key

        elif entity_type == EntityType.ENCOUNTER.value:
            if action == OperationAction.CREATE.value:
                conn.execute(
                    """
                    INSERT INTO outreach_encounters (
                        encounter_id, worker_id, hotspot_id, visit_date,
                        client_kind, user_type, gender,
                        hiv, hcv, hbv, syphilis,
                        dist_3cc, dist_1cc, dist_lds, dist_alcohol_swab,
                        dist_sterile_water, dist_condom,
                        recollect_3cc, recollect_1cc, recollect_lds,
                        refer_dic, remark,
                        current_revision, created_at, updated_at, deleted_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)
                    """,
                    (
                        entity_id,
                        payload['worker_id'],
                        payload['hotspot_id'],
                        payload['visit_date'],
                        payload.get('client_kind'),
                        payload.get('user_type'),
                        payload.get('gender'),
                        payload.get('hiv'),
                        payload.get('hcv'),
                        payload.get('hbv'),
                        payload.get('syphilis'),
                        payload.get('dist_3cc', 0),
                        payload.get('dist_1cc', 0),
                        payload.get('dist_lds', 0),
                        payload.get('dist_alcohol_swab', 0),
                        payload.get('dist_sterile_water', 0),
                        payload.get('dist_condom', 0),
                        payload.get('recollect_3cc', 0),
                        payload.get('recollect_1cc', 0),
                        payload.get('recollect_lds', 0),
                        payload.get('refer_dic', 0),
                        payload.get('remark'),
                        revision,
                        occurred_at,
                        occurred_at
                    )
                )
            elif action == OperationAction.UPDATE.value:
                conn.execute(
                    """
                    UPDATE outreach_encounters
                    SET visit_date = ?, client_kind = ?, user_type = ?, gender = ?,
                        hiv = ?, hcv = ?, hbv = ?, syphilis = ?,
                        dist_3cc = ?, dist_1cc = ?, dist_lds = ?, dist_alcohol_swab = ?,
                        dist_sterile_water = ?, dist_condom = ?,
                        recollect_3cc = ?, recollect_1cc = ?, recollect_lds = ?,
                        refer_dic = ?, remark = ?,
                        current_revision = ?, updated_at = ?
                    WHERE encounter_id = ?
                    """,
                    (
                        payload['visit_date'],
                        payload.get('client_kind'),
                        payload.get('user_type'),
                        payload.get('gender'),
                        payload.get('hiv'),
                        payload.get('hcv'),
                        payload.get('hbv'),
                        payload.get('syphilis'),
                        payload.get('dist_3cc', 0),
                        payload.get('dist_1cc', 0),
                        payload.get('dist_lds', 0),
                        payload.get('dist_alcohol_swab', 0),
                        payload.get('dist_sterile_water', 0),
                        payload.get('dist_condom', 0),
                        payload.get('recollect_3cc', 0),
                        payload.get('recollect_1cc', 0),
                        payload.get('recollect_lds', 0),
                        payload.get('refer_dic', 0),
                        payload.get('remark'),
                        revision,
                        occurred_at,
                        entity_id
                    )
                )
            elif action == OperationAction.DELETE.value:
                conn.execute(
                    """
                    UPDATE outreach_encounters
                    SET deleted_at = ?, updated_at = ?, current_revision = ?
                    WHERE encounter_id = ?
                    """,
                    (occurred_at, occurred_at, revision, entity_id)
                )
