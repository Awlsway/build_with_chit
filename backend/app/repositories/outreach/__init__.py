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
]
