"""Integration tests for Outreach synchronization API - Phase 8 WP-08C.

Tests device authentication, batch processing, and sync status endpoints.
"""

import pytest
import hashlib
import json
from pathlib import Path
from fastapi.testclient import TestClient

from app.main_v2 import create_app
from app.core.config import Config
from app.repositories.outreach import init_outreach_db
from app.repositories.outreach.devices import DeviceRepository
from app.repositories.outreach.workers import WorkerRepository
from app.repositories.outreach.hotspots import HotspotRepository
from app.repositories.outreach.encounters import EncounterRepository
from app.repositories.outreach.operations import OperationRepository
from app.repositories.outreach.batches import BatchRepository
from app.repositories.outreach.constants import DeviceStatus, TrustStatus, WorkerStatus


@pytest.fixture
def test_config(tmp_path):
    """Create test configuration."""
    storage_root = tmp_path / "storage"
    storage_root.mkdir(parents=True, exist_ok=True)

    config = Config()
    config.storage.root = storage_root
    config.app.reporting_year = 2024
    config.app.adapter = 'ado-ace16'

    # Initialize outreach database
    outreach_db = storage_root / 'outreach.db'
    init_outreach_db(outreach_db)

    return config


@pytest.fixture
def client(test_config):
    """Create test client."""
    app = create_app(config=test_config)
    return TestClient(app)


@pytest.fixture
def device_repo(test_config):
    """Create device repository."""
    db_path = test_config.storage.root / 'outreach.db'
    return DeviceRepository(db_path)


@pytest.fixture
def worker_repo(test_config):
    """Create worker repository."""
    db_path = test_config.storage.root / 'outreach.db'
    return WorkerRepository(db_path)


@pytest.fixture
def hotspot_repo(test_config):
    """Create hotspot repository."""
    db_path = test_config.storage.root / 'outreach.db'
    return HotspotRepository(db_path)


@pytest.fixture
def encounter_repo(test_config):
    """Create encounter repository."""
    db_path = test_config.storage.root / 'outreach.db'
    return EncounterRepository(db_path)


@pytest.fixture
def operation_repo(test_config):
    """Create operation repository."""
    db_path = test_config.storage.root / 'outreach.db'
    return OperationRepository(db_path)


@pytest.fixture
def batch_repo(test_config):
    """Create batch repository."""
    db_path = test_config.storage.root / 'outreach.db'
    return BatchRepository(db_path)


@pytest.fixture
def enrolled_device(device_repo, worker_repo):
    """Create enrolled device with confirmed trust."""
    from app.repositories.outreach.base import BaseRepository

    device_id = "device-001"
    worker_id = "worker-001"
    credential = "test-credential-token-12345"
    verifier = hashlib.sha256(credential.encode('utf-8')).hexdigest()

    # Create provisional worker first
    worker_repo.create_worker({
        'worker_id': worker_id,
        'username': 'testworker',
        'display_name': 'Test Worker',
        'status': WorkerStatus.PROVISIONAL.value,
        'created_at': BaseRepository._utc_now(),
        'updated_at': BaseRepository._utc_now()
    })

    # Create device with confirmed trust
    device_repo.create_device({
        'device_id': device_id,
        'device_name': 'Test Device',
        'worker_id': worker_id,
        'credential_verifier': verifier,
        'status': DeviceStatus.ACTIVE.value,
        'paired_at': BaseRepository._utc_now(),
        'certificate_sha256': 'cert-hash-001',
        'certificate_generation': 1,
        'trust_status': TrustStatus.CONFIRMED.value
    })

    return {
        'device_id': device_id,
        'worker_id': worker_id,
        'credential': credential,
        'token': credential
    }


# ============================================================================
# Authentication Tests
# ============================================================================

