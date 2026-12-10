"""Archive verification service for validating backup integrity.

This module handles:
1. Decrypting and opening archive containers
2. Reconstructing files from chunks
3. Verifying checksums match originals
4. Checking SQLite database integrity
5. Validating entity counts

Verification is performed in an isolated workspace to avoid affecting
the original archive or captured files.
"""

import logging
import shutil
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from .archive_format import ArchiveManifest, FileMetadata, DataGroup
from .assembly import AssemblyService
from .crypto import calculate_file_sha256, decrypt_archive
from .snapshot import SnapshotService


logger = logging.getLogger(__name__)


class VerificationError(Exception):
    """Base exception for verification operations."""
    pass


class ChecksumMismatchError(VerificationError):
    """Raised when file checksum doesn't match expected value."""
    pass


class IntegrityCheckError(VerificationError):
    """Raised when SQLite integrity check fails."""
    pass


@dataclass
class FileVerification:
    """Result of verifying a single file."""
    name: str
    expected_size: int
    actual_size: int
    expected_sha256: str
    actual_sha256: str
    size_matches: bool
    checksum_matches: bool
    integrity_ok: Optional[bool] = None  # Only for SQLite files


@dataclass
class VerificationResult:
    """Complete verification result."""
    success: bool
    manifest: ArchiveManifest
    file_verifications: List[FileVerification]
    errors: List[str]
    total_files: int
    verified_files: int
    failed_files: int


