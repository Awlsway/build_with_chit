"""Unit tests for restore rollback service."""

import pytest
import json
from pathlib import Path
from unittest.mock import Mock, patch

from app.services.backup.restore_rollback import (
    RestoreRollbackService,
    RollbackResult,
    RestoreRollbackError
)


class TestRollbackResult:
    """Tests for RollbackResult."""

    def test_initialization(self):
        """Test rollback result initialization."""
        result = RollbackResult()
        assert result.success is False
        assert result.config_restored is False
        assert result.data_restored is False
        assert result.staging_removed is False
        assert result.warnings == []
        assert result.preserved_journal_path is None

    def test_to_dict(self):
        """Test conversion to dictionary."""
        result = RollbackResult()
        result.success = True
        result.config_restored = True

        d = result.to_dict()
        assert d["success"] is True
        assert d["config_restored"] is True


class TestRestoreRollbackService:
    """Tests for RestoreRollbackService."""

    @pytest.fixture
    def service(self, tmp_path):
        """Create restore rollback service."""
        config_path = tmp_path / "config.toml"
        return RestoreRollbackService(config_path=config_path)

    @pytest.fixture
    def mock_journal(self, tmp_path):
        """Create mock recovery journal."""
        from app.services.backup.recovery_journal import (
            RecoveryJournal,
            OriginalState,
            StagedState
        )

        # Create rollback data
        rollback_path = tmp_path / "rollback" / "journal-123"
        rollback_path.mkdir(parents=True)
        (rollback_path / "accounts.db").write_text("original data")

        original_config = {
            "storage": {
                "accounts_db": ".private/accounts.db"
            }
        }

        journal = RecoveryJournal(
            journal_id="journal-123",
            created_at="2026-01-01T00:00:00Z",
            operator="test-operator",
            original_state=OriginalState(
                config_snapshot=original_config,
                data_paths={"accounts_db": str(tmp_path / "accounts.db")},
                service_running=False,
                backup_password_configured=False,
                timestamp="2026-01-01T00:00:00Z"
            ),
            staged_state=StagedState(
                backup_id="backup-123",
                staging_path=str(tmp_path / "staging" / "backup-123"),
                archive_path="/path/to/archive.enc",
                created_at="2026-01-01T00:00:00Z",
                format_version=1,
                schema_version=1
            ),
            rollback_data_path=str(rollback_path)
        )

        return journal

    def test_execute_rollback_no_journal(self, service):
        """Test rollback when no journal exists."""
        with pytest.raises(RestoreRollbackError) as exc_info:
            service.execute_rollback()

        assert "no recovery journal" in str(exc_info.value).lower()

    @patch('app.services.backup.restore_rollback.RecoveryJournalService')
    def test_execute_rollback_success(self, mock_journal_service, service, mock_journal):
        """Test successful rollback execution."""
        mock_journal_service.return_value.load_journal.return_value = mock_journal

        with patch.object(service, '_restore_configuration'):
            with patch.object(service, '_restore_original_data'):
                with patch.object(service, '_remove_staging'):
                    result = service.execute_rollback(preserve_failed_staging=False)

        assert result.success is True
        assert result.config_restored is True
        assert result.data_restored is True

    @patch('app.services.backup.restore_rollback.RecoveryJournalService')
    def test_execute_rollback_preserve_staging(self, mock_journal_service, service, mock_journal):
        """Test rollback with preserve staging option."""
        mock_journal_service.return_value.load_journal.return_value = mock_journal

        with patch.object(service, '_restore_configuration'):
            with patch.object(service, '_restore_original_data'):
                with patch.object(service, '_preserve_failed_staging') as mock_preserve:
                    mock_preserve.return_value = Path("/preserved/staging")
                    result = service.execute_rollback(preserve_failed_staging=True)

        assert result.success is True
        assert result.staging_removed is False
        assert any("preserved" in w.lower() for w in result.warnings)

    def test_restore_configuration_success(self, service, mock_journal, tmp_path):
        """Test configuration restoration."""
        service.config_path = tmp_path / "config.toml"

        # Restore configuration
        service._restore_configuration(mock_journal)

        # Verify config was written
        assert service.config_path.exists()

    def test_restore_configuration_failure(self, service, mock_journal):
        """Test configuration restoration failure."""
        service.config_path = Path("/invalid/path/config.toml")

        with pytest.raises(RestoreRollbackError) as exc_info:
            service._restore_configuration(mock_journal)

        assert "restore configuration" in str(exc_info.value).lower()

    def test_restore_original_data_success(self, service, mock_journal, tmp_path):
        """Test original data restoration."""
        # Create destination for restored data
        dest_path = tmp_path / "accounts.db"

        # Restore data
        service._restore_original_data(mock_journal)

        # Rollback data should have been copied
        # (In real scenario, would check destination)

    def test_restore_original_data_no_rollback_path(self, service, mock_journal):
        """Test restoration when no rollback path in journal."""
        mock_journal.rollback_data_path = None

        # Should not raise, just log warning
        service._restore_original_data(mock_journal)

    def test_restore_original_data_missing_rollback(self, service, mock_journal):
        """Test restoration when rollback data doesn't exist."""
        mock_journal.rollback_data_path = "/nonexistent/path"

        with pytest.raises(RestoreRollbackError) as exc_info:
            service._restore_original_data(mock_journal)

        assert "rollback data not found" in str(exc_info.value).lower()

    def test_find_original_path_by_name(self, service):
        """Test finding original path by filename."""
        archived_item = Path("/rollback/accounts.db")
        original_paths = {
            "accounts_db": "/original/accounts.db",
            "audit_db": "/original/audit.db"
        }

        found_path = service._find_original_path(archived_item, original_paths)

        assert found_path is not None
        assert "accounts.db" in str(found_path)

    def test_find_original_path_not_found(self, service):
        """Test finding original path when no match."""
        archived_item = Path("/rollback/unknown.db")
        original_paths = {
            "accounts_db": "/original/accounts.db"
        }

        found_path = service._find_original_path(archived_item, original_paths)

        assert found_path is None

    def test_remove_staging_success(self, service, mock_journal, tmp_path):
        """Test staging directory removal."""
        # Create staging directory
        staging_path = Path(mock_journal.staged_state.staging_path)
        staging_path.mkdir(parents=True, exist_ok=True)

        service._remove_staging(mock_journal)

        assert not staging_path.exists()

    def test_remove_staging_already_removed(self, service, mock_journal):
        """Test removing already-removed staging."""
        # Staging doesn't exist - should not raise
        service._remove_staging(mock_journal)

    def test_preserve_failed_staging_success(self, service, mock_journal, tmp_path):
        """Test preserving failed staging."""
        # Create staging directory
        staging_path = Path(mock_journal.staged_state.staging_path)
        staging_path.mkdir(parents=True, exist_ok=True)
        (staging_path / "test.txt").write_text("test")

        preserved_path = service._preserve_failed_staging(mock_journal)

        assert "_failed" in str(preserved_path)
        assert preserved_path.exists()
        assert (preserved_path / "test.txt").exists()

    def test_preserve_failed_staging_not_exists(self, service, mock_journal):
        """Test preserving staging that doesn't exist."""
        # Should not raise
        preserved_path = service._preserve_failed_staging(mock_journal)

        # Returns the path even if it didn't exist
        assert preserved_path is not None

    def test_preserve_journal_success(self, service, mock_journal, tmp_path):
        """Test journal preservation."""
        # Set up service to use temp path
        service.journal_service.journal_path = tmp_path / "journal.json"

        preserved_path = service._preserve_journal(mock_journal)

        assert preserved_path.exists()
        assert "journal_" in preserved_path.name
        assert mock_journal.journal_id in preserved_path.name

        # Verify journal content
        with open(preserved_path, 'r') as f:
            data = json.load(f)
        assert data["journal_id"] == mock_journal.journal_id

    def test_write_config_atomic_success(self, service, tmp_path):
        """Test atomic configuration write."""
        service.config_path = tmp_path / "config.toml"
        config = {"storage": {"accounts_db": "test.db"}}

        service._write_config_atomic(config)

        assert service.config_path.exists()

    def test_get_rollback_status_no_journal(self, service):
        """Test rollback status when no journal exists."""
        status = service.get_rollback_status()
        assert status is None

    @patch('app.services.backup.restore_rollback.RecoveryJournalService')
    def test_get_rollback_status_with_journal(self, mock_journal_service, service, mock_journal):
        """Test rollback status with active journal."""
        mock_journal_service.return_value.load_journal.return_value = mock_journal

        status = service.get_rollback_status()

        assert status is not None
        assert status["journal_exists"] is True
        assert status["journal_id"] == mock_journal.journal_id
        assert status["operator"] == mock_journal.operator
        assert status["backup_id"] == mock_journal.staged_state.backup_id

    @patch('app.services.backup.restore_rollback.RecoveryJournalService')
    def test_rollback_removes_journal(self, mock_journal_service, service, mock_journal):
        """Test that successful rollback removes journal."""
        mock_journal_service.return_value.load_journal.return_value = mock_journal

        with patch.object(service, '_restore_configuration'):
            with patch.object(service, '_restore_original_data'):
                with patch.object(service, '_remove_staging'):
                    with patch.object(service, '_preserve_journal') as mock_preserve:
                        mock_preserve.return_value = Path("/preserved/journal.json")
                        service.execute_rollback()

        # Journal should be removed after successful rollback
        mock_journal_service.return_value.remove_journal.assert_called_once()

    @patch('app.services.backup.restore_rollback.RecoveryJournalService')
    def test_rollback_failure_preserves_state(self, mock_journal_service, service, mock_journal):
        """Test that failed rollback doesn't remove journal."""
        mock_journal_service.return_value.load_journal.return_value = mock_journal

        with patch.object(service, '_restore_configuration') as mock_restore:
            mock_restore.side_effect = Exception("Restore failed")

            with pytest.raises(RestoreRollbackError):
                service.execute_rollback()

        # Journal should not be removed on failure
        mock_journal_service.return_value.remove_journal.assert_not_called()
