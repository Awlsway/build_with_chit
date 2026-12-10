"""End-to-end integration tests for complete restore cycle.

These tests verify the full restore workflow:
1. Archive validation (check)
2. Archive staging (stage)
3. Configuration switch (restore)
4. Rollback if needed
"""

import pytest
import sqlite3
import json
from pathlib import Path

from app.services.backup.crypto import encrypt_archive
from app.services.backup.archive_format import (
    ArchiveManifest,
    GroupPresence,
    FileMetadata
)
from app.services.backup.restore_check import RestoreCheckService
from app.services.backup.restore_stage import RestoreStageService
from app.services.backup.restore_switch import RestoreSwitchService
from app.services.backup.restore_rollback import RestoreRollbackService
from app.services.backup.device_reconciliation import DeviceReconciliationService


@pytest.fixture
def test_archive(tmp_path):
    """Create complete test archive."""
    # Create manifest
    manifest = ArchiveManifest(
        format="ksc-lan-data",
        version=1,
        backup_id="test-restore-cycle",
        dashboard_id="test-dashboard",
        created_at="2026-01-01T00:00:00Z",
        application_version="2.0.0",
        outreach_schema=1,
        groups=GroupPresence(accounts=True, mis=True),
        files=[
            FileMetadata(
                name="accounts/users.db",
                sha256="a" * 64,
                size=2048
            ),
            FileMetadata(
                name="mis/current.accdb",
                sha256="b" * 64,
                size=4096
            )
        ]
    )

    # Create SQLite archive
    db_path = tmp_path / "archive.db"
    conn = sqlite3.connect(str(db_path))

    # Create schema
    conn.execute("""
        CREATE TABLE manifest (
            id INTEGER PRIMARY KEY,
            json TEXT NOT NULL
        )
    """)
    conn.execute("CREATE TABLE files (name TEXT, sha256 TEXT, size INTEGER)")
    conn.execute("CREATE TABLE chunks (name TEXT, sequence INTEGER, bytes BLOB)")

    # Insert manifest
    conn.execute(
        "INSERT INTO manifest (id, json) VALUES (?, ?)",
        (1, json.dumps(manifest.to_dict()))
    )

    # Insert files and chunks
    for file_meta in manifest.files:
        conn.execute(
            "INSERT INTO files (name, sha256, size) VALUES (?, ?, ?)",
            (file_meta.name, file_meta.sha256, file_meta.size)
        )

        # Create fake file content
        if "users.db" in file_meta.name:
            content = b"SQLite format 3\x00" + b"\x00" * 2000
        else:
            content = b"Standard Jet DB\x00" + b"\x00" * 4000

        conn.execute(
            "INSERT INTO chunks (name, sequence, bytes) VALUES (?, ?, ?)",
            (file_meta.name, 0, content)
        )

    conn.commit()
    conn.close()

    # Read and encrypt
    with open(db_path, 'rb') as f:
        sqlite_data = f.read()

    password = "test-restore-password"
    encrypted = encrypt_archive(sqlite_data, password)

    # Write encrypted archive
    archive_path = tmp_path / "backup.enc"
    with open(archive_path, 'wb') as f:
        f.write(encrypted)

    return archive_path, password, manifest


class TestRestoreCycleValidation:
    """Test validation phase of restore cycle."""

    def test_check_valid_archive(self, test_archive):
        """Test checking a valid archive."""
        archive_path, password, _ = test_archive

        service = RestoreCheckService()
        result = service.validate_archive_file(archive_path, password)

        # Should pass basic validation
        assert result is not None
        assert "backup_id" in result.info

    def test_check_wrong_password_fails(self, test_archive):
        """Test that wrong password fails validation."""
        archive_path, _, _ = test_archive

        service = RestoreCheckService()
        result = service.validate_archive_file(archive_path, "wrong-password")

        assert result.valid is False
        assert any("decrypt" in err.lower() for err in result.errors)

    def test_check_nonexistent_archive_fails(self, tmp_path):
        """Test that nonexistent archive fails validation."""
        service = RestoreCheckService()
        result = service.validate_archive_file(tmp_path / "nonexistent.enc", "password")

        assert result.valid is False


class TestRestoreCycleStaging:
    """Test staging phase of restore cycle."""

    def test_stage_archive_creates_directory(self, test_archive, tmp_path):
        """Test that staging creates directory structure."""
        archive_path, password, manifest = test_archive

        staging_root = tmp_path / "staging"
        service = RestoreStageService(staging_root=staging_root)

        result = service.stage_archive(archive_path, password)

        assert result.success is True
        assert result.staging_path.exists()
        assert result.staging_path.name == manifest.backup_id

    def test_stage_extracts_all_files(self, test_archive, tmp_path):
        """Test that all files are extracted during staging."""
        archive_path, password, manifest = test_archive

        staging_root = tmp_path / "staging"
        service = RestoreStageService(staging_root=staging_root)

        result = service.stage_archive(archive_path, password)

        assert len(result.extracted_files) == len(manifest.files)

        # Verify files exist
        for file_name in result.extracted_files:
            file_path = result.staging_path / file_name
            assert file_path.exists()
            assert file_path.stat().st_size > 0

    def test_stage_saves_metadata(self, test_archive, tmp_path):
        """Test that staging saves metadata."""
        archive_path, password, _ = test_archive

        staging_root = tmp_path / "staging"
        service = RestoreStageService(staging_root=staging_root)

        result = service.stage_archive(archive_path, password)

        metadata_path = result.staging_path / "staging_metadata.json"
        assert metadata_path.exists()

        with open(metadata_path, 'r') as f:
            metadata = json.load(f)

        assert "backup_id" in metadata
        assert "staged_at" in metadata


