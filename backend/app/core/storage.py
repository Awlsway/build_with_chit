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
    ACCOUNTS_V3 = 3  # Added: permissions and role_permissions tables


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


def migrate_accounts_v2_to_v3(conn: sqlite3.Connection) -> None:
    """Migrate accounts database from v2 to v3.

    Adds permissions and role_permissions tables (Phase 3 WP-03E).
    """
    # Create permissions table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS permissions (
            id INTEGER PRIMARY KEY,
            action TEXT NOT NULL,
            resource TEXT NOT NULL,
            description TEXT,
            UNIQUE(action, resource)
        )
    ''')

    # Create role_permissions mapping table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS role_permissions (
            role TEXT NOT NULL,
            permission_id INTEGER NOT NULL,
            FOREIGN KEY (permission_id) REFERENCES permissions(id),
            PRIMARY KEY (role, permission_id)
        )
    ''')

    # Update schema version
    conn.execute('INSERT INTO schema_version (version) VALUES (?)', (SchemaVersion.ACCOUNTS_V3,))
    conn.commit()

    # Seed initial permissions
    seed_permissions_if_empty(conn)


def seed_permissions_if_empty(conn: sqlite3.Connection) -> None:
    """Seed initial permissions if permissions table is empty."""
    cursor = conn.execute('SELECT COUNT(*) FROM permissions')
    count = cursor.fetchone()[0]

    if count == 0:
        # Insert permissions
        permissions = [
            ('*', '*', 'All permissions (admin)'),
            ('read', 'clinical_data', 'Read clinical data from MIS/LMIS'),
            ('read', 'own_profile', 'Read own user profile'),
            ('write', 'own_password', 'Change own password'),
            ('read', 'users', 'List and view users'),
            ('write', 'users', 'Create and update users'),
            ('delete', 'users', 'Deactivate users'),
            ('read', 'audit_log', 'View audit logs'),
            ('write', 'sessions', 'Revoke sessions'),
        ]

        conn.executemany(
            'INSERT OR IGNORE INTO permissions (action, resource, description) VALUES (?, ?, ?)',
            permissions
        )

        # Get permission IDs
        cursor = conn.execute('SELECT id, action, resource FROM permissions')
        perm_map = {(row[1], row[2]): row[0] for row in cursor.fetchall()}

        # Role-permission mappings
        role_perms = [
            # Admin gets everything
            ('admin', perm_map[('*', '*')]),

            # Officer permissions
            ('officer', perm_map[('read', 'clinical_data')]),
            ('officer', perm_map[('read', 'own_profile')]),
            ('officer', perm_map[('write', 'own_password')]),

            # Guest permissions
            ('guest', perm_map[('read', 'own_profile')]),
            ('guest', perm_map[('write', 'own_password')]),
        ]

        conn.executemany(
            'INSERT OR IGNORE INTO role_permissions (role, permission_id) VALUES (?, ?)',
            role_perms
        )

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

                if existing_version > SchemaVersion.ACCOUNTS_V3:
                    raise RuntimeError(
                        f'Accounts database schema v{existing_version} is newer than supported v{SchemaVersion.ACCOUNTS_V3}. '
                        f'Cannot downgrade. Use newer application version or restore from backup.'
                    )

                # Run migrations if needed
                if existing_version == SchemaVersion.ACCOUNTS_V1:
                    # Migrate v1 -> v2
                    migrate_accounts_v1_to_v2(conn)
                    # Continue to v3 migration (don't return yet)
                    existing_version = SchemaVersion.ACCOUNTS_V2

                if existing_version == SchemaVersion.ACCOUNTS_V2:
                    # Migrate v2 -> v3
                    migrate_accounts_v2_to_v3(conn)
                    return

                # Already at v3 - nothing to do
                return

        # Initialize fresh schema v3
        conn.execute('''
            CREATE TABLE IF NOT EXISTS schema_version (
                version INTEGER NOT NULL,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Create accounts table with active column (v2+ schema)
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY NOT NULL,
                hash BLOB NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('admin','officer','guest')),
                active INTEGER NOT NULL DEFAULT 1
            )
        ''')

        # Create permissions table (v3 schema)
        conn.execute('''
            CREATE TABLE IF NOT EXISTS permissions (
                id INTEGER PRIMARY KEY,
                action TEXT NOT NULL,
                resource TEXT NOT NULL,
                description TEXT,
                UNIQUE(action, resource)
            )
        ''')

        # Create role_permissions mapping table (v3 schema)
        conn.execute('''
            CREATE TABLE IF NOT EXISTS role_permissions (
                role TEXT NOT NULL,
                permission_id INTEGER NOT NULL,
                FOREIGN KEY (permission_id) REFERENCES permissions(id),
                PRIMARY KEY (role, permission_id)
            )
        ''')

        # Record schema version
        conn.execute('INSERT INTO schema_version (version) VALUES (?)', (SchemaVersion.ACCOUNTS_V3,))
        conn.commit()

        # Seed initial permissions
        seed_permissions_if_empty(conn)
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

        cursor = conn.execute("SELECT version FROM schema_version ORDER BY version DESC LIMIT 1")
        row = cursor.fetchone()
        return row[0] if row else None
    finally:
        conn.close()
