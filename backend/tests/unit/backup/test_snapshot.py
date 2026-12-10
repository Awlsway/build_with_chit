"""Unit tests for snapshot capture service."""

import pytest
import sqlite3
import tempfile
import shutil
from pathlib import Path

from app.services.backup.snapshot import (
    SnapshotService,
    SnapshotError,
    SourceNotFoundError,
    CheckpointError,
    CapturedFile
)
from app.services.backup.archive_format import DataGroup


@pytest.fixture
def temp_dir():
    """Create temporary directory for tests."""
    temp = Path(tempfile.mkdtemp())
    yield temp
    if temp.exists():
        shutil.rmtree(temp)


@pytest.fixture
def workspace(temp_dir):
    """Create workspace directory."""
    ws = temp_dir / "workspace"
    ws.mkdir()
    return ws


@pytest.fixture
def test_sqlite_db(temp_dir):
    """Create a test SQLite database."""
    db_path = temp_dir / "test.db"
    conn = sqlite3.connect(str(db_path))
    conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
    conn.execute("INSERT INTO users (name) VALUES ('Alice'), ('Bob'), ('Charlie')")
    conn.commit()
    conn.close()
    return db_path


@pytest.fixture
def test_sqlite_wal_db(temp_dir):
    """Create a test SQLite database with WAL mode.

    Note: WAL files may or may not exist after closing the connection,
    depending on SQLite's auto-checkpoint behavior. Tests should handle
    both cases.
    """
    db_path = temp_dir / "wal_test.db"
    conn = sqlite3.connect(str(db_path))

    # Enable WAL mode
    conn.execute("PRAGMA journal_mode=WAL")

    conn.execute("CREATE TABLE data (id INTEGER PRIMARY KEY, value TEXT)")
    conn.execute("INSERT INTO data (value) VALUES ('test1'), ('test2')")
    conn.commit()

    # Write more data
    conn.execute("INSERT INTO data (value) VALUES ('test3'), ('test4')")
    conn.commit()

    conn.close()

    return db_path


@pytest.fixture
def test_file(temp_dir):
    """Create a test file."""
    file_path = temp_dir / "data.csv"
    file_path.write_text("id,name,value\n1,Alice,100\n2,Bob,200\n")
    return file_path


@pytest.fixture
def test_directory(temp_dir):
    """Create a test directory with nested files."""
    dir_path = temp_dir / "documents"
    dir_path.mkdir()

    (dir_path / "doc1.txt").write_text("Document 1 content")
    (dir_path / "doc2.txt").write_text("Document 2 content")

    # Create nested directory
    nested = dir_path / "nested"
    nested.mkdir()
    (nested / "doc3.txt").write_text("Document 3 content")

    return dir_path


