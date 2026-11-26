import sqlite3
from pathlib import Path
import bcrypt

def password_bytes(password):
    encoded = password.encode('utf-8')
    if not encoded or len(encoded) > 72 or '\x00' in password:
        raise ValueError('Password must contain 1-72 UTF-8 bytes without NUL')
    return encoded

class Accounts:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, hash BLOB NOT NULL, role TEXT NOT NULL CHECK(role IN (\'admin\',\'officer\',\'guest\')))')

    def connect(self):
        return sqlite3.connect(self.path)

    def create(self, username, password, role):
        if not username or role not in ('admin', 'officer', 'guest'):
            raise ValueError('Invalid account')
        hashed = bcrypt.hashpw(password_bytes(password), bcrypt.gensalt(rounds=12))
        with self.connect() as db:
            db.execute('INSERT INTO users VALUES (?,?,?)', (username, hashed, role))

    def verify(self, username, password):
        try:
            encoded = password_bytes(password)
        except ValueError:
            return None
        with self.connect() as db:
            row = db.execute('SELECT hash,role FROM users WHERE username=?', (username,)).fetchone()
        if row and bcrypt.checkpw(encoded, row[0]):
            return {'username': username, 'role': row[1]}
        return None
