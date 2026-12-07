"""Document storage initialization and schema management.

Phase 7 WP-07E: Document management foundation.
Filesystem-based storage with SQLite metadata.
"""
import sqlite3
from pathlib import Path
from typing import Optional


class SchemaVersion:
    """Document storage schema version constants."""
    DOCUMENTS_V1 = 1  # Initial schema: documents table with FTS


def init_documents_storage(documents_root: Path, db_path: Path) -> None:
    """Initialize document storage with filesystem and metadata database.

    Creates:
    - Document root directory structure
    - Metadata database with schema versioning
    - Documents table with indexes
    - Full-text search table

    Args:
        documents_root: Root directory for document file storage
        db_path: Path to documents metadata.db

    Raises:
        RuntimeError: If existing schema is newer than supported version
    """
    # Create directory structure
    documents_root.mkdir(parents=True, exist_ok=True)
    (documents_root / 'files').mkdir(exist_ok=True)

    # Ensure parent directory exists for database
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        # Check existing schema version
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'"
        )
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

                if existing_version > SchemaVersion.DOCUMENTS_V1:
                    raise RuntimeError(
                        f'Documents database schema v{existing_version} is newer than supported '
                        f'v{SchemaVersion.DOCUMENTS_V1}. Cannot downgrade. '
                        f'Use newer application version or restore from backup.'
                    )

                # Already at v1 - nothing to do
                return

        # Initialize fresh schema v1
        conn.execute('''
            CREATE TABLE IF NOT EXISTS schema_version (
                version INTEGER NOT NULL,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Create documents table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                category TEXT NOT NULL CHECK(category IN ('reports','policies','forms','other')),
                description TEXT,
                uploader TEXT NOT NULL,
                upload_date TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                mime_type TEXT NOT NULL,
                storage_path TEXT NOT NULL,
                tags TEXT,
                deleted INTEGER NOT NULL DEFAULT 0,
                deleted_at TEXT,
                deleted_by TEXT
            )
        ''')

        # Create indexes for efficient querying
        conn.execute('CREATE INDEX IF NOT EXISTS idx_category ON documents(category)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_uploader ON documents(uploader)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_upload_date ON documents(upload_date)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_deleted ON documents(deleted)')

        # Create full-text search table
        conn.execute('''
            CREATE VIRTUAL TABLE IF NOT EXISTS documents_fts USING fts5(
                filename,
                description,
                tags,
                content='documents',
                content_rowid=rowid
            )
        ''')

        # Create triggers to keep FTS in sync
        conn.execute('''
            CREATE TRIGGER IF NOT EXISTS documents_ai AFTER INSERT ON documents BEGIN
                INSERT INTO documents_fts(rowid, filename, description, tags)
                VALUES (new.rowid, new.filename, new.description, new.tags);
            END
        ''')

        conn.execute('''
            CREATE TRIGGER IF NOT EXISTS documents_ad AFTER DELETE ON documents BEGIN
                DELETE FROM documents_fts WHERE rowid = old.rowid;
            END
        ''')

        conn.execute('''
            CREATE TRIGGER IF NOT EXISTS documents_au AFTER UPDATE ON documents BEGIN
                UPDATE documents_fts SET
                    filename = new.filename,
                    description = new.description,
                    tags = new.tags
                WHERE rowid = new.rowid;
            END
        ''')

        # Record schema version
        conn.execute('INSERT INTO schema_version (version) VALUES (?)', (SchemaVersion.DOCUMENTS_V1,))
        conn.commit()
    finally:
        conn.close()


def get_documents_db_connection(db_path: Path) -> sqlite3.Connection:
    """Get a connection to the documents metadata database.

    Args:
        db_path: Path to documents metadata.db

    Returns:
        SQLite connection with row_factory set to sqlite3.Row
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def get_schema_version(db_path: Path) -> Optional[int]:
    """Get current schema version from documents database.

    Args:
        db_path: Path to database file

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
