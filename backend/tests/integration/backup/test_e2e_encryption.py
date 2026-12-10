"""Integration tests for backup encryption system.

Tests the complete encryption/decryption cycle, archive format validation,
password handling, and tampering detection.
"""
import pytest
import os
import tempfile
from pathlib import Path

from app.services.backup.crypto import (
    encrypt_archive, decrypt_archive, derive_key,
    calculate_sha256, CryptoError, DecryptionError
)
from app.services.backup.archive_format import (
    MAGIC, validate_magic_header, parse_archive_header
)


class TestEncryptionRoundTrip:
    """Test complete encryption/decryption cycles."""

    def test_small_data_round_trip(self, tmp_path):
        """Test encryption and decryption of small data."""
        password = "test-password-12345"
        plaintext = b"Hello, World! This is a test."

        # Encrypt
        encrypted_path = tmp_path / "encrypted.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        # Verify file exists and has content
        assert encrypted_path.exists()
        assert encrypted_path.stat().st_size > len(plaintext)

        # Decrypt
        decrypted = decrypt_archive(encrypted_path, password)

        # Verify
        assert decrypted == plaintext

    def test_medium_data_round_trip(self, tmp_path):
        """Test encryption and decryption of medium data (100KB)."""
        password = "another-test-password-123"
        plaintext = b"X" * 100_000  # 100KB

        encrypted_path = tmp_path / "encrypted.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        decrypted = decrypt_archive(encrypted_path, password)
        assert decrypted == plaintext

    def test_large_data_round_trip(self, tmp_path):
        """Test encryption and decryption of large data (1MB)."""
        password = "large-data-password-123"
        plaintext = b"Y" * 1_000_000  # 1MB

        encrypted_path = tmp_path / "encrypted.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        decrypted = decrypt_archive(encrypted_path, password)
        assert decrypted == plaintext

    def test_very_large_data_round_trip(self, tmp_path):
        """Test encryption and decryption of very large data (10MB)."""
        password = "very-large-data-password-123"
        plaintext = b"Z" * 10_000_000  # 10MB

        encrypted_path = tmp_path / "encrypted.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        decrypted = decrypt_archive(encrypted_path, password)
        assert decrypted == plaintext

    def test_binary_data_round_trip(self, tmp_path):
        """Test encryption and decryption of binary data."""
        password = "binary-password-12345"
        # Create binary data with all byte values
        plaintext = bytes(range(256)) * 100

        encrypted_path = tmp_path / "encrypted.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        decrypted = decrypt_archive(encrypted_path, password)
        assert decrypted == plaintext

    def test_empty_data(self, tmp_path):
        """Test encryption and decryption of empty data."""
        password = "empty-password-12345"
        plaintext = b""

        encrypted_path = tmp_path / "encrypted.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        decrypted = decrypt_archive(encrypted_path, password)
        assert decrypted == plaintext


class TestArchiveFormat:
    """Test archive format validation."""

    def test_magic_header_present(self, tmp_path):
        """Verify magic header is present in encrypted archive."""
        password = "test-password-12345"
        plaintext = b"Test data"

        encrypted_path = tmp_path / "encrypted.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        # Read first bytes
        with open(encrypted_path, 'rb') as f:
            header = f.read(len(MAGIC))

        assert header == MAGIC

    def test_validate_magic_header_success(self, tmp_path):
        """Test magic header validation with valid archive."""
        password = "test-password-12345"
        plaintext = b"Test data"

        encrypted_path = tmp_path / "encrypted.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        # Should not raise
        validate_magic_header(encrypted_path)

    def test_validate_magic_header_invalid(self, tmp_path):
        """Test magic header validation with invalid file."""
        invalid_path = tmp_path / "invalid.bin"
        invalid_path.write_bytes(b"INVALID_MAGIC_12345")

        with pytest.raises(CryptoError, match="Invalid archive format"):
            validate_magic_header(invalid_path)

    def test_parse_archive_header(self, tmp_path):
        """Test parsing archive header."""
        password = "test-password-12345"
        plaintext = b"Test data"

        encrypted_path = tmp_path / "encrypted.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        # Parse header
        header = parse_archive_header(encrypted_path)

        # Verify structure
        assert 'version' in header
        assert 'salt' in header
        assert 'nonce' in header
        assert len(header['salt']) == 32
        assert len(header['nonce']) == 24


