"""Tests for RecordHandlerService."""
import pytest
import uuid
from pathlib import Path

from app.repositories.outreach.storage_repo import OutreachStorageRepository
from app.repositories.outreach.operations import OperationRepository
from app.repositories.outreach.workers import WorkerRepository
from app.repositories.outreach.hotspots import HotspotRepository
from app.repositories.outreach.encounters import EncounterRepository
from app.repositories.outreach.batches import BatchRepository
from app.services.outreach.record_handler import RecordHandlerService


@pytest.fixture
def db_path(tmp_path):
    """Create temporary test database."""
    return tmp_path / "test_outreach.db"


@pytest.fixture
def storage_repo(db_path):
    """Initialize test database."""
    repo = OutreachStorageRepository(db_path)
    repo.initialize()
    return repo


@pytest.fixture
def operation_repo(db_path, storage_repo):
    """Create operation repository."""
    return OperationRepository(db_path)


@pytest.fixture
def worker_repo(db_path, storage_repo):
    """Create worker repository."""
    return WorkerRepository(db_path)


@pytest.fixture
def hotspot_repo(db_path, storage_repo):
    """Create hotspot repository."""
    return HotspotRepository(db_path)


@pytest.fixture
def encounter_repo(db_path, storage_repo):
    """Create encounter repository."""
    return EncounterRepository(db_path)


@pytest.fixture
def batch_repo(db_path, storage_repo):
    """Create batch repository."""
    return BatchRepository(db_path)


@pytest.fixture
def record_handler(operation_repo, worker_repo, hotspot_repo, encounter_repo, batch_repo):
    """Create record handler service."""
    return RecordHandlerService(
        operation_repo=operation_repo,
        worker_repo=worker_repo,
        hotspot_repo=hotspot_repo,
        encounter_repo=encounter_repo,
        batch_repo=batch_repo
    )


@pytest.fixture
def test_batch(batch_repo):
    """Create a test batch."""
    batch_id = str(uuid.uuid4())
    device_id = str(uuid.uuid4())
    worker_id = str(uuid.uuid4())

    from app.repositories.outreach.base import BaseRepository
    batch_repo.create_batch({
        'batch_id': batch_id,
        'device_id': device_id,
        'worker_id': worker_id,
        'received_at': BaseRepository._utc_now(),
        'operation_count': 10
    })

    return {
        'batch_id': batch_id,
        'device_id': device_id,
        'worker_id': worker_id
    }


class TestAcceptWorkerCreate:
    """Tests for accepting worker create operations."""

    def test_accept_valid_worker_create(self, record_handler, test_batch):
        """Test accepting a valid worker create operation."""
        worker_id = str(uuid.uuid4())
        operation_id = str(uuid.uuid4())

        operation = {
            'operation_id': operation_id,
            'sequence': 1,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'create',
            'revision': 1,
            'payload': {
                'username': 'test_worker',
                'display_name': 'Test Worker'
            }
        }

        result = record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result['status'] == 'accepted'
        assert result['operation_id'] == operation_id
        assert result['duplicate'] == False
        assert 'accepted_at' in result

    def test_worker_created_in_projection(self, record_handler, worker_repo, test_batch):
        """Test that worker is created in projection table."""
        worker_id = str(uuid.uuid4())
        operation_id = str(uuid.uuid4())

        operation = {
            'operation_id': operation_id,
            'sequence': 1,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'create',
            'revision': 1,
            'payload': {
                'username': 'test_worker',
                'display_name': 'Test Worker'
            }
        }

        record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        # Verify worker exists in projection
        worker = worker_repo.get_worker(worker_id)
        assert worker is not None
        assert worker['username'] == 'test_worker'
        assert worker['display_name'] == 'Test Worker'
        assert worker['status'] == 'confirmed'
        assert worker['current_revision'] == 1
        assert worker['deleted_at'] is None


