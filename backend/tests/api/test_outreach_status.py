"""Tests for Outreach status and audit API endpoints.

Covers GET /api/outreach/status and /api/outreach/audit
Tests authentication, authorization, operational metrics, and audit log access.
"""
import pytest
import sqlite3
import json
from pathlib import Path
from datetime import datetime
from fastapi.testclient import TestClient

from app.main_v2 import create_app
from app.core.config import Config
from app.repositories.outreach.storage import init_outreach_db
from app.repositories.outreach.constants import TableName, DeviceStatus, WorkerStatus


@pytest.fixture
def temp_storage(tmp_path):
    """Create temporary storage directory with Outreach database."""
    storage_root = tmp_path / 'storage'
    storage_root.mkdir()

    outreach_db = storage_root / 'outreach.db'
    init_outreach_db(outreach_db)

    return storage_root


@pytest.fixture
def test_config(temp_storage):
    """Create test configuration."""
    config = Config()
    config.storage.root = temp_storage
    return config


@pytest.fixture
def populated_status_db(temp_storage):
    """Create Outreach database with status test data."""
    db_path = temp_storage / 'outreach.db'

    conn = sqlite3.connect(str(db_path))
    try:
        # Insert test devices
        conn.execute(f"""
            INSERT INTO {TableName.DEVICES} (device_id, worker_id, status, created_at, updated_at, deleted_at)
            VALUES
                ('dev-001', 'worker-001', ?, datetime('now'), datetime('now'), NULL),
                ('dev-002', 'worker-002', ?, datetime('now'), datetime('now'), NULL),
                ('dev-003', 'worker-003', ?, datetime('now'), datetime('now'), NULL),
                ('dev-004', 'worker-004', ?, datetime('now'), datetime('now'), NULL)
        """, (DeviceStatus.ACTIVE.value, DeviceStatus.ACTIVE.value,
              DeviceStatus.PENDING_BOOTSTRAP.value, DeviceStatus.REVOKED.value))

        # Insert test workers
        conn.execute(f"""
            INSERT INTO {TableName.WORKERS} (worker_id, username, display_name, status, current_revision, created_at, updated_at, deleted_at)
            VALUES
                ('worker-001', 'worker01', 'Worker One', ?, 1, datetime('now'), datetime('now'), NULL),
                ('worker-002', 'worker02', 'Worker Two', ?, 1, datetime('now'), datetime('now'), NULL),
                ('worker-003', 'worker03', 'Worker Three', ?, 1, datetime('now'), datetime('now'), NULL)
        """, (WorkerStatus.CONFIRMED.value, WorkerStatus.CONFIRMED.value, WorkerStatus.PROVISIONAL.value))

        # Insert test hotspots
        conn.execute(f"""
            INSERT INTO {TableName.HOTSPOTS} (hotspot_id, worker_id, name, township, current_revision, created_at, updated_at, deleted_at)
            VALUES
                ('hotspot-001', 'worker-001', 'Hotspot A', 'TSP001', 1, datetime('now'), datetime('now'), NULL)
        """)

        # Insert test encounters
        conn.execute(f"""
            INSERT INTO {TableName.ENCOUNTERS} (
                encounter_id, worker_id, hotspot_id, visit_date,
                client_kind, user_type, gender, current_revision,
                created_at, updated_at, deleted_at
            )
            VALUES
                ('enc-001', 'worker-001', 'hotspot-001', '2026-01-15', 'PWID', 'New', 'Male', 1, datetime('now'), datetime('now'), NULL),
                ('enc-002', 'worker-001', 'hotspot-001', '2026-01-16', 'PWID', 'Old', 'Female', 1, datetime('now'), datetime('now'), NULL)
        """)

        # Insert current month encounter (use actual current date)
        now = datetime.utcnow()
        current_month_date = f"{now.year}-{now.month:02d}-15"
        conn.execute(f"""
            INSERT INTO {TableName.ENCOUNTERS} (
                encounter_id, worker_id, hotspot_id, visit_date,
                client_kind, user_type, gender, current_revision,
                created_at, updated_at, deleted_at
            )
            VALUES
                ('enc-current', 'worker-001', 'hotspot-001', ?, 'PWID', 'New', 'Male', 1, datetime('now'), datetime('now'), NULL)
        """, (current_month_date,))

        # Insert test operations
        for i in range(10):
            conn.execute(f"""
                INSERT INTO {TableName.OPERATIONS} (
                    operation_id, batch_id, worker_id, entity_type, entity_id,
                    action, revision, payload_json, occurred_at, received_at
                )
                VALUES (?, 'batch-001', 'worker-001', 'encounter', ?, 'create', 1, '{{}}', datetime('now'), datetime('now'))
            """, (f'op-{i:03d}', f'enc-{i:03d}'))

        # Insert test batches
        conn.execute(f"""
            INSERT INTO {TableName.BATCHES} (
                batch_id, device_id, worker_id, operation_count,
                status, received_at, processed_at
            )
            VALUES
                ('batch-001', 'dev-001', 'worker-001', 10, 'processed', datetime('now'), datetime('now')),
                ('batch-002', 'dev-002', 'worker-002', 5, 'processed', datetime('now'), datetime('now'))
        """)

        # Insert test audit events
        audit_events = [
            ('device_enrolled', 'admin', 'dev-001', 'worker-001', '{"worker_username": "worker01"}'),
            ('device_revoked', 'admin', 'dev-004', 'worker-004', '{"reason": "security"}'),
            ('worker_confirmed', 'system', None, 'worker-001', '{"status": "confirmed"}'),
            ('batch_processed', 'system', 'dev-001', None, '{"batch_id": "batch-001", "count": 10}'),
        ]

        for event_type, actor, device_id, worker_id, details_json in audit_events:
            conn.execute(f"""
                INSERT INTO {TableName.AUDIT_EVENTS} (
                    event_type, actor, device_id, worker_id, occurred_at, details_json
                )
                VALUES (?, ?, ?, ?, datetime('now'), ?)
            """, (event_type, actor, device_id, worker_id, details_json))

        conn.commit()
    finally:
        conn.close()

    return db_path


