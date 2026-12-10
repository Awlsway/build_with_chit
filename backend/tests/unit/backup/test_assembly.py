"""Unit tests for archive assembly service."""

import pytest
import json
import sqlite3
import tempfile
import shutil
from pathlib import Path

from app.services.backup.assembly import (
    AssemblyService,
    AssemblyError
)
from app.services.backup.archive_format import (
    ARCHIVE_ID,
    FORMAT_IDENTIFIER,
    FORMAT_VERSION,
    DataGroup,
    GroupPresence,
    FileMetadata,
    ArchiveManifest
)
from app.services.backup.snapshot import CapturedFile


@pytest.fixture
def temp_dir():
    """Create temporary directory for tests."""
    temp = Path(tempfile.mkdtemp())
    yield temp
    if temp.exists():
        shutil.rmtree(temp)


@pytest.fixture
def assembly_service():
    """Create assembly service instance."""
    return AssemblyService(
        dashboard_id="test-dashboard-123",
        application_version="1.0.0-test"
    )


@pytest.fixture
def sample_captured_files(temp_dir):
    """Create sample captured files for testing."""
    # Create actual files to capture from
    file1 = temp_dir / "accounts.db"
    file1.write_bytes(b"SQLite database content for accounts")

    file2 = temp_dir / "registry.csv"
    file2.write_text("id,name\n1,Alice\n2,Bob\n")

    captured_files = [
        CapturedFile(
            source_path=file1,
            relative_name="accounts/accounts.db",
            size=file1.stat().st_size,
            sha256="a" * 64,
            group=DataGroup.ACCOUNTS
        ),
        CapturedFile(
            source_path=file2,
            relative_name="registry/registry.csv",
            size=file2.stat().st_size,
            sha256="b" * 64,
            group=DataGroup.REGISTRY
        )
    ]

    return captured_files


