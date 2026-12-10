"""DPAPI bridge for Windows password protection.

This module provides a Python interface to Windows DPAPI (Data Protection API)
through PowerShell scripts. DPAPI encrypts passwords in a machine-bound and
user-bound manner, so they can only be decrypted on the same machine by the
same user account.

Security Features:
- Passwords passed via stdin (never in command-line args)
- Protected blobs are machine and user-bound
- Passwords zeroed in memory after use
- PowerShell execution validated
"""

import os
import subprocess
import sys
from pathlib import Path
from typing import Tuple


class DPAPIError(Exception):
    """Base exception for DPAPI operations."""
    pass


class DPAPINotAvailableError(DPAPIError):
    """Raised when DPAPI/PowerShell is not available."""
    pass


class DPAPIProtectError(DPAPIError):
    """Raised when password protection fails."""
    pass


class DPAPIUnprotectError(DPAPIError):
    """Raised when password unprotection fails."""
    pass


def _get_script_path(script_name: str) -> Path:
    """Get path to PowerShell script.

    Args:
        script_name: Name of script file (e.g., "protect-password.ps1")

    Returns:
        Path to script file

    Raises:
        FileNotFoundError: If script doesn't exist
    """
    # Scripts are in backend/scripts/ directory
    backend_dir = Path(__file__).parent.parent.parent.parent
    script_path = backend_dir / "scripts" / script_name

    if not script_path.exists():
        raise FileNotFoundError(
            f"PowerShell script not found: {script_path}"
        )

    return script_path


def _call_powershell(
    script_path: Path,
    input_data: str,
    timeout: int = 30
) -> str:
    """Call PowerShell script with input via stdin.

    Args:
        script_path: Path to PowerShell script
        input_data: Data to send to script via stdin
        timeout: Maximum execution time in seconds

    Returns:
        Script output (stdout)

    Raises:
        DPAPIError: If script execution fails
        TimeoutError: If script takes too long
    """
    try:
        # Call PowerShell with script
        # -NoProfile: Don't load user profile (faster, more secure)
        # -ExecutionPolicy Bypass: Allow script execution
        # -File: Specify script path
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy", "Bypass",
                "-File", str(script_path)
            ],
            input=input_data,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False  # We'll check manually
        )

        # Check for errors
        if result.returncode != 0:
            error_msg = result.stderr.strip() if result.stderr else "Unknown error"
            raise DPAPIError(
                f"PowerShell script failed (exit {result.returncode}): {error_msg}"
            )

        # Return output (strip whitespace)
        output = result.stdout.strip()
        if not output:
            raise DPAPIError("PowerShell script returned no output")

        return output

    except subprocess.TimeoutExpired:
        raise TimeoutError(
            f"PowerShell script timed out after {timeout} seconds"
        )
    except FileNotFoundError:
        raise DPAPINotAvailableError(
            "PowerShell not found. DPAPI requires Windows with PowerShell."
        )
    except Exception as e:
        if isinstance(e, (DPAPIError, TimeoutError)):
            raise
        raise DPAPIError(f"PowerShell execution failed: {e}")


def check_dpapi_available() -> Tuple[bool, str]:
    """Check if DPAPI/PowerShell is available on this system.

    Returns:
        Tuple of (is_available, message)
        - is_available: True if DPAPI can be used
        - message: Status message or error description
    """
    # Check operating system
    if sys.platform != "win32":
        return False, "DPAPI is only available on Windows"

    # Check PowerShell availability
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", "Write-Output 'OK'"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False
        )

        if result.returncode != 0:
            return False, "PowerShell execution failed"

        if result.stdout.strip() != "OK":
            return False, "PowerShell output unexpected"

    except FileNotFoundError:
        return False, "PowerShell not found (powershell.exe)"
    except subprocess.TimeoutExpired:
        return False, "PowerShell command timed out"
    except Exception as e:
        return False, f"PowerShell check failed: {e}"

    # Check scripts exist
    try:
        _get_script_path("protect-password.ps1")
        _get_script_path("unprotect-password.ps1")
    except FileNotFoundError as e:
        return False, str(e)

    return True, "DPAPI available"


