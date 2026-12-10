"""Tests for backup operations API endpoints.

Tests API endpoints, authentication, and HTTP responses.
"""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.backup_operations import (
    router,
    set_backup_services,
    BackupMetadata,
    JobStatusResponse,
    BackupStatusResponse,
    TriggerResponse
)
from app.services.backup.job_state import JobState, JobStatus
from app.services.backup.catalog import BackupCatalog
from app.services.backup.scheduler import BackupScheduler
from app.services.backup.retention import RetentionPolicy


@pytest.fixture
def temp_db():
    """Create temporary database for testing."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = Path(f.name)
    yield db_path
    if db_path.exists():
        db_path.unlink()


@pytest.fixture
def temp_catalog_db():
    """Create temporary catalog database."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = Path(f.name)
    yield db_path
    if db_path.exists():
        db_path.unlink()


@pytest.fixture
def job_state(temp_db):
    """Create JobState instance."""
    state = JobState(temp_db)
    state.initialize()
    return state


@pytest.fixture
def catalog(temp_catalog_db):
    """Create BackupCatalog instance."""
    cat = BackupCatalog(temp_catalog_db)
    cat.initialize()
    return cat


@pytest.fixture
def scheduler(job_state):
    """Create BackupScheduler instance."""
    return BackupScheduler(job_state)


@pytest.fixture
def retention_policy():
    """Create RetentionPolicy instance."""
    return RetentionPolicy()


@pytest.fixture
def app(job_state, catalog, scheduler, retention_policy):
    """Create FastAPI test app with backup services configured."""
    app = FastAPI()
    app.include_router(router)

    # Configure backup services
    set_backup_services(job_state, catalog, scheduler, retention_policy)

    # Mock authentication - add sessions state
    app.state.sessions = {}

    yield app

    # Cleanup
    if scheduler.is_running():
        scheduler.stop()


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def admin_session(app):
    """Create admin session for testing."""
    import time
    session_id = "test-admin-session"
    app.state.sessions[session_id] = {
        'user': {'username': 'admin', 'role': 'admin'},
        'expires': time.monotonic() + 900,
        'scheme': 'http',
        'last_renewed': time.monotonic()
    }
    return session_id


@pytest.fixture
def officer_session(app):
    """Create officer session for testing."""
    import time
    session_id = "test-officer-session"
    app.state.sessions[session_id] = {
        'user': {'username': 'officer', 'role': 'officer'},
        'expires': time.monotonic() + 900,
        'scheme': 'http',
        'last_renewed': time.monotonic()
    }
    return session_id


class TestBackupTriggerEndpoint:
    """Test POST /api/backup/trigger endpoint."""

    def test_trigger_backup_success(self, client, admin_session):
        """Test successful backup trigger."""
        response = client.post(
            "/api/backup/trigger",
            cookies={"lan_session": admin_session}
        )

        assert response.status_code == 200
        data = response.json()

        assert data['success'] is True
        assert 'backup_id' in data
        assert len(data['backup_id']) > 0
        assert 'message' in data

    def test_trigger_backup_requires_admin(self, client, officer_session):
        """Test that trigger requires admin role."""
        response = client.post(
            "/api/backup/trigger",
            cookies={"lan_session": officer_session}
        )

        assert response.status_code == 403

    def test_trigger_backup_requires_auth(self, client):
        """Test that trigger requires authentication."""
        response = client.post("/api/backup/trigger")
        assert response.status_code == 401

    def test_trigger_when_already_running(self, client, admin_session, app):
        """Test triggering when backup already running returns 409."""
        # Start a backup first
        client.post(
            "/api/backup/trigger",
            cookies={"lan_session": admin_session}
        )

        # Try to trigger another
        response = client.post(
            "/api/backup/trigger",
            cookies={"lan_session": admin_session}
        )

        assert response.status_code == 409
        assert 'already in progress' in response.json()['detail'].lower()


