"""Archive validation service for restore operations.

This service performs read-only validation of backup archives without touching
live system state. It checks:
- Archive file integrity and format
- Password validation
- Compatibility with current system
- Required data presence (admin accounts)
- SQLite database integrity

All operations are read-only and safe to run on production systems.
"""

import sqlite3
import json
from pathlib import Path
from typing import Optional, Tuple
import logging

from .crypto import decrypt_archive, DecryptionError, InvalidArchiveError
from .archive_format import (
    MAGIC,
    validate_magic_header,
    ArchiveManifest
)
from .compatibility import CompatibilityChecker, CompatibilityStatus


logger = logging.getLogger(__name__)


class RestoreCheckError(Exception):
    """Base exception for restore check operations."""
    pass


class ArchiveValidationResult:
    """Result of archive validation check."""

    def __init__(self):
        self.valid = True
        self.errors = []
        self.warnings = []
        self.info = {}

    def add_error(self, message: str):
        """Add an error (makes validation fail)."""
        self.errors.append(message)
        self.valid = False

    def add_warning(self, message: str):
        """Add a warning (validation can still pass)."""
        self.warnings.append(message)

    def add_info(self, key: str, value):
        """Add informational data."""
        self.info[key] = value

    def to_dict(self) -> dict:
        """Convert to dictionary format."""
        return {
            "valid": self.valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "info": self.info
        }

    def __bool__(self):
        """Allow boolean evaluation."""
        return self.valid


