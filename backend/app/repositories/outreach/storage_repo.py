"""Outreach storage initialization and schema management."""
import sqlite3
from pathlib import Path
from typing import Optional, Tuple


class OutreachSchemaVersion:
    """Schema version constants for Outreach database."""
    V1 = 1  # Initial schema: operations, projections, devices, certificates


class OutreachStorageRepository:
    """Repository for Outreach storage initialization and schema management."""

    def __init__(self, db_path: Path):
        """Initialize storage repository.

        Args:
            db_path: Path to outreach.db
        """
        self.db_path = db_path

    def initialize(self) -> None:
        """Initialize or validate Outreach database.

        - Creates database if missing
        - Enables WAL mode
        - Creates schema v1 if fresh
        - Validates existing schema version
        - Rejects newer unsupported schemas

        Raises:
            RuntimeError: If schema is newer than supported or corrupted
        """
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(self.db_path)
        try:
            # Enable WAL mode for concurrent reads and durability
            conn.execute('PRAGMA journal_mode=WAL')
            conn.execute('PRAGMA foreign_keys=ON')
            conn.execute('PRAGMA busy_timeout=5000')

            # Check if schema exists
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='outreach_schema_version'"
            )
            if cursor.fetchone():
                # Schema exists - validate version
                version = self.get_schema_version()
                if version is None:
                    raise RuntimeError('Schema version table exists but contains no version')

                if version > OutreachSchemaVersion.V1:
                    raise RuntimeError(
                        f'Database schema version {version} is newer than supported version '
                        f'{OutreachSchemaVersion.V1}. Update application or use correct database.'
                    )

                # Version 1 is current - no action needed
                return

            # Fresh database - create schema v1
            self._create_schema_v1(conn)
            conn.commit()

        finally:
            conn.close()

    def get_schema_version(self) -> Optional[int]:
        """Get current schema version.

        Returns:
            Schema version integer or None if no version recorded
        """
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.execute(
                'SELECT version FROM outreach_schema_version ORDER BY applied_at DESC LIMIT 1'
            )
            row = cursor.fetchone()
            return row[0] if row else None
        except sqlite3.OperationalError:
            return None
        finally:
            conn.close()

    def check_integrity(self) -> Tuple[bool, str]:
        """Run PRAGMA integrity_check on database.

        Returns:
            Tuple of (is_ok, result_message)
        """
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.execute('PRAGMA integrity_check')
            result = cursor.fetchone()
            if result and result[0] == 'ok':
                return (True, 'ok')
            return (False, result[0] if result else 'Unknown error')
        finally:
            conn.close()

    def checkpoint_wal(self) -> None:
        """Checkpoint WAL to main database file (for backup)."""
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute('PRAGMA wal_checkpoint(TRUNCATE)')
            conn.commit()
        finally:
            conn.close()

    def get_connection(self) -> sqlite3.Connection:
        """Get database connection with foreign keys enabled.

        Returns:
            SQLite connection

        Raises:
            RuntimeError: If database not initialized
        """
        if not self.db_path.exists():
            raise RuntimeError(
                f'Outreach database not initialized: {self.db_path}'
            )

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys=ON')
        return conn

    def _create_schema_v1(self, conn: sqlite3.Connection) -> None:
        """Create initial schema version 1.

        Args:
            conn: Active database connection
        """
        # Schema version tracking
        conn.execute('''
            CREATE TABLE outreach_schema_version (
                version INTEGER NOT NULL,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute(
            'INSERT INTO outreach_schema_version (version) VALUES (?)',
            (OutreachSchemaVersion.V1,)
        )

        # Immutable operation history
        conn.execute('''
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
        ''')
        conn.execute(
            'CREATE UNIQUE INDEX idx_operations_canonical ON outreach_operations(canonical_hash)'
        )
        conn.execute(
            'CREATE INDEX idx_operations_entity ON outreach_operations(entity_type, entity_id)'
        )
        conn.execute(
            'CREATE INDEX idx_operations_device_seq ON outreach_operations(device_id, sequence)'
        )
        conn.execute(
            'CREATE INDEX idx_operations_received ON outreach_operations(received_at)'
        )

        # Current state: Workers
        conn.execute('''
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
        ''')
        conn.execute(
            'CREATE INDEX idx_workers_status ON outreach_workers(status) WHERE deleted_at IS NULL'
        )
        conn.execute(
            'CREATE INDEX idx_workers_username ON outreach_workers(username) WHERE deleted_at IS NULL'
        )

        # Current state: Hotspots
        conn.execute('''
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
        ''')
        conn.execute(
            'CREATE INDEX idx_hotspots_worker ON outreach_hotspots(worker_id) WHERE deleted_at IS NULL'
        )
        conn.execute(
            'CREATE INDEX idx_hotspots_name ON outreach_hotspots(name) WHERE deleted_at IS NULL'
        )

        # Hotspot peers (ordered list)
        conn.execute('''
            CREATE TABLE outreach_hotspot_peers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hotspot_id TEXT NOT NULL,
                peer_label TEXT NOT NULL,
                display_order INTEGER NOT NULL,

                FOREIGN KEY (hotspot_id) REFERENCES outreach_hotspots(hotspot_id) ON DELETE CASCADE,
                UNIQUE(hotspot_id, display_order)
            )
        ''')
        conn.execute(
            'CREATE INDEX idx_hotspot_peers_hotspot ON outreach_hotspot_peers(hotspot_id)'
        )

        # Current state: Encounters
        conn.execute('''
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
        ''')
        conn.execute(
            'CREATE INDEX idx_encounters_worker ON outreach_encounters(worker_id) WHERE deleted_at IS NULL'
        )
        conn.execute(
            'CREATE INDEX idx_encounters_hotspot ON outreach_encounters(hotspot_id) WHERE deleted_at IS NULL'
        )
        conn.execute(
            'CREATE INDEX idx_encounters_visit_date ON outreach_encounters(visit_date) WHERE deleted_at IS NULL'
        )
        conn.execute(
            'CREATE INDEX idx_encounters_worker_date ON outreach_encounters(worker_id, visit_date) WHERE deleted_at IS NULL'
        )

        # Device management
        conn.execute('''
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
        ''')
        conn.execute(
            'CREATE UNIQUE INDEX idx_devices_verifier ON outreach_devices(credential_verifier)'
        )
        conn.execute(
            'CREATE INDEX idx_devices_worker ON outreach_devices(worker_id)'
        )
        conn.execute(
            'CREATE INDEX idx_devices_status ON outreach_devices(status)'
        )

        # Pairing codes
        conn.execute('''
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
        ''')
        conn.execute(
            'CREATE INDEX idx_pairing_status ON outreach_pairing_codes(status)'
        )
        conn.execute(
            'CREATE INDEX idx_pairing_expires ON outreach_pairing_codes(expires_at) WHERE status = \'unused\''
        )

        # Certificates
        conn.execute('''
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
        ''')
        conn.execute(
            'CREATE INDEX idx_certificates_device ON outreach_certificates(device_id)'
        )
        conn.execute(
            'CREATE INDEX idx_certificates_status ON outreach_certificates(device_id, status)'
        )

        # Certificate trust bootstrap
        conn.execute('''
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
        ''')
        conn.execute(
            'CREATE INDEX idx_trust_device ON outreach_certificate_trust(device_id)'
        )
        conn.execute(
            'CREATE INDEX idx_trust_bootstrap ON outreach_certificate_trust(bootstrap_id)'
        )

        # Certificate renewal grants
        conn.execute('''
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
        ''')
        conn.execute(
            'CREATE INDEX idx_renewals_device ON outreach_certificate_renewals(device_id)'
        )
        conn.execute(
            'CREATE INDEX idx_renewals_status ON outreach_certificate_renewals(status)'
        )
        conn.execute(
            'CREATE INDEX idx_renewals_grant_digest ON outreach_certificate_renewals(grant_digest)'
        )

        # Sync batches
        conn.execute('''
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
        ''')
        conn.execute(
            'CREATE INDEX idx_batches_device ON outreach_sync_batches(device_id)'
        )
        conn.execute(
            'CREATE INDEX idx_batches_received ON outreach_sync_batches(received_at)'
        )

        # Backups
        conn.execute('''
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
        ''')
        conn.execute(
            'CREATE INDEX idx_backups_created ON outreach_backups(created_at DESC)'
        )
        conn.execute(
            'CREATE INDEX idx_backups_verified ON outreach_backups(verified)'
        )

        # Audit events
        conn.execute('''
            CREATE TABLE outreach_audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                actor TEXT NOT NULL,
                device_id TEXT,
                worker_id TEXT,
                occurred_at TEXT NOT NULL,
                details TEXT
            )
        ''')
        conn.execute(
            'CREATE INDEX idx_audit_occurred ON outreach_audit_events(occurred_at DESC)'
        )
        conn.execute(
            'CREATE INDEX idx_audit_type ON outreach_audit_events(event_type)'
        )
        conn.execute(
            'CREATE INDEX idx_audit_actor ON outreach_audit_events(actor)'
        )
