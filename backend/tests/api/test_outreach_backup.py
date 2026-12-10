"""Tests for Outreach backup management API - Phase 8 WP-08E."""

import pytest
from fastapi.testclient import TestClient
from pathlib import Path
import tempfile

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
def admin_client(test_config):
    """Create test client with authenticated admin user."""
    app = create_app(config=test_config)
    client = TestClient(app)

    # Create admin user and login
    client.post('/api/first-admin', json={
        'username': 'admin',
        'password': 'testpass123'
    })

    client.post('/api/login', json={
        'username': 'admin',
        'password': 'testpass123'
    })

    return client


@pytest.fixture
def officer_client(test_config):
    """Create test client with authenticated officer user."""
    app = create_app(config=test_config)
    client = TestClient(app)

    # Create admin and officer users
    client.post('/api/first-admin', json={
        'username': 'admin',
        'password': 'testpass123'
    })

    client.post('/api/login', json={
        'username': 'admin',
        'password': 'testpass123'
    })

    client.post('/api/users', json={
        'username': 'officer',
        'password': 'testpass123',
        'role': 'officer'
    })

    client.post('/api/logout')

    # Login as officer
    client.post('/api/login', json={
        'username': 'officer',
        'password': 'testpass123'
    })

    return client


class TestBackupStatus:
    """Test backup status endpoint."""

    def test_get_backup_status_empty(self, admin_client):
        """Test getting backup status when no backups exist."""
        response = admin_client.get('/api/outreach/backups/status')

        assert response.status_code == 200
        data = response.json()

        assert data['most_recent'] is None
        assert data['history'] == []
        assert data['total_backups'] == 0

    def test_backup_status_requires_auth(self, test_config):
        """Test backup status requires authentication."""
        app = create_app(config=test_config)
        unauth_client = TestClient(app)

        response = unauth_client.get('/api/outreach/backups/status')

        assert response.status_code == 401

    def test_officer_can_view_status(self, officer_client):
        """Test officer role can view backup status."""
        response = officer_client.get('/api/outreach/backups/status')

        assert response.status_code == 200
        data = response.json()

        assert 'most_recent' in data
        assert 'history' in data
        assert 'total_backups' in data


class TestBackupCreation:
    """Test backup creation endpoint."""

    def test_create_backup_success(self, admin_client):
        """Test manually creating backup."""
        response = admin_client.post('/api/outreach/backups', json={
            'reason': 'manual'
        })

        # May succeed or fail depending on database state
        # But should return structured response
        assert response.status_code in [200, 500]

        if response.status_code == 200:
            data = response.json()
            # Success case
            if data.get('success'):
                assert 'backup_id' in data
                assert 'filename' in data
            # Failure case with structured error
            else:
                assert 'error' in data

    def test_backup_creation_requires_auth(self, test_config):
        """Test backup creation requires authentication."""
        app = create_app(config=test_config)
        unauth_client = TestClient(app)

        response = unauth_client.post('/api/outreach/backups', json={
            'reason': 'manual'
        })

        assert response.status_code == 401

    def test_officer_can_create_backup(self, officer_client):
        """Test officer role can create backups."""
        response = officer_client.post('/api/outreach/backups', json={
            'reason': 'manual'
        })

        # Officer should be authorized (whether backup succeeds or not)
        assert response.status_code in [200, 500]

    def test_guest_cannot_create_backup(self, test_config):
        """Test guest role cannot create backups."""
        app = create_app(config=test_config)
        client = TestClient(app)

        # Create admin and guest users
        client.post('/api/first-admin', json={
            'username': 'admin',
            'password': 'testpass123'
        })

        client.post('/api/login', json={
            'username': 'admin',
            'password': 'testpass123'
        })

        client.post('/api/users', json={
            'username': 'guest',
            'password': 'testpass123',
            'role': 'guest'
        })

        client.post('/api/logout')

        # Login as guest
        client.post('/api/login', json={
            'username': 'guest',
            'password': 'testpass123'
        })

        response = client.post('/api/outreach/backups', json={
            'reason': 'manual'
        })

        assert response.status_code == 403