@pytest.fixture
def client(test_config, populated_status_db):
    """Create test client with admin authentication."""
    app = create_app(config=test_config)
    client = TestClient(app)

    # Create test user (admin)
    with app.state.accounts.connect() as db:
        db.execute(
            'INSERT OR REPLACE INTO users (username, hash, role, active) VALUES (?, ?, ?, ?)',
            ('testadmin', b'fake_hash', 'admin', 1)
        )
        db.commit()

    # Create session
    app.state.sessions['test_session'] = {
        'user': {'username': 'testadmin', 'role': 'admin'},
        'expires': 999999999999,
        'scheme': 'http',
        'last_renewed': 0
    }

    client.cookies.set('lan_session', 'test_session')

    return client


@pytest.fixture
def officer_client(test_config, populated_status_db):
    """Create test client with officer role."""
    app = create_app(config=test_config)
    client = TestClient(app)

    with app.state.accounts.connect() as db:
        db.execute(
            'INSERT OR REPLACE INTO users (username, hash, role, active) VALUES (?, ?, ?, ?)',
            ('testofficer', b'fake_hash', 'officer', 1)
        )
        db.commit()

    app.state.sessions['officer_session'] = {
        'user': {'username': 'testofficer', 'role': 'officer'},
        'expires': 999999999999,
        'scheme': 'http',
        'last_renewed': 0
    }

    client.cookies.set('lan_session', 'officer_session')

    return client


@pytest.fixture
def assistant_client(test_config, populated_status_db):
    """Create test client with assistant role."""
    app = create_app(config=test_config)
    client = TestClient(app)

    with app.state.accounts.connect() as db:
        db.execute(
            'INSERT OR REPLACE INTO users (username, hash, role, active) VALUES (?, ?, ?, ?)',
            ('testassistant', b'fake_hash', 'assistant', 1)
        )
        db.commit()

    app.state.sessions['assistant_session'] = {
        'user': {'username': 'testassistant', 'role': 'assistant'},
        'expires': 999999999999,
        'scheme': 'http',
        'last_renewed': 0
    }

    client.cookies.set('lan_session', 'assistant_session')

    return client


# ============================================================================
# GET /api/outreach/status Tests
# ============================================================================

def test_status_requires_authentication(test_config, populated_status_db):
    """Test that status endpoint requires authentication."""
    app = create_app(config=test_config)
    client = TestClient(app)

    response = client.get('/api/outreach/status')
    assert response.status_code == 401


def test_status_allows_admin(client):
    """Test that status endpoint allows admin role."""
    response = client.get('/api/outreach/status')
    assert response.status_code == 200


def test_status_allows_officer(officer_client):
    """Test that status endpoint allows officer role."""
    response = officer_client.get('/api/outreach/status')
    assert response.status_code == 200


def test_status_allows_assistant(assistant_client):
    """Test that status endpoint allows assistant role."""
    response = assistant_client.get('/api/outreach/status')
    assert response.status_code == 200


def test_status_returns_storage_info(client):
    """Test that status endpoint returns storage information."""
    response = client.get('/api/outreach/status')
    assert response.status_code == 200

    data = response.json()
    assert 'storage' in data

    storage = data['storage']
    assert 'initialized' in storage
    assert storage['initialized'] is True
    assert 'schema_version' in storage
    assert 'database_size_mb' in storage
    assert 'wal_enabled' in storage


def test_status_returns_device_stats(client):
    """Test that status endpoint returns device statistics."""
    response = client.get('/api/outreach/status')
    assert response.status_code == 200

    data = response.json()
    assert 'devices' in data

    devices = data['devices']
    assert devices['total'] == 4
    assert devices['active'] == 2
    assert devices['pending_bootstrap'] == 1
    assert devices['revoked'] == 1


