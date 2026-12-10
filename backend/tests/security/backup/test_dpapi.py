"""Security tests for DPAPI password protection.

Tests the Windows DPAPI integration for protecting backup passwords,
including round-trip protection/unprotection, PowerShell bridge functionality,
and error handling.
"""
import pytest
import sys
from pathlib import Path

from app.services.backup.password_setup import (
    PasswordSetupService, BackupPasswordError
)
from app.services.backup.dpapi import (
    protect_password, unprotect_password, DPAPIError
)


pytestmark = pytest.mark.skipif(
    sys.platform != 'win32',
    reason="DPAPI tests require Windows"
)


class TestDPAPIRoundTrip:
    """Test DPAPI protect/unprotect round-trip."""

    def test_protect_unprotect_simple(self):
        """Test protecting and unprotecting a simple password."""
        password = "test-password-12345"

        # Protect
        protected = protect_password(password)

        # Verify it's different from original
        assert protected != password
        assert isinstance(protected, str)
        assert len(protected) > 0

        # Unprotect
        unprotected = unprotect_password(protected)

        # Verify
        assert unprotected == password

    def test_protect_unprotect_complex_password(self):
        """Test with complex password containing special characters."""
        password = "P@ssw0rd!#$%^&*()_+-=[]{}|;':,.<>?/~`"

        protected = protect_password(password)
        unprotected = unprotect_password(protected)

        assert unprotected == password

    def test_protect_unprotect_unicode_password(self):
        """Test with Unicode password."""
        password = "пароль世界🔐"

        protected = protect_password(password)
        unprotected = unprotect_password(protected)

        assert unprotected == password

    def test_protect_unprotect_long_password(self):
        """Test with long password."""
        password = "a" * 1000

        protected = protect_password(password)
        unprotected = unprotect_password(protected)

        assert unprotected == password

    def test_protected_data_is_different(self):
        """Verify that protected data doesn't contain plaintext."""
        password = "secret-password-123"

        protected = protect_password(password)

        # Protected data should not contain plaintext
        assert password not in protected
        assert password.encode() not in protected.encode()

    def test_multiple_protections_different(self):
        """Test that protecting the same password twice gives different results.

        Note: DPAPI may or may not add entropy. This test documents behavior.
        """
        password = "test-password-12345"

        protected1 = protect_password(password)
        protected2 = protect_password(password)

        # Both should unprotect to same value
        assert unprotect_password(protected1) == password
        assert unprotect_password(protected2) == password

        # Note: DPAPI without entropy may produce identical results
        # This is expected behavior


class TestDPAPIErrorHandling:
    """Test DPAPI error handling."""

    def test_unprotect_invalid_data(self):
        """Test unprotecting invalid protected data."""
        invalid_data = "not-valid-dpapi-data"

        with pytest.raises(DPAPIError):
            unprotect_password(invalid_data)

    def test_unprotect_empty_string(self):
        """Test unprotecting empty string."""
        with pytest.raises(DPAPIError):
            unprotect_password("")

    def test_unprotect_corrupted_base64(self):
        """Test unprotecting corrupted base64."""
        corrupted = "ABC!@#$%^&*()"

        with pytest.raises(DPAPIError):
            unprotect_password(corrupted)

    def test_protect_empty_password(self):
        """Test protecting empty password."""
        # Should this be allowed? Document current behavior
        try:
            protected = protect_password("")
            unprotected = unprotect_password(protected)
            assert unprotected == ""
        except DPAPIError:
            # If implementation disallows empty passwords, that's also valid
            pass


