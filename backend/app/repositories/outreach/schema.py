"""Outreach SQLite schema definition.

Provides DDL statements for all Outreach tables and initialization logic.
Schema version 1: Initial schema with operations, projections, devices, and certificates.
"""
import sqlite3
from pathlib import Path
from typing import List


def get_schema_version_ddl() -> str:
    """Get DDL for schema version tracking table."""
    return """
        CREATE TABLE outreach_schema_version (
            version INTEGER NOT NULL,
            applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """


def get_operations_ddl() -> List[str]:
    """Get DDL for immutable operations table."""
    return [
        """
        CREATE TABLE outreach_operations (
            operation_id TEXT PRIMARY KEY NOT NULL,
            sequence INTEGER NOT NULL,
            batch_id TEXT NOT NULL,
            device_id TEXT NOT NULL,
            worker_id TEXT NOT NULL,
            entity_type TEXT NOT NULL CHECK(entity_type IN ('worker','hotspot','encounter')),
            entity_id TEXT NOT NULL,
            action TEXT NOT NULL CHECK(action IN ('create','update','delete')),
            revision INTEGER NOT NULL CHECK(revision > 0),
            payload_json TEXT NOT NULL,
            canonical_hash TEXT NOT NULL,
            received_at TEXT NOT NULL,
            accepted_at TEXT NOT NULL,

            FOREIGN KEY (device_id) REFERENCES outreach_devices(device_id),
            FOREIGN KEY (worker_id) REFERENCES outreach_workers(worker_id),
            FOREIGN KEY (batch_id) REFERENCES outreach_sync_batches(batch_id)
        )
        """,
        "CREATE UNIQUE INDEX idx_operations_canonical ON outreach_operations(canonical_hash)",
        "CREATE INDEX idx_operations_entity ON outreach_operations(entity_type, entity_id)",
        "CREATE INDEX idx_operations_device_seq ON outreach_operations(device_id, sequence)",
        "CREATE INDEX idx_operations_received ON outreach_operations(received_at)"
    ]


def get_workers_ddl() -> List[str]:
    """Get DDL for current workers state table."""
    return [
        """
        CREATE TABLE outreach_workers (
            worker_id TEXT PRIMARY KEY NOT NULL,
            username TEXT NOT NULL,
            display_name TEXT,
            status TEXT NOT NULL CHECK(status IN ('provisional','confirmed')) DEFAULT 'provisional',
            current_revision INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            deleted_at TEXT
        )
        """,
        "CREATE INDEX idx_workers_status ON outreach_workers(status) WHERE deleted_at IS NULL",
        "CREATE INDEX idx_workers_username ON outreach_workers(username) WHERE deleted_at IS NULL"
    ]


def get_hotspots_ddl() -> List[str]:
    """Get DDL for current hotspots state table."""
    return [
        """
        CREATE TABLE outreach_hotspots (
            hotspot_id TEXT PRIMARY KEY NOT NULL,
            worker_id TEXT NOT NULL,
            name TEXT NOT NULL,
            township TEXT,
            latitude REAL,
            longitude REAL,
            has_coordinates INTEGER NOT NULL DEFAULT 0,
            current_revision INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            deleted_at TEXT,

            FOREIGN KEY (worker_id) REFERENCES outreach_workers(worker_id)
        )
        """,
        "CREATE INDEX idx_hotspots_worker ON outreach_hotspots(worker_id) WHERE deleted_at IS NULL",
        "CREATE INDEX idx_hotspots_name ON outreach_hotspots(name) WHERE deleted_at IS NULL"
    ]


def get_hotspot_peers_ddl() -> List[str]:
    """Get DDL for hotspot peers (ordered list) table."""
    return [
        """
        CREATE TABLE outreach_hotspot_peers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hotspot_id TEXT NOT NULL,
            peer_label TEXT NOT NULL,
            display_order INTEGER NOT NULL,

            FOREIGN KEY (hotspot_id) REFERENCES outreach_hotspots(hotspot_id) ON DELETE CASCADE,
            UNIQUE(hotspot_id, display_order)
        )
        """,
        "CREATE INDEX idx_hotspot_peers_hotspot ON outreach_hotspot_peers(hotspot_id)"
    ]