class VerificationService:
    """Service for verifying backup archive integrity."""

    def __init__(self, verification_workspace: Path):
        """Initialize verification service.

        Args:
            verification_workspace: Isolated workspace for verification
        """
        self.workspace = Path(verification_workspace)
        self.workspace.mkdir(parents=True, exist_ok=True)

    def verify_archive(
        self,
        encrypted_archive_path: Path,
        password: str,
        expected_manifest: Optional[ArchiveManifest] = None
    ) -> VerificationResult:
        """Verify complete archive integrity.

        Steps:
        1. Decrypt archive to get SQLite container
        2. Read manifest from container
        3. Reconstruct all files from chunks
        4. Verify checksums for each file
        5. Verify SQLite integrity for database files
        6. Compare with expected manifest if provided

        Args:
            encrypted_archive_path: Path to encrypted .lanbackup file
            password: Decryption password
            expected_manifest: Optional expected manifest for comparison

        Returns:
            VerificationResult with detailed findings

        Raises:
            VerificationError: If verification setup fails
        """
        errors = []
        file_verifications = []

        try:
            logger.info(f"Starting verification of {encrypted_archive_path}")

            # Step 1: Decrypt archive
            container_path = self.workspace / "decrypted_container.db"
            try:
                with open(encrypted_archive_path, 'rb') as f:
                    encrypted_data = f.read()

                decrypted_data = decrypt_archive(encrypted_data, password)

                with open(container_path, 'wb') as f:
                    f.write(decrypted_data)

                logger.info(f"Decrypted archive: {len(decrypted_data)} bytes")

            except Exception as e:
                raise VerificationError(f"Failed to decrypt archive: {e}")

            # Step 2: Read manifest
            assembly_service = AssemblyService("", "")
            try:
                manifest = assembly_service.read_manifest_from_container(
                    container_path
                )
                logger.info(f"Read manifest: {len(manifest.files)} files")

            except Exception as e:
                raise VerificationError(f"Failed to read manifest: {e}")

            # Step 3: Reconstruct and verify each file
            reconstructed_dir = self.workspace / "reconstructed"
            reconstructed_dir.mkdir(exist_ok=True)

            for file_meta in manifest.files:
                try:
                    verification = self._verify_file(
                        container_path,
                        file_meta,
                        reconstructed_dir
                    )
                    file_verifications.append(verification)

                    if not verification.checksum_matches:
                        errors.append(
                            f"{file_meta.name}: Checksum mismatch "
                            f"(expected {file_meta.sha256[:16]}..., "
                            f"got {verification.actual_sha256[:16]}...)"
                        )

                    if not verification.size_matches:
                        errors.append(
                            f"{file_meta.name}: Size mismatch "
                            f"(expected {file_meta.size}, "
                            f"got {verification.actual_size})"
                        )

                    if verification.integrity_ok is False:
                        errors.append(
                            f"{file_meta.name}: SQLite integrity check failed"
                        )

                except Exception as e:
                    errors.append(f"{file_meta.name}: Verification failed - {e}")
                    logger.error(f"Failed to verify {file_meta.name}: {e}")

            # Step 4: Compare with expected manifest if provided
            if expected_manifest:
                manifest_errors = self._compare_manifests(
                    expected_manifest,
                    manifest
                )
                errors.extend(manifest_errors)

            # Build result
            verified_count = sum(
                1 for v in file_verifications
                if v.checksum_matches and v.size_matches
                and (v.integrity_ok is None or v.integrity_ok)
            )
            failed_count = len(file_verifications) - verified_count

            success = len(errors) == 0 and verified_count == len(manifest.files)

            result = VerificationResult(
                success=success,
                manifest=manifest,
                file_verifications=file_verifications,
                errors=errors,
                total_files=len(manifest.files),
                verified_files=verified_count,
                failed_files=failed_count
            )

            if success:
                logger.info(
                    f"Verification PASSED: {verified_count}/{len(manifest.files)} files verified"
                )
            else:
                logger.error(
                    f"Verification FAILED: {failed_count} errors, "
                    f"{len(errors)} total issues"
                )

            return result

        except VerificationError:
            raise
        except Exception as e:
            raise VerificationError(f"Verification failed: {e}")

    def _verify_file(
        self,
        container_path: Path,
        file_meta: FileMetadata,
        reconstructed_dir: Path
    ) -> FileVerification:
        """Verify a single file from the archive.

        Args:
            container_path: Path to SQLite container
            file_meta: Expected file metadata
            reconstructed_dir: Directory for reconstructed files

        Returns:
            FileVerification with results
        """
        # Reconstruct file from chunks
        output_path = reconstructed_dir / file_meta.name
        assembly_service = AssemblyService("", "")
        assembly_service.reconstruct_file_from_chunks(
            container_path,
            file_meta.name,
            output_path
        )

        # Verify size
        actual_size = output_path.stat().st_size
        size_matches = actual_size == file_meta.size

        # Verify checksum
        actual_sha256 = calculate_file_sha256(str(output_path))
        checksum_matches = actual_sha256 == file_meta.sha256

        # Verify SQLite integrity if it's a database
        integrity_ok = None
        if file_meta.name.endswith('.db'):
            snapshot_service = SnapshotService(Path("/tmp"))
            integrity_ok = snapshot_service.verify_sqlite_integrity(output_path)

        logger.info(
            f"Verified {file_meta.name}: "
            f"size={'OK' if size_matches else 'FAIL'}, "
            f"checksum={'OK' if checksum_matches else 'FAIL'}"
            + (f", integrity={'OK' if integrity_ok else 'FAIL'}"
               if integrity_ok is not None else "")
        )

        return FileVerification(
            name=file_meta.name,
            expected_size=file_meta.size,
            actual_size=actual_size,
            expected_sha256=file_meta.sha256,
            actual_sha256=actual_sha256,
            size_matches=size_matches,
            checksum_matches=checksum_matches,
            integrity_ok=integrity_ok
        )

    def _compare_manifests(
        self,
        expected: ArchiveManifest,
        actual: ArchiveManifest
    ) -> List[str]:
        """Compare expected and actual manifests.

        Args:
            expected: Expected manifest
            actual: Actual manifest from archive

        Returns:
            List of error messages (empty if manifests match)
        """
        errors = []

        # Compare basic fields
        if expected.format != actual.format:
            errors.append(
                f"Format mismatch: expected {expected.format}, got {actual.format}"
            )

        if expected.version != actual.version:
            errors.append(
                f"Version mismatch: expected {expected.version}, got {actual.version}"
            )

        if expected.dashboard_id != actual.dashboard_id:
            errors.append(
                f"Dashboard ID mismatch: "
                f"expected {expected.dashboard_id}, got {actual.dashboard_id}"
            )

        # Compare groups
        if expected.groups.to_dict() != actual.groups.to_dict():
            errors.append("Group presence mismatch")

        # Compare file count
        if len(expected.files) != len(actual.files):
            errors.append(
                f"File count mismatch: "
                f"expected {len(expected.files)}, got {len(actual.files)}"
            )

        # Compare file names
        expected_names = {f.name for f in expected.files}
        actual_names = {f.name for f in actual.files}

        missing = expected_names - actual_names
        extra = actual_names - expected_names

        if missing:
            errors.append(f"Missing files: {', '.join(sorted(missing))}")

        if extra:
            errors.append(f"Extra files: {', '.join(sorted(extra))}")

        return errors

    def cleanup_workspace(self) -> None:
        """Remove all files from verification workspace.

        Warning: This deletes all reconstructed files and decrypted containers.
        """
        try:
            if self.workspace.exists():
                logger.info(f"Cleaning up verification workspace: {self.workspace}")
                shutil.rmtree(self.workspace)
        except Exception as e:
            logger.error(f"Failed to cleanup verification workspace: {e}")

    def get_workspace_path(self) -> Path:
        """Get verification workspace path.

        Returns:
            Path to verification workspace
        """
        return self.workspace
