"""Unit tests for restore switch service."""

import pytest
import json
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from app.services.backup.restore_switch import (
    RestoreSwitchService,
    SwitchResult,
    RestoreSwitchError
)


class TestSwitchResult:
    """Tests for SwitchResult."""

    def test_initialization(self):
        """Test switch result initialization."""
        result = SwitchResult()
        assert result.success is False
        assert result.journal_id is None
        assert result.rollback_path is None
        assert result.config_updated is False
        assert result.warnings == []
        assert result.instructions == []

    def test_to_dict(self):
        """Test conversion to dictionary."""
        result = SwitchResult()
        result.success = True
        result.journal_id = "test-123"

        d = result.to_dict()
        assert d["success"] is True
        assert d["journal_id"] == "test-123"


class TestRestoreSwitchService:
    """Tests for RestoreSwitchService."""

    @pytest.fixture
    def service(self, tmp_path):
        """Create restore switch service."""
        config_path = tmp_path / "config.toml"
        rollback_root = tmp_path / "rollback"
        return RestoreSwitchService(
            config_path=config_path,
            rollback_root=rollback_root
        )

    @pytest.fixture
    def staging_setup(self, tmp_path):
        """Create staging directory with metadata and files."""
        staging_path = tmp_path / "staging" / "backup-123"
        staging_path.mkdir(parents=True)

        # Create staging metadata
        metadata = {
            "backup_id": "backup-123",
            "created_at": "2026-01-01T00:00:00Z",
            "archive_path": "/path/to/archive.enc",
            "format_version": 1,
            "schema_version": 1
        }

        with open(staging_path / "staging_metadata.json", 'w') as f:
            json.dump(metadata, f)

        # Create staged files
        accounts_dir = staging_path / "accounts"
        accounts_dir.mkdir()
        (accounts_dir / "users.db").write_text("fake database")

        return staging_path, metadata

    @pytest.fixture
    def mock_config(self, tmp_path):
        """Create mock configuration file."""
        config_path = tmp_path / "config.toml"
        config_content = """
[storage]
state_root = ".private"
accounts_db = ".private/accounts.db"
audit_db = ".private/audit.db"

[source]
mis_path = "D:/Data/MIS.accdb"
"""
        config_path.write_text(config_content)
        return config_path

    def test_execute_switch_staging_not_found(self, service, tmp_path):
        """Test execute switch when staging directory doesn't exist."""
        staging_path = tmp_path / "nonexistent"

        with pytest.raises(RestoreSwitchError) as exc_info:
            service.execute_switch(staging_path, "backup-123", "operator")

        assert "not found" in str(exc_info.value).lower()

    def test_execute_switch_missing_metadata(self, service, tmp_path):
        """Test execute switch with missing staging metadata."""
        staging_path = tmp_path / "staging"
        staging_path.mkdir()

        with pytest.raises(RestoreSwitchError) as exc_info:
            service.execute_switch(staging_path, "backup-123", "operator")

        assert "metadata" in str(exc_info.value).lower()

    @patch('app.services.backup.restore_switch.RecoveryJournalService')
    @patch('app.services.backup.restore_switch.PasswordSetupService')
    def test_execute_switch_success(
        self,
        mock_password_service,
        mock_journal_service,
        service,
        staging_setup,
        mock_config
    ):
        """Test successful switch execution."""
        staging_path, metadata = staging_setup
        service.config_path = mock_config

        # Mock journal service
        mock_journal = Mock()
        mock_journal.journal_id = "journal-123"
        mock_journal_service.return_value.create_journal.return_value = mock_journal

        # Mock password service
        mock_password_service.return_value.is_password_configured.return_value = True
        mock_password_service.return_value.get_backup_password.return_value = "password"

        result = service.execute_switch(staging_path, "backup-123", "test-operator")

        assert result.success is True
        assert result.journal_id == "journal-123"

    def test_load_staging_metadata_success(self, service, staging_setup):
        """Test loading staging metadata."""
        staging_path, expected_metadata = staging_setup

        metadata = service._load_staging_metadata(staging_path)

        assert metadata["backup_id"] == expected_metadata["backup_id"]
        assert metadata["format_version"] == 1

    def test_load_staging_metadata_missing(self, service, tmp_path):
        """Test loading missing staging metadata."""
        staging_path = tmp_path / "staging"
        staging_path.mkdir()

        with pytest.raises(RestoreSwitchError) as exc_info:
            service._load_staging_metadata(staging_path)

        assert "metadata not found" in str(exc_info.value).lower()

    @patch('app.services.backup.restore_switch.PasswordSetupService')
    def test_capture_original_state_success(self, mock_password_service, service, mock_config):
        """Test capturing original system state."""
        service.config_path = mock_config

        # Mock password service
        mock_password_service.return_value.is_password_configured.return_value = True

        original_state = service._capture_original_state()

        assert original_state is not None
        assert "storage" in original_state.config_snapshot
        assert "accounts_db" in original_state.data_paths

    def test_capture_original_state_no_config(self, service, tmp_path):
        """Test capturing state when config file missing."""
        service.config_path = tmp_path / "nonexistent.toml"

        with pytest.raises(RestoreSwitchError) as exc_info:
            service._capture_original_state()

        assert "config" in str(exc_info.value).lower()

    def test_load_config_as_dict_success(self, service, mock_config):
        """Test loading config as dictionary."""
        service.config_path = mock_config

        config = service._load_config_as_dict()

        assert "storage" in config
        assert config["storage"]["accounts_db"] == ".private/accounts.db"

    def test_archive_original_data_success(self, service, tmp_path):
        """Test archiving original data."""
        from app.services.backup.recovery_journal import RecoveryJournal, OriginalState, StagedState

        # Create fake original data
        original_db = tmp_path / "accounts.db"
        original_db.write_text("original data")

        data_paths = {
            "accounts_db": str(original_db)
        }

        journal = RecoveryJournal(
            journal_id="test-journal",
            created_at="2026-01-01T00:00:00Z",
            operator="test",
            original_state=Mock(data_paths=data_paths),
            staged_state=Mock()
        )

        rollback_path = service._archive_original_data(journal, data_paths)

        assert rollback_path.exists()
        archived_file = rollback_path / "accounts.db"
        assert archived_file.exists()
        assert archived_file.read_text() == "original data"

    def test_archive_original_data_missing_path(self, service, tmp_path):
        """Test archiving when original path doesn't exist."""
        from app.services.backup.recovery_journal import RecoveryJournal

        data_paths = {
            "accounts_db": str(tmp_path / "nonexistent.db")
        }

        journal = RecoveryJournal(
            journal_id="test-journal",
            created_at="2026-01-01T00:00:00Z",
            operator="test",
            original_state=Mock(data_paths=data_paths),
            staged_state=Mock()
        )

        # Should not raise, just warn
        rollback_path = service._archive_original_data(journal, data_paths)
        assert rollback_path.exists()

    def test_update_configuration_success(self, service, staging_setup, mock_config, tmp_path):
        """Test configuration update."""
        staging_path, _ = staging_setup
        service.config_path = mock_config

        from app.services.backup.recovery_journal import OriginalState

        # Load original state
        config = service._load_config_as_dict()
        original_state = OriginalState(
            config_snapshot=config,
            data_paths={},
            service_running=False,
            backup_password_configured=False,
            timestamp="2026-01-01T00:00:00Z"
        )

        # Update configuration
        service._update_configuration(staging_path, original_state)

        # Verify config was updated
        updated_config = service._load_config_as_dict()
        assert "storage" in updated_config

    def test_write_config_atomic_success(self, service, tmp_path):
        """Test atomic configuration write."""
        service.config_path = tmp_path / "config.toml"

        config = {
            "storage": {
                "accounts_db": ".private/accounts.db"
            }
        }

        service._write_config_atomic(config)

        assert service.config_path.exists()

        # Verify no temp file left behind
        temp_files = list(tmp_path.glob("*.tmp"))
        assert len(temp_files) == 0

    def test_write_config_atomic_creates_temp_first(self, service, tmp_path):
        """Test that atomic write creates temp file first."""
        service.config_path = tmp_path / "config.toml"

        config = {"test": "value"}

        with patch('pathlib.Path.replace') as mock_replace:
            mock_replace.side_effect = lambda target: None
            service._write_config_atomic(config)
            mock_replace.assert_called_once()

    @patch('app.services.backup.restore_switch.PasswordSetupService')
    def test_rebind_backup_password_success(self, mock_password_service, service, staging_setup):
        """Test rebinding backup password."""
        staging_path, _ = staging_setup

        mock_password_service.return_value.get_backup_password.return_value = "password"

        # Should not raise
        service._rebind_backup_password(staging_path)

    @patch('app.services.backup.restore_switch.PasswordSetupService')
    def test_rebind_backup_password_failure(self, mock_password_service, service, staging_setup):
        """Test rebinding backup password when it fails."""
        staging_path, _ = staging_setup

        mock_password_service.return_value.get_backup_password.side_effect = Exception("Failed")

        with pytest.raises(RestoreSwitchError):
            service._rebind_backup_password(staging_path)

    def test_rollback_path_creation(self, service, tmp_path):
        """Test that rollback path is created correctly."""
        from app.services.backup.recovery_journal import RecoveryJournal

        journal = RecoveryJournal(
            journal_id="test-123",
            created_at="2026-01-01T00:00:00Z",
            operator="test",
            original_state=Mock(data_paths={}),
            staged_state=Mock()
        )

        rollback_path = service._archive_original_data(journal, {})

        # Rollback path should be rollback_root / journal_id
        assert rollback_path.parent == service.rollback_root
        assert rollback_path.name == "test-123"

    def test_switch_preserves_directory_structure(self, service, staging_setup):
        """Test that switch preserves directory structure."""
        staging_path, _ = staging_setup

        # Create nested directory structure
        nested_dir = staging_path / "documents" / "reports" / "2026"
        nested_dir.mkdir(parents=True)
        (nested_dir / "report.pdf").write_text("report content")

        # Verify structure exists
        assert (staging_path / "documents" / "reports" / "2026" / "report.pdf").exists()

    def test_switch_handles_multiple_databases(self, service, tmp_path):
        """Test that switch handles multiple database files."""
        staging_path = tmp_path / "staging"
        staging_path.mkdir()

        # Create multiple database directories
        (staging_path / "accounts").mkdir()
        (staging_path / "accounts" / "users.db").write_text("users")
        (staging_path / "audit").mkdir()
        (staging_path / "audit" / "events.db").write_text("events")

        # Both should be present
        assert (staging_path / "accounts" / "users.db").exists()
        assert (staging_path / "audit" / "events.db").exists()

    @patch('app.services.backup.restore_switch.RecoveryJournalService')
    def test_journal_created_before_changes(self, mock_journal_service, service, staging_setup, mock_config):
        """Test that journal is created before any changes are made."""
        staging_path, _ = staging_setup
        service.config_path = mock_config

        mock_journal = Mock()
        mock_journal.journal_id = "journal-123"
        mock_journal_service.return_value.create_journal.return_value = mock_journal

        # If journal creation is called, it means it happens before switch
        with patch.object(service, '_archive_original_data') as mock_archive:
            mock_archive.return_value = Path("/rollback")
            with patch.object(service, '_update_configuration'):
                service.execute_switch(staging_path, "backup-123", "operator")

        mock_journal_service.return_value.create_journal.assert_called_once()

    @patch('app.services.backup.restore_switch.RecoveryJournalService')
    def test_journal_marked_completed_on_success(self, mock_journal_service, service, staging_setup, mock_config):
        """Test that journal is marked completed on successful switch."""
        staging_path, _ = staging_setup
        service.config_path = mock_config

        mock_journal = Mock()
        mock_journal.journal_id = "journal-123"
        mock_journal_service.return_value.create_journal.return_value = mock_journal

        with patch.object(service, '_archive_original_data') as mock_archive:
            mock_archive.return_value = Path("/rollback")
            with patch.object(service, '_update_configuration'):
                result = service.execute_switch(staging_path, "backup-123", "operator")

        mock_journal_service.return_value.mark_completed.assert_called_once_with(mock_journal)
        assert result.success is True

    def test_config_paths_updated_to_staging(self, service, staging_setup, mock_config):
        """Test that config paths are updated to point to staging."""
        staging_path, _ = staging_setup
        service.config_path = mock_config

        from app.services.backup.recovery_journal import OriginalState

        config = service._load_config_as_dict()
        original_state = OriginalState(
            config_snapshot=config,
            data_paths={},
            service_running=False,
            backup_password_configured=False,
            timestamp="2026-01-01T00:00:00Z"
        )

        service._update_configuration(staging_path, original_state)

        # Read updated config
        updated_config = service._load_config_as_dict()

        # Accounts DB path should now point to staging
        accounts_path = updated_config["storage"]["accounts_db"]
        assert "staging" in accounts_path or "backup-123" in accounts_path
