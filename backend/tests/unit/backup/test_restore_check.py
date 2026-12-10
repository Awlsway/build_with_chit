"""Unit tests for backup archive validation service."""

import pytest
import sqlite3
import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from app.services.backup.restore_check import (
    RestoreCheckService,
    ArchiveValidationResult,
    RestoreCheckError
)
from app.services.backup.crypto import encrypt_archive
from app.services.backup.archive_format import (
    MAGIC,
    ArchiveManifest,
    GroupPresence,
    FileMetadata
)


class TestArchiveValidationResult:
    """Tests for ArchiveValidationResult."""

    def test_initialization(self):
        """Test validation result initialization."""
        result = ArchiveValidationResult()
        assert result.valid is True
        assert result.errors == []
        assert result.warnings == []
        assert result.info == {}

    def test_add_error(self):
        """Test adding error makes validation fail."""
        result = ArchiveValidationResult()
        result.add_error("Test error")

        assert result.valid is False
        assert "Test error" in result.errors

    def test_add_warning(self):
        """Test adding warning doesn't fail validation."""
        result = ArchiveValidationResult()
        result.add_warning("Test warning")

        assert result.valid is True
        assert "Test warning" in result.warnings

    def test_add_info(self):
        """Test adding informational data."""
        result = ArchiveValidationResult()
        result.add_info("key", "value")

        assert result.info["key"] == "value"

    def test_to_dict(self):
        """Test conversion to dictionary."""
        result = ArchiveValidationResult()
        result.add_error("Error")
        result.add_warning("Warning")
        result.add_info("key", "value")

        d = result.to_dict()
        assert d["valid"] is False
        assert "Error" in d["errors"]
        assert "Warning" in d["warnings"]
        assert d["info"]["key"] == "value"

    def test_bool_evaluation(self):
        """Test boolean evaluation."""
        result = ArchiveValidationResult()
        assert bool(result) is True

        result.add_error("Error")
        assert bool(result) is False