class TestPasswordValidation:
    """Test password validation and authentication."""

    def test_correct_password(self, tmp_path):
        """Test decryption with correct password."""
        password = "correct-password-12345"
        plaintext = b"Secret data"

        encrypted_path = tmp_path / "encrypted.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        # Should succeed
        decrypted = decrypt_archive(encrypted_path, password)
        assert decrypted == plaintext

    def test_wrong_password(self, tmp_path):
        """Test decryption with wrong password."""
        password = "correct-password-12345"
        wrong_password = "wrong-password-12345"
        plaintext = b"Secret data"

        encrypted_path = tmp_path / "encrypted.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        # Should fail
        with pytest.raises(DecryptionError):
            decrypt_archive(encrypted_path, wrong_password)

    def test_slightly_different_password(self, tmp_path):
        """Test that even slight password differences cause failure."""
        password = "Password123"
        wrong_password = "Password124"  # Only last char different
        plaintext = b"Secret data"

        encrypted_path = tmp_path / "encrypted.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        with pytest.raises(DecryptionError):
            decrypt_archive(encrypted_path, wrong_password)

    def test_case_sensitive_password(self, tmp_path):
        """Test that passwords are case-sensitive."""
        password = "Password123"
        wrong_password = "password123"  # Different case
        plaintext = b"Secret data"

        encrypted_path = tmp_path / "encrypted.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        with pytest.raises(DecryptionError):
            decrypt_archive(encrypted_path, wrong_password)


class TestTamperingDetection:
    """Test detection of archive tampering."""

    def test_modified_ciphertext(self, tmp_path):
        """Test detection when ciphertext is modified."""
        password = "test-password-12345"
        plaintext = b"Original data"

        encrypted_path = tmp_path / "encrypted.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        # Tamper with ciphertext (modify byte in middle of file)
        with open(encrypted_path, 'r+b') as f:
            f.seek(len(MAGIC) + 100)  # Skip magic and header
            byte = f.read(1)
            f.seek(-1, 1)
            f.write(bytes([(byte[0] ^ 0xFF) if byte else 0]))

        # Should fail to decrypt
        with pytest.raises(DecryptionError):
            decrypt_archive(encrypted_path, password)

    def test_truncated_archive(self, tmp_path):
        """Test detection when archive is truncated."""
        password = "test-password-12345"
        plaintext = b"Original data that is long enough to test truncation"

        encrypted_path = tmp_path / "encrypted.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        # Truncate file
        original_size = encrypted_path.stat().st_size
        with open(encrypted_path, 'r+b') as f:
            f.truncate(original_size - 10)

        # Should fail to decrypt
        with pytest.raises((DecryptionError, CryptoError)):
            decrypt_archive(encrypted_path, password)

    def test_corrupted_header(self, tmp_path):
        """Test detection when header is corrupted."""
        password = "test-password-12345"
        plaintext = b"Original data"

        encrypted_path = tmp_path / "encrypted.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        # Corrupt salt in header
        with open(encrypted_path, 'r+b') as f:
            f.seek(len(MAGIC) + 2)  # Skip magic and version
            f.write(b'\x00' * 16)  # Corrupt part of salt

        # Should fail to decrypt
        with pytest.raises(DecryptionError):
            decrypt_archive(encrypted_path, password)


