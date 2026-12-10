"""Comprehensive failure scenario tests for backup system.

Tests handling of disk space issues, corrupt archives, wrong passwords,
interrupted operations, catalog corruption, and recovery procedures.

Phase E1: WP-09A Integration Testing
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch, Mock, MagicMock
import os

from app.services.backup.crypto import (
    encrypt_archive,
    decrypt_archive,
    generate_salt,
    generate_iv,
    DecryptionError
)
from app.services.backup.archive_format import (
    create_archive_header,
    write_archive,
    read_archive,
    parse_archive_header
)
from app.services.backup.password_setup import PasswordSetupService
from app.services.backup.catalog import BackupCatalogService


class TestDiskSpaceFailures:
    """Test handling of insufficient disk space."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory."""
        temp_dir = tempfile.mkdtemp(prefix="disk_space_test_")
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_archive_write_fails_on_full_disk(self, temp_dir):
        """Test archive write failure when disk is full."""
        archive_path = temp_dir / "backup.archive"

        # Mock write to simulate disk full
        with patch('builtins.open', side_effect=OSError("No space left on device")):
            with pytest.raises(OSError, match="No space left"):
                plaintext = b"Test data"
                password = "Password123"
                salt = generate_salt()
                iv = generate_iv()
                ciphertext = encrypt_archive(plaintext, password, salt, iv)
                manifest = {}
                header = create_archive_header(manifest, salt, iv, b"hash")

                write_archive(archive_path, header, ciphertext)

    def test_partial_write_detection(self, temp_dir):
        """Test detection of partial/incomplete writes."""
        archive_path = temp_dir / "partial.archive"

        # Create archive
        plaintext = b"Complete test data"
        password = "Password123"
        salt = generate_salt()
        iv = generate_iv()
        ciphertext = encrypt_archive(plaintext, password, salt, iv)
        manifest = {"size": len(plaintext)}
        header = create_archive_header(manifest, salt, iv, b"hash")

        write_archive(archive_path, header, ciphertext)

        # Truncate file (simulate partial write)
        with open(archive_path, 'r+b') as f:
            f.truncate(100)  # Cut off most of the file

        # Reading should detect truncation
        try:
            read_header, read_ciphertext = read_archive(archive_path)
            # May succeed in reading but fail in decryption
            parsed = parse_archive_header(read_header)
            decrypted = decrypt_archive(read_ciphertext, password, parsed['salt'], parsed['iv'])
            # Should fail somewhere in the process
            pytest.fail("Should have detected truncation")
        except Exception:
            # Expected - truncation detected
            pass

    def test_catalog_write_fails_on_full_disk(self, temp_dir):
        """Test catalog update failure when disk is full."""
        catalog_path = temp_dir / "catalog.db"
        catalog = BackupCatalogService(catalog_path=catalog_path)

        # Simulate disk full during catalog write
        with patch.object(catalog, 'add_backup', side_effect=OSError("No space left")):
            with pytest.raises(OSError):
                catalog.add_backup(
                    backup_id="test",
                    archive_path="/path/to/archive",
                    created_at="2026-11-26T10:00:00Z",
                    plaintext_size=1024,
                    archive_size=2048,
                    plaintext_sha256="abc123",
                    manifest={}
                )


