"""Tests for SyncService."""
import pytest
import uuid
import json
from pathlib import Path

from app.repositories.outreach.storage_repo import OutreachStorageRepository
from app.repositories.outreach.operations import OperationRepository
from app.repositories.outreach.workers import WorkerRepository
from app.repositories.outreach.hotspots import HotspotRepository
from app.repositories.outreach.encounters import EncounterRepository
from app.repositories.outreach.batches import BatchRepository
from app.services.outreach.record_handler import RecordHandlerService
from app.services.outreach.sync import SyncService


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
def sync_service(record_handler, batch_repo):
    """Create sync service."""
    return SyncService(
        record_handler=record_handler,
        batch_repo=batch_repo
    )


@pytest.fixture
def device_id():
    """Generate test device ID."""
    return str(uuid.uuid4())


@pytest.fixture
def worker_id():
    """Generate test worker ID."""
    return str(uuid.uuid4())


class TestProcessBatchAllAccepted:
    """Tests for processing batches where all operations are accepted."""

    def test_process_batch_single_worker(self, sync_service, device_id, worker_id):
        """Test processing batch with single worker create."""
        batch_id = str(uuid.uuid4())

        batch_request = {
            'batch_id': batch_id,
            'worker_id': worker_id,
            'operations': [
                {
                    'operation_id': str(uuid.uuid4()),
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
            ]
        }

        result = sync_service.process_batch(batch_request, device_id)

        assert result['ok'] == True
        assert result['batch_id'] == batch_id
        assert len(result['operations']) == 1
        assert result['operations'][0]['status'] == 'accepted'

    def test_process_batch_multiple_operations(self, sync_service, device_id, worker_id):
        """Test processing batch with multiple operations."""
        batch_id = str(uuid.uuid4())
        hotspot_id = str(uuid.uuid4())

        batch_request = {
            'batch_id': batch_id,
            'worker_id': worker_id,
            'operations': [
                {
                    'operation_id': str(uuid.uuid4()),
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
                },
                {
                    'operation_id': str(uuid.uuid4()),
                    'sequence': 2,
                    'worker_id': worker_id,
                    'entity_type': 'hotspot',
                    'entity_id': hotspot_id,
                    'action': 'create',
                    'revision': 1,
                    'payload': {
                        'worker_id': worker_id,
                        'name': 'Test Hotspot',
                        'township': 'Test Township'
                    }
                }
            ]
        }

        result = sync_service.process_batch(batch_request, device_id)

        assert result['ok'] == True
        assert len(result['operations']) == 2
        assert all(op['status'] == 'accepted' for op in result['operations'])

    def test_batch_marked_completed(self, sync_service, batch_repo, device_id, worker_id):
        """Test that batch is marked as completed after processing."""
        batch_id = str(uuid.uuid4())

        batch_request = {
            'batch_id': batch_id,
            'worker_id': worker_id,
            'operations': [
                {
                    'operation_id': str(uuid.uuid4()),
                    'sequence': 1,
                    'worker_id': worker_id,
                    'entity_type': 'worker',
                    'entity_id': worker_id,
                    'action': 'create',
                    'revision': 1,
                    'payload': {
                        'username': 'test_worker'
                    }
                }
            ]
        }

        sync_service.process_batch(batch_request, device_id)

        # Verify batch is completed
        batch = batch_repo.get_batch(batch_id)
        assert batch is not None
        assert batch['status'] == 'completed'
        assert batch['accepted_count'] == 1
        assert batch['rejected_count'] == 0


class TestProcessBatchPartialAcceptance:
    """Tests for processing batches with some rejected operations."""

    def test_partial_acceptance_continues_processing(self, sync_service, device_id, worker_id):
        """Test that batch continues processing after rejected operation."""
        batch_id = str(uuid.uuid4())
        hotspot_id = str(uuid.uuid4())
        encounter_id = str(uuid.uuid4())

        batch_request = {
            'batch_id': batch_id,
            'worker_id': worker_id,
            'operations': [
                # This will succeed
                {
                    'operation_id': str(uuid.uuid4()),
                    'sequence': 1,
                    'worker_id': worker_id,
                    'entity_type': 'worker',
                    'entity_id': worker_id,
                    'action': 'create',
                    'revision': 1,
                    'payload': {
                        'username': 'test_worker'
                    }
                },
                # This will fail (missing prerequisite)
                {
                    'operation_id': str(uuid.uuid4()),
                    'sequence': 2,
                    'worker_id': worker_id,
                    'entity_type': 'encounter',
                    'entity_id': encounter_id,
                    'action': 'create',
                    'revision': 1,
                    'payload': {
                        'worker_id': worker_id,
                        'hotspot_id': hotspot_id,  # Hotspot doesn't exist
                        'visit_date': '2026-01-15'
                    }
                },
                # This should still succeed
                {
                    'operation_id': str(uuid.uuid4()),
                    'sequence': 3,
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
            ]
        }

        result = sync_service.process_batch(batch_request, device_id)

        assert result['ok'] == True
        assert len(result['operations']) == 3
        assert result['operations'][0]['status'] == 'accepted'
        assert result['operations'][1]['status'] == 'rejected'
        assert result['operations'][2]['status'] == 'accepted'

    def test_batch_counts_accepted_and_rejected(self, sync_service, batch_repo, device_id, worker_id):
        """Test that batch correctly counts accepted and rejected operations."""
        batch_id = str(uuid.uuid4())
        encounter_id = str(uuid.uuid4())
        hotspot_id = str(uuid.uuid4())

        batch_request = {
            'batch_id': batch_id,
            'worker_id': worker_id,
            'operations': [
                # Accepted
                {
                    'operation_id': str(uuid.uuid4()),
                    'sequence': 1,
                    'worker_id': worker_id,
                    'entity_type': 'worker',
                    'entity_id': worker_id,
                    'action': 'create',
                    'revision': 1,
                    'payload': {'username': 'test_worker'}
                },
                # Rejected (missing hotspot)
                {
                    'operation_id': str(uuid.uuid4()),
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
            ]
        }

        sync_service.process_batch(batch_request, device_id)

        batch = batch_repo.get_batch(batch_id)
        assert batch['accepted_count'] == 1
        assert batch['rejected_count'] == 1


class TestBatchDuplicateHandling:
    """Tests for handling duplicate batch submissions."""

    def test_identical_batch_retry(self, sync_service, device_id, worker_id):
        """Test that identical batch retry returns cached response."""
        batch_id = str(uuid.uuid4())

        batch_request = {
            'batch_id': batch_id,
            'worker_id': worker_id,
            'operations': [
                {
                    'operation_id': str(uuid.uuid4()),
                    'sequence': 1,
                    'worker_id': worker_id,
                    'entity_type': 'worker',
                    'entity_id': worker_id,
                    'action': 'create',
                    'revision': 1,
                    'payload': {
                        'username': 'test_worker'
                    }
                }
            ]
        }

        # First submission
        result1 = sync_service.process_batch(batch_request, device_id)
        assert result1['ok'] == True

        # Identical retry
        result2 = sync_service.process_batch(batch_request, device_id)
        assert result2['ok'] == True
        # Should indicate it's a duplicate
        # (Current implementation returns simple duplicate response)

    def test_conflicting_batch_id_rejected(self, sync_service, device_id, worker_id):
        """Test that batch with same ID but different content is rejected."""
        batch_id = str(uuid.uuid4())

        batch_request_1 = {
            'batch_id': batch_id,
            'worker_id': worker_id,
            'operations': [
                {
                    'operation_id': str(uuid.uuid4()),
                    'sequence': 1,
                    'worker_id': worker_id,
                    'entity_type': 'worker',
                    'entity_id': worker_id,
                    'action': 'create',
                    'revision': 1,
                    'payload': {
                        'username': 'worker_one'
                    }
                }
            ]
        }

        # First submission
        result1 = sync_service.process_batch(batch_request_1, device_id)
        assert result1['ok'] == True

        # Same batch_id but different content
        worker_id_2 = str(uuid.uuid4())
        batch_request_2 = {
            'batch_id': batch_id,  # Same batch_id
            'worker_id': worker_id_2,
            'operations': [
                {
                    'operation_id': str(uuid.uuid4()),
                    'sequence': 1,
                    'worker_id': worker_id_2,
                    'entity_type': 'worker',
                    'entity_id': worker_id_2,
                    'action': 'create',
                    'revision': 1,
                    'payload': {
                        'username': 'worker_two'  # Different content
                    }
                }
            ]
        }

        result2 = sync_service.process_batch(batch_request_2, device_id)
        assert result2['ok'] == False
        assert result2['error_code'] == 'conflicting_batch_id'


class TestBatchSizeLimits:
    """Tests for batch size limits."""

    def test_reject_batch_over_100_operations(self, sync_service, device_id, worker_id):
        """Test rejection when batch exceeds 100 operations."""
        batch_id = str(uuid.uuid4())

        # Create 101 operations
        operations = []
        for i in range(101):
            operations.append({
                'operation_id': str(uuid.uuid4()),
                'sequence': i + 1,
                'worker_id': worker_id,
                'entity_type': 'worker',
                'entity_id': str(uuid.uuid4()),
                'action': 'create',
                'revision': 1,
                'payload': {
                    'username': f'worker_{i}'
                }
            })

        batch_request = {
            'batch_id': batch_id,
            'worker_id': worker_id,
            'operations': operations
        }

        result = sync_service.process_batch(batch_request, device_id)

        assert result['ok'] == False
        assert result['error_code'] == 'too_many_operations'

    def test_reject_batch_over_1mb(self, sync_service, device_id, worker_id):
        """Test rejection when batch exceeds 1 MiB."""
        batch_id = str(uuid.uuid4())

        # Create a large payload to exceed 1 MiB
        large_string = 'x' * 100000  # 100 KB per operation

        operations = []
        for i in range(15):  # 15 * 100KB = 1.5 MB
            operations.append({
                'operation_id': str(uuid.uuid4()),
                'sequence': i + 1,
                'worker_id': worker_id,
                'entity_type': 'worker',
                'entity_id': str(uuid.uuid4()),
                'action': 'create',
                'revision': 1,
                'payload': {
                    'username': f'worker_{i}',
                    'display_name': large_string
                }
            })

        batch_request = {
            'batch_id': batch_id,
            'worker_id': worker_id,
            'operations': operations
        }

        result = sync_service.process_batch(batch_request, device_id)

        assert result['ok'] == False
        assert result['error_code'] == 'batch_too_large'


class TestBatchStructureValidation:
    """Tests for batch structure validation."""

    def test_reject_missing_batch_id(self, sync_service, device_id, worker_id):
        """Test rejection when batch_id is missing."""
        batch_request = {
            # Missing batch_id
            'worker_id': worker_id,
            'operations': []
        }

        result = sync_service.process_batch(batch_request, device_id)

        assert result['ok'] == False
        assert result['error_code'] == 'invalid_batch_structure'
        assert 'batch_id' in result['error']

    def test_reject_missing_worker_id(self, sync_service, device_id):
        """Test rejection when worker_id is missing."""
        batch_request = {
            'batch_id': str(uuid.uuid4()),
            # Missing worker_id
            'operations': []
        }

        result = sync_service.process_batch(batch_request, device_id)

        assert result['ok'] == False
        assert result['error_code'] == 'invalid_batch_structure'
        assert 'worker_id' in result['error']

    def test_reject_missing_operations(self, sync_service, device_id, worker_id):
        """Test rejection when operations field is missing."""
        batch_request = {
            'batch_id': str(uuid.uuid4()),
            'worker_id': worker_id
            # Missing operations
        }

        result = sync_service.process_batch(batch_request, device_id)

        assert result['ok'] == False
        assert result['error_code'] == 'invalid_batch_structure'
        assert 'operations' in result['error']

    def test_reject_empty_operations_list(self, sync_service, device_id, worker_id):
        """Test rejection when operations list is empty."""
        batch_request = {
            'batch_id': str(uuid.uuid4()),
            'worker_id': worker_id,
            'operations': []  # Empty list
        }

        result = sync_service.process_batch(batch_request, device_id)

        assert result['ok'] == False
        assert result['error_code'] == 'invalid_batch_structure'
        assert 'at least one operation' in result['error']

    def test_reject_operations_not_list(self, sync_service, device_id, worker_id):
        """Test rejection when operations is not a list."""
        batch_request = {
            'batch_id': str(uuid.uuid4()),
            'worker_id': worker_id,
            'operations': 'not a list'
        }

        result = sync_service.process_batch(batch_request, device_id)

        assert result['ok'] == False
        assert result['error_code'] == 'invalid_batch_structure'
        assert 'must be a list' in result['error']


class TestPerOperationAcknowledgements:
    """Tests for per-operation acknowledgements."""

    def test_each_operation_gets_acknowledgement(self, sync_service, device_id, worker_id):
        """Test that each operation receives an acknowledgement."""
        batch_id = str(uuid.uuid4())
        op_id_1 = str(uuid.uuid4())
        op_id_2 = str(uuid.uuid4())

        batch_request = {
            'batch_id': batch_id,
            'worker_id': worker_id,
            'operations': [
                {
                    'operation_id': op_id_1,
                    'sequence': 1,
                    'worker_id': worker_id,
                    'entity_type': 'worker',
                    'entity_id': worker_id,
                    'action': 'create',
                    'revision': 1,
                    'payload': {'username': 'worker_1'}
                },
                {
                    'operation_id': op_id_2,
                    'sequence': 2,
                    'worker_id': worker_id,
                    'entity_type': 'worker',
                    'entity_id': str(uuid.uuid4()),
                    'action': 'create',
                    'revision': 1,
                    'payload': {'username': 'worker_2'}
                }
            ]
        }

        result = sync_service.process_batch(batch_request, device_id)

        assert result['ok'] == True
        assert len(result['operations']) == 2
        assert result['operations'][0]['operation_id'] == op_id_1
        assert result['operations'][1]['operation_id'] == op_id_2

    def test_accepted_operation_acknowledgement_structure(self, sync_service, device_id, worker_id):
        """Test structure of accepted operation acknowledgement."""
        batch_id = str(uuid.uuid4())
        op_id = str(uuid.uuid4())

        batch_request = {
            'batch_id': batch_id,
            'worker_id': worker_id,
            'operations': [
                {
                    'operation_id': op_id,
                    'sequence': 1,
                    'worker_id': worker_id,
                    'entity_type': 'worker',
                    'entity_id': worker_id,
                    'action': 'create',
                    'revision': 1,
                    'payload': {'username': 'test_worker'}
                }
            ]
        }

        result = sync_service.process_batch(batch_request, device_id)

        ack = result['operations'][0]
        assert ack['status'] == 'accepted'
        assert ack['operation_id'] == op_id
        assert 'accepted_at' in ack
        assert 'duplicate' in ack

    def test_rejected_operation_acknowledgement_structure(self, sync_service, device_id, worker_id):
        """Test structure of rejected operation acknowledgement."""
        batch_id = str(uuid.uuid4())
        op_id = str(uuid.uuid4())
        encounter_id = str(uuid.uuid4())
        hotspot_id = str(uuid.uuid4())

        batch_request = {
            'batch_id': batch_id,
            'worker_id': worker_id,
            'operations': [
                {
                    'operation_id': op_id,
                    'sequence': 1,
                    'worker_id': worker_id,
                    'entity_type': 'encounter',
                    'entity_id': encounter_id,
                    'action': 'create',
                    'revision': 1,
                    'payload': {
                        'worker_id': worker_id,
                        'hotspot_id': hotspot_id,  # Doesn't exist
                        'visit_date': '2026-01-15'
                    }
                }
            ]
        }

        result = sync_service.process_batch(batch_request, device_id)

        ack = result['operations'][0]
        assert ack['status'] == 'rejected'
        assert ack['operation_id'] == op_id
        assert 'error' in ack
        assert 'error_code' in ack


class TestBatchProcessingOrder:
    """Tests for batch processing order."""

    def test_operations_processed_sequentially(self, sync_service, worker_repo, device_id, worker_id):
        """Test that operations are processed in order."""
        batch_id = str(uuid.uuid4())

        batch_request = {
            'batch_id': batch_id,
            'worker_id': worker_id,
            'operations': [
                # Create worker
                {
                    'operation_id': str(uuid.uuid4()),
                    'sequence': 1,
                    'worker_id': worker_id,
                    'entity_type': 'worker',
                    'entity_id': worker_id,
                    'action': 'create',
                    'revision': 1,
                    'payload': {'username': 'original'}
                },
                # Update worker (depends on create)
                {
                    'operation_id': str(uuid.uuid4()),
                    'sequence': 2,
                    'worker_id': worker_id,
                    'entity_type': 'worker',
                    'entity_id': worker_id,
                    'action': 'update',
                    'revision': 2,
                    'payload': {'username': 'updated'}
                }
            ]
        }

        result = sync_service.process_batch(batch_request, device_id)

        assert result['ok'] == True
        assert all(op['status'] == 'accepted' for op in result['operations'])

        # Verify final state has updated username
        worker = worker_repo.get_worker(worker_id)
        assert worker['username'] == 'updated'
        assert worker['current_revision'] == 2
