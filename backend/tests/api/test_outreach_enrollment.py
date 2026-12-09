"""Tests for Outreach enrollment and pairing API - Phase 8 WP-08B."""

import pytest
from fastapi.testclient import TestClient
from pathlib import Path
import tempfile
import shutil

from app.main_v2 import create_app
from app.core.config import Config, AppConfig, StorageConfig, SourceConfig
from app.repositories.outreach import init_outreach_db, set_outreach_db_path_override


@pytest.fixture
def test_config():
    """Create test configuration with temporary storage."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config(
            app=AppConfig(reporting_year=2026, adapter='ado-ace16'),
            storage=StorageConfig(root=Path(tmpdir)),
            source=SourceConfig()
        )

        # Initialize outreach database
        outreach_db = Path(tmpdir) / 'outreach.db'
        init_outreach_db(outreach_db)

        # Set override so repositories use the test database
        set_outreach_db_path_override(outreach_db)

        yield config

        # Clear override after test
        set_outreach_db_path_override(None)


@pytest.fixture
def client(test_config):
    """Create test client with authenticated admin user."""
    app = create_app(config=test_config)
    client = TestClient(app)

    # Create admin user and login
    response = client.post('/api/first-admin', json={
        'username': 'admin',
        'password': 'testpass123'
    })
    assert response.status_code == 200

    # Login
    response = client.post('/api/login', json={
        'username': 'admin',
        'password': 'testpass123'
    })
    assert response.status_code == 200

    return client


class TestPairingCodeEndpoints:
    """Test pairing code creation and management."""

    def test_create_pairing_code(self, client):
        """Test creating QR pairing code."""
        response = client.post('/api/outreach/pairing-codes', json={
            'office_id': 'office-001'
        })

        assert response.status_code == 200
        data = response.json()

        assert 'code_id' in data
        assert 'pairing_code' in data
        assert 'qr_data' in data
        assert 'expires_at' in data
        assert data['office_id'] == 'office-001'

    def test_get_pairing_code_status(self, client):
        """Test getting pairing code status."""
        # Create code first
        create_response = client.post('/api/outreach/pairing-codes', json={
            'office_id': 'office-001'
        })
        code_id = create_response.json()['code_id']

        # Get status
        response = client.get(f'/api/outreach/pairing-codes/{code_id}')

        assert response.status_code == 200
        data = response.json()

        assert data['code_id'] == code_id
        assert data['status'] == 'unused'
        assert 'expires_at' in data

    def test_cancel_pairing_code(self, client):
        """Test cancelling unused pairing code."""
        # Create code first
        create_response = client.post('/api/outreach/pairing-codes', json={
            'office_id': 'office-001'
        })
        code_id = create_response.json()['code_id']

        # Cancel code
        response = client.post(f'/api/outreach/pairing-codes/{code_id}/cancel')

        assert response.status_code == 200
        data = response.json()
        assert data['success'] is True

    def test_pairing_code_requires_auth(self, test_config):
        """Test that pairing code endpoints require authentication."""
        app = create_app(config=test_config)
        unauth_client = TestClient(app)

        response = unauth_client.post('/api/outreach/pairing-codes', json={
            'office_id': 'office-001'
        })

        assert response.status_code == 401


class TestDeviceEnrollment:
    """Test device enrollment endpoint."""

    def test_enroll_device_success(self, client):
        """Test successful device enrollment via pairing code."""
        # Create pairing code
        create_response = client.post('/api/outreach/pairing-codes', json={
            'office_id': 'office-001'
        })
        pairing_code = create_response.json()['pairing_code']

        # Enroll device (no auth required - pairing code is auth)
        app = client.app
        enroll_client = TestClient(app)

        response = enroll_client.post('/api/outreach/devices/enroll', json={
            'pairing_code': pairing_code,
            'device_id': 'device-001',
            'device_name': 'Test Phone',
            'worker_id': 'worker-001',
            'worker_username': 'testworker'
        })

        assert response.status_code == 200
        data = response.json()

        assert data['success'] is True
        assert data['device_id'] == 'device-001'
        assert data['worker_id'] == 'worker-001'
        assert 'credential' in data
        assert data['credential'] is not None

    def test_enroll_device_invalid_code(self, client):
        """Test enrollment with invalid pairing code."""
        app = client.app
        enroll_client = TestClient(app)

        response = enroll_client.post('/api/outreach/devices/enroll', json={
            'pairing_code': 'invalid-code-12345',
            'device_id': 'device-001',
            'device_name': 'Test Phone',
            'worker_id': 'worker-001',
            'worker_username': 'testworker'
        })

        assert response.status_code == 200
        data = response.json()

        assert data['success'] is False
        assert data['error'] == 'code_not_found'


class TestDeviceList:
    """Test device listing endpoint."""

    def test_list_devices_empty(self, client):
        """Test listing devices when none enrolled."""
        response = client.get('/api/outreach/devices')

        assert response.status_code == 200
        data = response.json()

        assert data['devices'] == []
        assert data['total'] == 0

    def test_list_devices_with_devices(self, client):
        """Test listing devices after enrollment."""
        # Create and enroll device
        create_response = client.post('/api/outreach/pairing-codes', json={
            'office_id': 'office-001'
        })
        pairing_code = create_response.json()['pairing_code']

        app = client.app
        enroll_client = TestClient(app)
        enroll_client.post('/api/outreach/devices/enroll', json={
            'pairing_code': pairing_code,
            'device_id': 'device-001',
            'device_name': 'Test Phone',
            'worker_id': 'worker-001',
            'worker_username': 'testworker'
        })

        # List devices
        response = client.get('/api/outreach/devices')

        assert response.status_code == 200
        data = response.json()

        assert data['total'] == 1
        assert len(data['devices']) == 1
        assert data['devices'][0]['device_id'] == 'device-001'
        assert data['devices'][0]['status'] == 'active'