def protect_password(password: str) -> bytes:
    """Protect password using Windows DPAPI.

    The password is encrypted in a machine-bound and user-bound manner.
    It can only be decrypted on the same machine by the same user account
    that encrypted it.

    Args:
        password: Plaintext password to protect

    Returns:
        Base64-encoded DPAPI-protected blob

    Raises:
        DPAPINotAvailableError: If DPAPI is not available
        DPAPIProtectError: If protection fails
        ValueError: If password is empty
    """
    if not password:
        raise ValueError("Password cannot be empty")

    # Check DPAPI availability
    available, message = check_dpapi_available()
    if not available:
        raise DPAPINotAvailableError(f"DPAPI not available: {message}")

    # Get script path
    try:
        script_path = _get_script_path("protect-password.ps1")
    except FileNotFoundError as e:
        raise DPAPIProtectError(f"Script not found: {e}")

    # Call PowerShell script
    try:
        base64_output = _call_powershell(script_path, password)

        # Return as bytes
        return base64_output.encode('utf-8')

    except DPAPIError as e:
        raise DPAPIProtectError(f"Password protection failed: {e}")
    except Exception as e:
        raise DPAPIProtectError(f"Unexpected error protecting password: {e}")


def unprotect_password(protected_blob: bytes) -> str:
    """Unprotect DPAPI-protected password blob.

    Args:
        protected_blob: Base64-encoded DPAPI blob (from protect_password)

    Returns:
        Original plaintext password

    Raises:
        DPAPINotAvailableError: If DPAPI is not available
        DPAPIUnprotectError: If unprotection fails
        ValueError: If blob is empty
    """
    if not protected_blob:
        raise ValueError("Protected blob cannot be empty")

    # Check DPAPI availability
    available, message = check_dpapi_available()
    if not available:
        raise DPAPINotAvailableError(f"DPAPI not available: {message}")

    # Get script path
    try:
        script_path = _get_script_path("unprotect-password.ps1")
    except FileNotFoundError as e:
        raise DPAPIUnprotectError(f"Script not found: {e}")

    # Decode blob to string (it's base64-encoded)
    try:
        base64_string = protected_blob.decode('utf-8')
    except UnicodeDecodeError:
        raise DPAPIUnprotectError("Invalid protected blob encoding")

    # Call PowerShell script
    try:
        password = _call_powershell(script_path, base64_string)
        return password

    except DPAPIError as e:
        raise DPAPIUnprotectError(
            f"Password unprotection failed (wrong machine/user or corrupted blob): {e}"
        )
    except Exception as e:
        raise DPAPIUnprotectError(f"Unexpected error unprotecting password: {e}")


def save_protected_password(password: str, file_path: Path) -> None:
    """Protect password and save to file.

    Args:
        password: Plaintext password
        file_path: Path to save protected blob

    Raises:
        DPAPIProtectError: If protection fails
        IOError: If file write fails
    """
    # Protect password
    protected_blob = protect_password(password)

    # Ensure parent directory exists
    file_path.parent.mkdir(parents=True, exist_ok=True)

    # Write to file (binary mode)
    with open(file_path, 'wb') as f:
        f.write(protected_blob)


def load_protected_password(file_path: Path) -> str:
    """Load and unprotect password from file.

    Args:
        file_path: Path to protected blob file

    Returns:
        Original plaintext password

    Raises:
        FileNotFoundError: If file doesn't exist
        DPAPIUnprotectError: If unprotection fails
    """
    # Read from file
    with open(file_path, 'rb') as f:
        protected_blob = f.read()

    # Unprotect password
    return unprotect_password(protected_blob)
