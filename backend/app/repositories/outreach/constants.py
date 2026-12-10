"""Constants for Outreach storage.

Defines schema versions, table names, and enums used across the Outreach subsystem.
"""
from enum import Enum


class OutreachSchemaVersion:
    """Schema version constants for Outreach database."""
    V1 = 1  # Initial schema: operations, projections, devices, certificates


class TableName:
    """Table name constants."""
    SCHEMA_VERSION = 'outreach_schema_version'
    OPERATIONS = 'outreach_operations'
    WORKERS = 'outreach_workers'
    HOTSPOTS = 'outreach_hotspots'
    HOTSPOT_PEERS = 'outreach_hotspot_peers'
    ENCOUNTERS = 'outreach_encounters'
    DEVICES = 'outreach_devices'
    PAIRING_CODES = 'outreach_pairing_codes'
    CERTIFICATES = 'outreach_certificates'
    CERTIFICATE_TRUST = 'outreach_certificate_trust'
    CERTIFICATE_RENEWALS = 'outreach_certificate_renewals'
    SYNC_BATCHES = 'outreach_sync_batches'
    BACKUPS = 'outreach_backups'
    AUDIT_EVENTS = 'outreach_audit_events'


class EntityType(str, Enum):
    """Entity types for operations."""
    WORKER = 'worker'
    HOTSPOT = 'hotspot'
    ENCOUNTER = 'encounter'


class OperationAction(str, Enum):
    """Operation actions."""
    CREATE = 'create'
    UPDATE = 'update'
    DELETE = 'delete'


class WorkerStatus(str, Enum):
    """Worker status values."""
    PROVISIONAL = 'provisional'  # Created by pairing, awaiting first operation
    CONFIRMED = 'confirmed'      # First worker operation received


class DeviceStatus(str, Enum):
    """Device lifecycle status values."""
    ACTIVE = 'active'
    REVOKED = 'revoked'
    RETIRED = 'retired'


class TrustStatus(str, Enum):
    """Certificate trust status values."""
    PENDING_BOOTSTRAP = 'pending_bootstrap'
    BOOTSTRAPPED = 'bootstrapped'
    CONFIRMED = 'confirmed'


class PairingCodeStatus(str, Enum):
    """Pairing code lifecycle status values."""
    UNUSED = 'unused'
    USED = 'used'
    CANCELLED = 'cancelled'
    EXPIRED = 'expired'


class CertificateStatus(str, Enum):
    """Certificate status values."""
    ACTIVE = 'active'
    SUPERSEDED = 'superseded'
    REVOKED = 'revoked'


class CertificateTrustState(str, Enum):
    """Certificate trust bootstrap state."""
    PENDING = 'pending'
    CONFIRMED = 'confirmed'


class RenewalStatus(str, Enum):
    """Certificate renewal grant status values."""
    UNUSED = 'unused'
    CLAIMED = 'claimed'
    CONFIRMED = 'confirmed'
    CANCELLED = 'cancelled'
    EXPIRED = 'expired'


class BatchStatus(str, Enum):
    """Sync batch processing status values."""
    PROCESSING = 'processing'
    COMPLETED = 'completed'
    FAILED = 'failed'


class BackupReason(str, Enum):
    """Backup creation reasons."""
    DAILY = 'daily'
    MANUAL = 'manual'
    PRE_MIGRATION = 'pre_migration'
    PRE_DELETION = 'pre_deletion'
    PRE_RESTORE = 'pre_restore'
