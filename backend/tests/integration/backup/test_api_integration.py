"""Integration tests for backup API endpoints.

Tests complete API → Service → DPAPI workflows including authentication,
authorization, error handling, and response validation.

Phase E1: WP-09A Integration Testing
"""

import pytest
from fastapi.testclient import TestClient
from fastapi import status
from unittest.mock import Mock, patch
import tempfile
from pathlib import Path
import shutil

from app.main_v2 import app
from app.services.backup.password_setup import PasswordSetupService
from app.services.backup.dpapi_bridge import DPAPINotAvailableError


class TestBackupSetupAPI:
    """Integration tests for backup setup API endpoints."""

    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)

    @pytest.fixture
    def temp_credential_dir(self):
        """Create temporary directory for credentials."""
        temp_dir = tempfile.mkdtemp(prefix="backup_api_test_")
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.fixture
    def mock_dpapi(self):
        """Mock DPAPI operations for testing."""
        with patch('app.services.backup.password_setup.check_dpapi_available') as check, \
             patch('app.services.backup.password_setup.protect_password') as protect, \
             patch('app.services.backup.password_setup.unprotect_password') as unprotect:

            check.return_value = (True, "DPAPI available")
            protect.side_effect = lambda pwd: f"PROTECTED:{pwd}".encode('utf-8')
            unprotect.side_effect = lambda blob: blob.decode('utf-8').replace("PROTECTED:", "")

            yield {'check': check, 'protect': protect, 'unprotect': unprotect}

    @pytest.fixture
    def mock_service(self, temp_credential_dir, mock_dpapi):
        """Mock password setup service."""
        with patch('app.api.backup_setup.get_password_service') as get_service:
            credential_path = temp_credential_dir / "test-credential.bin"
            service = PasswordSetupService(credential_path=credential_path)
            get_service.return_value = service
            yield service

    @pytest.fixture
    def admin_token(self, client):
        """Get admin authentication token."""
        # This assumes auth system is set up; may need adjustment
        # For now, mock the auth dependency
        with patch('app.api.backup_setup.require_admin') as require_admin:
            require_admin.return_value = {'username': 'admin', 'role': 'admin'}
            yield "mock-admin-token"

    def test_setup_password_success(self, client, mock_service, admin_token):
        """Test successful password setup via API."""
        response = client.post(
            "/api/backup/setup/password",
            json={"password": "ValidPassword123"}
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True
        assert "successfully" in data["message"].lower()

    def test_setup_password_too_short(self, client, mock_service, admin_token):
        """Test password setup with too-short password."""
        response = client.post(
            "/api/backup/setup/password",
            json={"password": "short"}
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "12 characters" in response.json()["detail"]

    def test_setup_password_missing_field(self, client, admin_token):
        """Test password setup with missing password field."""
        response = client.post(
            "/api/backup/setup/password",
            json={}
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_setup_password_dpapi_unavailable(self, client, mock_service, admin_token):
        """Test password setup when DPAPI is unavailable."""
        with patch('app.services.backup.password_setup.check_dpapi_available',
                  return_value=(False, "Windows only")):

            response = client.post(
                "/api/backup/setup/password",
                json={"password": "ValidPassword123"}
            )

            assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
            assert "DPAPI" in response.json()["detail"]

    def test_setup_password_requires_admin(self, client, mock_service):
        """Test that password setup requires admin role."""
        # Mock non-admin user
        with patch('app.api.backup_setup.require_admin',
                  side_effect=Exception("Admin required")):

            response = client.post(
                "/api/backup/setup/password",
                json={"password": "ValidPassword123"}
            )

            # Should get auth error (exact code depends on auth implementation)
            assert response.status_code in [
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN,
                status.HTTP_500_INTERNAL_SERVER_ERROR
            ]

    def test_get_setup_status_configured(self, client, mock_service, admin_token):
        """Test getting setup status when password is configured."""
        # Setup password first
        mock_service.setup_backup_password("ValidPassword123")

        response = client.get("/api/backup/setup/status")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["is_configured"] is True
        assert data["dpapi_available"] is True
        assert data["validation_passed"] is True

    def test_get_setup_status_not_configured(self, client, mock_service, admin_token):
        """Test getting setup status when password is not configured."""
        response = client.get("/api/backup/setup/status")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["is_configured"] is False

    def test_validate_setup_success(self, client, mock_service, admin_token):
        """Test setup validation via API."""
        # Setup password first
        mock_service.setup_backup_password("ValidPassword123")

        response = client.get("/api/backup/setup/validate")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["is_valid"] is True
        assert "details" in data

    def test_validate_setup_not_configured(self, client, mock_service, admin_token):
        """Test validation when not configured."""
        response = client.get("/api/backup/setup/validate")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["is_valid"] is False

    def test_remove_password_success(self, client, mock_service, admin_token):
        """Test password removal via API."""
        # Setup password first
        mock_service.setup_backup_password("ValidPassword123")

        response = client.delete("/api/backup/setup/password")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True

    def test_remove_password_not_configured(self, client, mock_service, admin_token):
        """Test removing password when not configured."""
        response = client.delete("/api/backup/setup/password")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is False
        assert "No credential" in data["message"]

    def test_password_update_workflow(self, client, mock_service, admin_token):
        """Test complete password update workflow via API."""
        # Initial setup
        response1 = client.post(
            "/api/backup/setup/password",
            json={"password": "FirstPassword123"}
        )
        assert response1.status_code == status.HTTP_200_OK

        # Verify configured
        status_response = client.get("/api/backup/setup/status")
        assert status_response.json()["is_configured"] is True

        # Update password
        response2 = client.post(
            "/api/backup/setup/password",
            json={"password": "SecondPassword456"}
        )
        assert response2.status_code == status.HTTP_200_OK

        # Still configured
        status_response = client.get("/api/backup/setup/status")
        assert status_response.json()["is_configured"] is True

    def test_password_never_in_response(self, client, mock_service, admin_token):
        """Test that password never appears in API responses."""
        password = "SecretPassword123"

        # Setup
        response = client.post(
            "/api/backup/setup/password",
            json={"password": password}
        )

        # Verify password not in response
        response_text = response.text
        assert password not in response_text

        # Check status
        status_response = client.get("/api/backup/setup/status")
        assert password not in status_response.text

        # Validate
        validate_response = client.get("/api/backup/setup/validate")
        assert password not in validate_response.text

    def test_concurrent_api_requests(self, client, mock_service, admin_token):
        """Test handling of concurrent API requests."""
        import threading

        results = []

        def setup_password(pwd):
            response = client.post(
                "/api/backup/setup/password",
                json={"password": pwd}
            )
            results.append(response.status_code)

        # Create multiple threads
        threads = [
            threading.Thread(target=setup_password, args=(f"Password{i}123",))
            for i in range(5)
        ]

        # Start all threads
        for t in threads:
            t.start()

        # Wait for completion
        for t in threads:
            t.join()

        # All should succeed (last one wins)
        assert all(code == status.HTTP_200_OK for code in results)

    def test_api_error_response_format(self, client, mock_service, admin_token):
        """Test that API errors follow consistent format."""
        # Trigger validation error
        response = client.post(
            "/api/backup/setup/password",
            json={"password": "short"}
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        data = response.json()

        # Should have detail field
        assert "detail" in data
        assert isinstance(data["detail"], str)

    def test_api_response_timing(self, client, mock_service, admin_token):
        """Test that API responds in reasonable time."""
        import time

        start = time.time()
        response = client.post(
            "/api/backup/setup/password",
            json={"password": "ValidPassword123"}
        )
        elapsed = time.time() - start

        assert response.status_code == status.HTTP_200_OK
        # Should complete within 2 seconds
        assert elapsed < 2.0


class TestBackupAPIAuthentication:
    """Test authentication/authorization for backup APIs."""

    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)

    def test_setup_password_requires_authentication(self, client):
        """Test that setup endpoints require authentication."""
        with patch('app.api.backup_setup.require_admin',
                  side_effect=Exception("Not authenticated")):

            response = client.post(
                "/api/backup/setup/password",
                json={"password": "ValidPassword123"}
            )

            # Should fail (exact status depends on auth implementation)
            assert response.status_code != status.HTTP_200_OK

    def test_status_requires_authentication(self, client):
        """Test that status endpoint requires authentication."""
        with patch('app.api.backup_setup.require_admin',
                  side_effect=Exception("Not authenticated")):

            response = client.get("/api/backup/setup/status")

            assert response.status_code != status.HTTP_200_OK

    def test_validate_requires_authentication(self, client):
        """Test that validate endpoint requires authentication."""
        with patch('app.api.backup_setup.require_admin',
                  side_effect=Exception("Not authenticated")):

            response = client.get("/api/backup/setup/validate")

            assert response.status_code != status.HTTP_200_OK

    def test_remove_requires_authentication(self, client):
        """Test that remove endpoint requires authentication."""
        with patch('app.api.backup_setup.require_admin',
                  side_effect=Exception("Not authenticated")):

            response = client.delete("/api/backup/setup/password")

            assert response.status_code != status.HTTP_200_OK


class TestBackupAPILogging:
    """Test logging behavior of backup APIs."""

    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)

    def test_password_never_logged(self, client, caplog):
        """Test that password never appears in logs."""
        import logging
        caplog.set_level(logging.DEBUG)

        password = "SecretPassword123"

        with patch('app.api.backup_setup.require_admin',
                  return_value={'username': 'admin'}), \
             patch('app.services.backup.password_setup.check_dpapi_available',
                  return_value=(True, "OK")), \
             patch('app.services.backup.password_setup.protect_password',
                  return_value=b"protected"):

            response = client.post(
                "/api/backup/setup/password",
                json={"password": password}
            )

            # Check all log records
            for record in caplog.records:
                # Password should never appear in logs
                assert password not in record.message
                assert password not in str(record.args)