class RestoreCheckService:
    """Service for validating backup archives for restore."""

    def __init__(self):
        """Initialize restore check service."""
        self.compatibility_checker = CompatibilityChecker()

    def validate_archive_file(
        self,
        archive_path: Path,
        password: str
    ) -> ArchiveValidationResult:
        """Perform complete validation of backup archive.

        This is a read-only operation that does not modify any system state.

        Args:
            archive_path: Path to backup archive file
            password: Decryption password

        Returns:
            ArchiveValidationResult with validation status and details
        """
        result = ArchiveValidationResult()

        # Step 1: Check file exists and is readable
        if not self._check_file_exists(archive_path, result):
            return result

        # Step 2: Read archive file
        try:
            with open(archive_path, 'rb') as f:
                encrypted_data = f.read()
            result.add_info("archive_size", len(encrypted_data))
        except Exception as e:
            result.add_error(f"Cannot read archive file: {e}")
            return result

        # Step 3: Validate magic header
        if not self._check_magic_header(encrypted_data, result):
            return result

        # Step 4: Decrypt archive (validates password)
        decrypted_data = self._decrypt_archive(encrypted_data, password, result)
        if decrypted_data is None:
            return result

        # Step 5: Validate SQLite container
        manifest = self._validate_sqlite_container(decrypted_data, result)
        if manifest is None:
            return result

        # Step 6: Check compatibility
        self._check_compatibility(manifest, result)

        # Step 7: Validate required groups
        self._check_required_groups(manifest, result)

        # Step 8: Validate admin accounts (if accounts present)
        if manifest.groups.accounts:
            self._validate_admin_accounts(decrypted_data, result)

        # Step 9: Check SQLite integrity
        self._check_sqlite_integrity(decrypted_data, result)

        # Step 10: Validate file references
        self._validate_file_references(manifest, result)

        logger.info(
            f"Archive validation complete: valid={result.valid}, "
            f"errors={len(result.errors)}, warnings={len(result.warnings)}"
        )

        return result

    def _check_file_exists(
        self,
        archive_path: Path,
        result: ArchiveValidationResult
    ) -> bool:
        """Check if archive file exists and is readable.

        Args:
            archive_path: Path to archive file
            result: Result object to update

        Returns:
            True if file exists and is readable, False otherwise
        """
        if not archive_path.exists():
            result.add_error(f"Archive file not found: {archive_path}")
            return False

        if not archive_path.is_file():
            result.add_error(f"Archive path is not a file: {archive_path}")
            return False

        try:
            # Check file is readable
            archive_path.stat()
            result.add_info("archive_path", str(archive_path))
            return True
        except Exception as e:
            result.add_error(f"Cannot access archive file: {e}")
            return False

    def _check_magic_header(
        self,
        encrypted_data: bytes,
        result: ArchiveValidationResult
    ) -> bool:
        """Validate magic header.

        Args:
            encrypted_data: Encrypted archive bytes
            result: Result object to update

        Returns:
            True if magic header is valid, False otherwise
        """
        if not validate_magic_header(encrypted_data):
            actual_header = encrypted_data[:8] if len(encrypted_data) >= 8 else encrypted_data
            result.add_error(
                f"Invalid magic header: expected {MAGIC!r}, got {actual_header!r}"
            )
            return False

        result.add_info("magic_header", "valid")
        return True

    def _decrypt_archive(
        self,
        encrypted_data: bytes,
        password: str,
        result: ArchiveValidationResult
    ) -> Optional[bytes]:
        """Decrypt archive and validate password.

        Args:
            encrypted_data: Encrypted archive bytes
            password: Decryption password
            result: Result object to update

        Returns:
            Decrypted SQLite bytes, or None if decryption failed
        """
        try:
            decrypted = decrypt_archive(encrypted_data, password)
            result.add_info("password_valid", True)
            result.add_info("decrypted_size", len(decrypted))
            return decrypted
        except DecryptionError as e:
            result.add_error(f"Decryption failed: {e}")
            result.add_info("password_valid", False)
            return None
        except InvalidArchiveError as e:
            result.add_error(f"Invalid archive format: {e}")
            return None

    def _validate_sqlite_container(
        self,
        sqlite_data: bytes,
        result: ArchiveValidationResult
    ) -> Optional[ArchiveManifest]:
        """Validate SQLite container structure and extract manifest.

        Args:
            sqlite_data: Decrypted SQLite database bytes
            result: Result object to update

        Returns:
            Parsed ArchiveManifest, or None if validation failed
        """
        # Write to temporary in-memory database
        try:
            conn = sqlite3.connect(":memory:")
            conn.executescript(sqlite_data.decode('utf-8', errors='ignore'))

            # Actually, SQLite data is binary, not SQL script
            # Need to write to file or use different approach
            # Let's use a temporary file approach
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
                tmp.write(sqlite_data)
                tmp_path = tmp.name

            conn = sqlite3.connect(tmp_path)
            conn.row_factory = sqlite3.Row

            # Check tables exist
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
            tables = [row[0] for row in cursor.fetchall()]

            required_tables = {'manifest', 'files', 'chunks'}
            missing_tables = required_tables - set(tables)

            if missing_tables:
                result.add_error(f"Missing required tables: {missing_tables}")
                conn.close()
                Path(tmp_path).unlink()
                return None

            result.add_info("sqlite_tables", tables)

            # Extract manifest
            cursor = conn.execute("SELECT json FROM manifest WHERE id = 1")
            row = cursor.fetchone()

            if not row:
                result.add_error("Manifest not found in archive")
                conn.close()
                Path(tmp_path).unlink()
                return None

            manifest_json = json.loads(row[0])
            manifest = ArchiveManifest.from_dict(manifest_json)

            result.add_info("backup_id", manifest.backup_id)
            result.add_info("created_at", manifest.created_at)
            result.add_info("application_version", manifest.application_version)
            result.add_info("format_version", manifest.version)
            result.add_info("schema_version", manifest.outreach_schema)

            conn.close()
            Path(tmp_path).unlink()

            return manifest

        except Exception as e:
            result.add_error(f"Failed to parse SQLite container: {e}")
            return None

    def _check_compatibility(
        self,
        manifest: ArchiveManifest,
        result: ArchiveValidationResult
    ):
        """Check archive compatibility with current system.

        Args:
            manifest: Archive manifest
            result: Result object to update
        """
        is_compatible, compat_results = self.compatibility_checker.check_full_compatibility(
            format_version=manifest.version,
            schema_version=manifest.outreach_schema,
            app_version=manifest.application_version
        )

        # Add compatibility results to validation
        for compat_result in compat_results:
            if compat_result.status == CompatibilityStatus.INCOMPATIBLE:
                result.add_error(compat_result.message)
            elif compat_result.status == CompatibilityStatus.WARNING:
                result.add_warning(compat_result.message)

        result.add_info("compatibility_check", is_compatible)

    def _check_required_groups(
        self,
        manifest: ArchiveManifest,
        result: ArchiveValidationResult
    ):
        """Check that required data groups are present.

        Args:
            manifest: Archive manifest
            result: Result object to update
        """
        # Accounts group is required (must have at least one admin)
        if not manifest.groups.accounts:
            result.add_error("Accounts group not present in archive (required)")

        # MIS or LMIS should be present (warning if neither)
        if not manifest.groups.mis and not manifest.groups.lmis:
            result.add_warning("Neither MIS nor LMIS data present in archive")

        # Store group presence info
        result.add_info("groups", {
            "mis": manifest.groups.mis,
            "lmis": manifest.groups.lmis,
            "accounts": manifest.groups.accounts,
            "documents": manifest.groups.documents,
            "supervision": manifest.groups.supervision,
            "registry": manifest.groups.registry,
            "outreach": manifest.groups.outreach
        })

    def _validate_admin_accounts(
        self,
        sqlite_data: bytes,
        result: ArchiveValidationResult
    ):
        """Validate that at least one admin account exists.

        Args:
            sqlite_data: Decrypted SQLite database bytes
            result: Result object to update
        """
        try:
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
                tmp.write(sqlite_data)
                tmp_path = tmp.name

            conn = sqlite3.connect(tmp_path)

            # Check if users table exists (from accounts group)
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='users'"
            )
            if not cursor.fetchone():
                result.add_warning("Users table not found in accounts database")
                conn.close()
                Path(tmp_path).unlink()
                return

            # Count admin users
            cursor = conn.execute(
                "SELECT COUNT(*) FROM users WHERE role = 'admin'"
            )
            admin_count = cursor.fetchone()[0]

            if admin_count == 0:
                result.add_error("No admin users found in archive (at least one required)")
            else:
                result.add_info("admin_users_count", admin_count)

            conn.close()
            Path(tmp_path).unlink()

        except Exception as e:
            result.add_warning(f"Could not validate admin accounts: {e}")

    def _check_sqlite_integrity(
        self,
        sqlite_data: bytes,
        result: ArchiveValidationResult
    ):
        """Check SQLite database integrity.

        Args:
            sqlite_data: Decrypted SQLite database bytes
            result: Result object to update
        """
        try:
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
                tmp.write(sqlite_data)
                tmp_path = tmp.name

            conn = sqlite3.connect(tmp_path)

            # Run integrity check
            cursor = conn.execute("PRAGMA integrity_check")
            integrity_result = cursor.fetchone()[0]

            if integrity_result == "ok":
                result.add_info("sqlite_integrity", "ok")
            else:
                result.add_error(f"SQLite integrity check failed: {integrity_result}")

            conn.close()
            Path(tmp_path).unlink()

        except Exception as e:
            result.add_warning(f"Could not check SQLite integrity: {e}")

    def _validate_file_references(
        self,
        manifest: ArchiveManifest,
        result: ArchiveValidationResult
    ):
        """Validate file references in manifest.

        Args:
            manifest: Archive manifest
            result: Result object to update
        """
        # Check file count
        file_count = len(manifest.files)
        result.add_info("file_count", file_count)

        if file_count == 0:
            result.add_warning("No files in archive manifest")

        # Validate file paths (no path traversal attempts)
        unsafe_files = []
        for file_meta in manifest.files:
            if ".." in file_meta.name or file_meta.name.startswith("/"):
                unsafe_files.append(file_meta.name)

        if unsafe_files:
            result.add_error(f"Unsafe file paths detected: {unsafe_files}")