class TestAcceptHotspotCreate:
    """Tests for accepting hotspot create operations."""

    def test_accept_hotspot_with_gps(self, record_handler, worker_repo, hotspot_repo, test_batch):
        """Test accepting hotspot with GPS coordinates."""
        # Create worker first
        worker_id = str(uuid.uuid4())
        worker_repo.create_worker({
            'worker_id': worker_id,
            'username': 'test_worker',
            'display_name': 'Test Worker',
            'status': 'confirmed',
            'current_revision': 1
        })

        hotspot_id = str(uuid.uuid4())
        operation_id = str(uuid.uuid4())

        operation = {
            'operation_id': operation_id,
            'sequence': 2,
            'worker_id': worker_id,
            'entity_type': 'hotspot',
            'entity_id': hotspot_id,
            'action': 'create',
            'revision': 1,
            'payload': {
                'worker_id': worker_id,
                'name': 'Test Hotspot',
                'township': 'Test Township',
                'latitude': 16.8661,
                'longitude': 96.1951,
                'peers': ['Peer A', 'Peer B']
            }
        }

        result = record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result['status'] == 'accepted'

        # Verify hotspot created
        hotspot = hotspot_repo.get_hotspot(hotspot_id)
        assert hotspot is not None
        assert hotspot['name'] == 'Test Hotspot'
        assert hotspot['has_coordinates'] == 1
        assert hotspot['latitude'] == 16.8661
        assert hotspot['longitude'] == 96.1951
        assert len(hotspot['peers']) == 2

    def test_accept_hotspot_without_gps(self, record_handler, worker_repo, hotspot_repo, test_batch):
        """Test accepting hotspot without GPS coordinates."""
        # Create worker first
        worker_id = str(uuid.uuid4())
        worker_repo.create_worker({
            'worker_id': worker_id,
            'username': 'test_worker',
            'display_name': 'Test Worker',
            'status': 'confirmed',
            'current_revision': 1
        })

        hotspot_id = str(uuid.uuid4())
        operation_id = str(uuid.uuid4())

        operation = {
            'operation_id': operation_id,
            'sequence': 2,
            'worker_id': worker_id,
            'entity_type': 'hotspot',
            'entity_id': hotspot_id,
            'action': 'create',
            'revision': 1,
            'payload': {
                'worker_id': worker_id,
                'name': 'Indoor Hotspot',
                'township': 'Test Township',
                'peers': []
            }
        }

        result = record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result['status'] == 'accepted'

        # Verify hotspot created without coordinates
        hotspot = hotspot_repo.get_hotspot(hotspot_id)
        assert hotspot is not None
        assert hotspot['has_coordinates'] == 0
        assert hotspot['latitude'] is None
        assert hotspot['longitude'] is None


class TestAcceptEncounterCreate:
    """Tests for accepting encounter create operations."""

    def test_accept_valid_encounter(self, record_handler, worker_repo, hotspot_repo, encounter_repo, test_batch):
        """Test accepting a valid encounter create operation."""
        # Create worker and hotspot first
        worker_id = str(uuid.uuid4())
        worker_repo.create_worker({
            'worker_id': worker_id,
            'username': 'test_worker',
            'display_name': 'Test Worker',
            'status': 'confirmed',
            'current_revision': 1
        })

        hotspot_id = str(uuid.uuid4())
        hotspot_repo.create_hotspot({
            'hotspot_id': hotspot_id,
            'worker_id': worker_id,
            'name': 'Test Hotspot',
            'current_revision': 1
        })

        encounter_id = str(uuid.uuid4())
        operation_id = str(uuid.uuid4())

        operation = {
            'operation_id': operation_id,
            'sequence': 3,
            'worker_id': worker_id,
            'entity_type': 'encounter',
            'entity_id': encounter_id,
            'action': 'create',
            'revision': 1,
            'payload': {
                'worker_id': worker_id,
                'hotspot_id': hotspot_id,
                'visit_date': '2026-01-15',
                'client_kind': 'PWID',
                'gender': 'Male',
                'hiv': 'Non-Reactive',
                'dist_3cc': 10,
                'dist_condom': 5
            }
        }

        result = record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result['status'] == 'accepted'

        # Verify encounter created
        encounter = encounter_repo.get_encounter(encounter_id)
        assert encounter is not None
        assert encounter['visit_date'] == '2026-01-15'
        assert encounter['client_kind'] == 'PWID'
        assert encounter['hiv'] == 'Non-Reactive'
        assert encounter['dist_3cc'] == 10


class TestAcceptUpdateOperation:
    """Tests for accepting update operations."""

    def test_accept_worker_update(self, record_handler, worker_repo, test_batch):
        """Test accepting a worker update operation."""
        worker_id = str(uuid.uuid4())

        # Create worker first
        worker_repo.create_worker({
            'worker_id': worker_id,
            'username': 'old_name',
            'display_name': 'Old Name',
            'status': 'confirmed',
            'current_revision': 1
        })

        operation_id = str(uuid.uuid4())
        operation = {
            'operation_id': operation_id,
            'sequence': 2,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'update',
            'revision': 2,
            'payload': {
                'username': 'new_name',
                'display_name': 'New Name'
            }
        }

        result = record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result['status'] == 'accepted'

        # Verify update applied
        worker = worker_repo.get_worker(worker_id)
        assert worker['username'] == 'new_name'
        assert worker['display_name'] == 'New Name'
        assert worker['current_revision'] == 2