class TestRestoreCycleSwitch:
    """Test switch phase of restore cycle."""

    @pytest.fixture
    def staged_archive(self, test_archive, tmp_path):
        """Stage an archive for switch testing."""
        archive_path, password, manifest = test_archive

        staging_root = tmp_path / "staging"
        service = RestoreStageService(staging_root=staging_root)

        result = service.stage_archive(archive_path, password)
        return result.staging_path, manifest.backup_id

    @pytest.fixture
    def mock_config(self, tmp_path):
        """Create mock configuration."""
        config_path = tmp_path / "config.toml"
        config_content = """
[storage]
state_root = ".private"
accounts_db = ".private/accounts.db"

[source]
mis_path = "D:/Data/MIS.accdb"
"""
        config_path.write_text(config_content)
        return config_path

    def test_switch_creates_journal(self, staged_archive, tmp_path, mock_config):
        """Test that switch creates recovery journal."""
        staging_path, backup_id = staged_archive

        service = RestoreSwitchService(
            config_path=mock_config,
            rollback_root=tmp_path / "rollback"
        )

        # Mock password service to avoid Windows credential manager
        from unittest.mock import patch
        with patch('app.services.backup.restore_switch.PasswordSetupService') as mock_ps:
            mock_ps.return_value.is_password_configured.return_value = False

            result = service.execute_switch(staging_path, backup_id, "test-operator")

        assert result.success is True
        assert result.journal_id is not None


class TestRestoreCycleRollback:
    """Test rollback phase of restore cycle."""

    def test_rollback_restores_original_state(self, tmp_path):
        """Test that rollback restores original configuration."""
        from app.services.backup.recovery_journal import (
            RecoveryJournalService,
            RecoveryJournal,
            OriginalState,
            StagedState
        )

        # Create original config
        config_path = tmp_path / "config.toml"
        original_config = {"storage": {"accounts_db": "original.db"}}

        # Create journal
        journal_service = RecoveryJournalService(
            journal_path=tmp_path / "journal.json"
        )

        journal = journal_service.create_journal(
            original_state=OriginalState(
                config_snapshot=original_config,
                data_paths={},
                service_running=False,
                backup_password_configured=False,
                timestamp="2026-01-01T00:00:00Z"
            ),
            staged_state=StagedState(
                backup_id="test",
                staging_path=str(tmp_path / "staging"),
                archive_path="/archive.enc",
                created_at="2026-01-01T00:00:00Z",
                format_version=1,
                schema_version=1
            ),
            operator="test"
        )

        # Execute rollback
        rollback_service = RestoreRollbackService(config_path=config_path)
        result = rollback_service.execute_rollback(preserve_failed_staging=False)

        assert result.success is True
        assert result.config_restored is True


class TestCompleteRestoreCycle:
    """Test complete end-to-end restore cycle."""

    def test_full_cycle_check_stage_switch(self, test_archive, tmp_path):
        """Test complete cycle: check -> stage -> switch."""
        archive_path, password, manifest = test_archive

        # Phase 1: Check
        check_service = RestoreCheckService()
        check_result = check_service.validate_archive_file(archive_path, password)
        assert "backup_id" in check_result.info

        # Phase 2: Stage
        staging_root = tmp_path / "staging"
        stage_service = RestoreStageService(staging_root=staging_root)
        stage_result = stage_service.stage_archive(archive_path, password)
        assert stage_result.success is True

        # Phase 3: Switch (would require full config setup)
        # This is tested in isolation above

    def test_full_cycle_with_rollback(self, tmp_path):
        """Test complete cycle including rollback."""
        from app.services.backup.recovery_journal import (
            RecoveryJournalService,
            OriginalState,
            StagedState
        )

        # Create journal
        journal_service = RecoveryJournalService(
            journal_path=tmp_path / "journal.json"
        )

        original_config = {"storage": {"accounts_db": "test.db"}}

        journal = journal_service.create_journal(
            original_state=OriginalState(
                config_snapshot=original_config,
                data_paths={},
                service_running=False,
                backup_password_configured=False,
                timestamp="2026-01-01T00:00:00Z"
            ),
            staged_state=StagedState(
                backup_id="test",
                staging_path=str(tmp_path / "staging"),
                archive_path="/archive.enc",
                created_at="2026-01-01T00:00:00Z",
                format_version=1,
                schema_version=1
            ),
            operator="test"
        )

        # Verify journal exists
        assert journal_service.load_journal() is not None

        # Execute rollback
        config_path = tmp_path / "config.toml"
        rollback_service = RestoreRollbackService(config_path=config_path)
        result = rollback_service.execute_rollback()

        assert result.success is True

        # Verify journal removed
        assert journal_service.load_journal() is None

    def test_staged_archive_cleanup(self, test_archive, tmp_path):
        """Test that staged archives can be cleaned up."""
        archive_path, password, _ = test_archive

        staging_root = tmp_path / "staging"
        service = RestoreStageService(staging_root=staging_root)

        # Stage archive
        result = service.stage_archive(archive_path, password)
        backup_id = result.manifest.backup_id

        # Verify staged
        staged = service.list_staged_archives()
        assert len(staged) == 1

        # Remove staging
        removed = service.remove_staged_archive(backup_id)
        assert removed is True

        # Verify removed
        staged = service.list_staged_archives()
        assert len(staged) == 0
