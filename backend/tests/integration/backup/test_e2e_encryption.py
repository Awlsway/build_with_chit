"""End-to-end encryption workflow tests for backup system (WP-09A components).

Tests complete encryption/decryption cycles, archive header format,
password management via DPAPI, and catalog operations using only
components available in WP-09A.

Phase E1: WP-09A Integration Testing
Full backup/restore cycle testing requires WP-09B/C/D completion.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch, Mock

from app.services.backup.crypto import (
    encrypt_archive,
    decrypt_archive,
    generate_salt,
    generate_iv,
    calculate_sha256,
    derive_key,
    validate_password_strength,
    DecryptionError
)
from app.services.backup.archive_format import (
    create_archive_header,
    parse_archive_header,
    validate_magic_header,
    ArchiveManifest,
    GroupPresence,
    MAGIC
)
from app.services.backup.password_setup import PasswordSetupService
from app.services.backup.catalog import BackupCatalog


class TestCryptoWorkflows:
    """Test cryptographic operations end-to-end."""

    def test_encrypt_decrypt_roundtrip(self):
        """Test basic encryption/decryption roundtrip."""
        plaintext = b"Test backup data"
        password = "TestPassword123"
        salt = generate_salt()
        iv = generate_iv()

        # Encrypt - returns complete archive with header
        archive = encrypt_archive(plaintext, password, salt, iv)

        # Verify encrypted
        assert archive != plaintext
        assert len(archive) > len(plaintext)

        # Decrypt - extracts salt/IV from archive
        decrypted = decrypt_archive(archive, password)

        # Verify roundtrip
        assert decrypted == plaintext

    def test_wrong_password_rejected(self):
        """Test that wrong password is rejected."""
        plaintext = b"Secret data"
        correct_password = "Correct123"
        wrong_password = "Wrong456"

        salt = generate_salt()
        iv = generate_iv()

        archive = encrypt_archive(plaintext, correct_password, salt, iv)

        with pytest.raises(DecryptionError):
            decrypt_archive(archive, wrong_password)

    def test_tampering_detected(self):
        """Test that tampering is detected."""
        plaintext = b"Original data"
        password = "Password123"
        salt = generate_salt()
        iv = generate_iv()

        archive = encrypt_archive(plaintext, password, salt, iv)

        # Tamper with archive
        tampered = bytearray(archive)
        tampered[-1] ^= 0x01
        tampered = bytes(tampered)

        # Should fail authentication
        with pytest.raises(DecryptionError):
            decrypt_archive(tampered, password)

    def test_unique_salts_produce_different_ciphertexts(self):
        """Test that unique salts prevent identical ciphertexts."""
        plaintext = b"Same data"
        password = "SamePassword123"

        salt1 = generate_salt()
        salt2 = generate_salt()
        iv = generate_iv()

        archive1 = encrypt_archive(plaintext, password, salt1, iv)
        archive2 = encrypt_archive(plaintext, password, salt2, iv)

        # Different salts should produce different archives
        assert salt1 != salt2
        assert archive1 != archive2

    def test_key_derivation_consistency(self):
        """Test that key derivation is deterministic."""
        password = "TestPassword123"
        salt = generate_salt()

        key1 = derive_key(password, salt)
        key2 = derive_key(password, salt)

        # Same password and salt should produce same key
        assert key1 == key2


class TestArchiveHeaders:
    """Test archive header creation and parsing."""

    def test_header_creation_and_parsing(self):
        """Test header roundtrip."""
        manifest = ArchiveManifest(
            created_at="2026-11-26T10:00:00Z",
            dashboard_version="2.0.0",
            presence=GroupPresence(mis=True, accounts=True),
            files=[]
        )

        salt = generate_salt()
        iv = generate_iv()

        # Create header
        header = create_archive_header(manifest, salt, iv)

        # Verify structure
        assert len(header) >= 36
        assert header[:8] == MAGIC

        # Validate
        assert validate_magic_header(header) is True

        # Parse
        parsed_manifest, parsed_salt, parsed_iv = parse_archive_header(header)

        # Verify roundtrip
        assert parsed_salt == salt
        assert parsed_iv == iv
        assert parsed_manifest.created_at == manifest.created_at

    def test_invalid_magic_rejected(self):
        """Test that invalid magic bytes are rejected."""
        invalid_header = b"BADMAGIC" + b"\x00" * 100

        assert validate_magic_header(invalid_header) is False


class TestPasswordSetupIntegration:
    """Test password setup service integration."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory."""
        temp_dir = tempfile.mkdtemp(prefix="pwd_setup_")
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.fixture
    def mock_dpapi(self):
        """Mock DPAPI operations."""
        with patch('app.services.backup.password_setup.check_dpapi_available',
                  return_value=(True, "OK")), \
             patch('app.services.backup.password_setup.protect_password') as protect, \
             patch('app.services.backup.password_setup.unprotect_password') as unprotect:

            protected_store = {}

            def mock_protect(pwd):
                blob = f"PROTECTED:{pwd}".encode('utf-8')
                protected_store[blob] = pwd
                return blob

            def mock_unprotect(blob):
                return protected_store.get(blob, "")

            protect.side_effect = mock_protect
            unprotect.side_effect = mock_unprotect

            yield

    def test_password_setup_and_retrieval(self, temp_dir, mock_dpapi):
        """Test password setup and retrieval workflow."""
        credential_path = temp_dir / "credential.bin"
        service = PasswordSetupService(credential_path=credential_path)

        password = "TestPassword123!"

        # Setup
        result = service.setup_backup_password(password)
        assert result.success is True

        # Retrieve
        retrieved = service.get_backup_password()
        assert retrieved == password

    def test_password_used_for_encryption(self, temp_dir, mock_dpapi):
        """Test that retrieved password works for encryption."""
        credential_path = temp_dir / "credential.bin"
        service = PasswordSetupService(credential_path=credential_path)

        password = "EncryptionTest123"

        # Setup password
        service.setup_backup_password(password)

        # Retrieve and use for encryption
        retrieved = service.get_backup_password()

        plaintext = b"Test data"
        salt = generate_salt()
        iv = generate_iv()

        archive = encrypt_archive(plaintext, retrieved, salt, iv)
        decrypted = decrypt_archive(archive, retrieved)

        assert decrypted == plaintext


