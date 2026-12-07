"""Audit logging for Phase 3.

Captures identity events, admin actions, and permission denials.
Separate audit.db for isolation from accounts database.
"""
import sqlite3
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any
from enum import Enum


class AuditAction(Enum):
    """Audit event actions."""
    # Identity events
    LOGIN = "login"
    LOGOUT = "logout"
    SESSION_EXPIRED = "session_expired"
    SESSION_REVOKED = "session_revoked"

    # BEH-03 events
    ACCOUNT_DEACTIVATED = "account_deactivated"
    SESSION_INVALIDATED_DEACTIVATION = "session_invalidated_deactivation"

    # Admin actions
    USER_CREATED = "user_created"
    USER_ACTIVATED = "user_activated"
    USER_DEACTIVATED = "user_deactivated"
    PASSWORD_CHANGED = "password_changed"
    ROLE_CHANGED = "role_changed"

    # First-admin
    FIRST_ADMIN_SETUP = "first_admin_setup"

    # Permission denials
    PERMISSION_DENIED = "permission_denied"
    ACCESS_DENIED = "access_denied"

    # Document operations (Phase 7)
    DOCUMENT_DELETED = "document_deleted"
    DOCUMENT_RESTORED = "document_restored"


class AuditResult(Enum):
    """Audit event results."""
    SUCCESS = "success"
    FAILURE = "failure"
    DENIED = "denied"


class SchemaVersion:
    """Audit database schema version."""
    AUDIT_V1 = 1  # Initial audit schema


def init_audit_db(db_path: Path) -> None:
    """Initialize audit database with schema version tracking.

    Args:
        db_path: Path to audit.db

    Raises:
        RuntimeError: If existing schema is newer than supported version
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        # Check existing schema version
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'")
        if cursor.fetchone():
            # Schema exists - check version
            cursor = conn.execute("SELECT version FROM schema_version ORDER BY version DESC LIMIT 1")
            row = cursor.fetchone()
            if row:
                existing_version = row[0]

                if existing_version > SchemaVersion.AUDIT_V1:
                    raise RuntimeError(
                        f'Audit database schema v{existing_version} is newer than supported v{SchemaVersion.AUDIT_V1}. '
                        f'Cannot downgrade. Use newer application version.'
                    )

                # Already at v1 - nothing to do
                return

        # Initialize fresh schema v1
        conn.execute('''
            CREATE TABLE IF NOT EXISTS schema_version (
                version INTEGER NOT NULL,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Create audit_log table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                actor TEXT NOT NULL,
                action TEXT NOT NULL,
                target TEXT,
                result TEXT NOT NULL,
                details TEXT
            )
        ''')

        # Create indexes
        conn.execute('CREATE INDEX IF NOT EXISTS idx_timestamp ON audit_log(timestamp)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_actor ON audit_log(actor)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_action ON audit_log(action)')

        # Record schema version
        conn.execute('INSERT INTO schema_version (version) VALUES (?)', (SchemaVersion.AUDIT_V1,))
        conn.commit()
    finally:
        conn.close()


def log_audit_event(
    db_path: Path,
    actor: str,
    action: AuditAction,
    result: AuditResult,
    target: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None
) -> None:
    """Log an audit event.

    Args:
        db_path: Path to audit.db
        actor: Username performing the action
        action: Action being performed
        result: Result of the action
        target: Target of the action (username, resource, etc.)
        details: Additional details as JSON-serializable dict
    """
    import json

    conn = sqlite3.connect(db_path)
    try:
        details_json = json.dumps(details) if details else None

        conn.execute('''
            INSERT INTO audit_log (actor, action, target, result, details)
            VALUES (?, ?, ?, ?, ?)
        ''', (actor, action.value, target, result.value, details_json))

        conn.commit()
    finally:
        conn.close()


def query_audit_logs(
    db_path: Path,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    actor: Optional[str] = None,
    action: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
) -> list[Dict[str, Any]]:
    """Query audit logs with filters.

    Args:
        db_path: Path to audit.db
        start_date: ISO date string (YYYY-MM-DD)
        end_date: ISO date string (YYYY-MM-DD)
        actor: Filter by actor username
        action: Filter by action type
        limit: Maximum records to return
        offset: Offset for pagination

    Returns:
        List of audit log entries as dicts
    """
    import json

    conn = sqlite3.connect(db_path)
    try:
        # Build query
        where_clauses = []
        params = []

        if start_date:
            where_clauses.append("timestamp >= ?")
            params.append(f"{start_date} 00:00:00")

        if end_date:
            where_clauses.append("timestamp <= ?")
            params.append(f"{end_date} 23:59:59")

        if actor:
            where_clauses.append("actor = ?")
            params.append(actor)

        if action:
            where_clauses.append("action = ?")
            params.append(action)

        where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"

        cursor = conn.execute(f'''
            SELECT id, timestamp, actor, action, target, result, details
            FROM audit_log
            WHERE {where_sql}
            ORDER BY timestamp DESC
            LIMIT ? OFFSET ?
        ''', params + [limit, offset])

        rows = cursor.fetchall()

        return [
            {
                'id': row[0],
                'timestamp': row[1],
                'actor': row[2],
                'action': row[3],
                'target': row[4],
                'result': row[5],
                'details': json.loads(row[6]) if row[6] else None
            }
            for row in rows
        ]
    finally:
        conn.close()


def cleanup_old_audit_logs(db_path: Path, retention_days: int = 365) -> int:
    """Remove audit logs older than retention period.

    Args:
        db_path: Path to audit.db
        retention_days: Keep logs newer than this many days

    Returns:
        Number of records deleted
    """
    cutoff_date = datetime.now() - timedelta(days=retention_days)
    cutoff_str = cutoff_date.strftime('%Y-%m-%d %H:%M:%S')

    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.execute('DELETE FROM audit_log WHERE timestamp < ?', (cutoff_str,))
        deleted_count = cursor.rowcount
        conn.commit()
        return deleted_count
    finally:
        conn.close()


def export_audit_logs_csv(
    db_path: Path,
    output_path: Path,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    actor: Optional[str] = None,
    action: Optional[str] = None
) -> int:
    """Export audit logs to CSV file.

    Args:
        db_path: Path to audit.db
        output_path: Path to write CSV file
        start_date: ISO date string (YYYY-MM-DD)
        end_date: ISO date string (YYYY-MM-DD)
        actor: Filter by actor username
        action: Filter by action type

    Returns:
        Number of records exported
    """
    import csv

    # Query all matching records (no limit)
    logs = query_audit_logs(db_path, start_date, end_date, actor, action, limit=1000000)

    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['id', 'timestamp', 'actor', 'action', 'target', 'result', 'details'])
        writer.writeheader()

        for log in logs:
            # Flatten details for CSV
            log_copy = log.copy()
            if log_copy['details']:
                import json
                log_copy['details'] = json.dumps(log_copy['details'])
            writer.writerow(log_copy)

    return len(logs)
