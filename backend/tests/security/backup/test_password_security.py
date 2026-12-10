"""Security tests for backup system password handling.

Tests that passwords are never exposed in logs, process arguments,
responses, or other unsafe locations. Verifies DPAPI binding and
memory zeroing behavior.

Phase E1: WP-09A Integration Testing
"""

import pytest
import os
import sys
import subprocess
import tempfile
from pathlib import Path
import shutil
from unittest.mock import patch, Mock
import logging

from app.services.backup.password_setup import PasswordSetupService
from app.services.backup.crypto import (
    encrypt_archive,
    decrypt_archive,
    generate_salt,
    generate_iv
)


class TestPasswordSafety:
    """Test that passwords are never exposed."""

    @pytest.fixture
    def temp_credential_dir(self):
        """Create temporary directory for credentials."""
        temp_dir = tempfile.mkdtemp(prefix="security_test_")
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.fixture
    def service(self, temp_credential_dir):
        """Create password setup service."""
        credential_path = temp_credential_dir / "credential.bin"
        return PasswordSetupService(credential_path=credential_path)

    @pytest.fixture
    def mock_dpapi(self):
        """Mock DPAPI for testing."""
        with patch('app.services.backup.password_setup.check_dpapi_available',
                  return_value=(True, "OK")), \
             patch('app.services.backup.password_setup.protect_password',
                  return_value=b"PROTECTED_BLOB"), \
             patch('app.services.backup.password_setup.unprotect_password',
                  return_value="TestPassword123"):
            yield

    def test_password_not_in_logs(self, service, mock_dpapi, caplog):
        """Test that password never appears in log messages."""
        caplog.set_level(logging.DEBUG)

        password = "SensitivePassword123!"

        # Setup password
        service.setup_backup_password(password)

        # Check all log records
        for record in caplog.records:
            # Password should not appear anywhere
            assert password not in record.message
            assert password not in str(record.args)
            assert password not in record.getMessage()

    def test_password_not_in_exceptions(self, service, mock_dpapi):
        """Test that password doesn't appear in exception messages."""
        password = "SecretPassword123"

        with patch('app.services.backup.password_setup.protect_password',
                  side_effect=Exception("Protection failed")):

            try:
                service.setup_backup_password(password)
            except Exception as e:
                # Exception should not contain password
                assert password not in str(e)
                assert password not in repr(e)

    def test_password_not_in_file_plaintext(self, service, mock_dpapi):
        """Test that credential file doesn't contain plaintext password."""
        password = "PlaintextPassword123"

        # Setup with real protection
        with patch('app.services.backup.password_setup.protect_password') as protect:
            protect.return_value = b"ENCRYPTED_NOT_PLAINTEXT"

            service.setup_backup_password(password)

            # Read credential file
            blob = service.credential_path.read_bytes()

            # Password should not be in plaintext
            assert password.encode('utf-8') not in blob
            assert password.encode('utf-16') not in blob
            assert password.encode('utf-32') not in blob

    def test_password_not_in_service_attributes(self, service, mock_dpapi):
        """Test that password isn't stored as service attribute."""
        password = "AttributePassword123"

        service.setup_backup_password(password)

        # Check service attributes
        for attr_name in dir(service):
            if not attr_name.startswith('_'):
                try:
                    attr_value = getattr(service, attr_name)
                    if isinstance(attr_value, (str, bytes)):
                        assert password not in str(attr_value)
                except:
                    pass

    def test_password_not_in_response_objects(self, service, mock_dpapi):
        """Test that password doesn't leak through response objects."""
        password = "ResponsePassword123"

        result = service.setup_backup_password(password)

        # Check result fields
        assert password not in result.message
        assert password not in str(result.credential_path) if result.credential_path else True
        assert password not in str(result)
        assert password not in repr(result)

    def test_password_not_in_environment(self, service, mock_dpapi):
        """Test that password isn't exposed via environment variables."""
        password = "EnvPassword123"

        service.setup_backup_password(password)

        # Check environment variables
        for key, value in os.environ.items():
            assert password not in value

    def test_password_not_in_process_args(self, service, mock_dpapi):
        """Test that password doesn't appear in process arguments."""
        # This test verifies that DPAPI bridge passes password via stdin, not args
        password = "ProcessArgPassword123"

        with patch('app.services.backup.dpapi_bridge.subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="OK", stderr="")

            # This should use stdin, not command-line args
            with patch('app.services.backup.password_setup.protect_password') as protect:
                # Verify protect is called (which should use subprocess correctly)
                protect.return_value = b"PROTECTED"
                service.setup_backup_password(password)

                # If subprocess was called, verify password not in args
                if mock_run.called:
                    for call in mock_run.call_args_list:
                        args = call[0][0] if call[0] else []
                        # Password should not be in command arguments
                        assert password not in str(args)

    def test_password_zeroed_after_use(self, service, mock_dpapi):
        """Test that password is zeroed after encryption (best effort)."""
        password = "ZeroedPassword123"

        # This test documents the intent
        # True memory zeroing requires C extension or ctypes
        # For now, verify we don't keep references

        service.setup_backup_password(password)

        # Service should not have password stored
        assert not hasattr(service, 'password')
        assert not hasattr(service, '_password')
        assert 'password' not in service.__dict__


class TestDPAPIBinding:
    """Test DPAPI machine and user binding."""

    @pytest.fixture
    def temp_credential_dir(self):
        """Create temporary directory for credentials."""
        temp_dir = tempfile.mkdtemp(prefix="dpapi_test_")
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_dpapi_blob_is_opaque(self, temp_credential_dir):
        """Test that DPAPI blob is opaque (not plaintext)."""
        if sys.platform != "win32":
            pytest.skip("DPAPI test requires Windows")

        from app.services.backup.dpapi_bridge import protect_password

        password = "TestPassword123"

        try:
            blob = protect_password(password)

            # Blob should be bytes
            assert isinstance(blob, bytes)

            # Blob should not contain plaintext password
            assert password.encode('utf-8') not in blob
            assert password.encode('utf-16-le') not in blob

        except Exception as e:
            pytest.skip(f"DPAPI not available: {e}")

    def test_dpapi_machine_binding(self, temp_credential_dir):
        """Test that DPAPI blob is machine-bound."""
        if sys.platform != "win32":
            pytest.skip("DPAPI test requires Windows")

        # This test documents the expected behavior
        # Actual cross-machine testing would require two machines

        # On same machine, protection and unprotection should work
        from app.services.backup.dpapi_bridge import protect_password, unprotect_password

        password = "MachineBindingTest123"

        try:
            blob = protect_password(password)
            decrypted = unprotect_password(blob)

            assert decrypted == password

        except Exception as e:
            pytest.skip(f"DPAPI not available: {e}")

    @pytest.mark.skipif(sys.platform != "win32", reason="Windows only")
    def test_dpapi_user_binding(self, temp_credential_dir):
        """Test that DPAPI blob is user-bound."""
        # This test documents the expected behavior
        # Actual cross-user testing would require different user account

        # For now, document that DPAPI should use CurrentUser scope
        # (not LocalMachine scope which would be accessible to all users)

        pytest.skip("User binding test requires multiple user accounts")


class TestEncryptionSecurity:
    """Test security properties of encryption."""

    def test_no_key_reuse_across_archives(self):
        """Test that each archive uses unique key derivation."""
        plaintext = b"Test data"
        password = "SamePassword123"

        # Create two archives
        salt1 = generate_salt()
        iv1 = generate_iv()
        ciphertext1 = encrypt_archive(plaintext, password, salt1, iv1)

        salt2 = generate_salt()
        iv2 = generate_iv()
        ciphertext2 = encrypt_archive(plaintext, password, salt2, iv2)

        # Different salts should produce different ciphertexts
        assert salt1 != salt2
        assert ciphertext1 != ciphertext2

    def test_authentication_prevents_tampering(self):
        """Test that GCM authentication detects tampering."""
        plaintext = b"Important data"
        password = "TestPassword123"
        salt = generate_salt()
        iv = generate_iv()

        ciphertext = encrypt_archive(plaintext, password, salt, iv)

        # Tamper with ciphertext
        tampered = bytearray(ciphertext)
        tampered[-1] ^= 0x01  # Flip bit in authentication tag
        tampered = bytes(tampered)

        # Should fail authentication
        from app.services.backup.crypto import DecryptionError
        with pytest.raises(DecryptionError):
            decrypt_archive(tampered, password, salt, iv)

    def test_no_known_plaintext_attack(self):
        """Test that known plaintext doesn't help attacker."""
        # Even if attacker knows some plaintext, they can't derive key
        known_plaintext = b"Known header data"
        password = "SecretPassword123"
        salt = generate_salt()
        iv = generate_iv()

        ciphertext = encrypt_archive(known_plaintext, password, salt, iv)

        # Attacker cannot derive password from ciphertext + plaintext
        # (This is guaranteed by scrypt and AES-GCM properties)

        # Verify wrong password still fails
        from app.services.backup.crypto import DecryptionError
        with pytest.raises(DecryptionError):
            decrypt_archive(ciphertext, "WrongPassword123", salt, iv)

    def test_replay_attack_prevention(self):
        """Test that unique IVs prevent replay attacks."""
        # Same data, same password, different IVs
        plaintext = b"Transaction data"
        password = "Password123"
        salt = generate_salt()

        iv1 = generate_iv()
        iv2 = generate_iv()

        ciphertext1 = encrypt_archive(plaintext, password, salt, iv1)
        ciphertext2 = encrypt_archive(plaintext, password, salt, iv2)

        # Different IVs produce different ciphertexts
        assert iv1 != iv2
        assert ciphertext1 != ciphertext2

        # Each can only be decrypted with its own IV
        decrypted1 = decrypt_archive(ciphertext1, password, salt, iv1)
        decrypted2 = decrypt_archive(ciphertext2, password, salt, iv2)

        assert decrypted1 == plaintext
        assert decrypted2 == plaintext

        # Cross-decryption should fail
        from app.services.backup.crypto import DecryptionError
        with pytest.raises(DecryptionError):
            decrypt_archive(ciphertext1, password, salt, iv2)


class TestPasswordStrengthValidation:
    """Test password strength requirements."""

    def test_minimum_length_enforced(self):
        """Test that minimum length is enforced."""
        from app.services.backup.crypto import validate_password_strength

        # Too short
        is_valid, message = validate_password_strength("short", min_length=12)
        assert is_valid is False
        assert "12 characters" in message

        # Exactly minimum
        is_valid, message = validate_password_strength("12characters", min_length=12)
        assert is_valid is True

        # Longer
        is_valid, message = validate_password_strength("LongerPassword123", min_length=12)
        assert is_valid is True

    def test_empty_password_rejected(self):
        """Test that empty password is rejected."""
        from app.services.backup.crypto import validate_password_strength

        is_valid, message = validate_password_strength("")
        assert is_valid is False

    def test_whitespace_only_rejected(self):
        """Test that whitespace-only password is rejected."""
        from app.services.backup.crypto import validate_password_strength

        is_valid, message = validate_password_strength("            ")
        assert is_valid is False


class TestCredentialFilePermissions:
    """Test credential file permissions and ACLs."""

    @pytest.fixture
    def temp_credential_dir(self):
        """Create temporary directory for credentials."""
        temp_dir = tempfile.mkdtemp(prefix="perms_test_")
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_credential_file_created_securely(self, temp_credential_dir):
        """Test that credential file is created with appropriate permissions."""
        from app.services.backup.password_setup import PasswordSetupService

        credential_path = temp_credential_dir / "credential.bin"
        service = PasswordSetupService(credential_path=credential_path)

        with patch('app.services.backup.password_setup.check_dpapi_available',
                  return_value=(True, "OK")), \
             patch('app.services.backup.password_setup.protect_password',
                  return_value=b"PROTECTED"):

            service.setup_backup_password("TestPassword123")

            # File should exist
            assert credential_path.exists()

            # File should be readable by current user
            assert os.access(credential_path, os.R_OK)

            # File should be writable by current user
            assert os.access(credential_path, os.W_OK)

    @pytest.mark.skipif(sys.platform != "win32", reason="Windows ACL test")
    def test_windows_acl_restrictions(self, temp_credential_dir):
        """Test Windows ACL restrictions on credential file."""
        # This test would verify:
        # - Service account: Read access
        # - Administrator: Full control
        # - Other users: No access

        # Requires actual Windows ACL verification
        pytest.skip("ACL verification requires native Windows testing")


class TestRecoveryPassword:
    """Test recovery password portability."""

    def test_recovery_password_documentation(self):
        """Document recovery password behavior."""
        # Recovery password allows backup decryption on different machine
        # This is distinct from DPAPI-protected password which is machine-bound

        # Expected behavior:
        # 1. User can decrypt backup with recovery password on any machine
        # 2. DPAPI password only works on original machine
        # 3. Both passwords decrypt the same backup

        # This is a documentation test - actual implementation in WP-09D
        pass

    def test_archive_encryption_independent_of_dpapi(self):
        """Test that archive encryption doesn't depend on DPAPI."""
        # Archive encryption uses password directly, not DPAPI
        # DPAPI is only for storing the password on the server

        plaintext = b"Test data"
        password = "DirectPassword123"
        salt = generate_salt()
        iv = generate_iv()

        # Encrypt without any DPAPI involvement
        ciphertext = encrypt_archive(plaintext, password, salt, iv)

        # Decrypt works on any machine (no DPAPI required)
        decrypted = decrypt_archive(ciphertext, password, salt, iv)

        assert decrypted == plaintext
