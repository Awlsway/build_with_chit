"""Tests for storage initialization and schema versioning."""
import sqlite3
import tempfile
from pathlib import Path
import pytest

from backend.app.core.storage import (
    init_accounts_db, get_schema_version, SchemaVersion
)


def test_init_fresh_accounts_db(tmp_path):
    """Test initializing fresh accounts database."""
    db_path = tmp_path / 'accounts.db'

    init_accounts_db(db_path)

    # Verify database exists
    assert db_path.exists()

    # Verify schema version table
    version = get_schema_version(db_path)
    assert version == SchemaVersion.ACCOUNTS_V3  # Phase 3 WP-03E: now creates v3 by default

    # Verify users table exists (Phase 1 schema name)
    conn = sqlite3.connect(db_path)
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
    assert cursor.fetchone() is not None

    # Phase 3 WP-03E: Verify active column exists (v2+)
    cursor = conn.execute("PRAGMA table_info(users)")
    columns = [row[1] for row in cursor.fetchall()]
    assert 'active' in columns

    # Phase 3 WP-03E: Verify permissions tables exist (v3)
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='permissions'")
    assert cursor.fetchone() is not None
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='role_permissions'")
    assert cursor.fetchone() is not None

    conn.close()


def test_init_existing_accounts_db_same_version(tmp_path):
    """Test initializing database that already exists with same schema version."""
    db_path = tmp_path / 'accounts.db'

    # Initialize first time
    init_accounts_db(db_path)

    # Add test data
    conn = sqlite3.connect(db_path)
    conn.execute("INSERT INTO users (username, hash, role) VALUES (?, ?, ?)",
                 ('testuser', b'hash123', 'admin'))
    conn.commit()
    conn.close()

    # Initialize again - should not reset data
    init_accounts_db(db_path)

    # Verify data still exists
    conn = sqlite3.connect(db_path)
    cursor = conn.execute("SELECT username FROM users WHERE username='testuser'")
    assert cursor.fetchone() is not None
    conn.close()


def test_init_accounts_db_creates_parent_dirs(tmp_path):
    """Test that parent directories are created if needed."""
    db_path = tmp_path / 'subdir1' / 'subdir2' / 'accounts.db'

    init_accounts_db(db_path)

    assert db_path.exists()
    assert db_path.parent.exists()


def test_get_schema_version_nonexistent_db(tmp_path):
    """Test getting schema version from nonexistent database."""
    db_path = tmp_path / 'nonexistent.db'
    version = get_schema_version(db_path)
    assert version is None


def test_get_schema_version_no_schema_table(tmp_path):
    """Test getting schema version from database without schema_version table."""
    db_path = tmp_path / 'old.db'

    # Create database without schema_version table
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE dummy (id INTEGER)")
    conn.close()

    version = get_schema_version(db_path)
    assert version is None


def test_invalid_schema_version_rejected(tmp_path):
    """Test that schema version 0 or negative is rejected."""
    db_path = tmp_path / 'accounts.db'

    # Create database with invalid schema version 0
    conn = sqlite3.connect(db_path)
    conn.execute('''
        CREATE TABLE schema_version (
            version INTEGER NOT NULL,
            applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('INSERT INTO schema_version (version) VALUES (0)')
    conn.commit()
    conn.close()

    # Should raise error about invalid version
    with pytest.raises(RuntimeError, match='Invalid schema version.*Minimum supported version is 1'):
        init_accounts_db(db_path)


def test_missing_users_table_with_version_1(tmp_path):
    """Test that version 1 without users table is rejected."""
    db_path = tmp_path / 'accounts.db'

    # Create database with version 1 but no users table
    conn = sqlite3.connect(db_path)
    conn.execute('''
        CREATE TABLE schema_version (
            version INTEGER NOT NULL,
            applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('INSERT INTO schema_version (version) VALUES (1)')
    conn.commit()
    conn.close()

    # Should raise error about missing users table
    with pytest.raises(RuntimeError, match='users table is missing'):
        init_accounts_db(db_path)


def test_accounts_table_schema(tmp_path):
    """Test that users table has correct schema."""
    db_path = tmp_path / 'accounts.db'
    init_accounts_db(db_path)

    conn = sqlite3.connect(db_path)
    cursor = conn.execute("PRAGMA table_info(users)")
    columns = {row[1]: row[2] for row in cursor.fetchall()}

    assert 'username' in columns
    assert 'hash' in columns
    assert 'role' in columns

    conn.close()


def test_schema_version_recorded_correctly(tmp_path):
    """Test that schema version is recorded with timestamp."""
    db_path = tmp_path / 'accounts.db'
    init_accounts_db(db_path)

    conn = sqlite3.connect(db_path)
    cursor = conn.execute("SELECT version, applied_at FROM schema_version ORDER BY version DESC LIMIT 1")
    row = cursor.fetchone()

    assert row[0] == SchemaVersion.ACCOUNTS_V3  # Phase 3 WP-03E: now creates v3 by default
    assert row[1] is not None  # Has timestamp

    conn.close()
