"""Outreach database migration framework.

Provides migration tracking and application for Outreach schema evolution.
Currently at schema v1 (initial schema) - no migrations exist yet.

Future migrations will follow this pattern:
- migrate_v1_to_v2(conn: sqlite3.Connection) -> None
- migrate_v2_to_v3(conn: sqlite3.Connection) -> None
etc.
"""
import sqlite3
from typing import Optional, Callable, Dict

from .constants import OutreachSchemaVersion


# Migration registry: maps (from_version, to_version) to migration function
# Example: {(1, 2): migrate_v1_to_v2, (2, 3): migrate_v2_to_v3}
MIGRATIONS: Dict[tuple[int, int], Callable[[sqlite3.Connection], None]] = {}


def apply_migration(
    conn: sqlite3.Connection,
    from_version: int,
    to_version: int
) -> None:
    """Apply migration from one version to another.

    Args:
        conn: Database connection (should have transaction active)
        from_version: Current schema version
        to_version: Target schema version

    Raises:
        RuntimeError: If migration not found or fails
    """
    migration_key = (from_version, to_version)

    if migration_key not in MIGRATIONS:
        raise RuntimeError(
            f'No migration defined from v{from_version} to v{to_version}'
        )

    migration_func = MIGRATIONS[migration_key]

    # Validate current version before migration
    cursor = conn.execute(
        'SELECT version FROM outreach_schema_version ORDER BY applied_at DESC LIMIT 1'
    )
    row = cursor.fetchone()
    current_version = row[0] if row else None

    if current_version != from_version:
        raise RuntimeError(
            f'Expected schema v{from_version}, found v{current_version}. '
            f'Cannot apply migration safely.'
        )

    # Apply migration
    migration_func(conn)

    # Record new version
    conn.execute(
        'INSERT INTO outreach_schema_version (version) VALUES (?)',
        (to_version,)
    )

    conn.commit()


def migrate_to_latest(conn: sqlite3.Connection, current_version: int) -> None:
    """Migrate database from current version to latest.

    Args:
        conn: Database connection
        current_version: Current schema version

    Raises:
        RuntimeError: If migration path not available
    """
    target_version = OutreachSchemaVersion.V1

    if current_version == target_version:
        # Already at latest
        return

    if current_version > target_version:
        raise RuntimeError(
            f'Database schema v{current_version} is newer than application supports v{target_version}. '
            f'Cannot downgrade. Use newer application version or restore from backup.'
        )

    # Apply migrations sequentially
    # Example for future migrations:
    # if current_version == 1:
    #     apply_migration(conn, 1, 2)
    #     current_version = 2
    # if current_version == 2:
    #     apply_migration(conn, 2, 3)
    #     current_version = 3

    # Currently no migrations exist (schema v1 is initial)
    raise RuntimeError(
        f'No migration path from v{current_version} to v{target_version}'
    )


# =============================================================================
# Future Migrations
# =============================================================================

# Example template for future migrations:
#
# def migrate_v1_to_v2(conn: sqlite3.Connection) -> None:
#     """Migrate Outreach schema from v1 to v2.
#
#     Changes:
#     - [Describe changes here]
#     """
#     # Validate table existence
#     cursor = conn.execute(
#         "SELECT name FROM sqlite_master WHERE type='table' AND name='outreach_workers'"
#     )
#     if not cursor.fetchone():
#         raise RuntimeError('Cannot migrate: outreach_workers table missing from v1 schema')
#
#     # Apply schema changes
#     # conn.execute('ALTER TABLE ...')
#     # conn.execute('CREATE TABLE ...')
#     # etc.
#
#     # Note: DO NOT commit here - apply_migration handles that
#     # Note: DO NOT insert schema version - apply_migration handles that
#
# # Register migration
# MIGRATIONS[(1, 2)] = migrate_v1_to_v2
