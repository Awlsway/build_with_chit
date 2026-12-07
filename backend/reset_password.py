"""Password reset utility for LAN Dashboard.

Usage:
    python -m backend.reset_password <username> <new_password>

Example:
    python -m backend.reset_password admin1 admin_pass
"""
import sys
import sqlite3
from pathlib import Path
import bcrypt

from app.core.config import get_config


def password_bytes(password):
    """Convert password to bytes with validation."""
    encoded = password.encode('utf-8')
    if not encoded or len(encoded) > 72 or '\x00' in password:
        raise ValueError('Password must contain 1-72 UTF-8 bytes without NUL')
    return encoded


def reset_password(username: str, new_password: str):
    """Reset user password.

    Args:
        username: Username to reset
        new_password: New password to set
    """
    # Load configuration
    config = get_config()
    accounts_path = config.storage.get_accounts_path()

    if not accounts_path.exists():
        print(f"ERROR: Accounts database not found at {accounts_path}", file=sys.stderr)
        return 1

    # Validate password
    if len(new_password) < 8:
        print("ERROR: Password must be at least 8 characters", file=sys.stderr)
        return 1

    # Hash new password
    try:
        hashed = bcrypt.hashpw(password_bytes(new_password), bcrypt.gensalt(rounds=12))
    except ValueError as e:
        print(f"ERROR: Invalid password: {e}", file=sys.stderr)
        return 1

    # Update database
    conn = sqlite3.connect(accounts_path)
    try:
        cursor = conn.cursor()

        # Check if user exists
        cursor.execute('SELECT username FROM users WHERE username=?', (username,))
        if not cursor.fetchone():
            print(f"ERROR: User '{username}' not found", file=sys.stderr)
            return 1

        # Update password
        cursor.execute('UPDATE users SET hash=? WHERE username=?', (hashed, username))
        conn.commit()

        print(f"SUCCESS: Password reset for user '{username}'")
        return 0

    except Exception as e:
        print(f"ERROR: Failed to reset password: {e}", file=sys.stderr)
        return 1
    finally:
        conn.close()


def main():
    """Main entry point."""
    if len(sys.argv) != 3:
        print("Usage: python -m backend.reset_password <username> <new_password>")
        return 1

    username = sys.argv[1]
    new_password = sys.argv[2]

    return reset_password(username, new_password)


if __name__ == '__main__':
    sys.exit(main())
