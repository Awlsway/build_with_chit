"""Rollback service for restore operations.

This service handles rollback when a restore fails or needs to be undone:
- Reads recovery journal
- Stops service if needed
- Restores original configuration
- Restores original data
- Removes staged data
- Restarts service in original state
- Preserves rollback journal as evidence

This is the safety net for the entire restore process.
"""

import shutil
import json
from pathlib import Path
from typing import Optional
import logging
try:
    import tomllib  # Python 3.11+
except ImportError:
    import tomli as tomllib

from .recovery_journal import RecoveryJournalService, RecoveryJournal


logger = logging.getLogger(__name__)


class RestoreRollbackError(Exception):
    """Base exception for restore rollback operations."""
    pass


class RollbackResult:
    """Result of rollback operation."""

    def __init__(self):
        self.success = False
        self.config_restored = False
        self.data_restored = False
        self.staging_removed = False
        self.warnings = []
        self.preserved_journal_path = None

    def to_dict(self) -> dict:
        """Convert to dictionary format."""
        return {
            "success": self.success,
            "config_restored": self.config_restored,
            "data_restored": self.data_restored,
            "staging_removed": self.staging_removed,
            "warnings": self.warnings,
            "preserved_journal_path": str(self.preserved_journal_path) if self.preserved_journal_path else None
        }