def get_encounters_ddl() -> List[str]:
    """Get DDL for current encounters state table."""
    return [
        """
        CREATE TABLE outreach_encounters (
            encounter_id TEXT PRIMARY KEY NOT NULL,
            worker_id TEXT NOT NULL,
            hotspot_id TEXT NOT NULL,
            visit_date TEXT NOT NULL,

            -- Demographics
            client_kind TEXT,
            user_type TEXT,
            gender TEXT,

            -- Test results
            hiv TEXT,
            hcv TEXT,
            hbv TEXT,
            syphilis TEXT,

            -- Commodity distribution (quantities)
            dist_3cc INTEGER NOT NULL DEFAULT 0,
            dist_1cc INTEGER NOT NULL DEFAULT 0,
            dist_lds INTEGER NOT NULL DEFAULT 0,
            dist_alcohol_swab INTEGER NOT NULL DEFAULT 0,
            dist_sterile_water INTEGER NOT NULL DEFAULT 0,
            dist_condom INTEGER NOT NULL DEFAULT 0,

            -- Commodity recollection (quantities)
            recollect_3cc INTEGER NOT NULL DEFAULT 0,
            recollect_1cc INTEGER NOT NULL DEFAULT 0,
            recollect_lds INTEGER NOT NULL DEFAULT 0,

            -- Referrals
            refer_dic INTEGER NOT NULL DEFAULT 0 CHECK(refer_dic IN (0,1)),

            -- Free text
            remark TEXT,

            -- State tracking
            current_revision INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            deleted_at TEXT,

            FOREIGN KEY (worker_id) REFERENCES outreach_workers(worker_id),
            FOREIGN KEY (hotspot_id) REFERENCES outreach_hotspots(hotspot_id)
        )
        """,
        "CREATE INDEX idx_encounters_worker ON outreach_encounters(worker_id) WHERE deleted_at IS NULL",
        "CREATE INDEX idx_encounters_hotspot ON outreach_encounters(hotspot_id) WHERE deleted_at IS NULL",
        "CREATE INDEX idx_encounters_visit_date ON outreach_encounters(visit_date) WHERE deleted_at IS NULL",
        "CREATE INDEX idx_encounters_worker_date ON outreach_encounters(worker_id, visit_date) WHERE deleted_at IS NULL"
    ]


def get_devices_ddl() -> List[str]:
    """Get DDL for device management table."""
    return [
        """
        CREATE TABLE outreach_devices (
            device_id TEXT PRIMARY KEY NOT NULL,
            device_name TEXT,
            worker_id TEXT,
            credential_verifier TEXT UNIQUE NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('active','revoked','retired')) DEFAULT 'active',
            paired_at TEXT NOT NULL,
            last_sync_at TEXT,
            last_accepted_sequence INTEGER NOT NULL DEFAULT 0,
            last_accepted_operation_id TEXT,
            certificate_sha256 TEXT,
            certificate_generation INTEGER,
            trust_status TEXT CHECK(trust_status IN ('pending_bootstrap','bootstrapped','confirmed')),

            FOREIGN KEY (worker_id) REFERENCES outreach_workers(worker_id)
        )
        """,
        "CREATE UNIQUE INDEX idx_devices_verifier ON outreach_devices(credential_verifier)",
        "CREATE INDEX idx_devices_worker ON outreach_devices(worker_id)",
        "CREATE INDEX idx_devices_status ON outreach_devices(status)"
    ]


def get_pairing_codes_ddl() -> List[str]:
    """Get DDL for pairing codes table."""
    return [
        """
        CREATE TABLE outreach_pairing_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code_hash TEXT UNIQUE NOT NULL,
            device_id TEXT,
            worker_id TEXT,
            issued_by TEXT NOT NULL,
            issued_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            attempt_count INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL CHECK(status IN ('unused','used','cancelled','expired')) DEFAULT 'unused',
            consumed_at TEXT,

            FOREIGN KEY (device_id) REFERENCES outreach_devices(device_id)
        )
        """,
        "CREATE INDEX idx_pairing_status ON outreach_pairing_codes(status)",
        "CREATE INDEX idx_pairing_expires ON outreach_pairing_codes(expires_at) WHERE status = 'unused'"
    ]