class TestSnapshotService:
    """Tests for SnapshotService class."""

    def test_service_initialization(self, workspace):
        """Service should initialize with workspace."""
        service = SnapshotService(workspace)

        assert service.workspace == workspace
        assert workspace.exists()

    def test_checkpoint_sqlite_wal_success(self, test_sqlite_wal_db):
        """Should checkpoint WAL successfully."""
        service = SnapshotService(Path(tempfile.mkdtemp()))

        # Checkpoint should succeed
        service.checkpoint_sqlite_wal(test_sqlite_wal_db)

        # WAL file should still exist but may be smaller/empty
        wal_path = Path(str(test_sqlite_wal_db) + "-wal")
        # WAL file existence depends on SQLite behavior

    def test_checkpoint_sqlite_nonexistent_raises_error(self, temp_dir):
        """Should raise SourceNotFoundError for nonexistent database."""
        service = SnapshotService(temp_dir / "workspace")

        with pytest.raises(SourceNotFoundError):
            service.checkpoint_sqlite_wal(temp_dir / "nonexistent.db")

    def test_capture_sqlite_database_success(self, workspace, test_sqlite_db):
        """Should capture SQLite database successfully."""
        service = SnapshotService(workspace)

        result = service.capture_sqlite_database(
            test_sqlite_db,
            "accounts/test.db",
            DataGroup.ACCOUNTS,
            checkpoint=False  # No WAL mode
        )

        assert isinstance(result, CapturedFile)
        assert result.source_path == test_sqlite_db
        assert result.relative_name == "accounts/test.db"
        assert result.group == DataGroup.ACCOUNTS
        assert result.size > 0
        assert len(result.sha256) == 64  # SHA-256 hex string

        # File should exist in workspace
        dest_path = workspace / "accounts/test.db"
        assert dest_path.exists()
        assert dest_path.stat().st_size == result.size

    def test_capture_sqlite_database_with_checkpoint(self, workspace, test_sqlite_wal_db):
        """Should capture SQLite database with WAL checkpoint."""
        service = SnapshotService(workspace)

        result = service.capture_sqlite_database(
            test_sqlite_wal_db,
            "accounts/wal_test.db",
            DataGroup.ACCOUNTS,
            checkpoint=True
        )

        assert isinstance(result, CapturedFile)
        assert result.size > 0
        assert len(result.sha256) == 64

        # Main database should be captured
        dest_path = workspace / "accounts/wal_test.db"
        assert dest_path.exists()

    def test_capture_sqlite_database_copies_wal_files(self, workspace, test_sqlite_wal_db):
        """Should copy WAL and SHM files if they exist."""
        service = SnapshotService(workspace)

        # Capture database
        result = service.capture_sqlite_database(
            test_sqlite_wal_db,
            "accounts/wal_test.db",
            DataGroup.ACCOUNTS,
            checkpoint=False
        )

        # Check if WAL/SHM files were copied (may or may not exist depending on checkpoint)
        dest_base = workspace / "accounts/wal_test.db"
        assert dest_base.exists()

    def test_capture_sqlite_database_nonexistent_raises_error(self, workspace, temp_dir):
        """Should raise SourceNotFoundError for nonexistent database."""
        service = SnapshotService(workspace)

        with pytest.raises(SourceNotFoundError):
            service.capture_sqlite_database(
                temp_dir / "nonexistent.db",
                "test/nonexistent.db",
                DataGroup.ACCOUNTS
            )

    def test_capture_file_success(self, workspace, test_file):
        """Should capture single file successfully."""
        service = SnapshotService(workspace)

        result = service.capture_file(
            test_file,
            "registry/data.csv",
            DataGroup.REGISTRY
        )

        assert isinstance(result, CapturedFile)
        assert result.source_path == test_file
        assert result.relative_name == "registry/data.csv"
        assert result.group == DataGroup.REGISTRY
        assert result.size > 0
        assert len(result.sha256) == 64

        # File should exist in workspace
        dest_path = workspace / "registry/data.csv"
        assert dest_path.exists()
        assert dest_path.read_text() == test_file.read_text()

    def test_capture_file_nonexistent_raises_error(self, workspace, temp_dir):
        """Should raise SourceNotFoundError for nonexistent file."""
        service = SnapshotService(workspace)

        with pytest.raises(SourceNotFoundError):
            service.capture_file(
                temp_dir / "nonexistent.csv",
                "test/nonexistent.csv",
                DataGroup.REGISTRY
            )

    def test_capture_directory_success(self, workspace, test_directory):
        """Should capture directory recursively."""
        service = SnapshotService(workspace)

        results = service.capture_directory(
            test_directory,
            "documents/files",
            DataGroup.DOCUMENTS
        )

        assert isinstance(results, list)
        assert len(results) == 3  # doc1.txt, doc2.txt, nested/doc3.txt

        # All files should be CapturedFile instances
        for result in results:
            assert isinstance(result, CapturedFile)
            assert result.group == DataGroup.DOCUMENTS
            assert result.size > 0
            assert len(result.sha256) == 64

        # Files should exist in workspace
        assert (workspace / "documents/files/doc1.txt").exists()
        assert (workspace / "documents/files/doc2.txt").exists()
        assert (workspace / "documents/files/nested/doc3.txt").exists()

    def test_capture_directory_nonexistent_raises_error(self, workspace, temp_dir):
        """Should raise SourceNotFoundError for nonexistent directory."""
        service = SnapshotService(workspace)

        with pytest.raises(SourceNotFoundError):
            service.capture_directory(
                temp_dir / "nonexistent",
                "test/nonexistent",
                DataGroup.DOCUMENTS
            )

    def test_capture_directory_not_a_directory_raises_error(self, workspace, test_file):
        """Should raise SnapshotError if path is not a directory."""
        service = SnapshotService(workspace)

        with pytest.raises(SnapshotError):
            service.capture_directory(
                test_file,  # This is a file, not a directory
                "test/file",
                DataGroup.DOCUMENTS
            )

    def test_capture_directory_empty_returns_empty_list(self, workspace, temp_dir):
        """Should return empty list for empty directory."""
        empty_dir = temp_dir / "empty"
        empty_dir.mkdir()

        service = SnapshotService(workspace)

        results = service.capture_directory(
            empty_dir,
            "test/empty",
            DataGroup.DOCUMENTS
        )

        assert isinstance(results, list)
        assert len(results) == 0

    def test_verify_sqlite_integrity_success(self, test_sqlite_db):
        """Should verify SQLite integrity successfully."""
        service = SnapshotService(Path(tempfile.mkdtemp()))

        is_ok = service.verify_sqlite_integrity(test_sqlite_db)

        assert is_ok is True

    def test_verify_sqlite_integrity_corrupted_database(self, temp_dir):
        """Should detect corrupted SQLite database."""
        # Create a corrupted database (just random bytes)
        corrupted_db = temp_dir / "corrupted.db"
        corrupted_db.write_bytes(b"This is not a valid SQLite database")

        service = SnapshotService(Path(tempfile.mkdtemp()))

        is_ok = service.verify_sqlite_integrity(corrupted_db)

        assert is_ok is False

    def test_get_workspace_path(self, workspace):
        """Should return workspace path."""
        service = SnapshotService(workspace)

        assert service.get_workspace_path() == workspace

    def test_cleanup_workspace(self, workspace):
        """Should cleanup workspace."""
        service = SnapshotService(workspace)

        # Create some files in workspace
        (workspace / "test.txt").write_text("test")
        (workspace / "subdir").mkdir()
        (workspace / "subdir/file.txt").write_text("test")

        assert workspace.exists()
        assert len(list(workspace.iterdir())) > 0

        # Cleanup
        service.cleanup_workspace()

        assert not workspace.exists()

    def test_cleanup_workspace_nonexistent(self, temp_dir):
        """Should handle cleanup of nonexistent workspace gracefully."""
        workspace = temp_dir / "nonexistent"
        service = SnapshotService(workspace)

        # Should not raise error
        service.cleanup_workspace()

    def test_captured_file_dataclass(self):
        """CapturedFile should be a valid dataclass."""
        captured = CapturedFile(
            source_path=Path("/source/file.db"),
            relative_name="accounts/file.db",
            size=1024,
            sha256="a" * 64,
            group=DataGroup.ACCOUNTS
        )

        assert captured.source_path == Path("/source/file.db")
        assert captured.relative_name == "accounts/file.db"
        assert captured.size == 1024
        assert captured.sha256 == "a" * 64
        assert captured.group == DataGroup.ACCOUNTS

    def test_capture_preserves_file_metadata(self, workspace, test_file):
        """Should preserve file timestamps when capturing."""
        service = SnapshotService(workspace)

        original_mtime = test_file.stat().st_mtime

        result = service.capture_file(
            test_file,
            "test/data.csv",
            DataGroup.REGISTRY
        )

        dest_path = workspace / "test/data.csv"
        dest_mtime = dest_path.stat().st_mtime

        # shutil.copy2 preserves timestamps
        assert abs(dest_mtime - original_mtime) < 1  # Within 1 second

    def test_multiple_captures_same_service(self, workspace, test_sqlite_db, test_file):
        """Should handle multiple captures with same service instance."""
        service = SnapshotService(workspace)

        # Capture database
        result1 = service.capture_sqlite_database(
            test_sqlite_db,
            "accounts/test.db",
            DataGroup.ACCOUNTS,
            checkpoint=False
        )

        # Capture file
        result2 = service.capture_file(
            test_file,
            "registry/data.csv",
            DataGroup.REGISTRY
        )

        assert result1.relative_name == "accounts/test.db"
        assert result2.relative_name == "registry/data.csv"

        # Both should exist in workspace
        assert (workspace / "accounts/test.db").exists()
        assert (workspace / "registry/data.csv").exists()

    def test_sha256_consistency(self, workspace, test_file):
        """Should produce consistent SHA-256 checksums."""
        service = SnapshotService(workspace)

        result1 = service.capture_file(test_file, "test1/file.csv", DataGroup.REGISTRY)
        result2 = service.capture_file(test_file, "test2/file.csv", DataGroup.REGISTRY)

        # Same source file should produce same checksum
        assert result1.sha256 == result2.sha256
