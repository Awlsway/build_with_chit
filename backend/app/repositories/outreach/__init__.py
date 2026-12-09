"""Outreach repository package.

Provides SQLite storage for Outreach phone-to-dashboard integration:
- Immutable operation history
- Current state projections (workers, hotspots, encounters)
- Device management and authentication
- Certificate trust and renewals
- Pairing codes
- Sync batch tracking
- Backup metadata
- Audit logging
"""

from pathlib import Path
from typing import Optional
from .constants import (
    OutreachSchemaVersion,
    TableName,
    EntityType,
    OperationAction,
    WorkerStatus,
    DeviceStatus,
    TrustStatus,
    PairingCodeStatus,
    CertificateStatus,
    CertificateTrustState,
    RenewalStatus,
    BatchStatus,
    BackupReason,
)

from .storage import (
    OutreachStorageRepository,
    init_outreach_db,
)

from .schema import (
    create_schema_v1,
    enable_wal_mode,
    enable_foreign_keys,
)

from .pairing import PairingRepository
from .devices import DeviceRepository
from .workers import WorkerRepository
from .certificates import CertificateRepository
from .backup import BackupRepository
from .storage_repo import OutreachStorageRepo

# Global repository instances (lazy-initialized)
_pairing_repo = None
_device_repo = None
_worker_repo = None
_certificate_repo = None
_backup_repo = None
_storage_repo = None

# Override for testing (set before creating repositories)
_db_path_override: Optional[Path] = None


def set_outreach_db_path_override(path: Optional[Path]) -> None:
    """Set override for outreach database path (for testing).

    Args:
        path: Path to outreach database, or None to clear override
    """
    global _db_path_override
    _db_path_override = path


def _get_outreach_db_path() -> Path:
    """Get Outreach database path from config.

    Returns:
        Path to Outreach database file
    """
    global _db_path_override
    if _db_path_override is not None:
        return _db_path_override

    from ...core.config import get_config
    config = get_config()
    outreach_path = config.storage.root / 'outreach.db'
    return outreach_path


def get_pairing_repository() -> PairingRepository:
    """Get PairingRepository instance (singleton).

    Returns:
        PairingRepository instance
    """
    global _pairing_repo
    if _pairing_repo is None:
        db_path = _get_outreach_db_path()
        _pairing_repo = PairingRepository(db_path)
    return _pairing_repo


def get_device_repository() -> DeviceRepository:
    """Get DeviceRepository instance (singleton).

    Returns:
        DeviceRepository instance
    """
    global _device_repo
    if _device_repo is None:
        db_path = _get_outreach_db_path()
        _device_repo = DeviceRepository(db_path)
    return _device_repo


def get_worker_repository() -> WorkerRepository:
    """Get WorkerRepository instance (singleton).

    Returns:
        WorkerRepository instance
    """
    global _worker_repo
    if _worker_repo is None:
        db_path = _get_outreach_db_path()
        _worker_repo = WorkerRepository(db_path)
    return _worker_repo


def get_certificate_repository() -> CertificateRepository:
    """Get CertificateRepository instance (singleton).

    Returns:
        CertificateRepository instance
    """
    global _certificate_repo
    if _certificate_repo is None:
        db_path = _get_outreach_db_path()
        _certificate_repo = CertificateRepository(db_path)
    return _certificate_repo


def get_backup_repository() -> BackupRepository:
    """Get BackupRepository instance (singleton).

    Returns:
        BackupRepository instance
    """
    global _backup_repo
    if _backup_repo is None:
        db_path = _get_outreach_db_path()
        _backup_repo = BackupRepository(db_path)
    return _backup_repo


def get_storage_repository() -> OutreachStorageRepo:
    """Get OutreachStorageRepo instance (singleton).

    Returns:
        OutreachStorageRepo instance
    """
    global _storage_repo
    if _storage_repo is None:
        db_path = _get_outreach_db_path()
        _storage_repo = OutreachStorageRepo(db_path)
    return _storage_repo


__all__ = [
    # Constants
    'OutreachSchemaVersion',
    'TableName',
    'EntityType',
    'OperationAction',
    'WorkerStatus',
    'DeviceStatus',
    'TrustStatus',
    'PairingCodeStatus',
    'CertificateStatus',
    'CertificateTrustState',
    'RenewalStatus',
    'BatchStatus',
    'BackupReason',

    # Storage
    'OutreachStorageRepository',
    'init_outreach_db',

    # Schema
    'create_schema_v1',
    'enable_wal_mode',
    'enable_foreign_keys',

    # Repository getters
    'get_pairing_repository',
    'get_device_repository',
    'get_worker_repository',
    'get_certificate_repository',
    'get_backup_repository',
    'get_storage_repository',

    # Test utilities
    'set_outreach_db_path_override',
]
