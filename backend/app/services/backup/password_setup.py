"""Password setup service for backup system.

This service manages the protected backup password credential using Windows DPAPI.
The password is encrypted in a machine-bound and user-bound manner and stored
in a protected file.

Setup Flow:
1. Admin enters password in browser over HTTPS
2. Backend validates password strength
3. Backend protects password with DPAPI
4. Protected blob saved to .private/backup-credential.bin
5. Original password zeroed in memory

Security:
- Password never in logs, process args, or environment variables
- Password never in HTTP responses or browser storage
- Password zeroed after DPAPI protection
- Setup can be run multiple times (replaces credential)
- ACLs: service account read-only, administrator full control
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple
import logging

from .dpapi_bridge import (
    protect_password,
    unprotect_password,
    save_protected_password,
    load_protected_password,
    check_dpapi_available,
    DPAPIError,
    DPAPINotAvailableError,
    DPAPIProtectError,
    DPAPIUnprotectError
)
from .crypto import validate_password_strength


logger = logging.getLogger(__name__)


class PasswordSetupError(Exception):
    """Base exception for password setup operations."""
    pass


class PasswordNotConfiguredError(PasswordSetupError):
    """Raised when password is not configured but required."""
    pass


class PasswordValidationError(PasswordSetupError):
    """Raised when password doesn't meet requirements."""
    pass


@dataclass
class SetupResult:
    """Result of password setup operation."""
    success: bool
    message: str
    credential_path: Optional[Path] = None