class TestCatalogIntegration:
    """Test catalog operations."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory."""
        temp_dir = tempfile.mkdtemp(prefix="catalog_")
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.fixture
    def catalog(self, temp_dir):
        """Create catalog service."""
        catalog_path = temp_dir / "backup-catalog.db"
        catalog = BackupCatalog(catalog_path=catalog_path)
        catalog.initialize()
        return catalog

    def test_catalog_records_backup(self, catalog, temp_dir):
        """Test recording backup in catalog."""
        backup_id = "backup-20261126-100000"
        archive_path = str(temp_dir / "test.archive")

        # Create dummy archive
        Path(archive_path).write_bytes(b"dummy")

        plaintext_sha256 = calculate_sha256(b"test data")

        # Record in catalog
        catalog.add_backup(
            backup_id=backup_id,
            archive_path=archive_path,
            created_at="2026-11-26T10:00:00Z",
            plaintext_size=1024,
            archive_size=2048,
            plaintext_sha256=plaintext_sha256.hex(),
            manifest={"version": "2.0.0"}
        )

        # Retrieve
        backup = catalog.get_backup(backup_id)
        assert backup is not None
        assert backup['backup_id'] == backup_id
        assert backup['plaintext_sha256'] == plaintext_sha256.hex()


class TestPasswordValidation:
    """Test password validation."""

    def test_minimum_length_enforced(self):
        """Test minimum length validation."""
        is_valid, message = validate_password_strength("short", min_length=12)
        assert is_valid is False
        assert "12" in message

    def test_valid_password_accepted(self):
        """Test valid password accepted."""
        is_valid, message = validate_password_strength("ValidPassword123", min_length=12)
        assert is_valid is True


class TestEndToEndScenarios:
    """Test complete end-to-end scenarios with WP-09A components."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory."""
        temp_dir = tempfile.mkdtemp(prefix="e2e_")
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.fixture
    def mock_dpapi(self):
        """Mock DPAPI operations."""
        with patch('app.services.backup.password_setup.check_dpapi_available',
                  return_value=(True, "OK")), \
             patch('app.services.backup.password_setup.protect_password') as protect, \
             patch('app.services.backup.password_setup.unprotect_password') as unprotect:

            protected_store = {}
            protect.side_effect = lambda pwd: protected_store.setdefault(
                f"BLOB:{pwd}".encode(), pwd) or f"BLOB:{pwd}".encode()
            unprotect.side_effect = lambda blob: blob.decode().replace("BLOB:", "")

            yield

    def test_complete_workflow(self, temp_dir, mock_dpapi):
        """Test complete workflow: setup → encrypt → catalog → verify.

        Note: This tests WP-09A components only.
        Full backup capture requires WP-09B.
        Full restore requires WP-09D.
        """
        # 1. Setup password
        credential_path = temp_dir / "credential.bin"
        pwd_service = PasswordSetupService(credential_path=credential_path)
        pwd_service.setup_backup_password("BackupPassword123!")

        # 2. Create manifest and header
        manifest = ArchiveManifest(
            created_at="2026-11-26T10:00:00Z",
            dashboard_version="2.0.0",
            presence=GroupPresence(mis=True, lmis=True, accounts=True),
            files=[]
        )

        salt = generate_salt()
        iv = generate_iv()
        header = create_archive_header(manifest, salt, iv)

        # 3. Encrypt test data
        plaintext = b"Test backup data payload"
        password = pwd_service.get_backup_password()
        salt = generate_salt()
        iv = generate_iv()
        archive = encrypt_archive(plaintext, password, salt, iv)

        # 4. Record in catalog
        catalog_path = temp_dir / "catalog.db"
        catalog = BackupCatalog(catalog_path=catalog_path)
        catalog.initialize()

        backup_id = "test-backup-001"
        sha256 = calculate_sha256(plaintext)

        catalog.add_backup(
            backup_id=backup_id,
            archive_path=str(temp_dir / "archive.bin"),
            created_at=manifest.created_at,
            plaintext_size=len(plaintext),
            archive_size=len(archive),
            plaintext_sha256=sha256.hex(),
            manifest={"version": manifest.dashboard_version}
        )

        # 5. Verify can decrypt
        decrypted = decrypt_archive(archive, password)
        assert decrypted == plaintext

        # 6. Verify catalog entry
        backup = catalog.get_backup(backup_id)
        assert backup is not None
        assert calculate_sha256(decrypted).hex() == backup['plaintext_sha256']


# Note: Full backup/restore cycle tests require WP-09B/C/D
# These tests verify that WP-09A components (crypto, headers, password, catalog)
# work correctly and can be integrated into the complete backup system.
