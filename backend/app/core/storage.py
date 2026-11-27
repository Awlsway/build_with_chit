"""Storage initialization and schema version management.

Writable stores persist across restart. Fresh initialization does not reset existing data.
Unsupported newer schemas must not be overwritten or silently downgraded.
"""
import sqlite3
from pathlib import Path
from typing import Optional


class SchemaVersion:
    """Schema version constants."""
    ACCOUNTS_V1 = 1  # Initial schema: username, hash, role
    ACCOUNTS_V2 = 2  # Added: active column for soft delete


def migrate_accounts_v1_to_v2(conn: sqlite3.Connection) -> None:
    """Migrate accounts database from v1 to v2.

    Adds active column for soft delete (Phase 3 decision #8).
    """
    # Validate users table exists before migration
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
    if not cursor.fetchone():
        raise RuntimeError('Cannot migrate: users table is missing from v1 schema')

    # Add active column (default 1 = active)
    conn.execute('ALTER TABLE users ADD COLUMN active INTEGER NOT NULL DEFAULT 1')

    # Update schema version
    conn.execute('INSERT INTO schema_version (version) VALUES (?)', (SchemaVersion.ACCOUNTS_V2,))
    conn.commit()


def init_accounts_db(db_path: Path) -> None:
    """Initialize accounts database with schema version tracking.

    Args:
        db_path: Path to accounts.db

    Raises:
        RuntimeError: If existing schema is newer than supported version or invalid
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        # Check existing schema version
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'")
        if cursor.fetchone():
            # Schema exists - check version
            cursor = conn.execute("SELECT version FROM schema_version ORDER BY applied_at DESC LIMIT 1")
            row = cursor.fetchone()
            if row:
                existing_version = row[0]

                # Validate version is supported
                if existing_version < 1:
                    raise RuntimeError(
                        f'Invalid schema version {existing_version}. Minimum supported version is 1.'
                    )

                if existing_version > SchemaVersion.ACCOUNTS_V2:
                    raise RuntimeError(
                        f'Accounts database schema v{existing_version} is newer than supported v{SchemaVersion.ACCOUNTS_V2}. '
                        f'Cannot downgrade. Use newer application version or restore from backup.'
                    )

                # Run migrations if needed
                if existing_version == SchemaVersion.ACCOUNTS_V1:
                    # Migrate v1 -> v2
                    migrate_accounts_v1_to_v2(conn)
                    return

                # Already at v2 - nothing to do
                return

        # Initialize fresh schema v2
        conn.execute('''
            CREATE TABLE IF NOT EXISTS schema_version (
                version INTEGER NOT NULL,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Create accounts table with active column (v2 schema)
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY NOT NULL,
                hash BLOB NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('admin','officer','guest')),
                active INTEGER NOT NULL DEFAULT 1
            )
        ''')

        # Record schema version
        conn.execute('INSERT INTO schema_version (version) VALUES (?)', (SchemaVersion.ACCOUNTS_V2,))
        conn.commit()
    finally:
        conn.close()


def get_schema_version(db_path: Path) -> Optional[int]:
    """Get current schema version from database.

    Args:
        db_path: Path to database file

    Returns:
        Schema version number, or None if schema_version table doesn't exist
    """
    if not db_path.exists():
        return None

    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'")
        if not cursor.fetchone():
            return None

        cursor = conn.execute("SELECT version FROM schema_version ORDER BY applied_at DESC LIMIT 1")
        row = cursor.fetchone()
        return row[0] if row else None
    finally:
        conn.close()