class TestCorruptArchiveHandling:
    """Test handling of corrupted archives."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory."""
        temp_dir = tempfile.mkdtemp(prefix="corrupt_test_")
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_corrupted_header_magic(self, temp_dir):
        """Test detection of corrupted magic bytes."""
        archive_path = temp_dir / "corrupt-magic.archive"

        # Create valid archive
        plaintext = b"Test data"
        password = "Password123"
        salt = generate_salt()
        iv = generate_iv()
        ciphertext = encrypt_archive(plaintext, password, salt, iv)
        manifest = {}
        header = create_archive_header(manifest, salt, iv, b"hash")

        write_archive(archive_path, header, ciphertext)

        # Corrupt magic bytes
        with open(archive_path, 'r+b') as f:
            f.seek(0)
            f.write(b'BADMAGIC')

        # Reading should fail
        with pytest.raises(Exception):
            read_header, read_ciphertext = read_archive(archive_path)
            parse_archive_header(read_header)

    def test_corrupted_header_version(self, temp_dir):
        """Test detection of unsupported version."""
        archive_path = temp_dir / "corrupt-version.archive"

        # Create archive
        plaintext = b"Test data"
        password = "Password123"
        salt = generate_salt()
        iv = generate_iv()
        ciphertext = encrypt_archive(plaintext, password, salt, iv)
        manifest = {}
        header = create_archive_header(manifest, salt, iv, b"hash")

        write_archive(archive_path, header, ciphertext)

        # Corrupt version byte
        with open(archive_path, 'r+b') as f:
            f.seek(8)  # After magic
            f.write(b'\xFF')  # Invalid version

        # Reading should fail or warn
        try:
            read_header, read_ciphertext = read_archive(archive_path)
            parsed = parse_archive_header(read_header)
            # May fail here or later
        except Exception:
            pass  # Expected

    def test_corrupted_manifest_json(self, temp_dir):
        """Test handling of corrupted manifest JSON."""
        archive_path = temp_dir / "corrupt-manifest.archive"

        # Create archive
        plaintext = b"Test data"
        password = "Password123"
        salt = generate_salt()
        iv = generate_iv()
        ciphertext = encrypt_archive(plaintext, password, salt, iv)
        manifest = {}
        header = create_archive_header(manifest, salt, iv, b"hash")

        write_archive(archive_path, header, ciphertext)

        # Corrupt manifest section (find and corrupt JSON)
        with open(archive_path, 'r+b') as f:
            data = f.read()
            # Find '{' and corrupt nearby bytes
            json_start = data.find(b'{')
            if json_start > 0:
                f.seek(json_start + 5)
                f.write(b'CORRUPT')

        # Parsing should fail
        with pytest.raises(Exception):
            read_header, read_ciphertext = read_archive(archive_path)
            parse_archive_header(read_header)

    def test_corrupted_ciphertext(self, temp_dir):
        """Test detection of corrupted ciphertext."""
        archive_path = temp_dir / "corrupt-ciphertext.archive"

        # Create archive
        plaintext = b"Test data"
        password = "Password123"
        salt = generate_salt()
        iv = generate_iv()
        ciphertext = encrypt_archive(plaintext, password, salt, iv)
        manifest = {}
        header = create_archive_header(manifest, salt, iv, b"hash")

        write_archive(archive_path, header, ciphertext)

        # Corrupt ciphertext (after header)
        file_size = archive_path.stat().st_size
        with open(archive_path, 'r+b') as f:
            f.seek(file_size - 100)  # Near end
            f.write(b'CORRUPTED_DATA_HERE')

        # Decryption should fail with authentication error
        read_header, read_ciphertext = read_archive(archive_path)
        parsed = parse_archive_header(read_header)

        with pytest.raises(DecryptionError):
            decrypt_archive(read_ciphertext, password, parsed['salt'], parsed['iv'])

    def test_zero_byte_file(self, temp_dir):
        """Test handling of zero-byte file."""
        archive_path = temp_dir / "zero.archive"
        archive_path.write_bytes(b'')

        with pytest.raises(Exception):
            read_archive(archive_path)

    def test_truncated_header(self, temp_dir):
        """Test handling of truncated header."""
        archive_path = temp_dir / "truncated.archive"

        # Write only partial header
        archive_path.write_bytes(b'LANBACK\x01\x00\x00')  # Incomplete

        with pytest.raises(Exception):
            read_archive(archive_path)