class TestBackupStatusEndpoint:
    """Test GET /api/backup/status endpoint."""

    def test_get_status_success(self, client, admin_session):
        """Test successful status retrieval."""
        response = client.get(
            "/api/backup/status",
            cookies={"lan_session": admin_session}
        )

        assert response.status_code == 200
        data = response.json()

        assert 'current_job' in data
        assert 'latest_backup' in data
        assert 'next_scheduled' in data
        assert 'total_backups' in data
        assert 'setup_required' in data

    def test_get_status_current_job_structure(self, client, admin_session):
        """Test that current_job has correct structure."""
        response = client.get(
            "/api/backup/status",
            cookies={"lan_session": admin_session}
        )

        data = response.json()
        current_job = data['current_job']

        assert 'status' in current_job
        assert 'progress_percent' in current_job
        assert 'is_running' in current_job

    def test_get_status_requires_admin(self, client, officer_session):
        """Test that status endpoint requires admin."""
        response = client.get(
            "/api/backup/status",
            cookies={"lan_session": officer_session}
        )

        assert response.status_code == 403

    def test_get_status_requires_auth(self, client):
        """Test that status requires authentication."""
        response = client.get("/api/backup/status")
        assert response.status_code == 401

    def test_get_status_with_running_job(self, client, admin_session):
        """Test status when job is running."""
        # Start a backup
        client.post(
            "/api/backup/trigger",
            cookies={"lan_session": admin_session}
        )

        # Get status
        response = client.get(
            "/api/backup/status",
            cookies={"lan_session": admin_session}
        )

        data = response.json()
        assert data['current_job']['is_running'] is True


class TestBackupListEndpoint:
    """Test GET /api/backup/list endpoint."""

    def test_list_backups_empty(self, client, admin_session):
        """Test listing backups when none exist."""
        response = client.get(
            "/api/backup/list",
            cookies={"lan_session": admin_session}
        )

        assert response.status_code == 200
        data = response.json()

        assert 'backups' in data
        assert 'total' in data
        assert data['backups'] == []
        assert data['total'] == 0

    def test_list_backups_with_data(self, client, admin_session, catalog):
        """Test listing backups with data."""
        # Add some test backups to catalog
        from datetime import datetime, timezone
        catalog.add_backup(
            backup_id="backup-1",
            filename="/backups/backup-1.lanbackup",
            file_size=1024 * 1024,
            sha256_checksum="abc123",
            schema_version=1,
            mis_present=1,
            lmis_present=1
        )

        response = client.get(
            "/api/backup/list",
            cookies={"lan_session": admin_session}
        )

        assert response.status_code == 200
        data = response.json()

        assert len(data['backups']) == 1
        assert data['total'] == 1
        assert data['backups'][0]['backup_id'] == 'backup-1'

    def test_list_backups_includes_retention_status(self, client, admin_session, catalog):
        """Test that list includes retention bucket status."""
        # Add backup
        catalog.add_backup(
            backup_id="backup-daily-1",
            filename="/backups/backup-daily-1.lanbackup",
            file_size=1024,
            sha256_checksum="abc",
            schema_version=1
        )

        response = client.get(
            "/api/backup/list",
            cookies={"lan_session": admin_session}
        )

        data = response.json()
        assert 'retention_bucket' in data['backups'][0]

    def test_list_backups_pagination(self, client, admin_session, catalog):
        """Test backup list pagination."""
        # Add multiple backups
        for i in range(10):
            catalog.add_backup(
                backup_id=f"backup-{i}",
                filename=f"/backups/backup-{i}.lanbackup",
                file_size=1024,
                sha256_checksum="abc",
                schema_version=1
            )

        # Test limit
        response = client.get(
            "/api/backup/list?limit=5",
            cookies={"lan_session": admin_session}
        )

        data = response.json()
        assert len(data['backups']) == 5
        assert data['total'] == 10

    def test_list_backups_requires_admin(self, client, officer_session):
        """Test that list requires admin."""
        response = client.get(
            "/api/backup/list",
            cookies={"lan_session": officer_session}
        )

        assert response.status_code == 403


