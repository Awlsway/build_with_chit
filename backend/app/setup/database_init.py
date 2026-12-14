"""
Database initialization for fresh installations.

Creates all required SQLite databases with correct schemas by calling
the existing initialization functions from each module.

Phase 10 WP-10E: Database Initialization
"""

import sys
from pathlib import Path
from typing import Dict, Any
import logging

# Import existing initialization functions
from app.core.storage import init_accounts_db, get_schema_version as get_accounts_version
from app.core.audit import init_audit_db
from app.services.documents.storage import init_documents_storage
from app.services.supervision.supervision_storage import init_supervision_db
from app.repositories.outreach.storage import init_outreach_db
from app.services.backup.catalog import BackupCatalog


logger = logging.getLogger(__name__)


class DatabaseInitError(Exception):
    """Exception raised during database initialization."""
    pass


def initialize_all_databases(private_dir: Path, documents_dir: Path = None) -> Dict[str, Any]:
    """
    Initialize all application databases.

    Creates all required SQLite databases with proper schemas if they don't exist.
    Safe to run on existing installations (idempotent).

    Args:
        private_dir: Path to .private directory where databases are stored
        documents_dir: Path to documents root directory (default: private_dir/documents)

    Returns:
        dict with status of each database creation:
        {
            'success': bool,
            'databases': {
                'accounts.db': {'status': 'created'|'exists'|'error', 'path': str, 'version': int},
                ...
            },
            'errors': [str, ...]  # List of error messages if any
        }

    Raises:
        DatabaseInitError: If critical initialization fails
    """
    # Ensure private directory exists
    private_dir = Path(private_dir)
    private_dir.mkdir(parents=True, exist_ok=True)

    # Default documents directory
    if documents_dir is None:
        documents_dir = private_dir / "documents"
    else:
        documents_dir = Path(documents_dir)

    result = {
        'success': True,
        'databases': {},
        'errors': []
    }

    # Database initialization tasks
    databases = [
        {
            'name': 'accounts.db',
            'path': private_dir / 'accounts.db',
            'init_func': init_accounts_db,
            'version_func': get_accounts_version
        },
        {
            'name': 'audit.db',
            'path': private_dir / 'audit.db',
            'init_func': init_audit_db,
            'version_func': None
        },
        {
            'name': 'supervision.db',
            'path': private_dir / 'supervision.db',
            'init_func': init_supervision_db,
            'version_func': None
        },
        {
            'name': 'outreach.db',
            'path': private_dir / 'outreach.db',
            'init_func': init_outreach_db,
            'version_func': None
        },
        {
            'name': 'backup-catalog.db',
            'path': private_dir / 'backup-catalog.db',
            'init_func': lambda p: BackupCatalog(p).initialize(),
            'version_func': None
        }
    ]

    # Initialize each database
    for db in databases:
        db_name = db['name']
        db_path = db['path']
        init_func = db['init_func']
        version_func = db['version_func']

        try:
            existed_before = db_path.exists()

            # Initialize database
            logger.info(f"Initializing {db_name}...")
            init_func(db_path)

            # Get schema version if available
            version = None
            if version_func:
                try:
                    version = version_func(db_path)
                except Exception as e:
                    logger.warning(f"Could not read version for {db_name}: {e}")

            # Record status
            status = 'exists' if existed_before else 'created'
            result['databases'][db_name] = {
                'status': status,
                'path': str(db_path.absolute()),
                'version': version
            }

            logger.info(f"[OK] {db_name}: {status}" + (f" (schema v{version})" if version else ""))

        except Exception as e:
            error_msg = f"Failed to initialize {db_name}: {e}"
            logger.error(error_msg)
            result['errors'].append(error_msg)
            result['databases'][db_name] = {
                'status': 'error',
                'path': str(db_path.absolute()),
                'error': str(e)
            }
            result['success'] = False

    # Initialize documents storage (special case: has both directory and database)
    try:
        db_name = 'documents (storage + metadata)'
        metadata_path = private_dir / 'documents-metadata.db'

        existed_before = metadata_path.exists() and documents_dir.exists()

        logger.info(f"Initializing {db_name}...")
        init_documents_storage(documents_dir, metadata_path)

        status = 'exists' if existed_before else 'created'
        result['databases']['documents'] = {
            'status': status,
            'storage_path': str(documents_dir.absolute()),
            'metadata_path': str(metadata_path.absolute())
        }

        logger.info(f"[OK] {db_name}: {status}")

    except Exception as e:
        error_msg = f"Failed to initialize documents storage: {e}"
        logger.error(error_msg)
        result['errors'].append(error_msg)
        result['databases']['documents'] = {
            'status': 'error',
            'error': str(e)
        }
        result['success'] = False

    return result


def main():
    """
    Command-line interface for database initialization.

    Usage:
        python -m app.setup.database_init <private_dir> [documents_dir]
    """
    logging.basicConfig(
        level=logging.INFO,
        format='%(levelname)s: %(message)s'
    )

    if len(sys.argv) < 2:
        print("Usage: python -m app.setup.database_init <private_dir> [documents_dir]")
        print()
        print("  private_dir    Path to .private directory (required)")
        print("  documents_dir  Path to documents directory (optional)")
        sys.exit(1)

    private_dir = Path(sys.argv[1])
    documents_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else None

    print()
    print("=" * 60)
    print("  LAN Dashboard - Database Initialization")
    print("=" * 60)
    print()
    print(f"Private directory: {private_dir.absolute()}")
    if documents_dir:
        print(f"Documents directory: {documents_dir.absolute()}")
    print()

    try:
        result = initialize_all_databases(private_dir, documents_dir)

        print()
        print("=" * 60)
        print("  Initialization Complete")
        print("=" * 60)
        print()

        # Print summary
        for db_name, db_info in result['databases'].items():
            status = db_info['status']
            if status == 'created':
                print(f"[OK] {db_name}: Created")
            elif status == 'exists':
                print(f"[OK] {db_name}: Already exists")
            elif status == 'error':
                print(f"[ERROR] {db_name}: {db_info.get('error', 'Unknown error')}")

        print()

        if result['errors']:
            print("ERRORS:")
            for error in result['errors']:
                print(f"  - {error}")
            print()
            sys.exit(1)
        else:
            print("All databases initialized successfully!")
            print()
            sys.exit(0)

    except Exception as e:
        print(f"\nFATAL ERROR: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