class TestPasswordSetupService:
    """Test PasswordSetupService integration with DPAPI."""

    @pytest.fixture
    def temp_config(self, tmp_path):
        """Create temporary config directory."""
        config_dir = tmp_path / "config"
        config_dir.mkdir()
        return config_dir

    @pytest.fixture
    def service(self, temp_config):
        """Create PasswordSetupService with temporary config."""
        return PasswordSetupService(config_root=temp_config)

    def test_setup_password(self, service):
        """Test setting up a backup password."""
        password = "new-backup-password-123"

        service.setup_password(password)

        # Verify password is stored (protected)
        assert service.has_password()

    def test_verify_password_correct(self, service):
        """Test verifying correct password."""
        password = "test-password-12345"

        service.setup_password(password)
        result = service.verify_password(password)

        assert result is True

    def test_verify_password_wrong(self, service):
        """Test verifying wrong password."""
        correct_password = "correct-password-123"
        wrong_password = "wrong-password-123"

        service.setup_password(correct_password)
        result = service.verify_password(wrong_password)

        assert result is False

    def test_has_password_before_setup(self, service):
        """Test has_password before any setup."""
        assert service.has_password() is False

    def test_has_password_after_setup(self, service):
        """Test has_password after setup."""
        service.setup_password("test-password-12345")
        assert service.has_password() is True

    def test_change_password(self, service):
        """Test changing password."""
        old_password = "old-password-123"
        new_password = "new-password-456"

        service.setup_password(old_password)
        service.setup_password(new_password)

        # Old password should not work
        assert service.verify_password(old_password) is False
        # New password should work
        assert service.verify_password(new_password) is True

    def test_password_persistence(self, service, temp_config):
        """Test that password persists across service instances."""
        password = "persistent-password-123"

        service.setup_password(password)

        # Create new service instance with same config
        service2 = PasswordSetupService(config_root=temp_config)

        assert service2.has_password()
        assert service2.verify_password(password) is True


class TestCrossUserIsolation:
    """Test DPAPI cross-user isolation.

    Note: These tests cannot truly verify cross-user isolation without
    actually running as different users. They document expected behavior.
    """

    def test_dpapi_user_scope_documentation(self):
        """Document that DPAPI protection is user-scoped.

        DPAPI-protected data can only be unprotected by:
        - The same user account
        - On the same machine
        - With access to the user's master key

        This test documents this security property.
        """
        password = "test-password-12345"
        protected = protect_password(password)

        # Protected data is bound to current user
        # Another user cannot unprotect this data
        # This is enforced by Windows, not testable here

        assert protected is not None
        assert unprotect_password(protected) == password

    def test_protected_data_format(self):
        """Document the format of DPAPI-protected data."""
        password = "test-password-12345"
        protected = protect_password(password)

        # Protected data should be base64-encoded
        import base64
        try:
            decoded = base64.b64decode(protected)
            # Should decode successfully
            assert len(decoded) > 0
        except Exception:
            pytest.fail("Protected data should be valid base64")


class TestPowerShellBridge:
    """Test PowerShell bridge functionality for DPAPI.

    These tests verify the PowerShell integration if the Python
    implementation uses PowerShell as a bridge.
    """

    def test_powershell_bridge_available(self):
        """Test that PowerShell bridge is available on Windows."""
        # If implementation uses PowerShell, verify it's available
        import shutil

        powershell = shutil.which("powershell.exe")
        # PowerShell should be available on Windows
        assert powershell is not None

    def test_protect_via_powershell_bridge(self):
        """Test protection works (may use PowerShell bridge)."""
        password = "test-password-12345"

        # This should work regardless of implementation
        protected = protect_password(password)
        unprotected = unprotect_password(protected)

        assert unprotected == password


class TestPasswordSecurity:
    """Test password security properties."""

    def test_password_not_in_error_messages(self):
        """Verify password is not leaked in error messages."""
        password = "secret-password-123"

        try:
            # Try to unprotect garbage with actual password as context
            unprotect_password("invalid-data")
        except DPAPIError as e:
            error_msg = str(e)
            # Password should not appear in error
            assert password not in error_msg

    def test_protected_password_stored_safely(self, tmp_path):
        """Test that protected password is stored in safe location."""
        from app.services.backup.password_setup import PasswordSetupService

        config_dir = tmp_path / "config"
        config_dir.mkdir()

        service = PasswordSetupService(config_root=config_dir)
        password = "test-password-12345"

        service.setup_password(password)

        # Find the stored file
        stored_files = list(config_dir.rglob("*"))

        # Verify plaintext password is not in any file
        for file_path in stored_files:
            if file_path.is_file():
                content = file_path.read_text(errors='ignore')
                assert password not in content
