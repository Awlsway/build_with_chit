"""Archive staging service for restore operations.

This service extracts backup archives to a separate staging directory without
touching live system state. It:
- Extracts to .private/restore-staging/<archive-id>/
- Reconstructs all database files from chunks
- Verifies checksums
- Validates disk space
- Rejects unsafe paths

Original data stores remain completely untouched during staging.
"""

import sqlite3
import json
import shutil
from pathlib import Path
from typing import Optional, Tuple
import logging
import hashlib

from .crypto import decrypt_archive, calculate_sha256, DecryptionError
from .archive_format import ArchiveManifest
from .restore_check import RestoreCheckService, ArchiveValidationResult


logger = logging.getLogger(__name__)


class RestoreStageError(Exception):
    """Base exception for restore staging operations."""
    pass


class InsufficientSpaceError(RestoreStageError):
    """Raised when insufficient disk space for extraction."""
    pass


class UnsafePathError(RestoreStageError):
    """Raised when archive contains unsafe file paths."""
    pass


class StagingResult:
    """Result of archive staging operation."""

    def __init__(self):
        self.success = False
        self.staging_path = None
        self.extracted_files = []
        self.warnings = []
        self.manifest = None

    def to_dict(self) -> dict:
        """Convert to dictionary format."""
        return {
            "success": self.success,
            "staging_path": str(self.staging_path) if self.staging_path else None,
            "extracted_files": self.extracted_files,
            "warnings": self.warnings,
            "manifest": self.manifest.to_dict() if self.manifest else None
        }


