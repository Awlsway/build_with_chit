"""Snapshot capture service for backup operations.

This module handles capturing files from various data sources:
- Access MDB/ACCDB databases (MIS/LMIS)
- SQLite databases (Accounts, Documents, Supervision, Outreach, Registry)
- File stores (Documents files)
- CSV files (Registry)

All captures include SHA-256 checksums and size metadata.
"""

import logging
import shutil
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from .crypto import calculate_file_sha256
from .archive_format import DataGroup


logger = logging.getLogger(__name__)


class SnapshotError(Exception):
    """Base exception for snapshot operations."""
    pass


class SourceNotFoundError(SnapshotError):
    """Raised when source file/directory doesn't exist."""
    pass


class CheckpointError(SnapshotError):
    """Raised when SQLite WAL checkpoint fails."""
    pass


@dataclass
class CapturedFile:
    """Metadata for a captured file."""
    source_path: Path  # Original file path
    relative_name: str  # Name in archive (e.g., "accounts/users.db")
    size: int  # File size in bytes
    sha256: str  # SHA-256 checksum
    group: DataGroup  # Which data group this belongs to


@dataclass
class SnapshotResult:
    """Result of snapshot capture operation."""
    files: List[CapturedFile]
    total_size: int
    file_count: int


class SnapshotService:
    """Service for capturing file snapshots during backup."""

    def __init__(self, workspace: Path):
        """Initialize snapshot service.

        Args:
            workspace: Temporary workspace for captured files
        """
        self.workspace = Path(workspace)
        self.workspace.mkdir(parents=True, exist_ok=True)

    def checkpoint_sqlite_wal(self, db_path: Path) -> None:
        """Checkpoint SQLite WAL to flush pending changes.

        Uses PRAGMA wal_checkpoint(TRUNCATE) to:
        1. Flush all WAL frames to main database
        2. Reset WAL file to empty
        3. Ensure clean snapshot state

        Args:
            db_path: Path to SQLite database

        Raises:
            CheckpointError: If checkpoint fails
            SourceNotFoundError: If database doesn't exist
        """
        if not db_path.exists():
            raise SourceNotFoundError(f"Database not found: {db_path}")

        try:
            logger.info(f"Checkpointing WAL for {db_path}")
            conn = sqlite3.connect(str(db_path))
            try:
                # TRUNCATE mode: checkpoint and truncate WAL
                cursor = conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                result = cursor.fetchone()
                # Result: (busy, log_frames, checkpointed_frames)
                # busy=0 means success, busy=1 means some frames not checkpointed
                if result and result[0] != 0:
                    logger.warning(
                        f"WAL checkpoint incomplete for {db_path}: "
                        f"busy={result[0]}, log={result[1]}, checkpointed={result[2]}"
                    )
                else:
                    logger.info(f"WAL checkpoint successful for {db_path}")
            finally:
                conn.close()

        except sqlite3.Error as e:
            raise CheckpointError(f"Failed to checkpoint {db_path}: {e}")

    def capture_sqlite_database(
        self,
        source_path: Path,
        relative_name: str,
        group: DataGroup,
        checkpoint: bool = True
    ) -> CapturedFile:
        """Capture SQLite database with optional WAL checkpoint.

        Args:
            source_path: Path to source SQLite database
            relative_name: Name in archive (e.g., "accounts/accounts.db")
            group: Data group this belongs to
            checkpoint: Whether to checkpoint WAL first (default True)

        Returns:
            CapturedFile with metadata

        Raises:
            SourceNotFoundError: If source doesn't exist
            CheckpointError: If checkpoint fails
            SnapshotError: If capture fails
        """
        if not source_path.exists():
            raise SourceNotFoundError(f"Source not found: {source_path}")

        # Checkpoint WAL if requested
        if checkpoint:
            self.checkpoint_sqlite_wal(source_path)

        # Copy main database file
        dest_path = self.workspace / relative_name
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            logger.info(f"Capturing SQLite: {source_path} -> {relative_name}")
            shutil.copy2(source_path, dest_path)

            # Also copy WAL and SHM if they exist
            wal_path = Path(str(source_path) + "-wal")
            shm_path = Path(str(source_path) + "-shm")

            if wal_path.exists():
                shutil.copy2(wal_path, Path(str(dest_path) + "-wal"))
                logger.info(f"Captured WAL: {wal_path.name}")

            if shm_path.exists():
                shutil.copy2(shm_path, Path(str(dest_path) + "-shm"))
                logger.info(f"Captured SHM: {shm_path.name}")

            # Calculate checksum and size (main file only)
            size = dest_path.stat().st_size
            sha256 = calculate_file_sha256(str(dest_path))

            logger.info(
                f"Captured {relative_name}: {size} bytes, "
                f"SHA-256: {sha256[:16]}..."
            )

            return CapturedFile(
                source_path=source_path,
                relative_name=relative_name,
                size=size,
                sha256=sha256,
                group=group
            )

        except Exception as e:
            raise SnapshotError(f"Failed to capture {source_path}: {e}")

    def capture_file(
        self,
        source_path: Path,
        relative_name: str,
        group: DataGroup
    ) -> CapturedFile:
        """Capture a single file (Access MDB, CSV, etc.).

        Args:
            source_path: Path to source file
            relative_name: Name in archive (e.g., "mis/01Client.accdb")
            group: Data group this belongs to

        Returns:
            CapturedFile with metadata

        Raises:
            SourceNotFoundError: If source doesn't exist
            SnapshotError: If capture fails
        """
        if not source_path.exists():
            raise SourceNotFoundError(f"Source not found: {source_path}")

        dest_path = self.workspace / relative_name
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            logger.info(f"Capturing file: {source_path} -> {relative_name}")
            shutil.copy2(source_path, dest_path)

            # Calculate checksum and size
            size = dest_path.stat().st_size
            sha256 = calculate_file_sha256(str(dest_path))

            logger.info(
                f"Captured {relative_name}: {size} bytes, "
                f"SHA-256: {sha256[:16]}..."
            )

            return CapturedFile(
                source_path=source_path,
                relative_name=relative_name,
                size=size,
                sha256=sha256,
                group=group
            )

        except Exception as e:
            raise SnapshotError(f"Failed to capture {source_path}: {e}")

    def capture_directory(
        self,
        source_dir: Path,
        relative_base: str,
        group: DataGroup
    ) -> List[CapturedFile]:
        """Recursively capture all files in a directory.

        Args:
            source_dir: Source directory to capture
            relative_base: Base name in archive (e.g., "documents/files")
            group: Data group this belongs to

        Returns:
            List of CapturedFile entries

        Raises:
            SourceNotFoundError: If source directory doesn't exist
            SnapshotError: If capture fails
        """
        if not source_dir.exists():
            raise SourceNotFoundError(f"Directory not found: {source_dir}")

        if not source_dir.is_dir():
            raise SnapshotError(f"Not a directory: {source_dir}")

        captured_files = []

        try:
            logger.info(f"Capturing directory: {source_dir} -> {relative_base}")

            # Recursively find all files
            for source_path in source_dir.rglob("*"):
                if source_path.is_file():
                    # Calculate relative path from source_dir
                    rel_path = source_path.relative_to(source_dir)
                    relative_name = f"{relative_base}/{rel_path.as_posix()}"

                    captured = self.capture_file(source_path, relative_name, group)
                    captured_files.append(captured)

            logger.info(
                f"Captured {len(captured_files)} files from {source_dir}"
            )

            return captured_files

        except Exception as e:
            raise SnapshotError(f"Failed to capture directory {source_dir}: {e}")

    def verify_sqlite_integrity(self, db_path: Path) -> bool:
        """Verify SQLite database integrity.

        Args:
            db_path: Path to SQLite database

        Returns:
            True if integrity check passes, False otherwise
        """
        try:
            conn = sqlite3.connect(str(db_path))
            try:
                cursor = conn.execute("PRAGMA integrity_check")
                result = cursor.fetchone()
                # Result is ('ok',) if database is intact
                is_ok = result and result[0] == 'ok'

                if is_ok:
                    logger.info(f"Integrity check passed: {db_path}")
                else:
                    logger.error(
                        f"Integrity check failed: {db_path}, result: {result}"
                    )

                return is_ok

            finally:
                conn.close()

        except sqlite3.Error as e:
            logger.error(f"Integrity check error for {db_path}: {e}")
            return False

    def get_workspace_path(self) -> Path:
        """Get the workspace directory path.

        Returns:
            Path to workspace
        """
        return self.workspace

    def cleanup_workspace(self) -> None:
        """Remove all files from workspace.

        Warning: This deletes all captured files. Only call after
        successful archive creation and verification.
        """
        try:
            if self.workspace.exists():
                logger.info(f"Cleaning up workspace: {self.workspace}")
                shutil.rmtree(self.workspace)
        except Exception as e:
            logger.error(f"Failed to cleanup workspace: {e}")
