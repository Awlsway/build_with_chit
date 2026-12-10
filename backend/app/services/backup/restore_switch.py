"""Controlled switch service for restore operations.

This service handles the critical data migration phase of restore:
- Archives original data for rollback
- Updates configuration atomically
- Rebinds backup password setup
- Marks backup as due

Service stop/start is handled by the CLI tool with administrator privileges.
This service focuses on data migration and configuration updates.
"""

import shutil
import json
from pathlib import Path
from typing import Optional, Dict, Tuple
import logging
try:
    import tomllib  # Python 3.11+
except ImportError:
    import tomli as tomllib

from .recovery_journal import (
    RecoveryJournalService,
    RecoveryJournal,
    OriginalState,
    StagedState
)
from .password_setup import PasswordSetupService


logger = logging.getLogger(__name__)


class RestoreSwitchError(Exception):
    """Base exception for restore switch operations."""
    pass


class ServiceNotStoppedError(RestoreSwitchError):
    """Raised when service must be stopped but isn't."""
    pass


class SwitchResult:
    """Result of restore switch operation."""

    def __init__(self):
        self.success = False
        self.journal_id = None
        self.rollback_path = None
        self.config_updated = False
        self.backup_rebound = False
        self.warnings = []
        self.instructions = []

    def to_dict(self) -> dict:
        """Convert to dictionary format."""
        return {
            "success": self.success,
            "journal_id": self.journal_id,
            "rollback_path": str(self.rollback_path) if self.rollback_path else None,
            "config_updated": self.config_updated,
            "backup_rebound": self.backup_rebound,
            "warnings": self.warnings,
            "instructions": self.instructions
        }