class RestoreStageService:
    """Service for staging backup archives to separate directory."""

    def __init__(self, staging_root: Optional[Path] = None):
        """Initialize restore stage service.

        Args:
            staging_root: Root directory for staging
                         (default: .private/restore-staging/)
        """
        if staging_root is None:
            self.staging_root = Path(".private/restore-staging")
        else:
            self.staging_root = Path(staging_root)

        self.check_service = RestoreCheckService()

    def stage_archive(
        self,
        archive_path: Path,
        password: str,
        force: bool = False
    ) -> StagingResult:
        """Extract archive to staging directory.

        Args:
            archive_path: Path to backup archive file
            password: Decryption password
            force: If True, overwrite existing staging directory

        Returns:
            StagingResult with extraction details

        Raises:
            RestoreStageError: If staging fails
            InsufficientSpaceError: If not enough disk space
            UnsafePathError: If archive contains unsafe paths
        """
        result = StagingResult()

        # Step 1: Validate archive first
        logger.info(f"Validating archive: {archive_path}")
        validation_result = self.check_service.validate_archive_file(
            archive_path, password
        )

        if not validation_result.valid:
            raise RestoreStageError(
                f"Archive validation failed: {validation_result.errors}"
            )

        # Step 2: Decrypt archive
        logger.info("Decrypting archive")
        with open(archive_path, 'rb') as f:
            encrypted_data = f.read()

        try:
            decrypted_data = decrypt_archive(encrypted_data, password)
        except DecryptionError as e:
            raise RestoreStageError(f"Failed to decrypt archive: {e}")

        # Step 3: Extract manifest
        manifest = self._extract_manifest(decrypted_data)
        result.manifest = manifest

        # Step 4: Determine staging path
        staging_path = self.staging_root / manifest.backup_id
        result.staging_path = staging_path

        # Step 5: Check if staging path already exists
        if staging_path.exists() and not force:
            raise RestoreStageError(
                f"Staging directory already exists: {staging_path}. "
                "Use force=True to overwrite."
            )

        # Step 6: Check disk space
        self._check_disk_space(decrypted_data, result)

        # Step 7: Validate file paths (security check)
        self._validate_file_paths(manifest)

        # Step 8: Create staging directory
        logger.info(f"Creating staging directory: {staging_path}")
        if staging_path.exists():
            shutil.rmtree(staging_path)
        staging_path.mkdir(parents=True, exist_ok=True)

        # Step 9: Extract files from archive
        logger.info("Extracting files from archive")
        extracted_files = self._extract_files(decrypted_data, staging_path, manifest)
        result.extracted_files = extracted_files

        # Step 10: Verify checksums
        logger.info("Verifying file checksums")
        self._verify_checksums(staging_path, manifest, result)

        # Step 11: Save staging metadata
        self._save_staging_metadata(staging_path, manifest, archive_path)

        result.success = True
        logger.info(f"Archive staged successfully: {len(extracted_files)} files extracted")

        return result

    def _extract_manifest(self, sqlite_data: bytes) -> ArchiveManifest:
        """Extract manifest from SQLite container.

        Args:
            sqlite_data: Decrypted SQLite database bytes

        Returns:
            Parsed ArchiveManifest

        Raises:
            RestoreStageError: If manifest extraction fails
        """
        try:
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
                tmp.write(sqlite_data)
                tmp_path = tmp.name

            conn = sqlite3.connect(tmp_path)
            cursor = conn.execute("SELECT json FROM manifest WHERE id = 1")
            row = cursor.fetchone()

            if not row:
                raise RestoreStageError("Manifest not found in archive")

            manifest_json = json.loads(row[0])
            manifest = ArchiveManifest.from_dict(manifest_json)

            conn.close()
            Path(tmp_path).unlink()

            return manifest

        except Exception as e:
            raise RestoreStageError(f"Failed to extract manifest: {e}")

    def _check_disk_space(self, sqlite_data: bytes, result: StagingResult):
        """Check if sufficient disk space is available.

        Args:
            sqlite_data: Decrypted SQLite database bytes
            result: Result object to update

        Raises:
            InsufficientSpaceError: If not enough space
        """
        # Estimate required space (archive size + 20% buffer)
        required_bytes = int(len(sqlite_data) * 1.2)

        # Check available space on staging directory's drive
        try:
            stat = shutil.disk_usage(self.staging_root.parent)
            available_bytes = stat.free

            if available_bytes < required_bytes:
                raise InsufficientSpaceError(
                    f"Insufficient disk space: need {required_bytes:,} bytes, "
                    f"have {available_bytes:,} bytes available"
                )

            logger.info(
                f"Disk space check passed: {required_bytes:,} bytes required, "
                f"{available_bytes:,} bytes available"
            )

        except InsufficientSpaceError:
            raise
        except Exception as e:
            # If we can't check space, log warning but continue
            result.warnings.append(f"Could not check disk space: {e}")
            logger.warning(f"Could not check disk space: {e}")

    def _validate_file_paths(self, manifest: ArchiveManifest):
        """Validate that file paths are safe (no path traversal).

        Args:
            manifest: Archive manifest

        Raises:
            UnsafePathError: If unsafe paths detected
        """
        unsafe_files = []

        for file_meta in manifest.files:
            # Check for path traversal
            if ".." in file_meta.name:
                unsafe_files.append(file_meta.name)
                continue

            # Check for absolute paths
            if file_meta.name.startswith("/") or file_meta.name.startswith("\\"):
                unsafe_files.append(file_meta.name)
                continue

            # Check for drive letters (Windows)
            if len(file_meta.name) > 1 and file_meta.name[1] == ":":
                unsafe_files.append(file_meta.name)

        if unsafe_files:
            raise UnsafePathError(
                f"Archive contains unsafe file paths: {unsafe_files}"
            )

    def _extract_files(
        self,
        sqlite_data: bytes,
        staging_path: Path,
        manifest: ArchiveManifest
    ) -> list[str]:
        """Extract all files from archive to staging directory.

        Args:
            sqlite_data: Decrypted SQLite database bytes
            staging_path: Staging directory path
            manifest: Archive manifest

        Returns:
            List of extracted file paths (relative to staging root)

        Raises:
            RestoreStageError: If extraction fails
        """
        try:
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
                tmp.write(sqlite_data)
                tmp_path = tmp.name

            conn = sqlite3.connect(tmp_path)
            extracted_files = []

            for file_meta in manifest.files:
                # Reconstruct file from chunks
                file_data = self._reconstruct_file(conn, file_meta.name)

                # Write to staging directory
                file_path = staging_path / file_meta.name
                file_path.parent.mkdir(parents=True, exist_ok=True)

                with open(file_path, 'wb') as f:
                    f.write(file_data)

                extracted_files.append(file_meta.name)
                logger.debug(f"Extracted: {file_meta.name} ({len(file_data)} bytes)")

            conn.close()
            Path(tmp_path).unlink()

            return extracted_files

        except Exception as e:
            raise RestoreStageError(f"Failed to extract files: {e}")

    def _reconstruct_file(
        self,
        conn: sqlite3.Connection,
        file_name: str
    ) -> bytes:
        """Reconstruct file from chunks.

        Args:
            conn: SQLite connection to archive
            file_name: Name of file to reconstruct

        Returns:
            Complete file bytes

        Raises:
            RestoreStageError: If file reconstruction fails
        """
        try:
            # Get all chunks for this file, ordered by sequence
            cursor = conn.execute(
                "SELECT bytes FROM chunks WHERE name = ? ORDER BY sequence",
                (file_name,)
            )

            chunks = []
            for row in cursor:
                chunks.append(row[0])

            if not chunks:
                raise RestoreStageError(f"No chunks found for file: {file_name}")

            # Concatenate all chunks
            return b''.join(chunks)

        except Exception as e:
            raise RestoreStageError(f"Failed to reconstruct file {file_name}: {e}")

    def _verify_checksums(
        self,
        staging_path: Path,
        manifest: ArchiveManifest,
        result: StagingResult
    ):
        """Verify SHA-256 checksums of extracted files.

        Args:
            staging_path: Staging directory path
            manifest: Archive manifest
            result: Result object to update

        Raises:
            RestoreStageError: If checksum verification fails
        """
        mismatches = []

        for file_meta in manifest.files:
            file_path = staging_path / file_meta.name

            if not file_path.exists():
                raise RestoreStageError(f"Extracted file not found: {file_path}")

            # Calculate checksum
            with open(file_path, 'rb') as f:
                file_data = f.read()
                actual_checksum = calculate_sha256(file_data)

            # Compare with manifest
            if actual_checksum != file_meta.sha256:
                mismatches.append({
                    "file": file_meta.name,
                    "expected": file_meta.sha256,
                    "actual": actual_checksum
                })

        if mismatches:
            raise RestoreStageError(
                f"Checksum verification failed for {len(mismatches)} files: {mismatches}"
            )

        logger.info(f"Checksum verification passed for {len(manifest.files)} files")

    def _save_staging_metadata(
        self,
        staging_path: Path,
        manifest: ArchiveManifest,
        archive_path: Path
    ):
        """Save staging metadata for later use.

        Args:
            staging_path: Staging directory path
            manifest: Archive manifest
            archive_path: Original archive file path
        """
        metadata = {
            "backup_id": manifest.backup_id,
            "created_at": manifest.created_at,
            "archive_path": str(archive_path),
            "staged_at": self._get_current_timestamp(),
            "format_version": manifest.version,
            "schema_version": manifest.outreach_schema,
            "application_version": manifest.application_version,
            "groups": manifest.groups.to_dict(),
            "file_count": len(manifest.files)
        }

        metadata_path = staging_path / "staging_metadata.json"
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)

        logger.info(f"Saved staging metadata: {metadata_path}")

    def _get_current_timestamp(self) -> str:
        """Get current timestamp in ISO 8601 format."""
        from datetime import datetime, timezone
        return datetime.now(timezone.utc).isoformat()

    def remove_staged_archive(self, backup_id: str) -> bool:
        """Remove staged archive directory.

        Args:
            backup_id: Backup ID of staged archive

        Returns:
            True if removed, False if not found

        Raises:
            RestoreStageError: If removal fails
        """
        staging_path = self.staging_root / backup_id

        if not staging_path.exists():
            logger.info(f"Staged archive not found: {backup_id}")
            return False

        try:
            shutil.rmtree(staging_path)
            logger.info(f"Removed staged archive: {staging_path}")
            return True
        except Exception as e:
            raise RestoreStageError(f"Failed to remove staged archive: {e}")

    def list_staged_archives(self) -> list[dict]:
        """List all currently staged archives.

        Returns:
            List of staging metadata dictionaries
        """
        if not self.staging_root.exists():
            return []

        staged = []
        for staging_dir in self.staging_root.iterdir():
            if not staging_dir.is_dir():
                continue

            metadata_path = staging_dir / "staging_metadata.json"
            if metadata_path.exists():
                try:
                    with open(metadata_path, 'r') as f:
                        metadata = json.load(f)
                    staged.append(metadata)
                except Exception as e:
                    logger.warning(f"Could not read staging metadata: {metadata_path}, {e}")

        return staged
