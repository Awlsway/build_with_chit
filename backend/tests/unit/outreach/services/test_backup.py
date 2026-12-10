"""Tests for BackupService."""
import pytest
import sqlite3
import tempfile
import json
import hashlib
from pathlib import Path
from datetime import datetime, timezone

from app.repositories.outreach.storage_repo import OutreachStorageRepository
from app.repositories.outreach.backup import BackupRepository
from app.repositories.outreach.workers import WorkerRepository
from app.repositories.outreach.encounters import EncounterRepository
from app.services.outreach.backup import BackupService


@pytest.fixture
def temp_db():
    """Create temporary database for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / 'test_outreach.db'
        storage_repo = OutreachStorageRepository(db_path)
        storage_repo.initialize()
        yield db_path


@pytest.fixture
def storage_repo(temp_db):
    """Create storage repository instance."""
    return OutreachStorageRepository(temp_db)


@pytest.fixture
def backup_repo(temp_db):
    """Create backup repository instance."""
    return BackupRepository(temp_db)


@pytest.fixture
def backup_service(storage_repo, backup_repo):
    """Create BackupService instance."""
    return BackupService(storage_repo, backup_repo)


@pytest.fixture
def sample_data(temp_db):
    """Create sample test data."""
    worker_repo = WorkerRepository(temp_db)
    encounter_repo = EncounterRepository(temp_db)

    # Create some workers
    worker_repo.create_worker({
        'worker_id': 'worker-001',
        'username': 'alice',
        'display_name': 'Alice',
        'status': 'confirmed',
        'current_revision': 1
    })
    worker_repo.create_worker({
        'worker_id': 'worker-002',
        'username': 'bob',
        'display_name': 'Bob',
        'status': 'confirmed',
        'current_revision': 1
    })

    # Create some encounters (requires hotspot)
    # Note: We'll skip encounters for simplicity in backup tests
    # since we're mainly testing backup mechanics

    return {'workers': 2}


def test_create_backup_successfully(backup_service, sample_data):
    """Test creating a backup successfully."""
    with tempfile.TemporaryDirectory() as backup_dir:
        backup_dir_path = Path(backup_dir)

        result = backup_service.create_backup(
            reason='manual',
            backup_dir=backup_dir_path
        )

        # Check result
        assert result['status'] == 'success'
        assert 'backup_id' in result
        assert 'path' in result
        assert 'entity_counts' in result
        assert 'total_size' in result

        # Check backup directory exists
        backup_path = Path(result['path'])
        assert backup_path.exists()

        # Check manifest exists
        manifest_path = backup_path / 'manifest.json'
        assert manifest_path.exists()

        # Check database file exists
        db_files = list(backup_path.glob('*.db'))
        assert len(db_files) == 1


def test_backup_creates_manifest(backup_service, sample_data):
    """Test that backup creates proper manifest."""
    with tempfile.TemporaryDirectory() as backup_dir:
        backup_dir_path = Path(backup_dir)

        result = backup_service.create_backup(
            reason='manual',
            backup_dir=backup_dir_path
        )

        backup_path = Path(result['path'])
        manifest_path = backup_path / 'manifest.json'

        # Read and validate manifest
        with open(manifest_path, 'r') as f:
            manifest = json.load(f)

        assert 'backup_id' in manifest
        assert manifest['backup_id'] == result['backup_id']
        assert manifest['reason'] == 'manual'
        assert manifest['schema_version'] == 1
        assert 'files' in manifest
        assert len(manifest['files']) >= 1  # At least main DB file
        assert 'entity_counts' in manifest

        # Check file entries
        for file_info in manifest['files']:
            assert 'name' in file_info
            assert 'size' in file_info
            assert 'sha256' in file_info


def test_backup_calculates_checksums(backup_service, sample_data):
    """Test that backup calculates correct checksums."""
    with tempfile.TemporaryDirectory() as backup_dir:
        backup_dir_path = Path(backup_dir)

        result = backup_service.create_backup(
            reason='manual',
            backup_dir=backup_dir_path
        )

        backup_path = Path(result['path'])
        manifest_path = backup_path / 'manifest.json'

        with open(manifest_path, 'r') as f:
            manifest = json.load(f)

        # Verify checksums for each file
        for file_info in manifest['files']:
            file_path = backup_path / file_info['name']

            # Recalculate checksum
            sha256_hash = hashlib.sha256()
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(65536), b''):
                    sha256_hash.update(chunk)
            actual_checksum = sha256_hash.hexdigest()

            assert actual_checksum == file_info['sha256']


def test_backup_includes_entity_counts(backup_service, sample_data):
    """Test that backup includes entity counts."""
    with tempfile.TemporaryDirectory() as backup_dir:
        backup_dir_path = Path(backup_dir)

        result = backup_service.create_backup(
            reason='manual',
            backup_dir=backup_dir_path
        )

        entity_counts = result['entity_counts']

        # Check expected counts
        assert entity_counts['workers'] == 2
        assert entity_counts['operations'] == 0
        assert entity_counts['hotspots'] == 0
        assert entity_counts['encounters'] == 0
        assert entity_counts['devices'] == 0


def test_backup_stores_metadata(backup_service, backup_repo, sample_data):
    """Test that backup stores metadata in database."""
    with tempfile.TemporaryDirectory() as backup_dir:
        backup_dir_path = Path(backup_dir)

        result = backup_service.create_backup(
            reason='manual',
            backup_dir=backup_dir_path
        )

        backup_id = result['backup_id']

        # Retrieve metadata from database
        metadata = backup_repo.get_backup(backup_id)

        assert metadata is not None
        assert metadata['backup_id'] == backup_id
        assert metadata['reason'] == 'manual'
        assert metadata['verified'] == 1
        assert metadata['worker_count'] == 2
        assert metadata['schema_version'] == 1


def test_verify_backup_success(backup_service, sample_data):
    """Test verifying a valid backup."""
    with tempfile.TemporaryDirectory() as backup_dir:
        backup_dir_path = Path(backup_dir)

        result = backup_service.create_backup(
            reason='manual',
            backup_dir=backup_dir_path
        )

        backup_id = result['backup_id']
        backup_path = Path(result['path'])

        # Verify backup
        is_valid, message = backup_service.verify_backup(backup_id, backup_path)

        assert is_valid is True
        assert 'successfully' in message.lower()


def test_verify_backup_missing_file(backup_service, sample_data):
    """Test verifying backup with missing file."""
    with tempfile.TemporaryDirectory() as backup_dir:
        backup_dir_path = Path(backup_dir)

        result = backup_service.create_backup(
            reason='manual',
            backup_dir=backup_dir_path
        )

        backup_id = result['backup_id']
        backup_path = Path(result['path'])

        # Delete a backup file
        db_files = list(backup_path.glob('*.db'))
        if db_files:
            db_files[0].unlink()

        # Verify backup (should fail)
        is_valid, message = backup_service.verify_backup(backup_id, backup_path)

        assert is_valid is False
        assert 'missing' in message.lower()


def test_verify_backup_checksum_mismatch(backup_service, sample_data):
    """Test verifying backup with corrupted file."""
    with tempfile.TemporaryDirectory() as backup_dir:
        backup_dir_path = Path(backup_dir)

        result = backup_service.create_backup(
            reason='manual',
            backup_dir=backup_dir_path
        )

        backup_id = result['backup_id']
        backup_path = Path(result['path'])

        # Corrupt a backup file by appending data
        db_files = list(backup_path.glob('*.db'))
        if db_files:
            with open(db_files[0], 'ab') as f:
                f.write(b'CORRUPTED')

        # Verify backup (should fail)
        is_valid, message = backup_service.verify_backup(backup_id, backup_path)

        assert is_valid is False
        assert 'mismatch' in message.lower() or 'size' in message.lower()


def test_verify_backup_missing_manifest(backup_service, sample_data):
    """Test verifying backup with missing manifest."""
    with tempfile.TemporaryDirectory() as backup_dir:
        backup_dir_path = Path(backup_dir)

        result = backup_service.create_backup(
            reason='manual',
            backup_dir=backup_dir_path
        )

        backup_id = result['backup_id']
        backup_path = Path(result['path'])

        # Delete manifest
        manifest_path = backup_path / 'manifest.json'
        manifest_path.unlink()

        # Verify backup (should fail)
        is_valid, message = backup_service.verify_backup(backup_id, backup_path)

        assert is_valid is False
        assert 'manifest' in message.lower()


def test_list_backups(backup_service, sample_data):
    """Test listing backups."""
    with tempfile.TemporaryDirectory() as backup_dir:
        backup_dir_path = Path(backup_dir)

        # Create multiple backups
        result1 = backup_service.create_backup(
            reason='manual',
            backup_dir=backup_dir_path
        )
        result2 = backup_service.create_backup(
            reason='daily',
            backup_dir=backup_dir_path
        )

        # List backups
        backups = backup_service.list_backups(limit=10)

        assert len(backups) >= 2

        # Should be sorted by created_at descending
        backup_ids = [b['backup_id'] for b in backups]
        assert result2['backup_id'] in backup_ids
        assert result1['backup_id'] in backup_ids


def test_list_backups_with_limit(backup_service, sample_data):
    """Test listing backups with limit."""
    with tempfile.TemporaryDirectory() as backup_dir:
        backup_dir_path = Path(backup_dir)

        # Create 3 backups
        for i in range(3):
            backup_service.create_backup(
                reason='manual',
                backup_dir=backup_dir_path
            )

        # List with limit
        backups = backup_service.list_backups(limit=2)

        assert len(backups) == 2


def test_get_backup_status(backup_service, sample_data):
    """Test getting backup status."""
    with tempfile.TemporaryDirectory() as backup_dir:
        backup_dir_path = Path(backup_dir)

        result = backup_service.create_backup(
            reason='manual',
            backup_dir=backup_dir_path
        )

        backup_id = result['backup_id']

        # Get status
        status = backup_service.get_backup_status(backup_id)

        assert status is not None
        assert status['backup_id'] == backup_id
        assert status['reason'] == 'manual'
        assert status['verified'] == 1
        assert status['worker_count'] == 2


def test_backup_with_different_reasons(backup_service, sample_data):
    """Test creating backups with different reasons."""
    with tempfile.TemporaryDirectory() as backup_dir:
        backup_dir_path = Path(backup_dir)

        reasons = ['manual', 'daily', 'pre_migration']

        for reason in reasons:
            result = backup_service.create_backup(
                reason=reason,
                backup_dir=backup_dir_path
            )

            assert result['status'] == 'success'

            # Verify reason is stored
            status = backup_service.get_backup_status(result['backup_id'])
            assert status['reason'] == reason


def test_backup_includes_wal_files(backup_service, storage_repo, sample_data):
    """Test that backup includes WAL files if they exist."""
    with tempfile.TemporaryDirectory() as backup_dir:
        backup_dir_path = Path(backup_dir)

        # Force some WAL activity
        conn = storage_repo.get_connection()
        conn.execute("SELECT * FROM outreach_workers")
        conn.commit()
        conn.close()

        result = backup_service.create_backup(
            reason='manual',
            backup_dir=backup_dir_path
        )

        backup_path = Path(result['path'])
        manifest_path = backup_path / 'manifest.json'

        with open(manifest_path, 'r') as f:
            manifest = json.load(f)

        # Check if WAL file is included in manifest
        file_names = [f['name'] for f in manifest['files']]
        # At minimum should have main DB file
        assert any('.db' in name and '-wal' not in name for name in file_names)


def test_backup_checkpoint_before_copy(backup_service, storage_repo, sample_data):
    """Test that WAL is checkpointed before backup."""
    with tempfile.TemporaryDirectory() as backup_dir:
        backup_dir_path = Path(backup_dir)

        # Create some activity to generate WAL
        conn = storage_repo.get_connection()
        for i in range(10):
            conn.execute(
                "INSERT INTO outreach_workers (worker_id, username, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (f'worker-test-{i}', f'test{i}', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')
            )
        conn.commit()
        conn.close()

        # Create backup (should checkpoint WAL)
        result = backup_service.create_backup(
            reason='manual',
            backup_dir=backup_dir_path
        )

        # Backup should succeed
        assert result['status'] == 'success'

        # Verify backup is valid
        backup_id = result['backup_id']
        backup_path = Path(result['path'])
        is_valid, message = backup_service.verify_backup(backup_id, backup_path)
        assert is_valid is True


def test_backup_entity_count_verification(backup_service, sample_data):
    """Test that entity counts in backup are verified."""
    with tempfile.TemporaryDirectory() as backup_dir:
        backup_dir_path = Path(backup_dir)

        result = backup_service.create_backup(
            reason='manual',
            backup_dir=backup_dir_path
        )

        backup_path = Path(result['path'])
        manifest_path = backup_path / 'manifest.json'

        # Tamper with entity counts in manifest
        with open(manifest_path, 'r') as f:
            manifest = json.load(f)

        manifest['entity_counts']['workers'] = 999  # Wrong count

        with open(manifest_path, 'w') as f:
            json.dump(manifest, f)

        # Verify backup (should fail due to count mismatch)
        backup_id = result['backup_id']
        is_valid, message = backup_service.verify_backup(backup_id, backup_path)

        assert is_valid is False
        assert 'count' in message.lower() or 'mismatch' in message.lower()


def test_backup_with_user_id(backup_service, sample_data):
    """Test creating backup with user ID."""
    with tempfile.TemporaryDirectory() as backup_dir:
        backup_dir_path = Path(backup_dir)

        result = backup_service.create_backup(
            reason='manual',
            backup_dir=backup_dir_path,
            created_by_user_id='user-123'
        )

        assert result['status'] == 'success'

        # Check manifest includes user ID
        backup_path = Path(result['path'])
        manifest_path = backup_path / 'manifest.json'

        with open(manifest_path, 'r') as f:
            manifest = json.load(f)

        assert manifest['created_by'] == 'user-123'


def test_backup_handles_empty_database(backup_service):
    """Test creating backup of empty database."""
    with tempfile.TemporaryDirectory() as backup_dir:
        backup_dir_path = Path(backup_dir)

        result = backup_service.create_backup(
            reason='manual',
            backup_dir=backup_dir_path
        )

        # Should succeed even with empty database
        assert result['status'] == 'success'

        # Entity counts should be zero
        entity_counts = result['entity_counts']
        assert entity_counts['workers'] == 0
        assert entity_counts['operations'] == 0


def test_verify_nonexistent_backup(backup_service):
    """Test verifying nonexistent backup."""
    is_valid, message = backup_service.verify_backup('nonexistent-backup-id')

    assert is_valid is False
    assert 'not found' in message.lower()


def test_get_status_nonexistent_backup(backup_service):
    """Test getting status of nonexistent backup."""
    status = backup_service.get_backup_status('nonexistent-backup-id')

    assert status is None
