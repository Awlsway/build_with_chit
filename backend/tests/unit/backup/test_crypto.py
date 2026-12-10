"""Tests for backup cryptographic services."""

import os
import pytest
from pathlib import Path

from app.services.backup.crypto import (
    derive_key,
    encrypt_archive,
    decrypt_archive,
    calculate_sha256,
    calculate_file_sha256,
    validate_password_strength,
    generate_salt,
    generate_iv,
    secure_zero,
    CryptoError,
    DecryptionError,
    InvalidArchiveError
)
from app.services.backup.archive_format import (
    MAGIC,
    HEADER_SIZE,
    TAG_SIZE,
    SCRYPT_DKLEN,
    GCM_IV_SIZE
)


class TestKeyDerivation:
    """Test scrypt key derivation."""

    def test_derive_key_valid(self):
        """Test key derivation with valid inputs."""
        password = "test-password-123"
        salt = os.urandom(16)

        key = derive_key(password, salt)

        assert isinstance(key, bytes)
        assert len(key) == SCRYPT_DKLEN
        assert len(key) == 32  # 256 bits

    def test_derive_key_deterministic(self):
        """Test that same password+salt produces same key."""
        password = "test-password-123"
        salt = os.urandom(16)

        key1 = derive_key(password, salt)
        key2 = derive_key(password, salt)

        assert key1 == key2

    def test_derive_key_different_salt(self):
        """Test that different salt produces different key."""
        password = "test-password-123"
        salt1 = os.urandom(16)
        salt2 = os.urandom(16)

        key1 = derive_key(password, salt1)
        key2 = derive_key(password, salt2)

        assert key1 != key2

    def test_derive_key_different_password(self):
        """Test that different password produces different key."""
        salt = os.urandom(16)
        password1 = "password-one"
        password2 = "password-two"

        key1 = derive_key(password1, salt)
        key2 = derive_key(password2, salt)

        assert key1 != key2

    def test_derive_key_invalid_salt_length(self):
        """Test that invalid salt length raises error."""
        password = "test-password"

        with pytest.raises(ValueError, match="Salt must be 16 bytes"):
            derive_key(password, b"short")

        with pytest.raises(ValueError, match="Salt must be 16 bytes"):
            derive_key(password, b"toolongsalttoolongsalt")


class TestEncryption:
    """Test archive encryption."""

    def test_encrypt_valid_data(self):
        """Test encrypting valid data."""
        plaintext = b"Test data for encryption"
        password = "test-password-123"
        salt = os.urandom(16)
        iv = os.urandom(GCM_IV_SIZE)

        encrypted = encrypt_archive(plaintext, password, salt, iv)

        assert isinstance(encrypted, bytes)
        assert len(encrypted) > len(plaintext)
        assert len(encrypted) == HEADER_SIZE + len(plaintext) + TAG_SIZE

    def test_encrypt_ciphertext_differs_from_plaintext(self):
        """Test that encrypted data is different from plaintext."""
        plaintext = b"Test data for encryption"
        password = "test-password-123"

        encrypted = encrypt_archive(plaintext, password)

        # Ciphertext (excluding header and tag) should differ from plaintext
        ciphertext = encrypted[HEADER_SIZE:-TAG_SIZE]
        assert ciphertext != plaintext

    def test_encrypt_generates_random_salt_and_iv(self):
        """Test that encryption generates random salt and IV when not provided."""
        plaintext = b"Test data"
        password = "test-password"

        encrypted1 = encrypt_archive(plaintext, password)
        encrypted2 = encrypt_archive(plaintext, password)

        # Different random salt/IV should produce different ciphertext
        assert encrypted1 != encrypted2

        # But headers should be valid
        assert encrypted1[:8] == MAGIC
        assert encrypted2[:8] == MAGIC

    def test_encrypt_deterministic_with_fixed_iv(self):
        """Test encryption is deterministic with fixed salt and IV."""
        plaintext = b"Test data"
        password = "test-password"
        salt = os.urandom(16)
        iv = os.urandom(GCM_IV_SIZE)

        encrypted1 = encrypt_archive(plaintext, password, salt, iv)
        encrypted2 = encrypt_archive(plaintext, password, salt, iv)

        assert encrypted1 == encrypted2

    def test_encrypt_magic_header(self):
        """Test that encrypted archive has correct magic header."""
        plaintext = b"Test data"
        password = "test-password"

        encrypted = encrypt_archive(plaintext, password)

        assert encrypted[:8] == MAGIC

    def test_encrypt_invalid_salt_length(self):
        """Test that invalid salt length raises error."""
        plaintext = b"Test data"
        password = "test-password"
        bad_salt = b"short"

        with pytest.raises(ValueError, match="Salt must be 16 bytes"):
            encrypt_archive(plaintext, password, salt=bad_salt)

    def test_encrypt_invalid_iv_length(self):
        """Test that invalid IV length raises error."""
        plaintext = b"Test data"
        password = "test-password"
        salt = os.urandom(16)
        bad_iv = b"short"

        with pytest.raises(ValueError, match=f"IV must be {GCM_IV_SIZE} bytes"):
            encrypt_archive(plaintext, password, salt=salt, iv=bad_iv)