def get_certificates_ddl() -> List[str]:
    """Get DDL for certificates table."""
    return [
        """
        CREATE TABLE outreach_certificates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id TEXT NOT NULL,
            generation INTEGER NOT NULL CHECK(generation > 0),
            certificate_sha256 TEXT NOT NULL,
            issued_at TEXT NOT NULL,
            expires_at TEXT,
            status TEXT NOT NULL CHECK(status IN ('active','superseded','revoked')) DEFAULT 'active',

            FOREIGN KEY (device_id) REFERENCES outreach_devices(device_id),
            UNIQUE(device_id, generation)
        )
        """,
        "CREATE INDEX idx_certificates_device ON outreach_certificates(device_id)",
        "CREATE INDEX idx_certificates_status ON outreach_certificates(device_id, status)"
    ]


def get_certificate_trust_ddl() -> List[str]:
    """Get DDL for certificate trust bootstrap table."""
    return [
        """
        CREATE TABLE outreach_certificate_trust (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id TEXT NOT NULL,
            bootstrap_id TEXT UNIQUE NOT NULL,
            authority_id TEXT NOT NULL,
            authority_kid TEXT NOT NULL,
            authority_jwk TEXT NOT NULL,
            not_before INTEGER NOT NULL,
            expires_at INTEGER NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('pending','confirmed')) DEFAULT 'pending',
            confirmed_at TEXT,

            FOREIGN KEY (device_id) REFERENCES outreach_devices(device_id)
        )
        """,
        "CREATE INDEX idx_trust_device ON outreach_certificate_trust(device_id)",
        "CREATE INDEX idx_trust_bootstrap ON outreach_certificate_trust(bootstrap_id)"
    ]


def get_certificate_renewals_ddl() -> List[str]:
    """Get DDL for certificate renewal grants table."""
    return [
        """
        CREATE TABLE outreach_certificate_renewals (
            grant_id TEXT PRIMARY KEY NOT NULL,
            device_id TEXT NOT NULL,
            from_certificate_sha256 TEXT NOT NULL,
            from_generation INTEGER NOT NULL,
            to_certificate_sha256 TEXT NOT NULL,
            to_generation INTEGER NOT NULL CHECK(to_generation > from_generation),
            grant_digest TEXT NOT NULL,
            issued_by TEXT NOT NULL,
            issued_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('unused','claimed','confirmed','cancelled','expired')) DEFAULT 'unused',
            claimed_at TEXT,
            confirmed_at TEXT,
            receipt_id TEXT,

            FOREIGN KEY (device_id) REFERENCES outreach_devices(device_id)
        )
        """,
        "CREATE INDEX idx_renewals_device ON outreach_certificate_renewals(device_id)",
        "CREATE INDEX idx_renewals_status ON outreach_certificate_renewals(status)",
        "CREATE INDEX idx_renewals_grant_digest ON outreach_certificate_renewals(grant_digest)"
    ]


def get_sync_batches_ddl() -> List[str]:
    """Get DDL for sync batches metadata table."""
    return [
        """
        CREATE TABLE outreach_sync_batches (
            batch_id TEXT PRIMARY KEY NOT NULL,
            device_id TEXT NOT NULL,
            worker_id TEXT NOT NULL,
            received_at TEXT NOT NULL,
            processed_at TEXT,
            operation_count INTEGER NOT NULL,
            accepted_count INTEGER NOT NULL DEFAULT 0,
            rejected_count INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL CHECK(status IN ('processing','completed','failed')) DEFAULT 'processing',

            FOREIGN KEY (device_id) REFERENCES outreach_devices(device_id),
            FOREIGN KEY (worker_id) REFERENCES outreach_workers(worker_id)
        )
        """,
        "CREATE INDEX idx_batches_device ON outreach_sync_batches(device_id)",
        "CREATE INDEX idx_batches_received ON outreach_sync_batches(received_at)"
    ]