class RestoreRollbackService:
    """Service for rolling back failed restore operations."""

    def __init__(self, config_path: Optional[Path] = None):
        """Initialize restore rollback service.

        Args:
            config_path: Path to config.toml (default: ./config.toml)
        """
        self.config_path = config_path or Path("config.toml")
        self.journal_service = RecoveryJournalService()

    def execute_rollback(
        self,
        preserve_failed_staging: bool = True
    ) -> RollbackResult:
        """Execute rollback to original state.

        This method assumes the service has already been stopped by the caller.

        Args:
            preserve_failed_staging: If True, preserve failed staging for investigation

        Returns:
            RollbackResult with rollback details

        Raises:
            RestoreRollbackError: If rollback fails
        """
        result = RollbackResult()

        # Step 1: Load recovery journal
        logger.info("Loading recovery journal")
        journal = self.journal_service.load_journal()

        if not journal:
            raise RestoreRollbackError(
                "No recovery journal found. Cannot rollback without journal."
            )

        try:
            # Step 2: Restore original configuration
            logger.info("Restoring original configuration")
            self._restore_configuration(journal)
            result.config_restored = True

            # Step 3: Restore original data from rollback archive
            logger.info("Restoring original data")
            self._restore_original_data(journal)
            result.data_restored = True

            # Step 4: Handle staged data
            if preserve_failed_staging:
                logger.info("Preserving failed staging directory for investigation")
                preserved_path = self._preserve_failed_staging(journal)
                result.warnings.append(
                    f"Failed staging preserved at: {preserved_path}"
                )
            else:
                logger.info("Removing staged data")
                self._remove_staging(journal)
                result.staging_removed = True

            # Step 5: Preserve recovery journal as evidence
            logger.info("Preserving recovery journal")
            preserved_journal = self._preserve_journal(journal)
            result.preserved_journal_path = preserved_journal

            # Step 6: Remove active journal (rollback complete)
            self.journal_service.remove_journal()

            result.success = True
            logger.info("Rollback completed successfully")

        except Exception as e:
            logger.error(f"Rollback failed: {e}")
            result.warnings.append(f"Rollback error: {e}")
            raise RestoreRollbackError(f"Rollback failed: {e}")

        return result

    def _restore_configuration(self, journal: RecoveryJournal):
        """Restore original configuration from journal.

        Args:
            journal: Recovery journal with original state

        Raises:
            RestoreRollbackError: If configuration restore fails
        """
        try:
            # Get original configuration
            original_config = journal.original_state.config_snapshot

            # Write configuration atomically
            self._write_config_atomic(original_config)

            logger.info("Configuration restored successfully")

        except Exception as e:
            raise RestoreRollbackError(f"Failed to restore configuration: {e}")

    def _restore_original_data(self, journal: RecoveryJournal):
        """Restore original data from rollback archive.

        Args:
            journal: Recovery journal

        Raises:
            RestoreRollbackError: If data restore fails
        """
        if not journal.rollback_data_path:
            logger.warning("No rollback data path in journal")
            return

        rollback_path = Path(journal.rollback_data_path)

        if not rollback_path.exists():
            raise RestoreRollbackError(
                f"Rollback data not found: {rollback_path}"
            )

        try:
            # Restore each archived item
            for item in rollback_path.iterdir():
                # Determine original location from journal
                original_paths = journal.original_state.data_paths

                # Try to match archived item to original path
                dest_path = self._find_original_path(item, original_paths)

                if not dest_path:
                    logger.warning(f"Could not determine original location for: {item}")
                    continue

                # Remove current (staged) data
                if dest_path.exists():
                    if dest_path.is_file():
                        dest_path.unlink()
                    elif dest_path.is_dir():
                        shutil.rmtree(dest_path)

                # Restore from rollback
                if item.is_file():
                    shutil.copy2(item, dest_path)
                    logger.info(f"Restored file: {item} -> {dest_path}")
                elif item.is_dir():
                    shutil.copytree(item, dest_path)
                    logger.info(f"Restored directory: {item} -> {dest_path}")

            logger.info("Original data restored successfully")

        except Exception as e:
            raise RestoreRollbackError(f"Failed to restore original data: {e}")

    def _find_original_path(
        self,
        archived_item: Path,
        original_paths: dict
    ) -> Optional[Path]:
        """Find original path for archived item.

        Args:
            archived_item: Archived file/directory
            original_paths: Dictionary of original paths

        Returns:
            Original path if found, None otherwise
        """
        # Match by name
        item_name = archived_item.name

        for key, path_str in original_paths.items():
            if not path_str:
                continue

            path = Path(path_str)

            # Match by filename or directory name
            if path.name == item_name or path.stem == item_name:
                return path

        return None

    def _remove_staging(self, journal: RecoveryJournal):
        """Remove staging directory.

        Args:
            journal: Recovery journal

        Raises:
            RestoreRollbackError: If removal fails
        """
        staging_path = Path(journal.staged_state.staging_path)

        if not staging_path.exists():
            logger.info(f"Staging directory already removed: {staging_path}")
            return

        try:
            shutil.rmtree(staging_path)
            logger.info(f"Removed staging directory: {staging_path}")
        except Exception as e:
            raise RestoreRollbackError(f"Failed to remove staging: {e}")

    def _preserve_failed_staging(self, journal: RecoveryJournal) -> Path:
        """Preserve failed staging for investigation.

        Args:
            journal: Recovery journal

        Returns:
            Path to preserved staging

        Raises:
            RestoreRollbackError: If preservation fails
        """
        staging_path = Path(journal.staged_state.staging_path)

        if not staging_path.exists():
            logger.warning(f"Staging directory not found: {staging_path}")
            return staging_path

        try:
            # Rename to include "failed" marker
            preserved_path = staging_path.parent / f"{staging_path.name}_failed"

            if preserved_path.exists():
                shutil.rmtree(preserved_path)

            staging_path.rename(preserved_path)

            logger.info(f"Preserved failed staging: {preserved_path}")
            return preserved_path

        except Exception as e:
            raise RestoreRollbackError(f"Failed to preserve staging: {e}")

    def _preserve_journal(self, journal: RecoveryJournal) -> Path:
        """Preserve recovery journal as evidence.

        Args:
            journal: Recovery journal

        Returns:
            Path to preserved journal

        Raises:
            RestoreRollbackError: If preservation fails
        """
        try:
            # Create rollback evidence directory
            evidence_dir = Path(".private/rollback-evidence")
            evidence_dir.mkdir(parents=True, exist_ok=True)

            # Save journal with timestamp
            from datetime import datetime, timezone
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            preserved_path = evidence_dir / f"journal_{journal.journal_id}_{timestamp}.json"

            with open(preserved_path, 'w') as f:
                json.dump(journal.to_dict(), f, indent=2)

            logger.info(f"Preserved journal: {preserved_path}")
            return preserved_path

        except Exception as e:
            raise RestoreRollbackError(f"Failed to preserve journal: {e}")

    def _write_config_atomic(self, config: dict):
        """Write configuration atomically.

        Args:
            config: Configuration dictionary

        Raises:
            RestoreRollbackError: If write fails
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
            raise RestoreRollbackError(f"Failed to write configuration: {e}")

    def get_rollback_status(self) -> Optional[dict]:
        """Get status of pending rollback.

        Returns:
            Rollback status dictionary if journal exists, None otherwise
        """
        journal = self.journal_service.load_journal()

        if not journal:
            return None

        return {
            "journal_exists": True,
            "journal_id": journal.journal_id,
            "created_at": journal.created_at,
            "operator": journal.operator,
            "restore_completed": journal.restore_completed,
            "backup_id": journal.staged_state.backup_id,
            "rollback_data_available": bool(journal.rollback_data_path)
        }