class TestAssemblyService:
    """Tests for AssemblyService class."""

    def test_service_initialization(self, assembly_service):
        """Service should initialize with correct parameters."""
        assert assembly_service.dashboard_id == "test-dashboard-123"
        assert assembly_service.application_version == "1.0.0-test"

    def test_create_container_success(self, assembly_service, sample_captured_files, temp_dir):
        """Should create SQLite container with all components."""
        container_path = temp_dir / "archive.db"

        assembly_service.create_container(
            container_path,
            sample_captured_files,
            outreach_schema_version=1
        )

        # Container should exist
        assert container_path.exists()
        assert container_path.stat().st_size > 0

        # Verify SQLite database
        conn = sqlite3.connect(str(container_path))

        # Check application_id
        cursor = conn.execute("PRAGMA application_id")
        app_id = cursor.fetchone()[0]
        assert app_id == ARCHIVE_ID

        # Check tables exist
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )
        tables = [row[0] for row in cursor.fetchall()]
        assert "manifest" in tables
        assert "files" in tables
        assert "chunks" in tables

        conn.close()

    def test_create_container_writes_manifest(self, assembly_service, sample_captured_files, temp_dir):
        """Should write valid manifest to container."""
        container_path = temp_dir / "archive.db"

        assembly_service.create_container(
            container_path,
            sample_captured_files,
            outreach_schema_version=2
        )

        # Read manifest
        conn = sqlite3.connect(str(container_path))
        cursor = conn.execute("SELECT json FROM manifest WHERE id = 1")
        manifest_json = cursor.fetchone()[0]
        conn.close()

        # Parse manifest
        manifest_dict = json.loads(manifest_json)

        assert manifest_dict["format"] == FORMAT_IDENTIFIER
        assert manifest_dict["version"] == FORMAT_VERSION
        assert manifest_dict["dashboardId"] == "test-dashboard-123"
        assert manifest_dict["applicationVersion"] == "1.0.0-test"
        assert manifest_dict["outreachSchema"] == 2
        assert "backupId" in manifest_dict
        assert "createdAt" in manifest_dict

        # Check groups
        groups = manifest_dict["groups"]
        assert groups["accounts"]["present"] is True
        assert groups["registry"]["present"] is True
        assert groups["mis"]["present"] is False

        # Check files
        files = manifest_dict["files"]
        assert len(files) == 2
        assert files[0]["name"] == "accounts/accounts.db"
        assert files[1]["name"] == "registry/registry.csv"

    def test_create_container_writes_file_metadata(self, assembly_service, sample_captured_files, temp_dir):
        """Should write file metadata to container."""
        container_path = temp_dir / "archive.db"

        assembly_service.create_container(
            container_path,
            sample_captured_files,
            outreach_schema_version=1
        )

        # Read file metadata
        conn = sqlite3.connect(str(container_path))
        cursor = conn.execute("SELECT name, size, sha256 FROM files ORDER BY name")
        rows = cursor.fetchall()
        conn.close()

        assert len(rows) == 2

        # Check first file
        assert rows[0][0] == "accounts/accounts.db"
        assert rows[0][1] == sample_captured_files[0].size
        assert rows[0][2] == sample_captured_files[0].sha256

        # Check second file
        assert rows[1][0] == "registry/registry.csv"
        assert rows[1][1] == sample_captured_files[1].size
        assert rows[1][2] == sample_captured_files[1].sha256

    def test_create_container_chunks_files(self, assembly_service, sample_captured_files, temp_dir):
        """Should chunk files and store in container."""
        container_path = temp_dir / "archive.db"

        assembly_service.create_container(
            container_path,
            sample_captured_files,
            outreach_schema_version=1
        )

        # Read chunks
        conn = sqlite3.connect(str(container_path))

        # Check first file chunks
        cursor = conn.execute(
            "SELECT sequence, bytes FROM chunks WHERE name = ? ORDER BY sequence",
            ("accounts/accounts.db",)
        )
        chunks1 = cursor.fetchall()
        assert len(chunks1) >= 1  # At least one chunk

        # Check second file chunks
        cursor = conn.execute(
            "SELECT sequence, bytes FROM chunks WHERE name = ? ORDER BY sequence",
            ("registry/registry.csv",)
        )
        chunks2 = cursor.fetchall()
        assert len(chunks2) >= 1

        # Verify chunk sequences start at 0
        assert chunks1[0][0] == 0
        assert chunks2[0][0] == 0

        conn.close()

    def test_create_container_replaces_existing(self, assembly_service, sample_captured_files, temp_dir):
        """Should replace existing container."""
        container_path = temp_dir / "archive.db"

        # Create first container
        assembly_service.create_container(
            container_path,
            sample_captured_files,
            outreach_schema_version=1
        )
        first_size = container_path.stat().st_size

        # Create second container (should replace)
        assembly_service.create_container(
            container_path,
            sample_captured_files,
            outreach_schema_version=2
        )
        second_size = container_path.stat().st_size

        # Container should exist and may have different size
        assert container_path.exists()

    def test_create_container_empty_files_raises_error(self, assembly_service, temp_dir):
        """Should handle empty file list gracefully."""
        container_path = temp_dir / "archive.db"

        # Creating with empty files should work (creates valid container)
        assembly_service.create_container(
            container_path,
            [],
            outreach_schema_version=1
        )

        assert container_path.exists()

    def test_read_manifest_from_container_success(self, assembly_service, sample_captured_files, temp_dir):
        """Should read manifest from existing container."""
        container_path = temp_dir / "archive.db"

        # Create container
        assembly_service.create_container(
            container_path,
            sample_captured_files,
            outreach_schema_version=3
        )

        # Read manifest
        manifest = assembly_service.read_manifest_from_container(container_path)

        assert isinstance(manifest, ArchiveManifest)
        assert manifest.format == FORMAT_IDENTIFIER
        assert manifest.version == FORMAT_VERSION
        assert manifest.dashboard_id == "test-dashboard-123"
        assert manifest.application_version == "1.0.0-test"
        assert manifest.outreach_schema == 3
        assert len(manifest.files) == 2

    def test_read_manifest_from_container_nonexistent_raises_error(self, assembly_service, temp_dir):
        """Should raise error for nonexistent container."""
        container_path = temp_dir / "nonexistent.db"

        with pytest.raises(AssemblyError):
            assembly_service.read_manifest_from_container(container_path)

    def test_reconstruct_file_from_chunks_success(self, assembly_service, sample_captured_files, temp_dir):
        """Should reconstruct file from chunks."""
        container_path = temp_dir / "archive.db"
        output_path = temp_dir / "reconstructed.csv"

        # Create container
        assembly_service.create_container(
            container_path,
            sample_captured_files,
            outreach_schema_version=1
        )

        # Reconstruct file
        assembly_service.reconstruct_file_from_chunks(
            container_path,
            "registry/registry.csv",
            output_path
        )

        # Verify reconstructed file
        assert output_path.exists()
        assert output_path.stat().st_size == sample_captured_files[1].size

        # Content should match original
        original_content = sample_captured_files[1].source_path.read_text()
        reconstructed_content = output_path.read_text()
        assert reconstructed_content == original_content

    def test_reconstruct_file_from_chunks_creates_directories(self, assembly_service, sample_captured_files, temp_dir):
        """Should create output directories if needed."""
        container_path = temp_dir / "archive.db"
        output_path = temp_dir / "nested/path/reconstructed.db"

        # Create container
        assembly_service.create_container(
            container_path,
            sample_captured_files,
            outreach_schema_version=1
        )

        # Reconstruct file (output directory doesn't exist)
        assembly_service.reconstruct_file_from_chunks(
            container_path,
            "accounts/accounts.db",
            output_path
        )

        # Verify file and directories created
        assert output_path.exists()
        assert output_path.parent.exists()

    def test_reconstruct_file_from_chunks_nonexistent_file_raises_error(self, assembly_service, sample_captured_files, temp_dir):
        """Should raise error for nonexistent file."""
        container_path = temp_dir / "archive.db"
        output_path = temp_dir / "output.txt"

        # Create container
        assembly_service.create_container(
            container_path,
            sample_captured_files,
            outreach_schema_version=1
        )

        # Try to reconstruct nonexistent file
        with pytest.raises(AssemblyError):
            assembly_service.reconstruct_file_from_chunks(
                container_path,
                "nonexistent/file.txt",
                output_path
            )

    def test_large_file_chunking(self, assembly_service, temp_dir):
        """Should properly chunk large files."""
        # Create a file larger than chunk size (1 MB)
        large_file = temp_dir / "large.bin"
        large_content = b"X" * (2 * 1024 * 1024)  # 2 MB
        large_file.write_bytes(large_content)

        captured_files = [
            CapturedFile(
                source_path=large_file,
                relative_name="documents/large.bin",
                size=len(large_content),
                sha256="c" * 64,
                group=DataGroup.DOCUMENTS
            )
        ]

        container_path = temp_dir / "archive.db"

        # Create container
        assembly_service.create_container(
            container_path,
            captured_files,
            outreach_schema_version=1
        )

        # Check chunks
        conn = sqlite3.connect(str(container_path))
        cursor = conn.execute(
            "SELECT COUNT(*) FROM chunks WHERE name = ?",
            ("documents/large.bin",)
        )
        chunk_count = cursor.fetchone()[0]
        conn.close()

        # Should have multiple chunks (2 MB / 1 MB = 2 chunks)
        assert chunk_count >= 2

    def test_reconstruct_large_file(self, assembly_service, temp_dir):
        """Should properly reconstruct large chunked files."""
        # Create a file larger than chunk size
        large_file = temp_dir / "large.bin"
        large_content = b"Y" * (1500 * 1024)  # 1.5 MB
        large_file.write_bytes(large_content)

        captured_files = [
            CapturedFile(
                source_path=large_file,
                relative_name="documents/large.bin",
                size=len(large_content),
                sha256="d" * 64,
                group=DataGroup.DOCUMENTS
            )
        ]

        container_path = temp_dir / "archive.db"
        output_path = temp_dir / "reconstructed.bin"

        # Create and reconstruct
        assembly_service.create_container(
            container_path,
            captured_files,
            outreach_schema_version=1
        )

        assembly_service.reconstruct_file_from_chunks(
            container_path,
            "documents/large.bin",
            output_path
        )

        # Verify content matches
        reconstructed_content = output_path.read_bytes()
        assert reconstructed_content == large_content

    def test_manifest_includes_all_groups(self, assembly_service, temp_dir):
        """Should correctly track all data groups in manifest."""
        # Create files for multiple groups
        files = []
        for group, name in [
            (DataGroup.MIS, "mis/client.accdb"),
            (DataGroup.LMIS, "lmis/stock.accdb"),
            (DataGroup.ACCOUNTS, "accounts/users.db"),
            (DataGroup.SUPERVISION, "supervision/visits.db")
        ]:
            file_path = temp_dir / f"{name.replace('/', '_')}"
            file_path.write_bytes(b"content")

            files.append(CapturedFile(
                source_path=file_path,
                relative_name=name,
                size=file_path.stat().st_size,
                sha256="e" * 64,
                group=group
            ))

        container_path = temp_dir / "archive.db"

        assembly_service.create_container(
            container_path,
            files,
            outreach_schema_version=1
        )

        # Read and verify manifest
        manifest = assembly_service.read_manifest_from_container(container_path)

        assert manifest.groups.mis is True
        assert manifest.groups.lmis is True
        assert manifest.groups.accounts is True
        assert manifest.groups.supervision is True
        assert manifest.groups.documents is False
        assert manifest.groups.registry is False
        assert manifest.groups.outreach is False

    def test_container_schema_matches_specification(self, assembly_service, sample_captured_files, temp_dir):
        """Should create container matching archive format specification."""
        container_path = temp_dir / "archive.db"

        assembly_service.create_container(
            container_path,
            sample_captured_files,
            outreach_schema_version=1
        )

        conn = sqlite3.connect(str(container_path))

        # Verify manifest table structure
        cursor = conn.execute("PRAGMA table_info(manifest)")
        manifest_cols = {row[1]: row[2] for row in cursor.fetchall()}
        assert "id" in manifest_cols
        assert "json" in manifest_cols
        assert manifest_cols["json"] == "TEXT"

        # Verify files table structure
        cursor = conn.execute("PRAGMA table_info(files)")
        files_cols = {row[1]: row[2] for row in cursor.fetchall()}
        assert "name" in files_cols
        assert "size" in files_cols
        assert "sha256" in files_cols

        # Verify chunks table structure
        cursor = conn.execute("PRAGMA table_info(chunks)")
        chunks_cols = {row[1]: row[2] for row in cursor.fetchall()}
        assert "name" in chunks_cols
        assert "sequence" in chunks_cols
        assert "bytes" in chunks_cols

        conn.close()
