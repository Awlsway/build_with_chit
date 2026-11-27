"""First-admin setup command-line tool.

One-time initialization to create the first admin account.
Checks for existing admins and initialization marker to prevent re-initialization.

Usage:
    python -m backend.setup

Security:
- Requires server access (no HTTP endpoint)
- Interactive password prompt (not echoed)
- Password validation (8+ characters)
- Creates initialization marker after success
- Cannot be run twice
"""
import sys
import getpass
from pathlib import Path

from app.core.config import get_config
from app.repositories.accounts import Accounts
from app.core.audit import init_audit_db, log_audit_event, AuditAction, AuditResult


def check_already_initialized(accounts_path: Path, storage_root: Path) -> tuple[bool, str]:
    """Check if first-admin setup already completed.

    Returns:
        (is_initialized, reason)
    """
    # Check 1: Initialization marker file
    marker = storage_root / '.initialized'
    if marker.exists():
        return True, "initialization marker found"

    # Check 2: Admin exists in database
    if accounts_path.exists():
        accounts = Accounts(accounts_path)
        with accounts.connect() as db:
            count = db.execute("SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0]
            if count > 0:
                return True, f"{count} admin account(s) exist"

    return False, ""


def validate_password(password: str) -> tuple[bool, str]:
    """Validate password meets requirements.

    Returns:
        (is_valid, error_message)
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters"
    return True, ""


def create_initialization_marker(storage_root: Path):
    """Create .initialized marker file."""
    marker = storage_root / '.initialized'
    marker.touch()


def main():
    """Run first-admin setup."""
    print("=" * 60)
    print("LAN Dashboard - First Admin Setup")
    print("=" * 60)
    print()

    # Load configuration
    try:
        config = get_config()
    except Exception as e:
        print(f"ERROR: Failed to load configuration: {e}", file=sys.stderr)
        return 1

    accounts_path = config.storage.get_accounts_path()
    storage_root = config.storage.root

    # Check if already initialized
    is_initialized, reason = check_already_initialized(accounts_path, storage_root)
    if is_initialized:
        print("ERROR: First-admin setup already completed.", file=sys.stderr)
        print(f"       {reason.capitalize()}.", file=sys.stderr)
        print(file=sys.stderr)
        if "marker" in reason:
            print("The system has been initialized.", file=sys.stderr)
            print("Use the user administration API for account management.", file=sys.stderr)
        else:
            print("To create additional admins, use the user administration API.", file=sys.stderr)
        return 1

    # Prompt for username
    print("Create First Admin Account")
    print("-" * 60)
    print()
    username = input("Admin username: ").strip()

    if not username:
        print("ERROR: Username cannot be empty", file=sys.stderr)
        return 1

    # Prompt for password (hidden input)
    password = getpass.getpass("Admin password: ")
    password_confirm = getpass.getpass("Confirm password: ")

    # Validate password
    is_valid, error = validate_password(password)
    if not is_valid:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    # Check passwords match
    if password != password_confirm:
        print("ERROR: Passwords do not match", file=sys.stderr)
        return 1

    # Create admin account
    try:
        accounts = Accounts(accounts_path)
        accounts.create(username, password, 'admin')
    except Exception as e:
        print(f"ERROR: Failed to create admin account: {e}", file=sys.stderr)
        return 1

    # Initialize audit database and log first-admin setup
    try:
        audit_db = storage_root / 'audit.db'
        init_audit_db(audit_db)
        log_audit_event(
            audit_db,
            username,
            AuditAction.FIRST_ADMIN_SETUP,
            AuditResult.SUCCESS,
            details={'setup_complete': True}
        )
    except Exception as e:
        print(f"WARNING: Failed to log audit event: {e}", file=sys.stderr)

    # Create initialization marker
    try:
        create_initialization_marker(storage_root)
    except Exception as e:
        print(f"WARNING: Failed to create initialization marker: {e}", file=sys.stderr)
        print("         First-admin setup may be run again.", file=sys.stderr)

    # Success
    print()
    print("=" * 60)
    print("SUCCESS: First admin account created successfully.")
    print("=" * 60)
    print()
    print(f"Username: {username}")
    print(f"Role: admin")
    print()
    print("You can now login at: http://localhost:8454/api/login")
    print()

    return 0


if __name__ == '__main__':
    sys.exit(main())