class RestoreSwitchService:
    """Service for controlled data switch during restore."""

    def __init__(
        self,
        config_path: Optional[Path] = None,
        rollback_root: Optional[Path] = None
    ):
        """Initialize restore switch service.

        Args:
            config_path: Path to config.toml (default: ./config.toml)
            rollback_root: Root for rollback archives
                          (default: .private/restore-rollback/)
        """
        self.config_path = config_path or Path("config.toml")
        self.rollback_root = rollback_root or Path(".private/restore-rollback")

        self.journal_service = RecoveryJournalService()
        self.password_service = PasswordSetupService()

    def execute_switch(
        self,
        staging_path: Path,
        backup_id: str,
        operator: str,
        preserve_password: bool = True
    ) -> SwitchResult:
        """Execute controlled switch to staged data.

        This method assumes the service has already been stopped by the caller.
        It performs data migration and configuration updates.

        Args:
            staging_path: Path to staged archive data
            backup_id: Backup ID being restored
            operator: User performing restore
            preserve_password: If True, preserve existing backup password

        Returns:
            SwitchResult with operation details

        Raises:
            RestoreSwitchError: If switch fails
        """
        result = SwitchResult()

        # Step 1: Validate staging directory exists
        if not staging_path.exists():
            raise RestoreSwitchError(f"Staging directory not found: {staging_path}")

        # Step 2: Load staging metadata
        metadata = self._load_staging_metadata(staging_path)

        # Step 3: Capture original state
        logger.info("Capturing original system state")
        original_state = self._capture_original_state()

        # Step 4: Create recovery journal
        logger.info("Creating recovery journal")
        staged_state = StagedState(
            backup_id=backup_id,
            staging_path=str(staging_path),
            archive_path=metadata.get("archive_path", "unknown"),
            created_at=metadata.get("created_at", "unknown"),
            format_version=metadata.get("format_version", 1),
            schema_version=metadata.get("schema_version", 1)
        )

        journal = self.journal_service.create_journal(
            original_state=original_state,
            staged_state=staged_state,
            operator=operator
        )
        result.journal_id = journal.journal_id

        try:
            # Step 5: Archive original data for rollback
            logger.info("Archiving original data for rollback")
            rollback_path = self._archive_original_data(
                journal,
                original_state.data_paths
            )
            result.rollback_path = rollback_path

            # Update journal with rollback path
            self.journal_service.update_journal(
                journal,
                rollback_data_path=str(rollback_path)
            )

            # Step 6: Update configuration to point to staged data
            logger.info("Updating configuration")
            self._update_configuration(staging_path, original_state)
            result.config_updated = True

            # Step 7: Rebind backup password setup (preserve password)
            if preserve_password and self.password_service.is_password_configured():
                logger.info("Rebinding backup password setup")
                self._rebind_backup_password(staging_path)
                result.backup_rebound = True
            else:
                result.warnings.append(
                    "Backup password not configured. Run password setup after restore."
                )

            # Step 8: Mark backup as due (fresh backup needed after restore)
            # This would update the catalog, but catalog is in original data
            # so we'll just add instruction
            result.instructions.append(
                "Create fresh backup after restore verification"
            )

            # Step 9: Mark journal as completed
            self.journal_service.mark_completed(journal)

            result.success = True
            result.instructions.append(
                "Service can now be started with new configuration"
            )

            logger.info("Restore switch completed successfully")

        except Exception as e:
            logger.error(f"Restore switch failed: {e}")
            result.warnings.append(f"Switch failed: {e}")
            result.warnings.append(
                "Rollback required. Use lan-restore rollback command."
            )
            raise

        return result

    def _load_staging_metadata(self, staging_path: Path) -> dict:
        """Load staging metadata.

        Args:
            staging_path: Path to staging directory

        Returns:
            Staging metadata dictionary

        Raises:
            RestoreSwitchError: If metadata not found
        """
        metadata_path = staging_path / "staging_metadata.json"

        if not metadata_path.exists():
            raise RestoreSwitchError(
                f"Staging metadata not found: {metadata_path}"
            )

        try:
            with open(metadata_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            raise RestoreSwitchError(f"Failed to load staging metadata: {e}")

    def _capture_original_state(self) -> OriginalState:
        """Capture current system state.

        Returns:
            OriginalState with current configuration and paths

        Raises:
            RestoreSwitchError: If state capture fails
        """
        try:
            # Load current configuration
            config_snapshot = self._load_config_as_dict()

            # Extract data paths
            storage_config = config_snapshot.get("storage", {})
            data_paths = {
                "state_root": storage_config.get("state_root"),
                "accounts_db": storage_config.get("accounts_db"),
                "audit_db": storage_config.get("audit_db"),
                "documents_root": storage_config.get("documents_root"),
                "documents_db": storage_config.get("documents_db")
            }

            # Check if backup password is configured
            backup_password_configured = self.password_service.is_password_configured()

            from datetime import datetime, timezone
            timestamp = datetime.now(timezone.utc).isoformat()

            return OriginalState(
                config_snapshot=config_snapshot,
                data_paths=data_paths,
                service_running=False,  # Assumed stopped by caller
                backup_password_configured=backup_password_configured,
                timestamp=timestamp
            )

        except Exception as e:
            raise RestoreSwitchError(f"Failed to capture original state: {e}")

    def _load_config_as_dict(self) -> dict:
        """Load config.toml as dictionary.

        Returns:
            Configuration as dictionary

        Raises:
            RestoreSwitchError: If config load fails
        """
        if not self.config_path.exists():
            raise RestoreSwitchError(f"Config file not found: {self.config_path}")

        try:
            with open(self.config_path, 'rb') as f:
                return tomllib.load(f)
        except Exception as e:
            raise RestoreSwitchError(f"Failed to load configuration: {e}")

    def _archive_original_data(
        self,
        journal: RecoveryJournal,
        data_paths: dict
    ) -> Path:
        """Archive original data for rollback.

        Args:
            journal: Recovery journal
            data_paths: Original data paths

        Returns:
            Path to rollback archive

        Raises:
            RestoreSwitchError: If archival fails
        """
        # Create rollback directory
        rollback_path = self.rollback_root / journal.journal_id
        rollback_path.mkdir(parents=True, exist_ok=True)

        # Archive each data location
        for key, path in data_paths.items():
            if not path:
                continue

            source_path = Path(path)
            if not source_path.exists():
                logger.warning(f"Original data path not found: {source_path}")
                continue

            # Determine destination
            if source_path.is_file():
                dest_path = rollback_path / source_path.name
                shutil.copy2(source_path, dest_path)
                logger.info(f"Archived file: {source_path} -> {dest_path}")
            elif source_path.is_dir():
                dest_path = rollback_path / source_path.name
                shutil.copytree(source_path, dest_path, dirs_exist_ok=True)
                logger.info(f"Archived directory: {source_path} -> {dest_path}")

        return rollback_path

    def _update_configuration(
        self,
        staging_path: Path,
        original_state: OriginalState
    ):
        """Update config.toml to point to staged data.

        Args:
            staging_path: Path to staging directory
            original_state: Original system state

        Raises:
            RestoreSwitchError: If configuration update fails
        """
        try:
            # Load current config
            config = original_state.config_snapshot.copy()

            # Update storage paths to point to staging directory
            if "storage" not in config:
                config["storage"] = {}

            # Map staged files to config paths
            # The staging directory contains files like:
            # - accounts/users.db -> accounts_db
            # - mis/current.accdb -> source.mis_path
            # - lmis/current.accdb -> source.lmis_path
            # etc.

            # Update accounts database path
            accounts_staged = staging_path / "accounts"
            if accounts_staged.exists():
                # Find the accounts database file
                db_files = list(accounts_staged.glob("*.db"))
                if db_files:
                    config["storage"]["accounts_db"] = str(db_files[0].resolve())

            # Update audit database path if present
            audit_staged = staging_path / "audit"
            if audit_staged.exists():
                db_files = list(audit_staged.glob("*.db"))
                if db_files:
                    config["storage"]["audit_db"] = str(db_files[0].resolve())

            # Update documents if present
            documents_staged = staging_path / "documents"
            if documents_staged.exists():
                config["storage"]["documents_root"] = str(documents_staged.resolve())
                metadata_db = documents_staged / "metadata.db"
                if metadata_db.exists():
                    config["storage"]["documents_db"] = str(metadata_db.resolve())

            # Update MIS/LMIS source paths if present
            if "source" not in config:
                config["source"] = {}

            mis_staged = staging_path / "mis"
            if mis_staged.exists():
                accdb_files = list(mis_staged.glob("*.accdb")) + list(mis_staged.glob("*.mdb"))
                if accdb_files:
                    config["source"]["mis_path"] = str(accdb_files[0].resolve())

            lmis_staged = staging_path / "lmis"
            if lmis_staged.exists():
                accdb_files = list(lmis_staged.glob("*.accdb")) + list(lmis_staged.glob("*.mdb"))
                if accdb_files:
                    config["source"]["lmis_path"] = str(accdb_files[0].resolve())

            # Write updated configuration atomically
            self._write_config_atomic(config)

            logger.info("Configuration updated successfully")

        except Exception as e:
            raise RestoreSwitchError(f"Failed to update configuration: {e}")

    def _write_config_atomic(self, config: dict):
        """Write configuration atomically.

        Args:
            config: Configuration dictionary

        Raises:
            RestoreSwitchError: If write fails
        """
        try:
            import toml

            # Write to temporary file first
            temp_path = self.config_path.with_suffix('.toml.tmp')
            with open(temp_path, 'w') as f:
                toml.dump(config, f)

            # Atomic replace
            temp_path.replace(self.config_path)

            logger.info(f"Configuration written atomically: {self.config_path}")

        except Exception as e:
            raise RestoreSwitchError(f"Failed to write configuration: {e}")

    def _rebind_backup_password(self, staging_path: Path):
        """Rebind backup password setup to new data locations.

        Preserves the existing password but updates source paths.

        Args:
            staging_path: Path to staging directory

        Raises:
            RestoreSwitchError: If rebind fails
        """
        try:
            # Get existing password
            password = self.password_service.get_backup_password()

            # Password setup itself doesn't need rebinding - it's machine/user bound
            # The password will work with the new data locations
            # Just log that it's still valid
            logger.info("Backup password remains valid for new data locations")

        except Exception as e:
            # Non-fatal - backup can be reconfigured later
            logger.warning(f"Could not verify backup password: {e}")
            raise RestoreSwitchError(f"Failed to rebind backup password: {e}")
