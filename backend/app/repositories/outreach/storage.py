"""Outreach storage initialization and management.

Provides database initialization, schema version management, and connection utilities
for the Outreach SQLite database.
"""
import sqlite3
from pathlib import Path
from typing import Optional, Tuple

from .constants import OutreachSchemaVersion
from .schema import create_schema_v1, enable_wal_mode, enable_foreign_keys


class OutreachStorageRepository:
    """Outreach storage initialization and schema management."""

    def __init__(self, db_path: Path):
        """Initialize storage repository.

        Args:
            db_path: Path to outreach.db
        """
        self.db_path = db_path

    def initialize(self) -> None:
        """Initialize or validate Outreach database.

        - Creates database if missing
        - Enables WAL mode
        - Creates schema v1 if fresh
        - Validates existing schema version
        - Rejects newer unsupported schemas

        Raises:
            RuntimeError: If schema is newer than supported or corrupted
        """
        # Ensure parent directory exists
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(self.db_path)
        try:
            # Check if schema version table exists
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='outreach_schema_version'"
            )
            schema_exists = cursor.fetchone() is not None

            if schema_exists:
                # Validate existing schema version
                cursor = conn.execute(
                    "SELECT version FROM outreach_schema_version ORDER BY applied_at DESC LIMIT 1"
                )
                row = cursor.fetchone()

                if row:
                    existing_version = row[0]

                    # Validate version is supported
                    if existing_version < 1:
                        raise RuntimeError(
                            f'Invalid Outreach schema version {existing_version}. Minimum supported version is 1.'
                        )

                    if existing_version > OutreachSchemaVersion.V1:
                        raise RuntimeError(
                            f'Outreach database schema v{existing_version} is newer than supported v{OutreachSchemaVersion.V1}. '
                            f'Cannot downgrade. Use newer application version or restore from backup.'
                        )

                    # Schema is at v1 - nothing to do
                    # Enable WAL mode (idempotent)
                    enable_wal_mode(conn)
                    return

            # Fresh database - create schema v1
            # Temporarily disable foreign keys during schema creation
            conn.execute('PRAGMA foreign_keys=OFF')

            # Enable WAL mode before creating tables
            enable_wal_mode(conn)

            # Create all tables
            create_schema_v1(conn)

            # Enable foreign keys for all future connections
            enable_foreign_keys(conn)

        finally:
            conn.close()

    def get_schema_version(self) -> Optional[int]:
        """Get current schema version from database.

        Returns:
            Schema version number, or None if schema_version table doesn't exist
        """
        if not self.db_path.exists():
            return None

        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='outreach_schema_version'"
            )
            if not cursor.fetchone():
                return None

            cursor = conn.execute(
                "SELECT version FROM outreach_schema_version ORDER BY version DESC LIMIT 1"
            )
            row = cursor.fetchone()
            return row[0] if row else None

        finally:
            conn.close()

    def check_integrity(self) -> Tuple[bool, str]:
        """Run PRAGMA integrity_check on database.

        Returns:
            Tuple of (is_ok, result_message)
        """
        if not self.db_path.exists():
            return (False, 'Database file does not exist')

        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.execute('PRAGMA integrity_check')
            result = cursor.fetchone()

            if result and result[0] == 'ok':
                return (True, 'ok')
            else:
                return (False, result[0] if result else 'Unknown error')

        except sqlite3.Error as e:
            return (False, f'Integrity check failed: {e}')

        finally:
            conn.close()

    def checkpoint_wal(self) -> None:
        """Checkpoint WAL to main database file.

        This is typically called before creating a backup to ensure
        all data is in the main database file.
        """
        if not self.db_path.exists():
            return

        conn = sqlite3.connect(self.db_path)
        try:
            # PRAGMA wal_checkpoint(RESTART) flushes WAL and resets it
            conn.execute('PRAGMA wal_checkpoint(RESTART)')
            conn.commit()

        finally:
            conn.close()

    def get_connection(self) -> sqlite3.Connection:
        """Get database connection with proper configuration.

        Returns:
            Connection with:
            - Foreign keys enabled
            - Row factory set for dict-like access
            - WAL mode (already set at database level)

        Raises:
            RuntimeError: If database not initialized
        """
        if not self.db_path.exists():
            raise RuntimeError(
                f'Outreach database not initialized: {self.db_path}'
            )

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row

        # Enable foreign keys for this connection
        conn.execute('PRAGMA foreign_keys=ON')

        return conn


def init_outreach_db(db_path: Path) -> None:
    """Initialize Outreach database (convenience function).

    Args:
        db_path: Path to outreach.db

    Raises:
        RuntimeError: If schema validation fails
    """
    storage = OutreachStorageRepository(db_path)
    storage.initialize()