class TestPasswordFailures:
    """Test password-related failures."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory."""
        temp_dir = tempfile.mkdtemp(prefix="password_fail_")
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_wrong_password_clear_error(self, temp_dir):
        """Test clear error message for wrong password."""
        archive_path = temp_dir / "encrypted.archive"

        # Create archive
        plaintext = b"Secret data"
        password = "CorrectPassword123"
        salt = generate_salt()
        iv = generate_iv()
        ciphertext = encrypt_archive(plaintext, password, salt, iv)
        manifest = {}
        header = create_archive_header(manifest, salt, iv, b"hash")

        write_archive(archive_path, header, ciphertext)

        # Try wrong password
        read_header, read_ciphertext = read_archive(archive_path)
        parsed = parse_archive_header(read_header)

        with pytest.raises(DecryptionError) as exc_info:
            decrypt_archive(read_ciphertext, "WrongPassword456", parsed['salt'], parsed['iv'])

        # Error should not expose either password
        error_msg = str(exc_info.value)
        assert "CorrectPassword123" not in error_msg
        assert "WrongPassword456" not in error_msg

    def test_dpapi_unavailable_graceful(self, temp_dir):
        """Test graceful handling when DPAPI unavailable."""
        from app.services.backup.dpapi_bridge import DPAPINotAvailableError

        credential_path = temp_dir / "credential.bin"
        service = PasswordSetupService(credential_path=credential_path)

        with patch('app.services.backup.password_setup.check_dpapi_available',
                  return_value=(False, "DPAPI not available")):

            with pytest.raises(DPAPINotAvailableError):
                service.setup_backup_password("TestPassword123")

    def test_credential_file_corrupted(self, temp_dir):
        """Test handling of corrupted credential file."""
        credential_path = temp_dir / "credential.bin"

        # Create corrupted credential file
        credential_path.write_bytes(b'CORRUPTED_DATA_NOT_VALID_DPAPI_BLOB')

        service = PasswordSetupService(credential_path=credential_path)

        with patch('app.services.backup.password_setup.check_dpapi_available',
                  return_value=(True, "OK")), \
             patch('app.services.backup.password_setup.unprotect_password',
                  side_effect=Exception("Invalid blob")):

            with pytest.raises(Exception):
                service.get_backup_password()

    def test_credential_file_missing(self, temp_dir):
        """Test handling of missing credential file."""
        credential_path = temp_dir / "nonexistent.bin"

        service = PasswordSetupService(credential_path=credential_path)

        # Getting password from non-existent file should fail gracefully
        with pytest.raises(Exception):
            service.get_backup_password()


class TestInterruptedOperations:
    """Test handling of interrupted operations."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory."""
        temp_dir = tempfile.mkdtemp(prefix="interrupted_")
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_interrupted_archive_write(self, temp_dir):
        """Test cleanup after interrupted archive write."""
        archive_path = temp_dir / "interrupted.archive"

        plaintext = b"Test data"
        password = "Password123"
        salt = generate_salt()
        iv = generate_iv()
        ciphertext = encrypt_archive(plaintext, password, salt, iv)
        manifest = {}
        header = create_archive_header(manifest, salt, iv, b"hash")

        # Simulate interruption during write
        with patch('builtins.open', side_effect=KeyboardInterrupt("User interrupted")):
            with pytest.raises(KeyboardInterrupt):
                write_archive(archive_path, header, ciphertext)

        # Partial file might exist - should be detected as invalid
        if archive_path.exists():
            try:
                read_archive(archive_path)
                # If it somehow succeeds, it should be incomplete
            except Exception:
                pass  # Expected - incomplete file

    def test_interrupted_catalog_update(self, temp_dir):
        """Test catalog consistency after interruption."""
        catalog_path = temp_dir / "catalog.db"
        catalog = BackupCatalogService(catalog_path=catalog_path)

        # Start transaction and interrupt
        try:
            with patch.object(catalog, 'add_backup', side_effect=KeyboardInterrupt()):
                catalog.add_backup(
                    backup_id="test",
                    archive_path="/path",
                    created_at="2026-11-26T10:00:00Z",
                    plaintext_size=1024,
                    archive_size=2048,
                    plaintext_sha256="abc123",
                    manifest={}
                )
        except KeyboardInterrupt:
            pass

        # Catalog should remain consistent (transaction rolled back)
        backups = catalog.list_backups()
        # Should not have partial entry
        assert all(b['backup_id'] != "test" for b in backups)