def get_backups_ddl() -> List[str]:
    """Get DDL for backup metadata table."""
    return [
        """
        CREATE TABLE outreach_backups (
            backup_id TEXT PRIMARY KEY NOT NULL,
            filename TEXT NOT NULL,
            created_at TEXT NOT NULL,
            reason TEXT NOT NULL CHECK(reason IN ('daily','manual','pre_migration','pre_deletion','pre_restore')),
            file_size INTEGER NOT NULL,
            sha256_checksum TEXT NOT NULL,
            schema_version INTEGER NOT NULL,
            verified INTEGER NOT NULL CHECK(verified IN (0,1)),
            verification_result TEXT,
            worker_count INTEGER,
            device_count INTEGER,
            operation_count INTEGER,
            hotspot_count INTEGER,
            encounter_count INTEGER
        )
        """,
        "CREATE INDEX idx_backups_created ON outreach_backups(created_at DESC)",
        "CREATE INDEX idx_backups_verified ON outreach_backups(verified)"
    ]


def get_audit_events_ddl() -> List[str]:
    """Get DDL for audit events table."""
    return [
        """
        CREATE TABLE outreach_audit_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL,
            actor TEXT NOT NULL,
            device_id TEXT,
            worker_id TEXT,
            occurred_at TEXT NOT NULL,
            details TEXT
        )
        """,
        "CREATE INDEX idx_audit_occurred ON outreach_audit_events(occurred_at DESC)",
        "CREATE INDEX idx_audit_type ON outreach_audit_events(event_type)",
        "CREATE INDEX idx_audit_actor ON outreach_audit_events(actor)"
    ]


def create_schema_v1(conn: sqlite3.Connection) -> None:
    """Create Outreach schema version 1.

    Args:
        conn: Database connection (should be fresh database)

    Raises:
        sqlite3.Error: If schema creation fails
    """
    # Schema version tracking
    conn.execute(get_schema_version_ddl())

    # Note: We must create tables in dependency order to satisfy foreign keys
    # Even though foreign keys are initially disabled, we follow logical order

    # Create workers first (no dependencies)
    for stmt in get_workers_ddl():
        conn.execute(stmt)

    # Create devices (depends on workers)
    for stmt in get_devices_ddl():
        conn.execute(stmt)

    # Create sync batches (depends on devices, workers)
    for stmt in get_sync_batches_ddl():
        conn.execute(stmt)

    # Create operations (depends on devices, workers, batches)
    for stmt in get_operations_ddl():
        conn.execute(stmt)

    # Create hotspots (depends on workers)
    for stmt in get_hotspots_ddl():
        conn.execute(stmt)

    # Create hotspot peers (depends on hotspots)
    for stmt in get_hotspot_peers_ddl():
        conn.execute(stmt)

    # Create encounters (depends on workers, hotspots)
    for stmt in get_encounters_ddl():
        conn.execute(stmt)

    # Create pairing codes (depends on devices)
    for stmt in get_pairing_codes_ddl():
        conn.execute(stmt)

    # Create certificates (depends on devices)
    for stmt in get_certificates_ddl():
        conn.execute(stmt)

    # Create certificate trust (depends on devices)
    for stmt in get_certificate_trust_ddl():
        conn.execute(stmt)

    # Create certificate renewals (depends on devices)
    for stmt in get_certificate_renewals_ddl():
        conn.execute(stmt)

    # Create backups (no dependencies)
    for stmt in get_backups_ddl():
        conn.execute(stmt)

    # Create audit events (no dependencies)
    for stmt in get_audit_events_ddl():
        conn.execute(stmt)

    # Record schema version
    from .constants import OutreachSchemaVersion
    conn.execute(
        'INSERT INTO outreach_schema_version (version) VALUES (?)',
        (OutreachSchemaVersion.V1,)
    )

    conn.commit()


def enable_wal_mode(conn: sqlite3.Connection) -> None:
    """Enable WAL mode for concurrent reads and durability.

    Args:
        conn: Database connection
    """
    conn.execute('PRAGMA journal_mode=WAL')
    conn.commit()


def enable_foreign_keys(conn: sqlite3.Connection) -> None:
    """Enable foreign key constraint enforcement.

    Args:
        conn: Database connection
    """
    conn.execute('PRAGMA foreign_keys=ON')