class TestRestoreCheckService:
    """Tests for RestoreCheckService."""

    @pytest.fixture
    def service(self):
        """Create restore check service."""
        return RestoreCheckService()

    @pytest.fixture
    def temp_dir(self, tmp_path):
        """Create temporary directory."""
        return tmp_path

    @pytest.fixture
    def mock_archive(self, temp_dir):
        """Create mock encrypted archive."""
        archive_path = temp_dir / "test.enc"

        # Create minimal SQLite archive
        db_path = temp_dir / "archive.db"
        conn = sqlite3.connect(str(db_path))

        # Create tables
        conn.execute("""
            CREATE TABLE manifest (
                id INTEGER PRIMARY KEY,
                json TEXT NOT NULL
            )
        """)
        conn.execute("CREATE TABLE files (name TEXT, sha256 TEXT, size INTEGER)")
        conn.execute("CREATE TABLE chunks (name TEXT, sequence INTEGER, bytes BLOB)")

        # Create manifest
        manifest = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="test-backup",
            dashboard_id="test-dashboard",
            created_at="2026-01-01T00:00:00Z",
            application_version="2.0.0",
            outreach_schema=1,
            groups=GroupPresence(accounts=True),
            files=[]
        )

        conn.execute(
            "INSERT INTO manifest (id, json) VALUES (?, ?)",
            (1, json.dumps(manifest.to_dict()))
        )
        conn.commit()
        conn.close()

        # Read SQLite data
        with open(db_path, 'rb') as f:
            sqlite_data = f.read()

        # Encrypt it
        password = "test-password"
        encrypted = encrypt_archive(sqlite_data, password)

        # Write encrypted archive
        with open(archive_path, 'wb') as f:
            f.write(encrypted)

        return archive_path, password

    def test_file_not_found(self, service, temp_dir):
        """Test validation when archive file doesn't exist."""
        archive_path = temp_dir / "nonexistent.enc"
        result = service.validate_archive_file(archive_path, "password")

        assert result.valid is False
        assert any("not found" in err.lower() for err in result.errors)

    def test_file_is_directory(self, service, temp_dir):
        """Test validation when path is a directory."""
        result = service.validate_archive_file(temp_dir, "password")

        assert result.valid is False
        assert any("not a file" in err.lower() for err in result.errors)

    def test_invalid_magic_header(self, service, temp_dir):
        """Test validation with invalid magic header."""
        archive_path = temp_dir / "invalid.enc"
        with open(archive_path, 'wb') as f:
            f.write(b"INVALID_HEADER" + b"x" * 100)

        result = service.validate_archive_file(archive_path, "password")

        assert result.valid is False
        assert any("magic header" in err.lower() for err in result.errors)

    def test_wrong_password(self, service, mock_archive):
        """Test validation with wrong password."""
        archive_path, correct_password = mock_archive
        result = service.validate_archive_file(archive_path, "wrong-password")

        assert result.valid is False
        assert any("decrypt" in err.lower() for err in result.errors)

    def test_valid_archive(self, service, mock_archive):
        """Test validation of valid archive."""
        archive_path, password = mock_archive
        result = service.validate_archive_file(archive_path, password)

        # May have warnings about missing admin users, but should be valid structurally
        # Check that it got past decryption and manifest extraction
        assert "backup_id" in result.info
        assert result.info["backup_id"] == "test-backup"

    def test_check_file_exists_success(self, service, temp_dir):
        """Test file existence check - success."""
        result = ArchiveValidationResult()
        archive_path = temp_dir / "test.enc"
        archive_path.touch()

        exists = service._check_file_exists(archive_path, result)

        assert exists is True
        assert result.valid is True
        assert "archive_path" in result.info

    def test_check_magic_header_valid(self, service):
        """Test magic header check - valid."""
        result = ArchiveValidationResult()
        data = MAGIC + b"rest of data"

        valid = service._check_magic_header(data, result)

        assert valid is True
        assert result.info["magic_header"] == "valid"

    def test_check_magic_header_invalid(self, service):
        """Test magic header check - invalid."""
        result = ArchiveValidationResult()
        data = b"INVALID!" + b"rest of data"

        valid = service._check_magic_header(data, result)

        assert valid is False
        assert result.valid is False

    def test_decrypt_archive_success(self, service, mock_archive):
        """Test archive decryption - success."""
        archive_path, password = mock_archive
        result = ArchiveValidationResult()

        with open(archive_path, 'rb') as f:
            encrypted_data = f.read()

        decrypted = service._decrypt_archive(encrypted_data, password, result)

        assert decrypted is not None
        assert result.info["password_valid"] is True

    def test_decrypt_archive_wrong_password(self, service, mock_archive):
        """Test archive decryption - wrong password."""
        archive_path, _ = mock_archive
        result = ArchiveValidationResult()

        with open(archive_path, 'rb') as f:
            encrypted_data = f.read()

        decrypted = service._decrypt_archive(encrypted_data, "wrong", result)

        assert decrypted is None
        assert result.info["password_valid"] is False

    def test_validate_sqlite_container_valid(self, service, mock_archive):
        """Test SQLite container validation - valid."""
        archive_path, password = mock_archive
        result = ArchiveValidationResult()

        with open(archive_path, 'rb') as f:
            encrypted_data = f.read()

        from app.services.backup.crypto import decrypt_archive
        sqlite_data = decrypt_archive(encrypted_data, password)

        manifest = service._validate_sqlite_container(sqlite_data, result)

        assert manifest is not None
        assert manifest.backup_id == "test-backup"
        assert "backup_id" in result.info

    def test_validate_sqlite_container_missing_tables(self, service, temp_dir):
        """Test SQLite validation - missing required tables."""
        # Create SQLite with missing tables
        db_path = temp_dir / "incomplete.db"
        conn = sqlite3.connect(str(db_path))
        conn.execute("CREATE TABLE manifest (id INTEGER, json TEXT)")
        # Missing 'files' and 'chunks' tables
        conn.close()

        with open(db_path, 'rb') as f:
            sqlite_data = f.read()

        result = ArchiveValidationResult()
        manifest = service._validate_sqlite_container(sqlite_data, result)

        assert manifest is None
        assert result.valid is False
        assert any("missing" in err.lower() for err in result.errors)

    def test_check_compatibility_incompatible_format(self, service):
        """Test compatibility check - incompatible format version."""
        manifest = ArchiveManifest(
            format="ksc-lan-data",
            version=999,  # Incompatible
            backup_id="test",
            dashboard_id="test-dashboard",
            created_at="2026-01-01T00:00:00Z",
            application_version="2.0.0",
            outreach_schema=1,
            groups=GroupPresence(),
            files=[]
        )

        result = ArchiveValidationResult()
        service._check_compatibility(manifest, result)

        assert result.valid is False
        assert any("format" in err.lower() for err in result.errors)

    def test_check_required_groups_missing_accounts(self, service):
        """Test required groups check - missing accounts."""
        manifest = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="test",
            dashboard_id="test-dashboard",
            created_at="2026-01-01T00:00:00Z",
            application_version="2.0.0",
            outreach_schema=1,
            groups=GroupPresence(accounts=False),  # Missing
            files=[]
        )

        result = ArchiveValidationResult()
        service._check_required_groups(manifest, result)

        assert result.valid is False
        assert any("accounts" in err.lower() for err in result.errors)

    def test_check_required_groups_no_data_warning(self, service):
        """Test required groups check - no MIS or LMIS warning."""
        manifest = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="test",
            dashboard_id="test-dashboard",
            created_at="2026-01-01T00:00:00Z",
            application_version="2.0.0",
            outreach_schema=1,
            groups=GroupPresence(accounts=True, mis=False, lmis=False),
            files=[]
        )

        result = ArchiveValidationResult()
        service._check_required_groups(manifest, result)

        assert result.valid is True  # Warning, not error
        assert any("neither mis nor lmis" in warn.lower() for warn in result.warnings)

    def test_validate_file_references_no_files_warning(self, service):
        """Test file references validation - no files warning."""
        manifest = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="test",
            dashboard_id="test-dashboard",
            created_at="2026-01-01T00:00:00Z",
            application_version="2.0.0",
            outreach_schema=1,
            groups=GroupPresence(),
            files=[]  # No files
        )

        result = ArchiveValidationResult()
        service._validate_file_references(manifest, result)

        assert result.valid is True
        assert result.info["file_count"] == 0
        assert any("no files" in warn.lower() for warn in result.warnings)

    def test_validate_file_references_unsafe_paths(self, service):
        """Test file references validation - unsafe paths detected."""
        manifest = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="test",
            dashboard_id="test-dashboard",
            created_at="2026-01-01T00:00:00Z",
            application_version="2.0.0",
            outreach_schema=1,
            groups=GroupPresence(),
            files=[
                FileMetadata(name="../etc/passwd", sha256="abc123", size=100),
                FileMetadata(name="/etc/shadow", sha256="def456", size=100)
            ]
        )

        result = ArchiveValidationResult()
        service._validate_file_references(manifest, result)

        assert result.valid is False
        assert any("unsafe" in err.lower() for err in result.errors)

    def test_archive_size_recorded(self, service, mock_archive):
        """Test that archive size is recorded in info."""
        archive_path, password = mock_archive
        result = service.validate_archive_file(archive_path, password)

        assert "archive_size" in result.info
        assert result.info["archive_size"] > 0

    def test_format_version_recorded(self, service, mock_archive):
        """Test that format version is recorded."""
        archive_path, password = mock_archive
        result = service.validate_archive_file(archive_path, password)

        assert "format_version" in result.info
        assert result.info["format_version"] == 1

    def test_schema_version_recorded(self, service, mock_archive):
        """Test that schema version is recorded."""
        archive_path, password = mock_archive
        result = service.validate_archive_file(archive_path, password)

        assert "schema_version" in result.info
        assert result.info["schema_version"] == 1