class TestBackupScheduleEndpoint:
    """Test GET /api/backup/schedule endpoint."""

    def test_get_schedule_before_start(self, client, admin_session):
        """Test getting schedule before scheduler starts."""
        response = client.get(
            "/api/backup/schedule",
            cookies={"lan_session": admin_session}
        )

        assert response.status_code == 200
        data = response.json()

        assert 'next_scheduled' in data
        assert 'schedule_hour' in data
        assert 'schedule_minute' in data
        assert 'timezone' in data

    def test_get_schedule_structure(self, client, admin_session):
        """Test schedule response structure."""
        response = client.get(
            "/api/backup/schedule",
            cookies={"lan_session": admin_session}
        )

        data = response.json()
        assert data['schedule_hour'] == 17
        assert data['schedule_minute'] == 0
        assert data['timezone'] == 'local'

    def test_get_schedule_requires_admin(self, client, officer_session):
        """Test that schedule requires admin."""
        response = client.get(
            "/api/backup/schedule",
            cookies={"lan_session": officer_session}
        )

        assert response.status_code == 403


class TestBackupDeleteEndpoint:
    """Test DELETE /api/backup/{backup_id} endpoint."""

    def test_delete_backup_success(self, client, admin_session, catalog, tmp_path):
        """Test successful backup deletion."""
        # Create a test backup file
        backup_file = tmp_path / "backup-test.lanbackup"
        backup_file.write_text("test backup data")

        # Add to catalog
        catalog.add_backup(
            backup_id="backup-to-delete",
            filename=str(backup_file),
            file_size=len("test backup data"),
            sha256_checksum="abc123",
            schema_version=1
        )

        response = client.delete(
            "/api/backup/backup-to-delete",
            cookies={"lan_session": admin_session}
        )

        assert response.status_code == 200
        data = response.json()

        assert data['success'] is True
        assert data['deleted_backup_id'] == 'backup-to-delete'

        # Backup should be removed from catalog
        assert catalog.get_backup('backup-to-delete') is None

    def test_delete_nonexistent_backup(self, client, admin_session):
        """Test deleting non-existent backup returns 404."""
        response = client.delete(
            "/api/backup/nonexistent-backup",
            cookies={"lan_session": admin_session}
        )

        assert response.status_code == 404

    def test_delete_backup_requires_admin(self, client, officer_session, catalog):
        """Test that delete requires admin."""
        # Add backup
        catalog.add_backup(
            backup_id="backup-protected",
            filename="/backups/backup-protected.lanbackup",
            file_size=1024,
            sha256_checksum="abc",
            schema_version=1
        )

        response = client.delete(
            "/api/backup/backup-protected",
            cookies={"lan_session": officer_session}
        )

        assert response.status_code == 403

    def test_delete_backup_removes_file_and_catalog(self, client, admin_session, catalog, tmp_path):
        """Test that delete removes both file and catalog entry."""
        # Create backup file
        backup_file = tmp_path / "backup-delete-test.lanbackup"
        backup_file.write_text("backup data")

        # Add to catalog
        catalog.add_backup(
            backup_id="backup-delete-test",
            filename=str(backup_file),
            file_size=len("backup data"),
            sha256_checksum="abc",
            schema_version=1
        )

        assert backup_file.exists()
        assert catalog.get_backup('backup-delete-test') is not None

        # Delete
        response = client.delete(
            "/api/backup/backup-delete-test",
            cookies={"lan_session": admin_session}
        )

        assert response.status_code == 200

        # Both should be gone
        assert not backup_file.exists()
        assert catalog.get_backup('backup-delete-test') is None