def test_sync_batches_valid_auth(client, enrolled_device):
    """Test sync with valid device authentication."""
    batch = {
        "batch_id": "batch-001",
        "worker_id": enrolled_device['worker_id'],
        "operations": [
            {
                "operation_id": "op-001",
                "sequence": 1,
                "worker_id": enrolled_device['worker_id'],
                "entity_type": "worker",
                "entity_id": enrolled_device['worker_id'],
                "action": "create",
                "revision": 1,
                "payload": {
                    "username": "testworker",
                    "display_name": "Test Worker"
                }
            }
        ]
    }

    response = client.post(
        "/api/v1/sync/batches",
        json=batch,
        headers={"Authorization": f"Bearer {enrolled_device['token']}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data['ok'] is True
    assert data['batch_id'] == "batch-001"
    assert data['accepted_count'] == 1
    assert data['rejected_count'] == 0


def test_sync_batches_invalid_token(client):
    """Test sync with invalid bearer token."""
    batch = {
        "batch_id": "batch-001",
        "worker_id": "worker-001",
        "operations": [
            {
                "operation_id": "op-001",
                "sequence": 1,
                "worker_id": "worker-001",
                "entity_type": "worker",
                "entity_id": "worker-001",
                "action": "create",
                "revision": 1,
                "payload": {
                    "username": "testworker",
                    "display_name": "Test Worker"
                }
            }
        ]
    }

    response = client.post(
        "/api/v1/sync/batches",
        json=batch,
        headers={"Authorization": "Bearer invalid-token"}
    )

    assert response.status_code == 401
    assert "Invalid device credentials" in response.json()['detail']


def test_sync_batches_missing_auth(client):
    """Test sync without authentication."""
    batch = {
        "batch_id": "batch-001",
        "worker_id": "worker-001",
        "operations": [
            {
                "operation_id": "op-001",
                "sequence": 1,
                "worker_id": "worker-001",
                "entity_type": "worker",
                "entity_id": "worker-001",
                "action": "create",
                "revision": 1,
                "payload": {
                    "username": "testworker"
                }
            }
        ]
    }

    response = client.post("/api/v1/sync/batches", json=batch)

    assert response.status_code == 403  # FastAPI HTTPBearer returns 403 for missing auth


def test_sync_batches_revoked_device(client, device_repo, enrolled_device):
    """Test sync with revoked device."""
    # Revoke device
    device_repo.revoke_device(enrolled_device['device_id'])

    batch = {
        "batch_id": "batch-001",
        "worker_id": enrolled_device['worker_id'],
        "operations": [
            {
                "operation_id": "op-001",
                "sequence": 1,
                "worker_id": enrolled_device['worker_id'],
                "entity_type": "worker",
                "entity_id": enrolled_device['worker_id'],
                "action": "create",
                "revision": 1,
                "payload": {
                    "username": "testworker"
                }
            }
        ]
    }

    response = client.post(
        "/api/v1/sync/batches",
        json=batch,
        headers={"Authorization": f"Bearer {enrolled_device['token']}"}
    )

    assert response.status_code == 403
    assert "revoked" in response.json()['detail']


def test_sync_batches_trust_not_confirmed(client, device_repo, worker_repo):
    """Test sync with device trust not confirmed."""
    from app.repositories.outreach.base import BaseRepository

    device_id = "device-002"
    worker_id = "worker-002"
    credential = "test-credential-token-67890"
    verifier = hashlib.sha256(credential.encode('utf-8')).hexdigest()

    # Create worker
    worker_repo.create_worker({
        'worker_id': worker_id,
        'username': 'testworker2',
        'display_name': 'Test Worker 2',
        'status': WorkerStatus.PROVISIONAL.value,
        'created_at': BaseRepository._utc_now(),
        'updated_at': BaseRepository._utc_now()
    })

    # Create device with pending trust
    device_repo.create_device({
        'device_id': device_id,
        'device_name': 'Test Device 2',
        'worker_id': worker_id,
        'credential_verifier': verifier,
        'status': DeviceStatus.ACTIVE.value,
        'paired_at': BaseRepository._utc_now(),
        'certificate_sha256': 'cert-hash-002',
        'certificate_generation': 1,
        'trust_status': TrustStatus.PENDING_BOOTSTRAP.value  # Not confirmed!
    })

    batch = {
        "batch_id": "batch-001",
        "worker_id": worker_id,
        "operations": [
            {
                "operation_id": "op-001",
                "sequence": 1,
                "worker_id": worker_id,
                "entity_type": "worker",
                "entity_id": worker_id,
                "action": "create",
                "revision": 1,
                "payload": {
                    "username": "testworker2"
                }
            }
        ]
    }

    response = client.post(
        "/api/v1/sync/batches",
        json=batch,
        headers={"Authorization": f"Bearer {credential}"}
    )

    assert response.status_code == 403
    assert "trust not confirmed" in response.json()['detail'].lower()


# ============================================================================
# Request Validation Tests
# ============================================================================

def test_sync_batches_empty_batch(client, enrolled_device):
    """Test sync with empty operations list."""
    batch = {
        "batch_id": "batch-001",
        "worker_id": enrolled_device['worker_id'],
        "operations": []
    }

    response = client.post(
        "/api/v1/sync/batches",
        json=batch,
        headers={"Authorization": f"Bearer {enrolled_device['token']}"}
    )

    assert response.status_code == 422  # Pydantic validation error (min_items=1)


def test_sync_batches_too_many_operations(client, enrolled_device):
    """Test sync with over 100 operations."""
    batch = {
        "batch_id": "batch-001",
        "worker_id": enrolled_device['worker_id'],
        "operations": [
            {
                "operation_id": f"op-{i:03d}",
                "sequence": i,
                "worker_id": enrolled_device['worker_id'],
                "entity_type": "worker",
                "entity_id": enrolled_device['worker_id'],
                "action": "create",
                "revision": 1,
                "payload": {
                    "username": "testworker"
                }
            }
            for i in range(1, 102)  # 101 operations
        ]
    }

    response = client.post(
        "/api/v1/sync/batches",
        json=batch,
        headers={"Authorization": f"Bearer {enrolled_device['token']}"}
    )

    assert response.status_code == 422  # Pydantic validation error (max_items=100)


def test_sync_batches_worker_id_mismatch(client, enrolled_device):
    """Test sync with batch worker ID not matching device worker ID."""
    batch = {
        "batch_id": "batch-001",
        "worker_id": "different-worker-id",  # Mismatch!
        "operations": [
            {
                "operation_id": "op-001",
                "sequence": 1,
                "worker_id": "different-worker-id",
                "entity_type": "worker",
                "entity_id": "different-worker-id",
                "action": "create",
                "revision": 1,
                "payload": {
                    "username": "testworker"
                }
            }
        ]
    }

    response = client.post(
        "/api/v1/sync/batches",
        json=batch,
        headers={"Authorization": f"Bearer {enrolled_device['token']}"}
    )

    assert response.status_code == 403
    assert "Worker ID mismatch" in response.json()['detail']


def test_sync_batches_missing_required_fields(client, enrolled_device):
    """Test sync with missing required operation fields."""
    batch = {
        "batch_id": "batch-001",
        "worker_id": enrolled_device['worker_id'],
        "operations": [
            {
                "operation_id": "op-001",
                "sequence": 1,
                # Missing worker_id, entity_type, etc.
                "action": "create",
                "revision": 1,
                "payload": {}
            }
        ]
    }

    response = client.post(
        "/api/v1/sync/batches",
        json=batch,
        headers={"Authorization": f"Bearer {enrolled_device['token']}"}
    )

    assert response.status_code == 422  # Pydantic validation error


def test_sync_batches_invalid_enum_values(client, enrolled_device):
    """Test sync with invalid enum values."""
    batch = {
        "batch_id": "batch-001",
        "worker_id": enrolled_device['worker_id'],
        "operations": [
            {
                "operation_id": "op-001",
                "sequence": 1,
                "worker_id": enrolled_device['worker_id'],
                "entity_type": "invalid_type",  # Invalid!
                "entity_id": enrolled_device['worker_id'],
                "action": "create",
                "revision": 1,
                "payload": {
                    "username": "testworker"
                }
            }
        ]
    }

    response = client.post(
        "/api/v1/sync/batches",
        json=batch,
        headers={"Authorization": f"Bearer {enrolled_device['token']}"}
    )

    # This will be caught by service layer validation, returning 200 with rejected operation
    assert response.status_code == 200
    data = response.json()
    assert data['rejected_count'] == 1
    assert data['operations'][0]['status'] == 'rejected'


# To be continued in next chunk...