class TestDecryption:
    """Test archive decryption."""

    def test_decrypt_valid_archive(self):
        """Test decrypting valid encrypted archive."""
        plaintext = b"Test data for round-trip"
        password = "test-password-123"

        # Encrypt
        encrypted = encrypt_archive(plaintext, password)

        # Decrypt
        decrypted = decrypt_archive(encrypted, password)

        assert decrypted == plaintext

    def test_decrypt_wrong_password(self):
        """Test that wrong password raises DecryptionError."""
        plaintext = b"Test data"
        correct_password = "correct-password"
        wrong_password = "wrong-password"

        encrypted = encrypt_archive(plaintext, correct_password)

        with pytest.raises(DecryptionError, match="wrong password"):
            decrypt_archive(encrypted, wrong_password)

    def test_decrypt_corrupted_data(self):
        """Test that corrupted data raises DecryptionError."""
        plaintext = b"Test data"
        password = "test-password"

        encrypted = encrypt_archive(plaintext, password)

        # Corrupt the ciphertext
        corrupted = bytearray(encrypted)
        corrupted[HEADER_SIZE + 10] ^= 0xFF  # Flip bits
        corrupted = bytes(corrupted)

        with pytest.raises(DecryptionError):
            decrypt_archive(corrupted, password)

    def test_decrypt_invalid_magic_header(self):
        """Test that invalid magic header raises InvalidArchiveError."""
        plaintext = b"Test data"
        password = "test-password"

        encrypted = encrypt_archive(plaintext, password)

        # Corrupt magic header
        corrupted = bytearray(encrypted)
        corrupted[0] = 0xFF
        corrupted = bytes(corrupted)

        with pytest.raises(InvalidArchiveError, match="Invalid magic header"):
            decrypt_archive(corrupted, password)

    def test_decrypt_too_short_archive(self):
        """Test that too-short archive raises InvalidArchiveError."""
        password = "test-password"
        too_short = b"short"

        with pytest.raises(InvalidArchiveError, match="Archive too small"):
            decrypt_archive(too_short, password)

    def test_decrypt_corrupted_tag(self):
        """Test that corrupted authentication tag raises DecryptionError."""
        plaintext = b"Test data"
        password = "test-password"

        encrypted = encrypt_archive(plaintext, password)

        # Corrupt the authentication tag
        corrupted = bytearray(encrypted)
        corrupted[-1] ^= 0xFF
        corrupted = bytes(corrupted)

        with pytest.raises(DecryptionError):
            decrypt_archive(corrupted, password)