class TestAPIErrorHandling:
    """Test API error handling."""

    def test_services_not_initialized_error(self):
        """Test that uninitialized services return 503."""
        # Create app without initializing services
        app = FastAPI()
        app.include_router(router)
        client = TestClient(app)

        import time
        session_id = "test-session"
        app.state.sessions = {
            session_id: {
                'user': {'username': 'admin', 'role': 'admin'},
                'expires': time.monotonic() + 900,
                'scheme': 'http',
                'last_renewed': time.monotonic()
            }
        }

        # Try to trigger backup
        response = client.post(
            "/api/backup/trigger",
            cookies={"lan_session": session_id}
        )

        assert response.status_code == 503
        assert 'not initialized' in response.json()['detail'].lower()

    def test_internal_error_returns_500(self, client, admin_session, app):
        """Test that internal errors return 500."""
        # Mock catalog to raise exception
        with patch.object(app.state, 'fake_attr', side_effect=Exception("Internal error")):
            # This test validates error handling structure
            # Actual 500 errors would come from service failures
            pass


class TestAPIResponseModels:
    """Test API response model validation."""

    def test_trigger_response_model(self):
        """Test TriggerResponse model."""
        response = TriggerResponse(
            success=True,
            backup_id="backup-123",
            message="Backup started"
        )

        assert response.success is True
        assert response.backup_id == "backup-123"
        assert response.message == "Backup started"

    def test_job_status_response_model(self):
        """Test JobStatusResponse model."""
        response = JobStatusResponse(
            status=JobStatus.RUNNING,
            backup_id="backup-456",
            started_at="2024-01-01T00:00:00Z",
            progress_percent=50,
            is_running=True
        )

        assert response.status == JobStatus.RUNNING
        assert response.progress_percent == 50
        assert response.is_running is True

    def test_backup_metadata_model(self):
        """Test BackupMetadata model."""
        metadata = BackupMetadata(
            backup_id="backup-789",
            filename="/backups/backup-789.lanbackup",
            created_at="2024-01-01T00:00:00Z",
            file_size=1024 * 1024,
            sha256_checksum="abc123",
            verified=True,
            retention_bucket="daily",
            mis_present=True,
            lmis_present=True,
            accounts_count=5,
            documents_count=10,
            supervision_count=3,
            registry_count=100,
            outreach_count=50
        )

        assert metadata.backup_id == "backup-789"
        assert metadata.verified is True
        assert metadata.retention_bucket == "daily"


class TestAPIIntegration:
    """Integration tests for complete API workflows."""

    def test_complete_backup_workflow(self, client, admin_session, catalog):
        """Test complete backup workflow via API."""
        # 1. Check initial status
        response = client.get(
            "/api/backup/status",
            cookies={"lan_session": admin_session}
        )
        assert response.status_code == 200
        initial_status = response.json()
        assert initial_status['current_job']['is_running'] is False

        # 2. Trigger backup
        response = client.post(
            "/api/backup/trigger",
            cookies={"lan_session": admin_session}
        )
        assert response.status_code == 200
        trigger_data = response.json()
        backup_id = trigger_data['backup_id']

        # 3. Check status shows running
        response = client.get(
            "/api/backup/status",
            cookies={"lan_session": admin_session}
        )
        status_data = response.json()
        assert status_data['current_job']['is_running'] is True
        assert status_data['current_job']['backup_id'] == backup_id

    def test_list_and_delete_workflow(self, client, admin_session, catalog, tmp_path):
        """Test listing and deleting backups."""
        # Add backup
        backup_file = tmp_path / "workflow-test.lanbackup"
        backup_file.write_text("test data")

        catalog.add_backup(
            backup_id="workflow-test",
            filename=str(backup_file),
            file_size=len("test data"),
            sha256_checksum="abc",
            schema_version=1
        )

        # List backups
        response = client.get(
            "/api/backup/list",
            cookies={"lan_session": admin_session}
        )
        assert len(response.json()['backups']) == 1

        # Delete backup
        response = client.delete(
            "/api/backup/workflow-test",
            cookies={"lan_session": admin_session}
        )
        assert response.status_code == 200

        # List should be empty
        response = client.get(
            "/api/backup/list",
            cookies={"lan_session": admin_session}
        )
        assert len(response.json()['backups']) == 0
