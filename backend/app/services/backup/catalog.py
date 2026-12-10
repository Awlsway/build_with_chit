"""Backup catalog database management.

The catalog tracks all backup archives created, their metadata, and verification
status. This provides a queryable history of backups without opening encrypted
archives.

Catalog Location: .private/backup-catalog.db (SQLite)
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Dict, Any
import logging

from .archive_format import CATALOG_SCHEMA_SQL


logger = logging.getLogger(__name__)


class CatalogError(Exception):
    """Base exception for catalog operations."""
    pass


class BackupCatalog:
    """Manages backup catalog database."""

    def __init__(self, catalog_path: Optional[Path] = None):
        """Initialize backup catalog.

        Args:
            catalog_path: Path to catalog database
                        (default: .private/backup-catalog.db)
        """
        if catalog_path is None:
            # Default to .private/backup-catalog.db
            # In production, this should come from Phase 2 configuration
            self.catalog_path = Path(".private/backup-catalog.db")
        else:
            self.catalog_path = Path(catalog_path)

        self._initialized = False

    def initialize(self) -> None:
        """Initialize catalog database and create tables if needed.

        Creates parent directory and tables on first run.
        Safe to call multiple times (idempotent).

        Raises:
            CatalogError: If initialization fails
        """
        try:
            # Ensure parent directory exists
            self.catalog_path.parent.mkdir(parents=True, exist_ok=True)

            # Connect and create schema
            conn = sqlite3.connect(self.catalog_path)
            conn.row_factory = sqlite3.Row

            # Execute schema creation
            conn.executescript(CATALOG_SCHEMA_SQL)
            conn.commit()
            conn.close()

            self._initialized = True
            logger.info(f"Catalog initialized: {self.catalog_path}")

        except Exception as e:
            raise CatalogError(f"Failed to initialize catalog: {e}")

    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection.

        Returns:
            SQLite connection with Row factory

        Raises:
            CatalogError: If catalog not initialized
        """
        if not self._initialized and not self.catalog_path.exists():
            raise CatalogError("Catalog not initialized. Call initialize() first.")

        conn = sqlite3.connect(self.catalog_path)
        conn.row_factory = sqlite3.Row
        return conn

    def add_backup(
        self,
        backup_id: str,
        filename: str,
        file_size: int,
        sha256_checksum: str,
        schema_version: int,
        application_version: Optional[str] = None,
        dashboard_id: Optional[str] = None,
        **counts: int
    ) -> None:
        """Add backup record to catalog.

        Args:
            backup_id: Unique backup identifier (UUID)
            filename: Path to backup archive file
            file_size: Archive file size in bytes
            sha256_checksum: SHA-256 of main file
            schema_version: Archive schema version
            application_version: Dashboard version that created backup
            dashboard_id: Dashboard instance UUID
            **counts: Entity counts (mis_present, lmis_present, accounts_count, etc.)

        Raises:
            CatalogError: If add fails
        """
        try:
            conn = self._get_connection()

            created_at = datetime.now(timezone.utc).isoformat()

            # Extract counts with defaults
            mis_present = counts.get("mis_present", 0)
            lmis_present = counts.get("lmis_present", 0)
            accounts_count = counts.get("accounts_count", 0)
            documents_count = counts.get("documents_count", 0)
            supervision_count = counts.get("supervision_count", 0)
            registry_count = counts.get("registry_count", 0)
            outreach_count = counts.get("outreach_count", 0)

            conn.execute("""
                INSERT INTO backups (
                    backup_id, filename, created_at, file_size, sha256_checksum,
                    schema_version, application_version, dashboard_id,
                    verified, verification_result,
                    mis_present, lmis_present, accounts_count, documents_count,
                    supervision_count, registry_count, outreach_count
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                backup_id, filename, created_at, file_size, sha256_checksum,
                schema_version, application_version, dashboard_id,
                0, None,  # verified, verification_result
                mis_present, lmis_present, accounts_count, documents_count,
                supervision_count, registry_count, outreach_count
            ))

            conn.commit()
            conn.close()

            logger.info(f"Added backup to catalog: {backup_id}")

        except sqlite3.IntegrityError as e:
            raise CatalogError(f"Backup {backup_id} already exists in catalog: {e}")
        except Exception as e:
            raise CatalogError(f"Failed to add backup to catalog: {e}")

    def update_verification(
        self,
        backup_id: str,
        success: bool,
        result_message: str
    ) -> None:
        """Update backup verification status.

        Args:
            backup_id: Backup identifier
            success: True if verification passed
            result_message: Verification result message

        Raises:
            CatalogError: If update fails
        """
        try:
            conn = self._get_connection()
            verified_at = datetime.now(timezone.utc).isoformat()

            # Update backup record
            conn.execute("""
                UPDATE backups
                SET verified = ?, verification_result = ?
                WHERE backup_id = ?
            """, (1 if success else 0, result_message, backup_id))

            # Add to verification history
            conn.execute("""
                INSERT INTO verification_history (backup_id, verified_at, success, result_message)
                VALUES (?, ?, ?, ?)
            """, (backup_id, verified_at, 1 if success else 0, result_message))

            conn.commit()
            conn.close()

            logger.info(f"Updated verification for backup: {backup_id}")

        except Exception as e:
            raise CatalogError(f"Failed to update verification: {e}")

    def get_backup(self, backup_id: str) -> Optional[Dict[str, Any]]:
        """Get backup record by ID.

        Args:
            backup_id: Backup identifier

        Returns:
            Backup record as dict, or None if not found
        """
        try:
            conn = self._get_connection()

            cursor = conn.execute("""
                SELECT * FROM backups WHERE backup_id = ?
            """, (backup_id,))

            row = cursor.fetchone()
            conn.close()

            if row:
                return dict(row)
            return None

        except Exception as e:
            logger.error(f"Failed to get backup {backup_id}: {e}")
            return None

    def list_backups(
        self,
        limit: int = 10,
        offset: int = 0,
        verified_only: bool = False
    ) -> List[Dict[str, Any]]:
        """List backups in catalog.

        Args:
            limit: Maximum number of backups to return
            offset: Number of backups to skip
            verified_only: If True, only return verified backups

        Returns:
            List of backup records (most recent first)
        """
        try:
            conn = self._get_connection()

            query = "SELECT * FROM backups"
            if verified_only:
                query += " WHERE verified = 1"
            query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"

            cursor = conn.execute(query, (limit, offset))
            rows = cursor.fetchall()
            conn.close()

            return [dict(row) for row in rows]

        except Exception as e:
            logger.error(f"Failed to list backups: {e}")
            return []

    def get_verification_history(
        self,
        backup_id: str
    ) -> List[Dict[str, Any]]:
        """Get verification history for a backup.

        Args:
            backup_id: Backup identifier

        Returns:
            List of verification records (most recent first)
        """
        try:
            conn = self._get_connection()

            cursor = conn.execute("""
                SELECT * FROM verification_history
                WHERE backup_id = ?
                ORDER BY verified_at DESC
            """, (backup_id,))

            rows = cursor.fetchall()
            conn.close()

            return [dict(row) for row in rows]

        except Exception as e:
            logger.error(f"Failed to get verification history: {e}")
            return []

    def count_backups(self, verified_only: bool = False) -> int:
        """Count backups in catalog.

        Args:
            verified_only: If True, only count verified backups

        Returns:
            Number of backups
        """
        try:
            conn = self._get_connection()

            query = "SELECT COUNT(*) FROM backups"
            if verified_only:
                query += " WHERE verified = 1"

            cursor = conn.execute(query)
            count = cursor.fetchone()[0]
            conn.close()

            return count

        except Exception as e:
            logger.error(f"Failed to count backups: {e}")
            return 0

    def delete_backup(self, backup_id: str) -> bool:
        """Remove backup from catalog.

        Note: This only removes the catalog entry, not the archive file.

        Args:
            backup_id: Backup identifier

        Returns:
            True if backup was deleted, False if not found

        Raises:
            CatalogError: If deletion fails
        """
        try:
            conn = self._get_connection()

            # Delete verification history first (foreign key)
            conn.execute("""
                DELETE FROM verification_history WHERE backup_id = ?
            """, (backup_id,))

            # Delete backup record
            cursor = conn.execute("""
                DELETE FROM backups WHERE backup_id = ?
            """, (backup_id,))

            deleted = cursor.rowcount > 0

            conn.commit()
            conn.close()

            if deleted:
                logger.info(f"Deleted backup from catalog: {backup_id}")

            return deleted

        except Exception as e:
            raise CatalogError(f"Failed to delete backup: {e}")

    def get_latest_backup(self) -> Optional[Dict[str, Any]]:
        """Get most recent backup.

        Returns:
            Latest backup record, or None if no backups
        """
        backups = self.list_backups(limit=1)
        return backups[0] if backups else None

    def search_backups(
        self,
        dashboard_id: Optional[str] = None,
        application_version: Optional[str] = None,
        schema_version: Optional[int] = None,
        verified: Optional[bool] = None
    ) -> List[Dict[str, Any]]:
        """Search backups by criteria.

        Args:
            dashboard_id: Filter by dashboard ID
            application_version: Filter by application version
            schema_version: Filter by schema version
            verified: Filter by verification status

        Returns:
            List of matching backup records
        """
        try:
            conn = self._get_connection()

            query = "SELECT * FROM backups WHERE 1=1"
            params = []

            if dashboard_id is not None:
                query += " AND dashboard_id = ?"
                params.append(dashboard_id)

            if application_version is not None:
                query += " AND application_version = ?"
                params.append(application_version)

            if schema_version is not None:
                query += " AND schema_version = ?"
                params.append(schema_version)

            if verified is not None:
                query += " AND verified = ?"
                params.append(1 if verified else 0)

            query += " ORDER BY created_at DESC"

            cursor = conn.execute(query, params)
            rows = cursor.fetchall()
            conn.close()

            return [dict(row) for row in rows]

        except Exception as e:
            logger.error(f"Failed to search backups: {e}")
            return []