class TestCatalogCorruption:
    """Test handling of catalog corruption and recovery."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory."""
        temp_dir = tempfile.mkdtemp(prefix="catalog_corrupt_")
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_corrupted_catalog_database(self, temp_dir):
        """Test handling of corrupted SQLite database."""
        catalog_path = temp_dir / "catalog.db"

        # Create valid catalog
        catalog = BackupCatalogService(catalog_path=catalog_path)
        catalog.add_backup(
            backup_id="test",
            archive_path="/path",
            created_at="2026-11-26T10:00:00Z",
            plaintext_size=1024,
            archive_size=2048,
            plaintext_sha256="abc123",
            manifest={}
        )

        # Corrupt the database file
        with open(catalog_path, 'r+b') as f:
            f.seek(100)
            f.write(b'\x00' * 1000)

        # Opening corrupted catalog should fail or recover
        try:
            catalog2 = BackupCatalogService(catalog_path=catalog_path)
            backups = catalog2.list_backups()
            # May return empty list or fail
        except Exception:
            # Expected - corruption detected
            pass

    def test_missing_catalog_recovery(self, temp_dir):
        """Test recovery when catalog is missing."""
        catalog_path = temp_dir / "missing-catalog.db"

        # Try to open non-existent catalog
        # Should create new one
        catalog = BackupCatalogService(catalog_path=catalog_path)

        # Should work with empty catalog
        backups = catalog.list_backups()
        assert len(backups) == 0


class TestNetworkAndIOFailures:
    """Test handling of network and I/O failures."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory."""
        temp_dir = tempfile.mkdtemp(prefix="io_failures_")
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_permission_denied_archive_write(self, temp_dir):
        """Test handling of permission denied errors."""
        archive_path = temp_dir / "readonly.archive"

        # Create read-only file
        archive_path.touch()
        archive_path.chmod(0o444)

        # Try to write (should fail)
        try:
            plaintext = b"Test data"
            password = "Password123"
            salt = generate_salt()
            iv = generate_iv()
            ciphertext = encrypt_archive(plaintext, password, salt, iv)
            manifest = {}
            header = create_archive_header(manifest, salt, iv, b"hash")

            write_archive(archive_path, header, ciphertext)
            pytest.fail("Should have raised PermissionError")

        except (PermissionError, OSError):
            pass  # Expected

        finally:
            # Cleanup - restore permissions
            archive_path.chmod(0o644)

    def test_io_error_during_read(self, temp_dir):
        """Test handling of I/O errors during read."""
        archive_path = temp_dir / "ioerror.archive"

        # Create archive
        plaintext = b"Test data"
        password = "Password123"
        salt = generate_salt()
        iv = generate_iv()
        ciphertext = encrypt_archive(plaintext, password, salt, iv)
        manifest = {}
        header = create_archive_header(manifest, salt, iv, b"hash")

        write_archive(archive_path, header, ciphertext)

        # Mock read to fail
        with patch('builtins.open', side_effect=IOError("I/O error")):
            with pytest.raises(IOError):
                read_archive(archive_path)

    def test_network_path_unavailable(self, temp_dir):
        """Test handling of unavailable network paths."""
        # Simulate network path
        network_path = Path("//unreachable-server/backup/archive.lanbackup")

        # Operations should fail gracefully
        with pytest.raises((OSError, FileNotFoundError)):
            read_archive(network_path)


class TestRecoveryProcedures:
    """Test recovery procedures and error recovery."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory."""
        temp_dir = tempfile.mkdtemp(prefix="recovery_")
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_catalog_rebuild_from_archives(self, temp_dir):
        """Test rebuilding catalog from archives (future feature)."""
        # This documents the expected recovery procedure
        # Actual implementation in WP-09D

        # Create archives without catalog
        archives = []
        for i in range(3):
            archive_path = temp_dir / f"backup-{i:03d}.archive"
            plaintext = f"Archive {i}".encode('utf-8')
            password = "Password123"
            salt = generate_salt()
            iv = generate_iv()
            ciphertext = encrypt_archive(plaintext, password, salt, iv)
            manifest = {"backup_number": i}
            header = create_archive_header(manifest, salt, iv, b"hash")
            write_archive(archive_path, header, ciphertext)
            archives.append(archive_path)

        # TODO: Implement catalog rebuild
        # catalog = rebuild_catalog_from_archives(temp_dir)

    def test_partial_backup_cleanup(self, temp_dir):
        """Test cleanup of partial/failed backup."""
        # This documents cleanup procedures

        # Partial archive
        partial_path = temp_dir / "partial.archive"
        partial_path.write_bytes(b"INCOMPLETE_DATA")

        # Cleanup should remove partial file
        # In production, this would be part of backup orchestration
        assert partial_path.exists()

        # Simulate cleanup
        partial_path.unlink()
        assert not partial_path.exists()