class TestRoundTrip:
    """Test encryption/decryption round-trip."""

    def test_roundtrip_small_data(self):
        """Test round-trip with small data (<1KB)."""
        plaintext = b"Small test data"
        password = "test-password"

        encrypted = encrypt_archive(plaintext, password)
        decrypted = decrypt_archive(encrypted, password)

        assert decrypted == plaintext

    def test_roundtrip_medium_data(self):
        """Test round-trip with medium data (~100KB)."""
        plaintext = os.urandom(100 * 1024)  # 100 KB
        password = "test-password"

        encrypted = encrypt_archive(plaintext, password)
        decrypted = decrypt_archive(encrypted, password)

        assert decrypted == plaintext

    def test_roundtrip_empty_data(self):
        """Test round-trip with empty data."""
        plaintext = b""
        password = "test-password"

        encrypted = encrypt_archive(plaintext, password)
        decrypted = decrypt_archive(encrypted, password)

        assert decrypted == plaintext

    def test_roundtrip_binary_data(self):
        """Test round-trip with binary data."""
        plaintext = bytes(range(256))  # All byte values
        password = "test-password"

        encrypted = encrypt_archive(plaintext, password)
        decrypted = decrypt_archive(encrypted, password)

        assert decrypted == plaintext

    def test_roundtrip_unicode_password(self):
        """Test round-trip with Unicode password."""
        plaintext = b"Test data"
        password = "пароль-密码-🔐"  # Russian, Chinese, emoji

        encrypted = encrypt_archive(plaintext, password)
        decrypted = decrypt_archive(encrypted, password)

        assert decrypted == plaintext


class TestPasswordValidation:
    """Test password strength validation."""

    def test_validate_strong_password(self):
        """Test that strong password passes validation."""
        password = "ThisIsAStrongPassword123!"

        is_valid, message = validate_password_strength(password)

        assert is_valid
        assert message == ""

    def test_validate_minimum_length(self):
        """Test minimum password length requirement."""
        short_password = "short"

        is_valid, message = validate_password_strength(short_password, min_length=12)

        assert not is_valid
        assert "at least 12 characters" in message

    def test_validate_exact_minimum_length(self):
        """Test password at exact minimum length."""
        password = "exactly12chr"  # Exactly 12 characters

        is_valid, message = validate_password_strength(password, min_length=12)

        assert is_valid
        assert message == ""

    def test_validate_custom_minimum_length(self):
        """Test custom minimum length."""
        password = "shortpass"

        is_valid, message = validate_password_strength(password, min_length=20)

        assert not is_valid
        assert "at least 20 characters" in message


class TestSHA256:
    """Test SHA-256 checksum calculation."""

    def test_calculate_sha256_bytes(self):
        """Test SHA-256 of bytes."""
        data = b"test data"

        checksum = calculate_sha256(data)

        assert isinstance(checksum, str)
        assert len(checksum) == 64  # SHA-256 is 256 bits = 64 hex chars

    def test_calculate_sha256_deterministic(self):
        """Test that same data produces same checksum."""
        data = b"test data"

        checksum1 = calculate_sha256(data)
        checksum2 = calculate_sha256(data)

        assert checksum1 == checksum2

    def test_calculate_sha256_different_data(self):
        """Test that different data produces different checksum."""
        data1 = b"test data one"
        data2 = b"test data two"

        checksum1 = calculate_sha256(data1)
        checksum2 = calculate_sha256(data2)

        assert checksum1 != checksum2

    def test_calculate_file_sha256(self, tmp_path):
        """Test SHA-256 of file."""
        test_file = tmp_path / "test.txt"
        test_data = b"test file content"
        test_file.write_bytes(test_data)

        file_checksum = calculate_file_sha256(str(test_file))
        data_checksum = calculate_sha256(test_data)

        assert file_checksum == data_checksum


class TestUtilities:
    """Test utility functions."""

    def test_generate_salt(self):
        """Test salt generation."""
        salt = generate_salt()

        assert isinstance(salt, bytes)
        assert len(salt) == 16

    def test_generate_salt_random(self):
        """Test that generated salts are random."""
        salt1 = generate_salt()
        salt2 = generate_salt()

        assert salt1 != salt2

    def test_generate_iv(self):
        """Test IV generation."""
        iv = generate_iv()

        assert isinstance(iv, bytes)
        assert len(iv) == GCM_IV_SIZE

    def test_generate_iv_random(self):
        """Test that generated IVs are random."""
        iv1 = generate_iv()
        iv2 = generate_iv()

        assert iv1 != iv2

    def test_secure_zero(self):
        """Test secure zeroing of bytearray."""
        data = bytearray(b"sensitive data")
        original_length = len(data)

        secure_zero(data)

        assert len(data) == original_length
        assert all(b == 0 for b in data)