class TestAcceptDeleteOperation:
    """Tests for accepting delete operations."""

    def test_accept_worker_delete_soft(self, record_handler, worker_repo, test_batch):
        """Test that delete operation performs soft delete."""
        worker_id = str(uuid.uuid4())

        # Create worker first
        worker_repo.create_worker({
            'worker_id': worker_id,
            'username': 'test_worker',
            'display_name': 'Test Worker',
            'status': 'confirmed',
            'current_revision': 1
        })

        operation_id = str(uuid.uuid4())
        operation = {
            'operation_id': operation_id,
            'sequence': 2,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'delete',
            'revision': 2,
            'payload': {}
        }

        result = record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result['status'] == 'accepted'

        # Verify soft delete
        worker = worker_repo.get_worker(worker_id)
        assert worker is not None
        assert worker['deleted_at'] is not None

        # Verify not returned by get_active_worker
        active_worker = worker_repo.get_active_worker(worker_id)
        assert active_worker is None


class TestDuplicateDetection:
    """Tests for duplicate operation detection."""

    def test_identical_retry_returns_same_ack(self, record_handler, test_batch):
        """Test that identical retry returns same acknowledgement."""
        worker_id = str(uuid.uuid4())
        operation_id = str(uuid.uuid4())

        operation = {
            'operation_id': operation_id,
            'sequence': 1,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'create',
            'revision': 1,
            'payload': {
                'username': 'test_worker',
                'display_name': 'Test Worker'
            }
        }

        # First attempt
        result1 = record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result1['status'] == 'accepted'
        assert result1['duplicate'] == False

        # Identical retry
        result2 = record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result2['status'] == 'accepted'
        assert result2['duplicate'] == True
        assert result2['operation_id'] == operation_id
        assert result2['accepted_at'] == result1['accepted_at']

    def test_conflicting_retry_rejected(self, record_handler, test_batch):
        """Test that conflicting retry (same content, different operation_id) is rejected."""
        worker_id = str(uuid.uuid4())
        operation_id_1 = str(uuid.uuid4())
        operation_id_2 = str(uuid.uuid4())

        payload = {
            'username': 'test_worker',
            'display_name': 'Test Worker'
        }

        operation1 = {
            'operation_id': operation_id_1,
            'sequence': 1,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'create',
            'revision': 1,
            'payload': payload
        }

        # First attempt
        result1 = record_handler.accept_operation(
            operation1,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result1['status'] == 'accepted'

        # Same content but different operation_id
        operation2 = {
            'operation_id': operation_id_2,
            'sequence': 2,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'create',
            'revision': 1,
            'payload': payload
        }

        result2 = record_handler.accept_operation(
            operation2,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result2['status'] == 'rejected'
        assert result2['error_code'] == 'duplicate_conflict'


class TestPrerequisiteValidation:
    """Tests for prerequisite validation."""

    def test_reject_encounter_without_worker(self, record_handler, test_batch):
        """Test rejection when encounter references non-existent worker."""
        worker_id = str(uuid.uuid4())
        hotspot_id = str(uuid.uuid4())
        encounter_id = str(uuid.uuid4())
        operation_id = str(uuid.uuid4())

        operation = {
            'operation_id': operation_id,
            'sequence': 1,
            'worker_id': worker_id,
            'entity_type': 'encounter',
            'entity_id': encounter_id,
            'action': 'create',
            'revision': 1,
            'payload': {
                'worker_id': worker_id,
                'hotspot_id': hotspot_id,
                'visit_date': '2026-01-15'
            }
        }

        result = record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result['status'] == 'rejected'
        assert result['error_code'] == 'missing_prerequisite'
        assert 'Worker not found' in result['error']

    def test_reject_encounter_without_hotspot(self, record_handler, worker_repo, test_batch):
        """Test rejection when encounter references non-existent hotspot."""
        worker_id = str(uuid.uuid4())

        # Create worker
        worker_repo.create_worker({
            'worker_id': worker_id,
            'username': 'test_worker',
            'status': 'confirmed',
            'current_revision': 1
        })

        hotspot_id = str(uuid.uuid4())
        encounter_id = str(uuid.uuid4())
        operation_id = str(uuid.uuid4())

        operation = {
            'operation_id': operation_id,
            'sequence': 2,
            'worker_id': worker_id,
            'entity_type': 'encounter',
            'entity_id': encounter_id,
            'action': 'create',
            'revision': 1,
            'payload': {
                'worker_id': worker_id,
                'hotspot_id': hotspot_id,
                'visit_date': '2026-01-15'
            }
        }

        result = record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result['status'] == 'rejected'
        assert result['error_code'] == 'missing_prerequisite'
        assert 'Hotspot not found' in result['error']

    def test_reject_hotspot_with_provisional_worker(self, record_handler, worker_repo, test_batch):
        """Test rejection when hotspot references provisional worker."""
        worker_id = str(uuid.uuid4())

        # Create provisional worker
        worker_repo.create_worker({
            'worker_id': worker_id,
            'username': 'test_worker',
            'status': 'provisional',  # Not confirmed yet
            'current_revision': 0
        })

        hotspot_id = str(uuid.uuid4())
        operation_id = str(uuid.uuid4())

        operation = {
            'operation_id': operation_id,
            'sequence': 1,
            'worker_id': worker_id,
            'entity_type': 'hotspot',
            'entity_id': hotspot_id,
            'action': 'create',
            'revision': 1,
            'payload': {
                'worker_id': worker_id,
                'name': 'Test Hotspot'
            }
        }

        result = record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result['status'] == 'rejected'
        assert result['error_code'] == 'missing_prerequisite'
        assert 'provisional' in result['error']


class TestRevisionValidation:
    """Tests for revision validation."""

    def test_reject_create_with_wrong_revision(self, record_handler, test_batch):
        """Test rejection when create has revision != 1."""
        worker_id = str(uuid.uuid4())
        operation_id = str(uuid.uuid4())

        operation = {
            'operation_id': operation_id,
            'sequence': 1,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'create',
            'revision': 2,  # Should be 1
            'payload': {
                'username': 'test_worker'
            }
        }

        result = record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result['status'] == 'rejected'
        assert result['error_code'] == 'revision_conflict'

    def test_reject_update_with_wrong_revision(self, record_handler, worker_repo, test_batch):
        """Test rejection when update has incorrect revision."""
        worker_id = str(uuid.uuid4())

        # Create worker with revision 1
        worker_repo.create_worker({
            'worker_id': worker_id,
            'username': 'test_worker',
            'status': 'confirmed',
            'current_revision': 1
        })

        operation_id = str(uuid.uuid4())
        operation = {
            'operation_id': operation_id,
            'sequence': 2,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'update',
            'revision': 5,  # Should be 2
            'payload': {
                'username': 'new_name'
            }
        }

        result = record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result['status'] == 'rejected'
        assert result['error_code'] == 'revision_conflict'

    def test_reject_delete_on_already_deleted(self, record_handler, worker_repo, test_batch):
        """Test rejection when trying to delete already deleted entity."""
        worker_id = str(uuid.uuid4())

        # Create and soft-delete worker
        from app.repositories.outreach.base import BaseRepository
        worker_repo.create_worker({
            'worker_id': worker_id,
            'username': 'test_worker',
            'status': 'confirmed',
            'current_revision': 1
        })
        worker_repo.soft_delete_worker(worker_id, BaseRepository._utc_now())

        operation_id = str(uuid.uuid4())
        operation = {
            'operation_id': operation_id,
            'sequence': 3,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'delete',
            'revision': 2,
            'payload': {}
        }

        result = record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result['status'] == 'rejected'
        assert result['error_code'] == 'revision_conflict'
        assert 'already deleted' in result['error']


class TestEnvelopeValidation:
    """Tests for operation envelope validation."""

    def test_reject_missing_required_field(self, record_handler, test_batch):
        """Test rejection when required field is missing."""
        operation = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 1,
            'worker_id': str(uuid.uuid4()),
            # Missing entity_type
            'entity_id': str(uuid.uuid4()),
            'action': 'create',
            'revision': 1,
            'payload': {}
        }

        result = record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result['status'] == 'rejected'
        assert result['error_code'] == 'invalid_envelope'
        assert 'entity_type' in result['error']

    def test_reject_invalid_entity_type(self, record_handler, test_batch):
        """Test rejection when entity_type is invalid."""
        operation = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 1,
            'worker_id': str(uuid.uuid4()),
            'entity_type': 'invalid_type',
            'entity_id': str(uuid.uuid4()),
            'action': 'create',
            'revision': 1,
            'payload': {}
        }

        result = record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result['status'] == 'rejected'
        assert result['error_code'] == 'invalid_envelope'
        assert 'Invalid entity_type' in result['error']

    def test_reject_invalid_action(self, record_handler, test_batch):
        """Test rejection when action is invalid."""
        operation = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 1,
            'worker_id': str(uuid.uuid4()),
            'entity_type': 'worker',
            'entity_id': str(uuid.uuid4()),
            'action': 'invalid_action',
            'revision': 1,
            'payload': {}
        }

        result = record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result['status'] == 'rejected'
        assert result['error_code'] == 'invalid_envelope'
        assert 'Invalid action' in result['error']

    def test_reject_non_positive_revision(self, record_handler, test_batch):
        """Test rejection when revision is not positive."""
        operation = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 1,
            'worker_id': str(uuid.uuid4()),
            'entity_type': 'worker',
            'entity_id': str(uuid.uuid4()),
            'action': 'create',
            'revision': 0,  # Must be positive
            'payload': {}
        }

        result = record_handler.accept_operation(
            operation,
            test_batch['batch_id'],
            test_batch['device_id']
        )

        assert result['status'] == 'rejected'
        assert result['error_code'] == 'invalid_envelope'
        assert 'Invalid revision' in result['error']
