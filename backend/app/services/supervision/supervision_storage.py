"""Supervision storage initialization and schema management.

Follows Phase 2 storage pattern with schema versioning.
"""
import sqlite3
from pathlib import Path
from typing import Optional


class SupervisionSchemaVersion:
    """Schema version constants."""
    V1 = 1  # Initial schema: drafts + action items
    V2 = 2  # WP-07I: Add comments table and issue workflow


def init_supervision_db(db_path: Path) -> None:
    """Initialize supervision database with schema versioning.

    Args:
        db_path: Path to supervision.db

    Raises:
        RuntimeError: If existing schema is newer than supported version
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        # Check existing schema version
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'"
        )
        if cursor.fetchone():
            # Schema exists - check version
            cursor = conn.execute(
                "SELECT version FROM schema_version ORDER BY applied_at DESC LIMIT 1"
            )
            row = cursor.fetchone()
            if row:
                existing_version = row[0]

                # Validate version is supported
                if existing_version < 1:
                    raise RuntimeError(
                        f'Invalid schema version {existing_version}. Minimum supported version is 1.'
                    )

                if existing_version > SupervisionSchemaVersion.V2:
                    raise RuntimeError(
                        f'Supervision database schema v{existing_version} is newer than supported v{SupervisionSchemaVersion.V2}. '
                        f'Cannot downgrade. Use newer application version or restore from backup.'
                    )

                # Upgrade from v1 to v2 if needed
                if existing_version == SupervisionSchemaVersion.V1:
                    _migrate_v1_to_v2(conn)
                    return

                # Already at v2 - nothing to do
                return

        # Initialize fresh schema v1
        conn.execute('''
            CREATE TABLE IF NOT EXISTS schema_version (
                version INTEGER NOT NULL,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Create supervision_drafts table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS supervision_drafts (
                id TEXT PRIMARY KEY,
                supervisor TEXT NOT NULL,
                supervisee TEXT NOT NULL,
                visit_date TEXT NOT NULL,
                facility TEXT NOT NULL,
                topics_covered TEXT,
                observations TEXT,
                strengths TEXT,
                areas_for_improvement TEXT,
                status TEXT NOT NULL DEFAULT 'draft',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                issued_at TEXT,
                CHECK(status IN ('draft', 'issued'))
            )
        ''')

        # Create supervision_action_items table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS supervision_action_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                draft_id TEXT NOT NULL,
                description TEXT NOT NULL,
                due_date TEXT,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                FOREIGN KEY (draft_id) REFERENCES supervision_drafts(id) ON DELETE CASCADE,
                CHECK(status IN ('pending', 'completed', 'cancelled'))
            )
        ''')

        # Create indexes
        conn.execute('CREATE INDEX IF NOT EXISTS idx_supervision_status ON supervision_drafts(status)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_supervision_supervisee ON supervision_drafts(supervisee)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_supervision_supervisor ON supervision_drafts(supervisor)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_supervision_visit_date ON supervision_drafts(visit_date)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_action_items_draft ON supervision_action_items(draft_id)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_action_items_status ON supervision_action_items(status)')

        # Create supervision_comments table (v2)
        conn.execute('''
            CREATE TABLE IF NOT EXISTS supervision_comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                draft_id TEXT NOT NULL,
                author TEXT NOT NULL,
                comment_text TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (draft_id) REFERENCES supervision_drafts(id) ON DELETE CASCADE
            )
        ''')

        # Create comment indexes
        conn.execute('CREATE INDEX IF NOT EXISTS idx_comments_draft ON supervision_comments(draft_id)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_comments_author ON supervision_comments(author)')

        # Record schema version as v2 (fresh install goes straight to v2)
        conn.execute('INSERT INTO schema_version (version) VALUES (?)', (SupervisionSchemaVersion.V2,))
        conn.commit()

    finally:
        conn.close()


def _migrate_v1_to_v2(conn: sqlite3.Connection) -> None:
    """Migrate supervision database from v1 to v2.

    Adds comments table for WP-07I.

    Args:
        conn: Active database connection (will be committed by caller)
    """
    # Create supervision_comments table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS supervision_comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            draft_id TEXT NOT NULL,
            author TEXT NOT NULL,
            comment_text TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (draft_id) REFERENCES supervision_drafts(id) ON DELETE CASCADE
        )
    ''')

    # Create comment indexes
    conn.execute('CREATE INDEX IF NOT EXISTS idx_comments_draft ON supervision_comments(draft_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_comments_author ON supervision_comments(author)')

    # Record v2 migration
    conn.execute('INSERT INTO schema_version (version) VALUES (?)', (SupervisionSchemaVersion.V2,))
    conn.commit()


def get_schema_version(db_path: Path) -> Optional[int]:
    """Get current schema version from supervision database.

    Args:
        db_path: Path to supervision.db

    Returns:
        Schema version number, or None if schema_version table doesn't exist
    """
    if not db_path.exists():
        return None

    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'"
        )
        if not cursor.fetchone():
            return None

        cursor = conn.execute("SELECT version FROM schema_version ORDER BY version DESC LIMIT 1")
        row = cursor.fetchone()
        return row[0] if row else None
    finally:
        conn.close()