def test_status_returns_sync_stats(client):
    """Test that status endpoint returns sync statistics."""
    response = client.get('/api/outreach/status')
    assert response.status_code == 200

    data = response.json()
    assert 'sync' in data

    sync = data['sync']
    assert sync['total_operations'] == 10
    assert sync['total_batches'] == 2
    assert 'last_sync_at' in sync


def test_status_returns_worker_stats(client):
    """Test that status endpoint returns worker statistics."""
    response = client.get('/api/outreach/status')
    assert response.status_code == 200

    data = response.json()
    assert 'workers' in data

    workers = data['workers']
    assert workers['total'] == 3
    assert workers['confirmed'] == 2
    assert workers['provisional'] == 1


def test_status_returns_encounter_stats(client):
    """Test that status endpoint returns encounter statistics."""
    response = client.get('/api/outreach/status')
    assert response.status_code == 200

    data = response.json()
    assert 'encounters' in data

    encounters = data['encounters']
    assert encounters['total'] == 3  # 2 old + 1 current month
    assert encounters['current_month'] == 1  # Only current month encounter


def test_status_privacy_enforcement(client):
    """Test that status endpoint excludes sensitive data."""
    response = client.get('/api/outreach/status')
    assert response.status_code == 200

    data = response.json()
    response_str = json.dumps(data)

    # Privacy: These should NOT be present
    assert 'credential' not in response_str.lower()
    assert 'password' not in response_str.lower()
    assert 'secret' not in response_str.lower()
    assert 'qr_code' not in response_str.lower()
    assert 'jws' not in response_str.lower()


# ============================================================================
# GET /api/outreach/audit Tests
# ============================================================================

def test_audit_requires_authentication(test_config, populated_status_db):
    """Test that audit endpoint requires authentication."""
    app = create_app(config=test_config)
    client = TestClient(app)

    response = client.get('/api/outreach/audit')
    assert response.status_code == 401


def test_audit_requires_admin_or_officer(assistant_client):
    """Test that audit endpoint denies assistant role."""
    response = assistant_client.get('/api/outreach/audit')
    assert response.status_code == 403


def test_audit_allows_admin(client):
    """Test that audit endpoint allows admin role."""
    response = client.get('/api/outreach/audit')
    assert response.status_code == 200


def test_audit_allows_officer(officer_client):
    """Test that audit endpoint allows officer role."""
    response = officer_client.get('/api/outreach/audit')
    assert response.status_code == 200


def test_audit_returns_events(client):
    """Test that audit endpoint returns audit events."""
    response = client.get('/api/outreach/audit')
    assert response.status_code == 200

    data = response.json()
    assert 'events' in data
    assert 'total' in data
    assert len(data['events']) == 4


def test_audit_event_structure(client):
    """Test that audit events have correct structure."""
    response = client.get('/api/outreach/audit')
    assert response.status_code == 200

    data = response.json()
    event = data['events'][0]

    # Required fields
    assert 'id' in event
    assert 'event_type' in event
    assert 'actor' in event
    assert 'occurred_at' in event
    assert 'details' in event


def test_audit_filter_by_event_type(client):
    """Test filtering audit events by event_type."""
    response = client.get('/api/outreach/audit?event_type=device_enrolled')
    assert response.status_code == 200

    data = response.json()
    assert len(data['events']) == 1
    assert data['events'][0]['event_type'] == 'device_enrolled'


def test_audit_filter_by_actor(client):
    """Test filtering audit events by actor."""
    response = client.get('/api/outreach/audit?actor=admin')
    assert response.status_code == 200

    data = response.json()
    # Should return 2 events (device_enrolled and device_revoked)
    assert len(data['events']) == 2
    for event in data['events']:
        assert event['actor'] == 'admin'


def test_audit_limit_parameter(client):
    """Test that limit parameter controls result count."""
    response = client.get('/api/outreach/audit?limit=2')
    assert response.status_code == 200

    data = response.json()
    assert len(data['events']) == 2
    assert data['total'] == 4  # Total count unchanged


def test_audit_max_limit_enforced(client):
    """Test that limit is capped at 1000."""
    response = client.get('/api/outreach/audit?limit=5000')
    assert response.status_code == 422  # Validation error


def test_audit_sorted_by_occurred_at(client):
    """Test that events are sorted by occurred_at descending."""
    response = client.get('/api/outreach/audit')
    assert response.status_code == 200

    data = response.json()
    events = data['events']

    # Check that timestamps are in descending order
    # (Most recent first)
    for i in range(len(events) - 1):
        assert events[i]['occurred_at'] >= events[i + 1]['occurred_at']


def test_audit_privacy_enforcement(client):
    """Test that audit details exclude sensitive data."""
    response = client.get('/api/outreach/audit')
    assert response.status_code == 200

    data = response.json()
    response_str = json.dumps(data)

    # Privacy: Credentials and secrets should NOT be present
    assert 'credential' not in response_str.lower()
    assert 'password' not in response_str.lower()
    assert 'secret' not in response_str.lower()