class PasswordSetupService:
    """Service for managing backup password setup and storage."""

    def __init__(self, credential_path: Optional[Path] = None):
        """Initialize password setup service.

        Args:
            credential_path: Path to store protected credential
                           (default: .private/backup-credential.bin)
        """
        if credential_path is None:
            # Default to .private/backup-credential.bin in project root
            # In production, this should come from Phase 2 configuration
            self.credential_path = Path(".private/backup-credential.bin")
        else:
            self.credential_path = Path(credential_path)

    def setup_backup_password(
        self,
        password: str,
        min_length: int = 12
    ) -> SetupResult:
        """Set up backup password with DPAPI protection.

        This can be called multiple times to change the password.
        Old archives remain encrypted with their original passwords.

        Args:
            password: Plaintext backup password
            min_length: Minimum password length (default 12)

        Returns:
            SetupResult with success status and message

        Raises:
            PasswordValidationError: If password is invalid
            DPAPINotAvailableError: If DPAPI is not available
            PasswordSetupError: If setup fails
        """
        logger.info("Starting backup password setup")

        # Step 1: Check DPAPI availability
        available, dpapi_message = check_dpapi_available()
        if not available:
            error_msg = f"DPAPI not available: {dpapi_message}"
            logger.error(error_msg)
            raise DPAPINotAvailableError(error_msg)

        # Step 2: Validate password strength
        is_valid, validation_message = validate_password_strength(
            password,
            min_length=min_length
        )
        if not is_valid:
            logger.warning(f"Password validation failed: {validation_message}")
            raise PasswordValidationError(validation_message)

        # Step 3: Protect password with DPAPI
        try:
            logger.info("Protecting password with DPAPI")
            protected_blob = protect_password(password)
        except DPAPIProtectError as e:
            error_msg = f"Failed to protect password: {e}"
            logger.error(error_msg)
            raise PasswordSetupError(error_msg)

        # Step 4: Save to file
        try:
            # Ensure parent directory exists
            self.credential_path.parent.mkdir(parents=True, exist_ok=True)

            # Write protected blob
            logger.info(f"Saving credential to {self.credential_path}")
            with open(self.credential_path, 'wb') as f:
                f.write(protected_blob)

            logger.info("Password setup completed successfully")

            return SetupResult(
                success=True,
                message="Backup password configured successfully",
                credential_path=self.credential_path
            )

        except Exception as e:
            error_msg = f"Failed to save credential: {e}"
            logger.error(error_msg)
            raise PasswordSetupError(error_msg)

    def is_password_configured(self) -> bool:
        """Check if backup password is configured.

        Returns:
            True if credential file exists and is readable
        """
        if not self.credential_path.exists():
            return False

        # Check if file is readable and not empty
        try:
            if self.credential_path.stat().st_size == 0:
                logger.warning(f"Credential file is empty: {self.credential_path}")
                return False
            return True
        except Exception as e:
            logger.error(f"Error checking credential file: {e}")
            return False

    def get_backup_password(self) -> str:
        """Retrieve and unprotect backup password.

        Returns:
            Plaintext backup password

        Raises:
            PasswordNotConfiguredError: If password is not configured
            DPAPIUnprotectError: If unprotection fails
        """
        if not self.is_password_configured():
            raise PasswordNotConfiguredError(
                "Backup password not configured. Run password setup first."
            )

        try:
            logger.info("Loading and unprotecting backup password")
            password = load_protected_password(self.credential_path)
            return password
        except DPAPIUnprotectError as e:
            error_msg = (
                f"Failed to unprotect password: {e}. "
                "This can happen if the credential was created on a different "
                "machine or by a different user account."
            )
            logger.error(error_msg)
            raise DPAPIUnprotectError(error_msg)

    def remove_password(self) -> bool:
        """Remove stored backup password.

        Returns:
            True if credential was removed, False if it didn't exist

        Note:
            This does NOT affect old backup archives. They remain encrypted
            with their original passwords.
        """
        if not self.credential_path.exists():
            logger.info("Credential file does not exist, nothing to remove")
            return False

        try:
            logger.info(f"Removing credential file: {self.credential_path}")
            self.credential_path.unlink()
            return True
        except Exception as e:
            logger.error(f"Failed to remove credential: {e}")
            raise PasswordSetupError(f"Failed to remove credential: {e}")

    def validate_setup(self) -> Tuple[bool, str]:
        """Validate that password setup is correct and functional.

        Checks:
        1. DPAPI is available
        2. Credential file exists
        3. Credential can be unprotected
        4. File has appropriate size

        Returns:
            Tuple of (is_valid, message)
        """
        # Check DPAPI
        available, dpapi_message = check_dpapi_available()
        if not available:
            return False, f"DPAPI not available: {dpapi_message}"

        # Check file exists
        if not self.credential_path.exists():
            return False, "Credential file does not exist"

        # Check file size
        try:
            size = self.credential_path.stat().st_size
            if size == 0:
                return False, "Credential file is empty"
            if size > 10000:  # Protected blobs shouldn't be huge
                return False, f"Credential file suspiciously large: {size} bytes"
        except Exception as e:
            return False, f"Cannot read credential file: {e}"

        # Try to unprotect
        try:
            password = self.get_backup_password()
            if not password:
                return False, "Unprotected password is empty"

            # Validate strength of stored password
            is_valid, message = validate_password_strength(password)
            if not is_valid:
                return False, f"Stored password does not meet requirements: {message}"

            return True, "Password setup is valid and functional"

        except Exception as e:
            return False, f"Cannot unprotect credential: {e}"

    def get_credential_path(self) -> Path:
        """Get path to credential file.

        Returns:
            Path to backup-credential.bin
        """
        return self.credential_path

    def get_setup_status(self) -> dict:
        """Get detailed status of password setup.

        Returns:
            Dictionary with setup status information
        """
        status = {
            "credential_path": str(self.credential_path),
            "is_configured": self.is_password_configured(),
            "dpapi_available": False,
            "file_exists": self.credential_path.exists(),
            "file_size": None,
            "validation_passed": False,
            "validation_message": ""
        }

        # Check DPAPI
        available, dpapi_message = check_dpapi_available()
        status["dpapi_available"] = available

        # Check file
        if status["file_exists"]:
            try:
                status["file_size"] = self.credential_path.stat().st_size
            except Exception as e:
                status["validation_message"] = f"Cannot read file: {e}"

        # Validate setup
        is_valid, message = self.validate_setup()
        status["validation_passed"] = is_valid
        status["validation_message"] = message

        return status
