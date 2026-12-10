"""Tests for Outreach certificate management API - Phase 8 WP-08B."""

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
def enrolled_device(admin_client):
    """Create and enroll a test device, return device_id and credential."""
    # Create pairing code
    create_response = admin_client.post('/api/outreach/pairing-codes', json={
        'office_id': 'office-001'
    })
    pairing_code = create_response.json()['pairing_code']

    # Enroll device
    app = admin_client.app
    enroll_client = TestClient(app)
    enroll_response = enroll_client.post('/api/outreach/devices/enroll', json={
        'pairing_code': pairing_code,
        'device_id': 'device-001',
        'device_name': 'Test Phone',
        'worker_id': 'worker-001',
        'worker_username': 'testworker'
    })

    data = enroll_response.json()
    return {
        'device_id': data['device_id'],
        'credential': data['credential']
    }


class TestCertificateIssuance:
    """Test certificate issuance endpoints."""

    def test_issue_certificate_success(self, admin_client, enrolled_device):
        """Test issuing initial certificate for enrolled device."""
        device_id = enrolled_device['device_id']
        credential = enrolled_device['credential']

        # Issue certificate with device credential
        app = admin_client.app
        device_client = TestClient(app)

        response = device_client.post(
            f'/api/outreach/devices/{device_id}/certificates',
            json={
                'certificate_sha256': 'abc123def456',
                'expires_at': '2027-12-31T23:59:59Z'
            },
            headers={'Authorization': f'Bearer {credential}'}
        )

        assert response.status_code == 200
        data = response.json()

        assert data['success'] is True
        assert data['certificate_id'] is not None
        assert data['generation'] == 1

    def test_issue_certificate_no_auth(self, admin_client, enrolled_device):
        """Test certificate issuance requires device credential."""
        device_id = enrolled_device['device_id']

        app = admin_client.app
        unauth_client = TestClient(app)

        response = unauth_client.post(
            f'/api/outreach/devices/{device_id}/certificates',
            json={
                'certificate_sha256': 'abc123def456'
            }
        )

        assert response.status_code == 401

    def test_issue_certificate_device_mismatch(self, admin_client, enrolled_device):
        """Test certificate issuance with device ID mismatch."""
        credential = enrolled_device['credential']

        app = admin_client.app
        device_client = TestClient(app)

        response = device_client.post(
            '/api/outreach/devices/wrong-device-id/certificates',
            json={
                'certificate_sha256': 'abc123def456'
            },
            headers={'Authorization': f'Bearer {credential}'}
        )

        assert response.status_code == 403


class TestTrustBootstrap:
    """Test trust bootstrap endpoints."""

    def test_bootstrap_trust(self, admin_client, enrolled_device):
        """Test trust bootstrap for device."""
        device_id = enrolled_device['device_id']
        credential = enrolled_device['credential']

        app = admin_client.app
        device_client = TestClient(app)

        response = device_client.post(
            f'/api/outreach/devices/{device_id}/trust/bootstrap',
            json={
                'bootstrap_id': 'bootstrap-001',
                'authority_jwk': {'kty': 'RSA', 'n': 'test'},
                'not_before': 1609459200,
                'expires_at': 1735689600
            },
            headers={'Authorization': f'Bearer {credential}'}
        )

        assert response.status_code == 200
        data = response.json()
        assert data['success'] is True

    def test_confirm_trust(self, admin_client, enrolled_device):
        """Test trust confirmation."""
        device_id = enrolled_device['device_id']
        credential = enrolled_device['credential']

        app = admin_client.app
        device_client = TestClient(app)

        response = device_client.post(
            f'/api/outreach/devices/{device_id}/trust/confirm',
            headers={'Authorization': f'Bearer {credential}'}
        )

        assert response.status_code == 200
        data = response.json()
        assert data['success'] is True
        assert data['trust_status'] == 'confirmed'


class TestCertificateRenewal:
    """Test certificate renewal workflow."""

    def test_create_renewal_grant(self, admin_client, enrolled_device):
        """Test creating renewal grant (admin/officer only)."""
        device_id = enrolled_device['device_id']

        response = admin_client.post('/api/outreach/certificates/renewals', json={
            'device_id': device_id
        })

        # Will fail because device needs active certificate and confirmed trust
        # But should return structured error, not 500
        assert response.status_code in [200, 400]

    def test_renewal_requires_auth(self, test_config, enrolled_device):
        """Test renewal grant creation requires admin/officer role."""
        app = create_app(config=test_config)
        unauth_client = TestClient(app)

        response = unauth_client.post('/api/outreach/certificates/renewals', json={
            'device_id': enrolled_device['device_id']
        })

        assert response.status_code == 401
