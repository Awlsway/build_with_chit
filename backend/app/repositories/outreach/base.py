"""Base repository utilities for Outreach repositories."""
import sqlite3
from pathlib import Path
from datetime import datetime, timezone


class BaseRepository:
    """Base class for Outreach repositories."""

    def __init__(self, db_path: Path):
        """Initialize repository with database path.

        Args:
            db_path: Path to outreach.db
        """
        self.db_path = db_path

    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection with row factory and foreign keys enabled.

        Returns:
            SQLite connection with Row factory
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        # Enable foreign keys for referential integrity
        conn.execute('PRAGMA foreign_keys = ON')
        return conn

    @staticmethod
    def _utc_now() -> str:
        """Generate ISO 8601 UTC timestamp.

        Returns:
            ISO 8601 timestamp string with milliseconds and Z suffix
        """
        return datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