class TestKeyDerivation:
    """Test key derivation functions."""

    def test_derive_key_deterministic(self):
        """Test that key derivation is deterministic with same inputs."""
        password = "test-password-12345"
        salt = b"fixed-salt-16bytes123456789012"[:32]

        key1 = derive_key(password, salt)
        key2 = derive_key(password, salt)

        assert key1 == key2

    def test_derive_key_different_passwords(self):
        """Test that different passwords produce different keys."""
        password1 = "password1"
        password2 = "password2"
        salt = b"fixed-salt-16bytes123456789012"[:32]

        key1 = derive_key(password1, salt)
        key2 = derive_key(password2, salt)

        assert key1 != key2

    def test_derive_key_different_salts(self):
        """Test that different salts produce different keys."""
        password = "test-password"
        salt1 = b"salt1" + b"0" * 27
        salt2 = b"salt2" + b"0" * 27

        key1 = derive_key(password, salt1)
        key2 = derive_key(password, salt2)

        assert key1 != key2

    def test_derive_key_length(self):
        """Test that derived key has correct length."""
        password = "test-password-12345"
        salt = b"fixed-salt-16bytes123456789012"[:32]

        key = derive_key(password, salt)

        # ChaCha20-Poly1305 uses 32-byte keys
        assert len(key) == 32


class TestHashFunctions:
    """Test hash and checksum functions."""

    def test_calculate_sha256(self):
        """Test SHA256 calculation."""
        data = b"Test data for hashing"

        hash1 = calculate_sha256(data)
        hash2 = calculate_sha256(data)

        # Deterministic
        assert hash1 == hash2
        # Correct length (32 bytes = 64 hex chars)
        assert len(hash1) == 64

    def test_calculate_sha256_different_data(self):
        """Test that different data produces different hashes."""
        data1 = b"Test data 1"
        data2 = b"Test data 2"

        hash1 = calculate_sha256(data1)
        hash2 = calculate_sha256(data2)

        assert hash1 != hash2


class TestRealWorldScenarios:
    """Test real-world usage scenarios."""

    def test_sqlite_database_round_trip(self, tmp_path):
        """Test encryption and decryption of a SQLite database."""
        import sqlite3

        # Create a test database
        db_path = tmp_path / "test.db"
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        cursor.execute("INSERT INTO users (name) VALUES ('Alice')")
        cursor.execute("INSERT INTO users (name) VALUES ('Bob')")
        conn.commit()
        conn.close()

        # Read database content
        plaintext = db_path.read_bytes()

        # Encrypt
        password = "db-backup-password-123"
        encrypted_path = tmp_path / "test.db.encrypted"
        encrypt_archive(plaintext, password, encrypted_path)

        # Decrypt
        decrypted = decrypt_archive(encrypted_path, password)

        # Write to new file and verify
        restored_path = tmp_path / "restored.db"
        restored_path.write_bytes(decrypted)

        # Verify restored database
        conn = sqlite3.connect(restored_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM users ORDER BY id")
        rows = cursor.fetchall()
        conn.close()

        assert rows == [('Alice',), ('Bob',)]

    def test_multiple_files_same_password(self, tmp_path):
        """Test encrypting multiple files with the same password."""
        password = "shared-password-12345"

        files = {
            "file1.txt": b"Content of file 1",
            "file2.txt": b"Content of file 2",
            "file3.txt": b"Content of file 3",
        }

        # Encrypt all files
        encrypted_files = {}
        for name, content in files.items():
            encrypted_path = tmp_path / f"{name}.encrypted"
            encrypt_archive(content, password, encrypted_path)
            encrypted_files[name] = encrypted_path

        # Decrypt all files
        for name, encrypted_path in encrypted_files.items():
            decrypted = decrypt_archive(encrypted_path, password)
            assert decrypted == files[name]

    def test_unicode_in_plaintext(self, tmp_path):
        """Test encryption of Unicode text data."""
        password = "unicode-password-12345"
        plaintext = "Hello 世界! Привет мир! 🎉".encode('utf-8')

        encrypted_path = tmp_path / "encrypted.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        decrypted = decrypt_archive(encrypted_path, password)

        assert decrypted == plaintext
        assert decrypted.decode('utf-8') == "Hello 世界! Привет мир! 🎉"
