import sqlite3
from pathlib import Path
import bcrypt

from ..core.storage import init_accounts_db


def password_bytes(password):
    encoded = password.encode('utf-8')
    if not encoded or len(encoded) > 72 or '\x00' in password:
        raise ValueError('Password must contain 1-72 UTF-8 bytes without NUL')
    return encoded


class Accounts:
    def __init__(self, path):
        self.path = Path(path)
        # Use schema-versioned initialization from core.storage
        init_accounts_db(self.path)

    def connect(self):
        return sqlite3.connect(self.path)

    def create(self, username, password, role):
        """Create a new user account.

        Phase 3: Creates with active=1 by default.
        """
        if not username or role not in ('admin', 'officer', 'guest'):
            raise ValueError('Invalid account')
        hashed = bcrypt.hashpw(password_bytes(password), bcrypt.gensalt(rounds=12))
        with self.connect() as db:
            # Phase 3: Insert with active column (defaults to 1 if not in schema yet)
            try:
                db.execute('INSERT INTO users (username, hash, role, active) VALUES (?,?,?,?)',
                          (username, hashed, role, 1))
            except sqlite3.OperationalError:
                # Fallback for v1 schema (no active column yet)
                db.execute('INSERT INTO users (username, hash, role) VALUES (?,?,?)',
                          (username, hashed, role))

    def verify(self, username, password):
        """Verify user credentials.

        Phase 3: Returns None if account is deactivated (active=0).
        """
        try:
            encoded = password_bytes(password)
        except ValueError:
            return None
        with self.connect() as db:
            # Phase 3: Check active column if it exists
            try:
                row = db.execute('SELECT hash, role, active FROM users WHERE username=?', (username,)).fetchone()
                if row:
                    # Check if deactivated (Phase 3)
                    if len(row) >= 3 and row[2] == 0:
                        return None  # Account deactivated
                    if bcrypt.checkpw(encoded, row[0]):
                        return {'username': username, 'role': row[1]}
            except sqlite3.OperationalError:
                # Fallback for v1 schema (no active column)
                row = db.execute('SELECT hash, role FROM users WHERE username=?', (username,)).fetchone()
                if row and bcrypt.checkpw(encoded, row[0]):
                    return {'username': username, 'role': row[1]}
        return None
