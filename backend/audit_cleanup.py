"""Audit log cleanup tool.

Removes audit logs older than retention period.

Usage:
    python -m backend.audit_cleanup [--retention-days N]

Default retention: 365 days
"""
import sys
from pathlib import Path

from app.core.config import get_config
from app.core.audit import cleanup_old_audit_logs


def main():
    """Run audit log cleanup."""
    # Parse arguments
    retention_days = 365
    if len(sys.argv) > 1:
        if sys.argv[1] == '--retention-days' and len(sys.argv) > 2:
            try:
                retention_days = int(sys.argv[2])
            except ValueError:
                print(f"Error: Invalid retention days: {sys.argv[2]}")
                sys.exit(1)
        else:
            print("Usage: python -m backend.audit_cleanup [--retention-days N]")
            sys.exit(1)

    # Load config
    config = get_config()
    audit_db = config.storage.root / 'audit.db'

    if not audit_db.exists():
        print(f"No audit database found at {audit_db}")
        sys.exit(0)

    # Run cleanup
    print(f"Cleaning up audit logs older than {retention_days} days...")
    deleted_count = cleanup_old_audit_logs(audit_db, retention_days)

    print(f"Removed {deleted_count} audit records.")
    sys.exit(0)


if __name__ == '__main__':
    main()
