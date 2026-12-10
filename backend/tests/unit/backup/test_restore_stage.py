"""Unit tests for backup archive staging service."""

import pytest
import sqlite3
import json
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from app.services.backup.restore_stage import (
    RestoreStageService,
    StagingResult,
    RestoreStageError,
    InsufficientSpaceError,
    UnsafePathError
)
from app.services.backup.crypto import encrypt_archive
from app.services.backup.archive_format import (
    ArchiveManifest,
    GroupPresence,
    FileMetadata
)


class TestStagingResult:
    """Tests for StagingResult."""

    def test_initialization(self):
        """Test staging result initialization."""
        result = StagingResult()
        assert result.success is False
        assert result.staging_path is None
        assert result.extracted_files == []
        assert result.warnings == []
        assert result.manifest is None

    def test_to_dict(self):
        """Test conversion to dictionary."""
        result = StagingResult()
        result.success = True
        result.staging_path = Path("/tmp/staging")
        result.extracted_files = ["file1.db", "file2.db"]

        d = result.to_dict()
        assert d["success"] is True
        assert "staging" in d["staging_path"]
        assert len(d["extracted_files"]) == 2


class TestRestoreStageService:
    """Tests for RestoreStageService."""

    @pytest.fixture
    def service(self, tmp_path):
        """Create restore stage service with temp staging root."""
        staging_root = tmp_path / "staging"
        return RestoreStageService(staging_root=staging_root)

    @pytest.fixture
    def mock_archive_data(self):
        """Create mock archive data."""
        # Create manifest
        manifest = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="test-backup-123",
            dashboard_id="test-dashboard",
            created_at="2026-01-01T00:00:00Z",
            application_version="2.0.0",
            outreach_schema=1,
            groups=GroupPresence(accounts=True),
            files=[
                FileMetadata(
                    name="accounts/users.db",
                    sha256="a" * 64,
                    size=1024
                )
            ]
        )

        # Create SQLite archive
        import tempfile
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
            db_path = tmp.name

        conn = sqlite3.connect(db_path)

        # Create tables
        conn.execute("""
            CREATE TABLE manifest (
                id INTEGER PRIMARY KEY,
                json TEXT NOT NULL
            )
        """)
        conn.execute("CREATE TABLE files (name TEXT, sha256 TEXT, size INTEGER)")
        conn.execute("CREATE TABLE chunks (name TEXT, sequence INTEGER, bytes BLOB)")

        # Insert manifest
        conn.execute(
            "INSERT INTO manifest (id, json) VALUES (?, ?)",
            (1, json.dumps(manifest.to_dict()))
        )

        # Insert file metadata
        conn.execute(
            "INSERT INTO files (name, sha256, size) VALUES (?, ?, ?)",
            ("accounts/users.db", "a" * 64, 1024)
        )

        # Insert file chunks (create fake database content)
        fake_db_content = b"SQLite format 3\x00" + b"\x00" * 1000
        conn.execute(
            "INSERT INTO chunks (name, sequence, bytes) VALUES (?, ?, ?)",
            ("accounts/users.db", 0, fake_db_content)
        )

        conn.commit()
        conn.close()

        # Read SQLite data
        with open(db_path, 'rb') as f:
            sqlite_data = f.read()

        Path(db_path).unlink()

        return sqlite_data, manifest

    @pytest.fixture
    def encrypted_archive(self, tmp_path, mock_archive_data):
        """Create encrypted archive file."""
        sqlite_data, manifest = mock_archive_data
        password = "test-password"

        # Encrypt
        encrypted = encrypt_archive(sqlite_data, password)

        # Write to file
        archive_path = tmp_path / "test.enc"
        with open(archive_path, 'wb') as f:
            f.write(encrypted)

        return archive_path, password, manifest

    def test_stage_archive_success(self, service, encrypted_archive):
        """Test successful archive staging."""
        archive_path, password, expected_manifest = encrypted_archive

        result = service.stage_archive(archive_path, password)

        assert result.success is True
        assert result.staging_path is not None
        assert result.staging_path.exists()
        assert result.manifest.backup_id == expected_manifest.backup_id
        assert len(result.extracted_files) == 1

    def test_stage_archive_nonexistent_file(self, service, tmp_path):
        """Test staging nonexistent archive."""
        archive_path = tmp_path / "nonexistent.enc"

        with pytest.raises(RestoreStageError) as exc_info:
            service.stage_archive(archive_path, "password")

        assert "validation failed" in str(exc_info.value).lower()

    def test_stage_archive_wrong_password(self, service, encrypted_archive):
        """Test staging with wrong password."""
        archive_path, _, _ = encrypted_archive

        with pytest.raises(RestoreStageError):
            service.stage_archive(archive_path, "wrong-password")

    def test_stage_archive_already_exists(self, service, encrypted_archive):
        """Test staging when staging directory already exists."""
        archive_path, password, _ = encrypted_archive

        # Stage once
        result1 = service.stage_archive(archive_path, password)
        assert result1.success is True

        # Try to stage again without force
        with pytest.raises(RestoreStageError) as exc_info:
            service.stage_archive(archive_path, password, force=False)

        assert "already exists" in str(exc_info.value).lower()

    def test_stage_archive_force_overwrite(self, service, encrypted_archive):
        """Test staging with force overwrite."""
        archive_path, password, _ = encrypted_archive

        # Stage once
        result1 = service.stage_archive(archive_path, password)
        staging_path1 = result1.staging_path

        # Stage again with force=True
        result2 = service.stage_archive(archive_path, password, force=True)

        assert result2.success is True
        assert result2.staging_path == staging_path1

    def test_validate_file_paths_safe(self, service):
        """Test file path validation - safe paths."""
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
                FileMetadata(name="accounts/users.db", sha256="abc", size=100),
                FileMetadata(name="mis/data.accdb", sha256="def", size=200)
            ]
        )

        # Should not raise
        service._validate_file_paths(manifest)

    def test_validate_file_paths_path_traversal(self, service):
        """Test file path validation - path traversal attempt."""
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
                FileMetadata(name="../etc/passwd", sha256="abc", size=100)
            ]
        )

        with pytest.raises(UnsafePathError) as exc_info:
            service._validate_file_paths(manifest)

        assert "unsafe" in str(exc_info.value).lower()

    def test_validate_file_paths_absolute_path(self, service):
        """Test file path validation - absolute path."""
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
                FileMetadata(name="/etc/passwd", sha256="abc", size=100)
            ]
        )

        with pytest.raises(UnsafePathError):
            service._validate_file_paths(manifest)

    def test_validate_file_paths_windows_drive(self, service):
        """Test file path validation - Windows drive letter."""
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
                FileMetadata(name="C:\\Windows\\System32\\config\\SAM", sha256="abc", size=100)
            ]
        )

        with pytest.raises(UnsafePathError):
            service._validate_file_paths(manifest)

    def test_staging_metadata_saved(self, service, encrypted_archive):
        """Test that staging metadata is saved."""
        archive_path, password, _ = encrypted_archive

        result = service.stage_archive(archive_path, password)

        metadata_path = result.staging_path / "staging_metadata.json"
        assert metadata_path.exists()

        with open(metadata_path, 'r') as f:
            metadata = json.load(f)

        assert metadata["backup_id"] == result.manifest.backup_id
        assert "staged_at" in metadata

    def test_remove_staged_archive_success(self, service, encrypted_archive):
        """Test removing staged archive."""
        archive_path, password, _ = encrypted_archive

        # Stage archive
        result = service.stage_archive(archive_path, password)
        backup_id = result.manifest.backup_id

        # Remove it
        removed = service.remove_staged_archive(backup_id)

        assert removed is True
        assert not result.staging_path.exists()

    def test_remove_staged_archive_not_found(self, service):
        """Test removing non-existent staged archive."""
        removed = service.remove_staged_archive("nonexistent-id")
        assert removed is False

    def test_list_staged_archives_empty(self, service):
        """Test listing staged archives when none exist."""
        staged = service.list_staged_archives()
        assert staged == []

    def test_list_staged_archives_with_data(self, service, encrypted_archive):
        """Test listing staged archives with data."""
        archive_path, password, _ = encrypted_archive

        # Stage archive
        service.stage_archive(archive_path, password)

        # List staged
        staged = service.list_staged_archives()

        assert len(staged) == 1
        assert "backup_id" in staged[0]

    def test_checksum_verification_pass(self, service, encrypted_archive):
        """Test checksum verification passes for valid files."""
        archive_path, password, _ = encrypted_archive

        result = service.stage_archive(archive_path, password)

        # If we got here, checksums passed
        assert result.success is True

    def test_extract_manifest_success(self, service, mock_archive_data):
        """Test manifest extraction from SQLite."""
        sqlite_data, expected_manifest = mock_archive_data

        manifest = service._extract_manifest(sqlite_data)

        assert manifest.backup_id == expected_manifest.backup_id
        assert manifest.version == expected_manifest.version

    def test_extract_manifest_no_manifest(self, service, tmp_path):
        """Test manifest extraction when manifest missing."""
        # Create SQLite without manifest
        db_path = tmp_path / "no_manifest.db"
        conn = sqlite3.connect(str(db_path))
        conn.execute("CREATE TABLE manifest (id INTEGER, json TEXT)")
        # Don't insert manifest
        conn.commit()
        conn.close()

        with open(db_path, 'rb') as f:
            sqlite_data = f.read()

        with pytest.raises(RestoreStageError) as exc_info:
            service._extract_manifest(sqlite_data)

        assert "manifest not found" in str(exc_info.value).lower()

    def test_reconstruct_file_success(self, service, mock_archive_data):
        """Test file reconstruction from chunks."""
        sqlite_data, _ = mock_archive_data

        import tempfile
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
            tmp.write(sqlite_data)
            tmp_path = tmp.name

        conn = sqlite3.connect(tmp_path)

        # Reconstruct file
        file_data = service._reconstruct_file(conn, "accounts/users.db")

        assert len(file_data) > 0
        assert file_data.startswith(b"SQLite format 3")

        conn.close()
        Path(tmp_path).unlink()

    def test_reconstruct_file_no_chunks(self, service, tmp_path):
        """Test file reconstruction when no chunks exist."""
        # Create SQLite with chunks table but no data
        db_path = tmp_path / "no_chunks.db"
        conn = sqlite3.connect(str(db_path))
        conn.execute("CREATE TABLE chunks (name TEXT, sequence INTEGER, bytes BLOB)")
        conn.commit()

        with pytest.raises(RestoreStageError) as exc_info:
            service._reconstruct_file(conn, "nonexistent.db")

        assert "no chunks found" in str(exc_info.value).lower()

        conn.close()

    def test_staging_path_structure(self, service, encrypted_archive):
        """Test that staging path follows expected structure."""
        archive_path, password, manifest = encrypted_archive

        result = service.stage_archive(archive_path, password)

        # Staging path should be staging_root / backup_id
        assert result.staging_path.name == manifest.backup_id
        assert result.staging_path.parent == service.staging_root

    def test_extracted_files_created(self, service, encrypted_archive):
        """Test that extracted files are actually created."""
        archive_path, password, _ = encrypted_archive

        result = service.stage_archive(archive_path, password)

        # Check that extracted file exists
        for file_name in result.extracted_files:
            file_path = result.staging_path / file_name
            assert file_path.exists()
            assert file_path.stat().st_size > 0

    @patch('shutil.disk_usage')
    def test_check_disk_space_sufficient(self, mock_disk_usage, service, mock_archive_data):
        """Test disk space check when sufficient space available."""
        sqlite_data, _ = mock_archive_data
        result = StagingResult()

        # Mock sufficient space
        mock_disk_usage.return_value = Mock(free=100_000_000)

        # Should not raise
        service._check_disk_space(sqlite_data, result)

        assert len(result.warnings) == 0

    @patch('shutil.disk_usage')
    def test_check_disk_space_insufficient(self, mock_disk_usage, service, mock_archive_data):
        """Test disk space check when insufficient space."""
        sqlite_data, _ = mock_archive_data
        result = StagingResult()

        # Mock insufficient space
        mock_disk_usage.return_value = Mock(free=100)

        with pytest.raises(InsufficientSpaceError) as exc_info:
            service._check_disk_space(sqlite_data, result)

        assert "insufficient" in str(exc_info.value).lower()
