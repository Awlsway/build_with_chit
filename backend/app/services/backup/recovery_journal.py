"""Recovery journal for restore operations.

The recovery journal records all state before a restore operation, allowing
safe rollback if the restore fails or needs to be undone. It stores:
- Original configuration
- Original data paths
- Service state
- Staged paths
- Rollback instructions

Journal Location: .private/restore-journal.json
"""

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional, Dict
from datetime import datetime, timezone
import logging


logger = logging.getLogger(__name__)


@dataclass
class OriginalState:
    """Original system state before restore."""
    config_snapshot: dict  # Complete config.toml as dict
    data_paths: dict  # Original data directory paths
    service_running: bool  # Whether service was running
    backup_password_configured: bool  # Whether backup password was set
    timestamp: str  # When state was captured


@dataclass
class StagedState:
    """Staged archive state."""
    backup_id: str
    staging_path: str
    archive_path: str
    created_at: str  # When archive was created
    format_version: int
    schema_version: int


@dataclass
class RecoveryJournal:
    """Complete recovery journal for restore operation."""
    journal_id: str  # Unique journal identifier
    created_at: str  # When journal was created
    operator: str  # User who performed restore
    original_state: OriginalState
    staged_state: StagedState
    rollback_data_path: Optional[str] = None  # Where original data was archived
    restore_completed: bool = False
    restore_completed_at: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "journal_id": self.journal_id,
            "created_at": self.created_at,
            "operator": self.operator,
            "original_state": asdict(self.original_state),
            "staged_state": asdict(self.staged_state),
            "rollback_data_path": self.rollback_data_path,
            "restore_completed": self.restore_completed,
            "restore_completed_at": self.restore_completed_at
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'RecoveryJournal':
        """Parse from dictionary."""
        return cls(
            journal_id=data["journal_id"],
            created_at=data["created_at"],
            operator=data["operator"],
            original_state=OriginalState(**data["original_state"]),
            staged_state=StagedState(**data["staged_state"]),
            rollback_data_path=data.get("rollback_data_path"),
            restore_completed=data.get("restore_completed", False),
            restore_completed_at=data.get("restore_completed_at")
        )


class RecoveryJournalService:
    """Service for managing recovery journals."""

    def __init__(self, journal_path: Optional[Path] = None):
        """Initialize recovery journal service.

        Args:
            journal_path: Path to journal file
                         (default: .private/restore-journal.json)
        """
        if journal_path is None:
            self.journal_path = Path(".private/restore-journal.json")
        else:
            self.journal_path = Path(journal_path)

    def create_journal(
        self,
        original_state: OriginalState,
        staged_state: StagedState,
        operator: str
    ) -> RecoveryJournal:
        """Create new recovery journal.

        Args:
            original_state: Original system state
            staged_state: Staged archive state
            operator: User performing restore

        Returns:
            New RecoveryJournal instance

        Raises:
            Exception: If journal already exists
        """
        if self.journal_path.exists():
            raise Exception(
                f"Recovery journal already exists: {self.journal_path}. "
                "Complete or rollback existing restore first."
            )

        # Generate journal ID
        import uuid
        journal_id = str(uuid.uuid4())

        # Create journal
        journal = RecoveryJournal(
            journal_id=journal_id,
            created_at=self._get_timestamp(),
            operator=operator,
            original_state=original_state,
            staged_state=staged_state
        )

        # Save to disk
        self._save_journal(journal)

        logger.info(f"Created recovery journal: {journal_id}")
        return journal

    def load_journal(self) -> Optional[RecoveryJournal]:
        """Load existing recovery journal.

        Returns:
            RecoveryJournal if exists, None otherwise
        """
        if not self.journal_path.exists():
            return None

        try:
            with open(self.journal_path, 'r') as f:
                data = json.load(f)

            journal = RecoveryJournal.from_dict(data)
            logger.info(f"Loaded recovery journal: {journal.journal_id}")
            return journal

        except Exception as e:
            logger.error(f"Failed to load recovery journal: {e}")
            raise

    def update_journal(
        self,
        journal: RecoveryJournal,
        **updates
    ) -> RecoveryJournal:
        """Update recovery journal with new information.

        Args:
            journal: Journal to update
            **updates: Fields to update

        Returns:
            Updated journal
        """
        # Update fields
        for key, value in updates.items():
            if hasattr(journal, key):
                setattr(journal, key, value)

        # Save updated journal
        self._save_journal(journal)

        logger.info(f"Updated recovery journal: {journal.journal_id}")
        return journal

    def mark_completed(self, journal: RecoveryJournal) -> RecoveryJournal:
        """Mark restore as completed.

        Args:
            journal: Journal to mark complete

        Returns:
            Updated journal
        """
        journal.restore_completed = True
        journal.restore_completed_at = self._get_timestamp()

        self._save_journal(journal)
        logger.info(f"Marked journal as completed: {journal.journal_id}")

        return journal

    def remove_journal(self) -> bool:
        """Remove recovery journal.

        Returns:
            True if journal was removed, False if didn't exist
        """
        if not self.journal_path.exists():
            return False

        try:
            self.journal_path.unlink()
            logger.info(f"Removed recovery journal: {self.journal_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to remove journal: {e}")
            raise

    def _save_journal(self, journal: RecoveryJournal):
        """Save journal to disk.

        Args:
            journal: Journal to save
        """
        # Ensure parent directory exists
        self.journal_path.parent.mkdir(parents=True, exist_ok=True)

        # Write journal
        with open(self.journal_path, 'w') as f:
            json.dump(journal.to_dict(), f, indent=2)

    def _get_timestamp(self) -> str:
        """Get current timestamp in ISO 8601 format."""
        return datetime.now(timezone.utc).isoformat()
