# WP-08A Technical Design: Outreach Storage and Record Handling

**Work Package:** Phase 8, WP-08A  
**Author:** Claude (Software Developer)  
**Date:** 2026-01-26  
**Status:** Design Review  

---

## 1. Executive Summary

This document defines the complete storage architecture for Outreach phone-to-dashboard integration. It provides durable, separate SQLite storage for accepted phone operations and their derived current records, ready for synchronization and reporting.

**Key Design Principles:**
- Immutable operation history (append-only, never modified)
- Current state derived from operations (projection tables)
- Per-operation transactions (not all-or-nothing batches)
- WAL mode for concurrent reads and durability
- Canonical content comparison for duplicate detection
- Clear repository/service boundaries

---

## 2. Architecture Overview

### 2.1 Storage Layers

```
┌─────────────────────────────────────────────────────────────┐
│                     Service Layer                           │
│  (Business Logic, Validation, Coordination)                 │
│                                                             │
│  - RecordHandlerService                                     │
│  - EnrollmentService                                        │
│  - CertificateService                                       │
│  - SyncService                                              │
│  - ReportingService                                         │
│  - BackupService                                            │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                   Repository Layer                          │
│  (SQL Adapters, Storage Operations)                         │
│                                                             │
│  - OutreachStorageRepository (init, schema)                 │
│  - OperationRepository (immutable history)                  │
│  - WorkerRepository (current state)                         │
│  - HotspotRepository (current state)                        │
│  - EncounterRepository (current state)                      │
│  - DeviceRepository (auth, lifecycle)                       │
│  - PairingRepository (codes, enrollment)                    │
│  - CertificateRepository (trust, renewals)                  │
│  - BatchRepository (sync metadata)                          │
│  - BackupRepository (backup metadata)                       │
│  - AuditRepository (audit events)                           │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                    SQLite Database                          │
│            outreach.db (WAL mode)                           │
│                                                             │
│  - Immutable: operations, audit_events                      │
│  - Current State: workers, hotspots, encounters             │
│  - Device: devices, pairing_codes, certificates, renewals   │
│  - Metadata: batches, backups, schema_version               │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| **SQLite with WAL mode** | Concurrent reads, crash recovery, checkpoint control for backups |
| **Schema version = 1** | Fresh schema independent of old system's migration 8 |
| **Per-operation transactions** | Partial batch acceptance, durability per operation |
| **Canonical SHA-256 hashing** | Duplicate detection without comparing full JSON |
| **Soft deletion** | Preserve history, exclude from active views via `deleted_at IS NULL` |
| **Separate projection tables** | Query performance, clear current-state contract |
| **Foreign keys enabled** | Referential integrity, cascade behavior |
| **ISO 8601 TEXT timestamps** | Sortable, human-readable, SQLite-compatible |

---

## 3. SQLite Schema Design

### 3.1 Schema Version Management

```sql
CREATE TABLE outreach_schema_version (
    version INTEGER NOT NULL,
    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

**Initial Version:** `1`

**Version Constants:**
```python
class OutreachSchemaVersion:
    V1 = 1  # Initial schema: operations, projections, devices, certificates
```

### 3.2 Immutable Operation History

```sql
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
);

CREATE UNIQUE INDEX idx_operations_canonical ON outreach_operations(canonical_hash);
CREATE INDEX idx_operations_entity ON outreach_operations(entity_type, entity_id);
CREATE INDEX idx_operations_device_seq ON outreach_operations(device_id, sequence);
CREATE INDEX idx_operations_received ON outreach_operations(received_at);
```

**Rationale:**
- `operation_id`: UUID from phone, primary key for idempotency
- `canonical_hash`: SHA-256 of minified/sorted JSON for duplicate detection
- `payload_json`: Full JSON preserved for audit and recovery
- Immutable: No UPDATE or DELETE on this table in normal operation
- Indexes support: duplicate detection, entity lookups, device sync status

### 3.3 Current State: Workers

```sql
CREATE TABLE outreach_workers (
    worker_id TEXT PRIMARY KEY NOT NULL,
    username TEXT NOT NULL,
    display_name TEXT,
    status TEXT NOT NULL CHECK(status IN ('provisional','confirmed')) DEFAULT 'provisional',
    current_revision INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    deleted_at TEXT
);

CREATE INDEX idx_workers_status ON outreach_workers(status) WHERE deleted_at IS NULL;
CREATE INDEX idx_workers_username ON outreach_workers(username) WHERE deleted_at IS NULL;
```

**Rationale:**
- `status = 'provisional'`: Created by pairing, awaiting first worker/create operation
- `status = 'confirmed'`: First matching worker operation received
- `deleted_at IS NULL`: Soft deletion filter for active workers
- Partial indexes for active-only queries

### 3.4 Current State: Hotspots

```sql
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
);

CREATE INDEX idx_hotspots_worker ON outreach_hotspots(worker_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_hotspots_name ON outreach_hotspots(name) WHERE deleted_at IS NULL;
```

**Rationale:**
- `has_coordinates`: Boolean flag (0/1) for quick filtering
- Lat/lon may be NULL for indoor/privacy hotspots
- Worker ownership enforced via foreign key

### 3.5 Current State: Hotspot Peers

```sql
CREATE TABLE outreach_hotspot_peers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hotspot_id TEXT NOT NULL,
    peer_label TEXT NOT NULL,
    display_order INTEGER NOT NULL,
    
    FOREIGN KEY (hotspot_id) REFERENCES outreach_hotspots(hotspot_id) ON DELETE CASCADE,
    UNIQUE(hotspot_id, display_order)
);

CREATE INDEX idx_hotspot_peers_hotspot ON outreach_hotspot_peers(hotspot_id);
```

**Rationale:**
- Separate table for ordered peer list (1-to-many)
- Cascade delete when hotspot soft-deleted (cleanup)
- `display_order` preserves phone order

### 3.6 Current State: Encounters

```sql
CREATE TABLE outreach_encounters (
    encounter_id TEXT PRIMARY KEY NOT NULL,
    worker_id TEXT NOT NULL,
    hotspot_id TEXT NOT NULL,
    visit_date TEXT NOT NULL,  -- YYYY-MM-DD local date
    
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
);

CREATE INDEX idx_encounters_worker ON outreach_encounters(worker_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_encounters_hotspot ON outreach_encounters(hotspot_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_encounters_visit_date ON outreach_encounters(visit_date) WHERE deleted_at IS NULL;
CREATE INDEX idx_encounters_worker_date ON outreach_encounters(worker_id, visit_date) WHERE deleted_at IS NULL;
```

**Rationale:**
- `visit_date`: Local service date (not UTC receipt time) for reporting
- Test results: TEXT to handle varied values ('Non-Reactive', 'Reactive', 'Inconclusive', 'Not Tested', 'No', etc.)
- Quantities: INTEGER DEFAULT 0 for arithmetic
- `refer_dic`: 0 or 1 for boolean referral
- `remark`: Free text excluded from routine reporting
- Partial indexes on `deleted_at IS NULL` for active encounter queries

### 3.7 Device Management

```sql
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
);

CREATE UNIQUE INDEX idx_devices_verifier ON outreach_devices(credential_verifier);
CREATE INDEX idx_devices_worker ON outreach_devices(worker_id);
CREATE INDEX idx_devices_status ON outreach_devices(status);
```

**Rationale:**
- `credential_verifier`: SHA-256 of bearer token (timing-safe lookup)
- `status`: Lifecycle state (revoked/retired blocks sync)
- `trust_status`: Certificate trust workflow state
- One active device per worker enforced at service layer

### 3.8 Pairing Codes

```sql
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
);

CREATE INDEX idx_pairing_status ON outreach_pairing_codes(status);
CREATE INDEX idx_pairing_expires ON outreach_pairing_codes(expires_at) WHERE status = 'unused';
```

**Rationale:**
- `code_hash`: HMAC with OUTREACH_PAIRING_PEPPER (never store plaintext)
- `attempt_count`: Incremented on failure, blocked at 5
- `status`: Lifecycle state machine
- Partial index on unexpired unused codes

### 3.9 Certificates

```sql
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
);

CREATE INDEX idx_certificates_device ON outreach_certificates(device_id);
CREATE INDEX idx_certificates_status ON outreach_certificates(device_id, status);
```

**Rationale:**
- `generation`: Positive integer sequence (1, 2, 3, ...)
- One active certificate per device at a time
- History preserved via superseded status

### 3.10 Certificate Trust Bootstrap

```sql
CREATE TABLE outreach_certificate_trust (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id TEXT NOT NULL,
    bootstrap_id TEXT UNIQUE NOT NULL,
    authority_id TEXT NOT NULL,
    authority_kid TEXT NOT NULL,
    authority_jwk TEXT NOT NULL,  -- JSON
    not_before INTEGER NOT NULL,  -- Unix timestamp
    expires_at INTEGER NOT NULL,  -- Unix timestamp
    status TEXT NOT NULL CHECK(status IN ('pending','confirmed')) DEFAULT 'pending',
    confirmed_at TEXT,
    
    FOREIGN KEY (device_id) REFERENCES outreach_devices(device_id)
);

CREATE INDEX idx_trust_device ON outreach_certificate_trust(device_id);
CREATE INDEX idx_trust_bootstrap ON outreach_certificate_trust(bootstrap_id);
```

**Rationale:**
- `bootstrap_id`: UUID for idempotent bootstrap/confirm
- `authority_jwk`: Ed25519 public key for renewal signature verification
- `not_before`/`expires_at`: Integer Unix timestamps per contract
- One confirmed trust per device

### 3.11 Certificate Renewal Grants

```sql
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
);

CREATE INDEX idx_renewals_device ON outreach_certificate_renewals(device_id);
CREATE INDEX idx_renewals_status ON outreach_certificate_renewals(status);
CREATE INDEX idx_renewals_grant_digest ON outreach_certificate_renewals(grant_digest);
```

**Rationale:**
- `grant_id`: UUID from QR payload
- `grant_digest`: SHA-256 of JWS Compact for claim validation
- `receipt_id`: UUID after claim (immutable proof)
- State machine: unused → claimed → confirmed

### 3.12 Sync Batches

```sql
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
);

CREATE INDEX idx_batches_device ON outreach_sync_batches(device_id);
CREATE INDEX idx_batches_received ON outreach_sync_batches(received_at);
```

**Rationale:**
- `batch_id`: UUID from phone
- Counts updated incrementally as operations process
- `status = 'completed'`: All operations processed (some may be rejected)

### 3.13 Backups

```sql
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
);

CREATE INDEX idx_backups_created ON outreach_backups(created_at DESC);
CREATE INDEX idx_backups_verified ON outreach_backups(verified);
```

**Rationale:**
- `backup_id`: UUID for unique identification
- `verified`: 0/1 boolean for integrity check result
- Entity counts: Snapshot metadata without exposing content

### 3.14 Audit Events

```sql
CREATE TABLE outreach_audit_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    actor TEXT NOT NULL,
    device_id TEXT,
    worker_id TEXT,
    occurred_at TEXT NOT NULL,
    details TEXT  -- JSON, no credentials/secrets
);

CREATE INDEX idx_audit_occurred ON outreach_audit_events(occurred_at DESC);
CREATE INDEX idx_audit_type ON outreach_audit_events(event_type);
CREATE INDEX idx_audit_actor ON outreach_audit_events(actor);
```

**Event Types:**
- `pairing_requested`, `pairing_completed`, `pairing_failed`
- `device_revoked`, `device_retired`
- `sync_batch_accepted`, `sync_batch_partial`, `sync_batch_failed`
- `certificate_bootstrap_requested`, `certificate_bootstrap_confirmed`
- `certificate_renewal_grant_created`, `certificate_renewal_claimed`, `certificate_renewal_confirmed`
- `backup_created`, `backup_verified`, `backup_failed`

**Rationale:**
- `details`: JSON blob for flexible event context
- Never log: credentials, pairing codes, bearer tokens, raw auth headers
- Performance: Index on occurred_at for time-range queries

---

## 4. Data Model and Relationships

### 4.1 Entity Relationship Diagram (Textual)

```
outreach_workers (1) ←──┐
    ↑                    │
    │                    │
    │ (1)                │ (1)
    │                    │
outreach_devices         │
    ↑                    │
    │ (1)                │
    ├──→ outreach_pairing_codes
    ├──→ outreach_certificates
    ├──→ outreach_certificate_trust
    ├──→ outreach_certificate_renewals
    └──→ outreach_sync_batches (1) ──→ (N) outreach_operations
    
outreach_workers (1) ──→ (N) outreach_hotspots
    │                           │
    │                           │ (1)
    │                           ↓
    └────────────────────→ (N) outreach_encounters
                                ↑
                                │ (N)
                                │
                          outreach_hotspot_peers
```

### 4.2 Operation Flow

```
Phone Operation → Batch Receipt → Operation Validation → Transaction:
                                                           │
                                      ┌────────────────────┼────────────────────┐
                                      ▼                    ▼                    ▼
                            Insert Operation    Update Projection    Update Batch Status
                            (immutable)         (workers/hotspots/   (accepted_count++)
                                                encounters)
                                      │                    │                    │
                                      └────────────────────┴────────────────────┘
                                                           │
                                                           ▼
                                                      COMMIT
                                                           │
                                                           ▼
                                                   Return Acknowledgement
```

### 4.3 Canonical Content Hashing

**Purpose:** Detect duplicate operations without full JSON comparison.

**Algorithm:**
1. Parse operation payload JSON
2. Remove whitespace, sort keys recursively
3. Serialize to minimal canonical form
4. Compute SHA-256 hex digest (lowercase)
5. Store in `canonical_hash` column
6. Check for existing hash before inserting

**Python Implementation:**
```python
import hashlib
import json

def canonical_hash(payload_dict: dict) -> str:
    """Compute canonical SHA-256 hash of operation payload.
    
    Args:
        payload_dict: Parsed operation payload
        
    Returns:
        64-character lowercase hex SHA-256 digest
    """
    # Sort keys recursively, no whitespace
    canonical_json = json.dumps(payload_dict, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(canonical_json.encode('utf-8')).hexdigest()
```

**Duplicate Detection Logic:**
1. Compute canonical hash of incoming operation
2. Query: `SELECT operation_id, action, revision FROM outreach_operations WHERE canonical_hash = ?`
3. If found and identical (same operation_id):
   - **Identical retry**: Return original acknowledgement with `duplicate: true`
4. If found but different operation_id:
   - **Conflicting retry**: Reject with `duplicate_conflict` error
5. If not found:
   - **New operation**: Proceed with validation and insertion

---

## 5. Repository Layer Design

### 5.1 Base Repository Pattern

Following the existing codebase pattern (from `supervision/repository.py`):

```python
"""Base repository utilities."""
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

class BaseRepository:
    """Base class for Outreach repositories."""
    
    def __init__(self, db_path: Path):
        self.db_path = db_path
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection with row factory."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        # Enable foreign keys
        conn.execute('PRAGMA foreign_keys = ON')
        return conn
    
    @staticmethod
    def _utc_now() -> str:
        """Generate ISO 8601 UTC timestamp."""
        return datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
```

### 5.2 OutreachStorageRepository

**File:** `backend/app/repositories/outreach/storage.py`

**Responsibilities:**
- Database initialization
- Schema version management
- WAL mode configuration
- Integrity checks
- Migration framework (future)

**Key Methods:**
```python
class OutreachStorageRepository:
    """Outreach storage initialization and schema management."""
    
    def __init__(self, db_path: Path):
        self.db_path = db_path
    
    def initialize() -> None:
        """Initialize or migrate Outreach database.
        
        - Creates database if missing
        - Enables WAL mode
        - Creates schema v1 if fresh
        - Validates existing schema version
        - Rejects newer unsupported schemas
        
        Raises:
            RuntimeError: If schema is newer than supported or corrupted
        """
    
    def get_schema_version() -> Optional[int]:
        """Get current schema version."""
    
    def check_integrity() -> tuple[bool, str]:
        """Run PRAGMA integrity_check.
        
        Returns:
            (is_ok, result_message)
        """
    
    def checkpoint_wal() -> None:
        """Checkpoint WAL to main database (for backup)."""
    
    def get_connection() -> sqlite3.Connection:
        """Get connection with foreign keys enabled."""
```

### 5.3 OperationRepository

**File:** `backend/app/repositories/outreach/operations.py`

**Responsibilities:**
- Insert immutable operations
- Duplicate detection (canonical hash lookup)
- Operation history queries

**Key Methods:**
```python
class OperationRepository(BaseRepository):
    """Repository for immutable operation history."""
    
    def find_by_canonical_hash(self, canonical_hash: str) -> Optional[dict]:
        """Check if operation with this canonical hash exists.
        
        Returns:
            Operation dict or None
        """
    
    def insert_operation(self, operation: dict) -> None:
        """Insert new operation (immutable).
        
        Args:
            operation: Dict with operation_id, sequence, batch_id, device_id,
                      worker_id, entity_type, entity_id, action, revision,
                      payload_json, canonical_hash, received_at, accepted_at
        
        Raises:
            sqlite3.IntegrityError: If operation_id or canonical_hash exists
        """
    
    def get_operations_for_entity(
        self, 
        entity_type: str, 
        entity_id: str
    ) -> list[dict]:
        """Get all operations for an entity, ordered by revision."""
    
    def get_operations_for_device(
        self,
        device_id: str,
        since_sequence: int = 0,
        limit: int = 100
    ) -> list[dict]:
        """Get operations for a device since sequence."""
```

### 5.4 WorkerRepository

**File:** `backend/app/repositories/outreach/projections.py`

**Responsibilities:**
- CRUD for current worker state
- Status transitions (provisional → confirmed)
- Soft deletion

**Key Methods:**
```python
class WorkerRepository(BaseRepository):
    """Repository for current worker state."""
    
    def create_worker(self, worker: dict) -> None:
        """Create new worker (from pairing or first operation).
        
        Args:
            worker: worker_id, username, display_name, status, current_revision
        """
    
    def get_worker(self, worker_id: str) -> Optional[dict]:
        """Get worker by ID (includes soft-deleted)."""
    
    def get_active_worker(self, worker_id: str) -> Optional[dict]:
        """Get worker by ID (excludes soft-deleted)."""
    
    def update_worker(self, worker_id: str, updates: dict) -> bool:
        """Update worker state (from operation).
        
        Args:
            updates: Fields to update (username, display_name, current_revision, updated_at)
        """
    
    def confirm_worker(self, worker_id: str) -> bool:
        """Mark worker as confirmed (first operation received)."""
    
    def soft_delete_worker(self, worker_id: str, deleted_at: str) -> bool:
        """Soft delete worker (from delete operation)."""
    
    def list_active_workers(self) -> list[dict]:
        """List all active workers (excludes soft-deleted)."""
```

### 5.5 HotspotRepository

**File:** `backend/app/repositories/outreach/projections.py`

**Key Methods:**
```python
class HotspotRepository(BaseRepository):
    """Repository for current hotspot state."""
    
    def create_hotspot(self, hotspot: dict) -> None:
        """Create new hotspot with optional peers."""
    
    def get_hotspot(self, hotspot_id: str) -> Optional[dict]:
        """Get hotspot with peers (includes soft-deleted)."""
    
    def get_active_hotspot(self, hotspot_id: str) -> Optional[dict]:
        """Get hotspot with peers (excludes soft-deleted)."""
    
    def update_hotspot(self, hotspot_id: str, updates: dict) -> bool:
        """Update hotspot state."""
    
    def soft_delete_hotspot(self, hotspot_id: str, deleted_at: str) -> bool:
        """Soft delete hotspot (cascades to peers)."""
    
    def list_hotspots_for_worker(
        self, 
        worker_id: str, 
        include_deleted: bool = False
    ) -> list[dict]:
        """List hotspots for worker."""
    
    def upsert_peers(self, hotspot_id: str, peer_labels: list[str]) -> None:
        """Replace peer list for hotspot."""
```

### 5.6 EncounterRepository

**File:** `backend/app/repositories/outreach/projections.py`

**Key Methods:**
```python
class EncounterRepository(BaseRepository):
    """Repository for current encounter state."""
    
    def create_encounter(self, encounter: dict) -> None:
        """Create new encounter."""
    
    def get_encounter(self, encounter_id: str) -> Optional[dict]:
        """Get encounter (includes soft-deleted)."""
    
    def get_active_encounter(self, encounter_id: str) -> Optional[dict]:
        """Get encounter (excludes soft-deleted)."""
    
    def update_encounter(self, encounter_id: str, updates: dict) -> bool:
        """Update encounter state."""
    
    def soft_delete_encounter(self, encounter_id: str, deleted_at: str) -> bool:
        """Soft delete encounter."""
    
    def query_encounters(
        self,
        worker_id: Optional[str] = None,
        hotspot_id: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        include_deleted: bool = False,
        limit: int = 1000,
        offset: int = 0
    ) -> list[dict]:
        """Query encounters with filters."""
    
    def count_encounters(
        self,
        worker_id: Optional[str] = None,
        hotspot_id: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        include_deleted: bool = False
    ) -> int:
        """Count encounters matching filters."""
```

### 5.7 DeviceRepository

**File:** `backend/app/repositories/outreach/devices.py`

**Key Methods:**
```python
class DeviceRepository(BaseRepository):
    """Repository for device authentication and lifecycle."""
    
    def create_device(self, device: dict) -> None:
        """Create new device (from pairing)."""
    
    def get_device_by_id(self, device_id: str) -> Optional[dict]:
        """Get device by ID."""
    
    def get_device_by_verifier(self, verifier: str) -> Optional[dict]:
        """Get device by credential verifier (for auth)."""
    
    def update_sync_status(
        self,
        device_id: str,
        last_sync_at: str,
        last_accepted_sequence: int,
        last_accepted_operation_id: str
    ) -> bool:
        """Update device sync tracking."""
    
    def revoke_device(self, device_id: str) -> bool:
        """Mark device as revoked."""
    
    def retire_device(self, device_id: str) -> bool:
        """Mark device as retired."""
    
    def list_devices_for_worker(self, worker_id: str) -> list[dict]:
        """List all devices for worker."""
    
    def get_active_device_for_worker(self, worker_id: str) -> Optional[dict]:
        """Get active device for worker (one max)."""
```

### 5.8 PairingRepository

**File:** `backend/app/repositories/outreach/devices.py`

**Key Methods:**
```python
class PairingRepository(BaseRepository):
    """Repository for pairing code lifecycle."""
    
    def create_pairing_code(
        self,
        code_hash: str,
        issued_by: str,
        issued_at: str,
        expires_at: str
    ) -> int:
        """Create new pairing code.
        
        Returns:
            Pairing code ID
        """
    
    def get_code_by_hash(self, code_hash: str) -> Optional[dict]:
        """Get pairing code by hash."""
    
    def increment_attempt(self, code_id: int) -> bool:
        """Increment attempt count."""
    
    def consume_code(
        self,
        code_id: int,
        device_id: str,
        worker_id: str,
        consumed_at: str
    ) -> bool:
        """Mark code as used."""
    
    def cancel_code(self, code_id: int) -> bool:
        """Mark code as cancelled."""
    
    def expire_old_codes(self, now: str) -> int:
        """Expire unused codes past expiry time.
        
        Returns:
            Count of expired codes
        """
```

### 5.9 CertificateRepository

**File:** `backend/app/repositories/outreach/certificates.py`

**Key Methods:**
```python
class CertificateRepository(BaseRepository):
    """Repository for certificate tracking and renewals."""
    
    # Certificate lifecycle
    def create_certificate(self, cert: dict) -> int:
        """Create certificate record."""
    
    def get_active_certificate(self, device_id: str) -> Optional[dict]:
        """Get active certificate for device."""
    
    def supersede_certificate(self, cert_id: int) -> bool:
        """Mark certificate as superseded."""
    
    # Trust bootstrap
    def create_trust_bootstrap(self, trust: dict) -> int:
        """Create trust bootstrap record."""
    
    def get_trust_by_bootstrap_id(self, bootstrap_id: str) -> Optional[dict]:
        """Get trust by bootstrap_id."""
    
    def confirm_trust_bootstrap(self, bootstrap_id: str, confirmed_at: str) -> bool:
        """Mark trust as confirmed."""
    
    # Renewal grants
    def create_renewal_grant(self, renewal: dict) -> None:
        """Create renewal grant."""
    
    def get_renewal_by_grant_id(self, grant_id: str) -> Optional[dict]:
        """Get renewal by grant_id."""
    
    def claim_renewal(
        self,
        grant_id: str,
        receipt_id: str,
        claimed_at: str
    ) -> bool:
        """Mark renewal as claimed."""
    
    def confirm_renewal(self, grant_id: str, confirmed_at: str) -> bool:
        """Mark renewal as confirmed."""
    
    def cancel_renewal(self, grant_id: str) -> bool:
        """Mark renewal as cancelled."""
```

### 5.10 BatchRepository

**File:** `backend/app/repositories/outreach/batches.py`

**Key Methods:**
```python
class BatchRepository(BaseRepository):
    """Repository for sync batch metadata."""
    
    def create_batch(self, batch: dict) -> None:
        """Create new batch record."""
    
    def get_batch(self, batch_id: str) -> Optional[dict]:
        """Get batch by ID."""
    
    def increment_accepted(self, batch_id: str) -> bool:
        """Increment accepted_count."""
    
    def increment_rejected(self, batch_id: str) -> bool:
        """Increment rejected_count."""
    
    def complete_batch(self, batch_id: str, processed_at: str) -> bool:
        """Mark batch as completed."""
    
    def fail_batch(self, batch_id: str, processed_at: str) -> bool:
        """Mark batch as failed."""
```

### 5.11 BackupRepository

**File:** `backend/app/repositories/outreach/backups.py`

**Key Methods:**
```python
class BackupRepository(BaseRepository):
    """Repository for backup metadata."""
    
    def create_backup_record(self, backup: dict) -> None:
        """Create backup metadata record."""
    
    def mark_verified(
        self,
        backup_id: str,
        verified: bool,
        verification_result: str
    ) -> bool:
        """Mark backup as verified."""
    
    def get_latest_backup(self) -> Optional[dict]:
        """Get most recent backup."""
    
    def list_backups(self, limit: int = 50) -> list[dict]:
        """List backups, most recent first."""
```

### 5.12 AuditRepository

**File:** `backend/app/repositories/outreach/audit.py`

**Key Methods:**
```python
class AuditRepository(BaseRepository):
    """Repository for audit event logging."""
    
    def log_event(
        self,
        event_type: str,
        actor: str,
        device_id: Optional[str] = None,
        worker_id: Optional[str] = None,
        details: Optional[dict] = None
    ) -> None:
        """Log audit event (never log credentials/secrets)."""
    
    def query_events(
        self,
        event_type: Optional[str] = None,
        actor: Optional[str] = None,
        device_id: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> list[dict]:
        """Query audit events with filters."""
```

---

## 6. Service Layer Design

### 6.1 RecordHandlerService

**File:** `backend/app/services/outreach/record_handler.py`

**Responsibilities:**
- Validate operation envelope
- Canonical hash computation
- Duplicate detection
- Prerequisite checking (parent entities exist)
- Revision validation
- Coordinate transaction: operation insert + projection update
- Return acknowledgement or rejection

**Key Methods:**
```python
class RecordHandlerService:
    """Service for operation acceptance and record handling."""
    
    def __init__(
        self,
        operation_repo: OperationRepository,
        worker_repo: WorkerRepository,
        hotspot_repo: HotspotRepository,
        encounter_repo: EncounterRepository,
        batch_repo: BatchRepository
    ):
        self.operation_repo = operation_repo
        self.worker_repo = worker_repo
        self.hotspot_repo = hotspot_repo
        self.encounter_repo = encounter_repo
        self.batch_repo = batch_repo
    
    def accept_operation(
        self,
        operation: dict,
        batch_id: str,
        device_id: str
    ) -> tuple[bool, dict]:
        """Accept or reject operation.
        
        Args:
            operation: Operation dict from phone
            batch_id: Current batch ID
            device_id: Authenticated device ID
        
        Returns:
            (accepted, result_dict)
            - If accepted: (True, acknowledgement_dict)
            - If rejected: (False, rejection_dict with error_code/message)
        
        Transaction:
            1. Compute canonical hash
            2. Check duplicate/conflict
            3. Validate prerequisites (worker, hotspot exist)
            4. Validate revision expectation
            5. BEGIN TRANSACTION
               - Insert into outreach_operations
               - Apply to projection table (workers/hotspots/encounters)
               - Update batch accepted/rejected count
               - COMMIT
            6. Return acknowledgement
        """
    
    def _validate_operation_envelope(self, operation: dict) -> Optional[str]:
        """Validate operation structure.
        
        Returns:
            Error message or None if valid
        """
    
    def _check_prerequisites(
        self,
        entity_type: str,
        payload: dict
    ) -> Optional[str]:
        """Check parent entities exist.
        
        For encounter: worker and hotspot must exist
        For hotspot: worker must exist and be confirmed
        For worker: no prerequisites
        
        Returns:
            Error message or None if prerequisites met
        """
    
    def _validate_revision(
        self,
        entity_type: str,
        entity_id: str,
        action: str,
        expected_revision: int
    ) -> Optional[str]:
        """Validate revision number.
        
        - create: revision=1, entity must not exist
        - update/delete: revision = current_revision + 1
        
        Returns:
            Error message or None if valid
        """
    
    def _apply_to_projection(
        self,
        conn: sqlite3.Connection,
        entity_type: str,
        entity_id: str,
        action: str,
        revision: int,
        payload: dict,
        occurred_at: str
    ) -> None:
        """Apply operation to projection table.
        
        Args:
            conn: Active transaction connection
            entity_type: 'worker', 'hotspot', 'encounter'
            entity_id: Entity UUID
            action: 'create', 'update', 'delete'
            revision: Operation revision
            payload: Entity payload
            occurred_at: Operation timestamp
        
        Raises:
            ValueError: If operation cannot be applied
        """
```

### 6.2 EnrollmentService

**File:** `backend/app/services/outreach/enrollment.py`

**Responsibilities:**
- Generate pairing codes
- Validate pairing requests
- Create device credentials
- Worker provisioning
- Device lifecycle (revoke, retire)

**Key Methods:**
```python
class EnrollmentService:
    """Service for device enrollment and lifecycle."""
    
    def create_pairing_code(
        self,
        issued_by: str,
        expiry_minutes: int = 5
    ) -> tuple[str, str]:
        """Generate pairing code.
        
        Returns:
            (plain_code, code_hash)
        """
    
    def pair_device(
        self,
        pairing_request: dict
    ) -> tuple[bool, dict]:
        """Process pairing request.
        
        Validates code, creates device, generates credential.
        
        Returns:
            (success, result_dict)
        """
    
    def revoke_device(
        self,
        device_id: str,
        revoked_by: str
    ) -> bool:
        """Revoke device (blocks future sync)."""
    
    def retire_device(
        self,
        device_id: str,
        retired_by: str
    ) -> bool:
        """Retire device (planned replacement)."""
```

### 6.3 CertificateService

**File:** `backend/app/services/outreach/certificates.py`

**Responsibilities:**
- Trust bootstrap workflow
- Renewal grant creation
- Renewal claim/confirmation
- Certificate generation tracking

**Key Methods:**
```python
class CertificateService:
    """Service for certificate trust and renewal."""
    
    def bootstrap_trust(
        self,
        request: dict,
        device_id: str
    ) -> tuple[bool, dict]:
        """Process trust bootstrap request."""
    
    def confirm_bootstrap(
        self,
        request: dict,
        device_id: str
    ) -> tuple[bool, dict]:
        """Process bootstrap confirmation."""
    
    def create_renewal_grant(
        self,
        device_id: str,
        to_certificate_sha256: str,
        to_generation: int,
        issued_by: str
    ) -> tuple[bool, dict]:
        """Create renewal grant and generate signed QR."""
    
    def claim_renewal(
        self,
        request: dict,
        device_id: str
    ) -> tuple[bool, dict]:
        """Process renewal claim."""
    
    def confirm_renewal(
        self,
        request: dict,
        device_id: str
    ) -> tuple[bool, dict]:
        """Process renewal confirmation."""
```

### 6.4 SyncService

**File:** `backend/app/services/outreach/sync.py`

**Responsibilities:**
- Batch envelope validation
- Coordinate operation processing
- Partial acceptance handling
- Acknowledgement generation

**Key Methods:**
```python
class SyncService:
    """Service for synchronization coordination."""
    
    def process_batch(
        self,
        batch_request: dict,
        device_id: str,
        worker_id: str
    ) -> dict:
        """Process sync batch.
        
        Returns:
            Response with accepted/rejected operations
        """
    
    def get_sync_status(
        self,
        device_id: str
    ) -> dict:
        """Get device sync status."""
```

### 6.5 ReportingService

**File:** `backend/app/services/outreach/reporting.py`

**Responsibilities:**
- Query active encounters
- Apply date/worker/hotspot filters
- Calculate service totals
- Normalize test results
- Enforce privacy boundaries

**Key Methods:**
```python
class ReportingService:
    """Service for Outreach reporting."""
    
    def get_summary(
        self,
        worker_id: Optional[str] = None,
        hotspot_id: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None
    ) -> dict:
        """Get service summary with totals.
        
        Returns:
            {
                'encounter_count': int,
                'worker_count': int,
                'hotspot_count': int,
                'hiv_tests': int,
                'hcv_tests': int,
                'hbv_tests': int,
                'syphilis_tests': int,
                'dist_3cc': int,
                ...
            }
        """
    
    def get_records(
        self,
        worker_id: Optional[str] = None,
        hotspot_id: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: int = 1000,
        offset: int = 0
    ) -> list[dict]:
        """Get encounter records with filters.
        
        Returns:
            List of encounter dicts (excludes client_code, remark per privacy)
        """
    
    def _normalize_test_result(self, result: Optional[str]) -> str:
        """Normalize test result for counting.
        
        Mappings:
            'Non reactive' → 'Non-Reactive'
            'No' → 'Not Tested'
            
        Returns:
            Normalized result
        """
    
    def _is_performed_test(self, result: Optional[str]) -> bool:
        """Check if test was performed.
        
        Performed: 'Non-Reactive', 'Reactive', 'Inconclusive'
        Not performed: 'Not Tested', 'Not Done', None
        """
```

### 6.6 BackupService

**File:** `backend/app/services/outreach/backup.py`

**Responsibilities:**
- Create SQLite backups
- WAL checkpoint coordination
- Backup verification
- Restore drills (test directory)

**Key Methods:**
```python
class BackupService:
    """Service for Outreach backup and restore."""
    
    def create_backup(
        self,
        reason: str,
        backup_dir: Path
    ) -> tuple[bool, dict]:
        """Create verified backup.
        
        Steps:
            1. Checkpoint WAL
            2. Use sqlite3.backup API to copy
            3. Verify copy (open, integrity check, counts)
            4. Compute SHA-256 checksum
            5. Record metadata
        
        Returns:
            (success, backup_metadata)
        """
    
    def verify_backup(
        self,
        backup_path: Path
    ) -> tuple[bool, str]:
        """Verify backup integrity.
        
        Returns:
            (is_ok, result_message)
        """
    
    def restore_drill(
        self,
        backup_path: Path,
        test_dir: Path
    ) -> tuple[bool, str]:
        """Restore backup to test directory.
        
        Does NOT replace live database.
        """
```

---

## 7. Transaction Semantics

### 7.1 Per-Operation Commit

**Principle:** Each operation is committed independently. A rejected operation does not roll back previously accepted operations in the same batch.

**Implementation:**
```python
def accept_operation(self, operation: dict, batch_id: str, device_id: str):
    # Validate outside transaction
    canonical_hash = compute_canonical_hash(operation['payload'])
    
    # Check duplicate
    existing = self.operation_repo.find_by_canonical_hash(canonical_hash)
    if existing:
        if existing['operation_id'] == operation['operation_id']:
            # Identical retry
            return (True, {'duplicate': True, ...})
        else:
            # Conflict
            return (False, {'error_code': 'duplicate_conflict', ...})
    
    # Validate prerequisites
    error = self._check_prerequisites(operation['entity_type'], operation['payload'])
    if error:
        return (False, {'error_code': 'missing_parent_operation', 'message': error})
    
    # Validate revision
    error = self._validate_revision(...)
    if error:
        return (False, {'error_code': 'revision_conflict', 'message': error})
    
    # BEGIN TRANSACTION (commit this operation only)
    conn = self.operation_repo._get_connection()
    try:
        # Insert operation
        conn.execute('INSERT INTO outreach_operations ...', (...))
        
        # Update projection
        self._apply_to_projection(conn, ...)
        
        # Update batch count
        conn.execute('UPDATE outreach_sync_batches SET accepted_count = accepted_count + 1 WHERE batch_id = ?', (batch_id,))
        
        conn.commit()
        return (True, {'duplicate': False, 'accepted_at': ..., ...})
    
    except sqlite3.Error as e:
        conn.rollback()
        # Log error, return retryable
        return (False, {'error_code': 'temporary_storage_error', 'retryable': True, ...})
    
    finally:
        conn.close()
```

### 7.2 Restart Durability

**WAL Mode Benefits:**
- Committed operations survive crash/restart
- WAL file replays on reopen
- No corruption from interrupted writes

**Recovery Scenario:**
1. Server crashes mid-batch
2. Some operations committed (in WAL)
3. Some operations not committed
4. Server restarts
5. SQLite replays WAL automatically
6. Committed operations are present
7. Phone retries batch with all operations
8. Committed operations detected as duplicates (canonical hash)
9. Uncommitted operations accepted
10. Batch completes

### 7.3 Concurrent Writer Coordination

**SQLite Locking:**
- WAL mode allows concurrent readers
- One writer at a time (SQLite manages)
- `PRAGMA busy_timeout = 5000` for retry

**Application Coordination:**
- One sync request per device at a time (enforced by API)
- Different devices can sync concurrently (SQLite serializes)
- Batch operations process sequentially within batch

---

## 8. File Structure

```
backend/
├── app/
│   ├── repositories/
│   │   └── outreach/
│   │       ├── __init__.py
│   │       ├── storage.py          # Initialization, schema management
│   │       ├── operations.py       # Operation history
│   │       ├── projections.py      # Workers, hotspots, encounters
│   │       ├── devices.py          # Devices, pairing codes
│   │       ├── certificates.py     # Certificates, renewals, trust
│   │       ├── batches.py          # Sync batches
│   │       ├── backups.py          # Backup metadata
│   │       └── audit.py            # Audit events
│   │
│   └── services/
│       └── outreach/
│           ├── __init__.py
│           ├── record_handler.py   # Operation acceptance
│           ├── enrollment.py       # Pairing, device lifecycle
│           ├── certificates.py     # Trust, renewals
│           ├── sync.py             # Batch coordination
│           ├── reporting.py        # Queries, totals
│           └── backup.py           # Backup/restore
│
└── tests/
    ├── repositories/
    │   └── outreach/
    │       ├── test_storage.py
    │       ├── test_operations.py
    │       ├── test_projections.py
    │       ├── test_devices.py
    │       ├── test_certificates.py
    │       └── ...
    │
    └── services/
        └── outreach/
            ├── test_record_handler.py
            ├── test_enrollment.py
            ├── test_certificates.py
            ├── test_sync.py
            ├── test_reporting.py
            └── test_backup.py
```

---

## 9. Integration Points

### 9.1 Phase 1 Device Infrastructure

**Current State:**
- `backend/app/api/device.py`: Minimal DeviceStore and FastAPI app
- `backend/tests/test_device.py`: Basic health/status tests

**Integration:**
- **Keep:** Separate device API app pattern
- **Expand:** Replace DeviceStore with full OutreachStorageRepository
- **Keep:** Health and status endpoints
- **Add:** Sync batch endpoint using SyncService
- **Keep:** Bearer token authentication pattern
- **Expand:** Use DeviceRepository for full device management

### 9.2 Phase 2 Storage Framework

**Reuse:**
- `backend/app/core/storage.py`: Schema version pattern
- Schema version table structure
- Migration framework approach
- `init_*_db()` function pattern
- Reject newer schemas logic

**Adapt:**
- Separate `OutreachSchemaVersion` constants
- Outreach-specific initialization
- Independent schema evolution

### 9.3 Phase 3 Authorization Framework

**Boundaries:**
- **Device API**: Separate from browser auth (no cookie middleware)
- **Browser Outreach routes**: Use existing session + role checks
- **Pairing**: Admin, Officer, Assistant roles
- **Reporting**: Admin, Officer (full), Assistant (limited)
- **Audit**: Admin, Officer only

### 9.4 Separation from MIS/LMIS

**Guarantees:**
- **No imports:** Outreach repositories never import MIS/LMIS adapters
- **No joins:** Outreach queries never join to Access tables
- **Separate database:** `outreach.db` ≠ `accounts.db` ≠ `documents.db`
- **Separate API:** Device API ≠ Browser API
- **No `client_code` linkage:** Never used for MIS matching

---

## 10. Testing Strategy

### 10.1 Repository Tests (Isolated, No Services)

**Storage Initialization:**
- Fresh database creation
- Schema version tracking
- Reject newer schema
- WAL mode enabled
- Foreign keys enabled
- Integrity check passes

**Operation Repository:**
- Insert operation
- Duplicate detection (identical hash)
- Conflict detection (different operation_id, same hash)
- Query by entity
- Query by device/sequence

**Projection Repositories:**
- Create entity
- Update entity
- Soft delete entity
- Query active entities (excludes deleted)
- Query all entities (includes deleted)
- Revision tracking

**Device Repository:**
- Create device
- Authenticate by verifier
- Update sync status
- Revoke/retire device
- One active device per worker

**Pairing Repository:**
- Create code
- Consume code
- Cancel code
- Expire old codes
- Attempt limit

**Certificate Repository:**
- Create certificate
- Bootstrap/confirm trust
- Create/claim/confirm renewal
- Generation tracking

### 10.2 Service Tests (Integration, With Repositories)

**RecordHandlerService:**
- Accept valid create operation
- Accept valid update operation
- Accept valid delete operation
- Reject duplicate conflict
- Accept identical retry (duplicate)
- Reject missing prerequisite
- Reject revision conflict
- Transaction commits per operation
- Transaction rollback doesn't affect previous operations

**EnrollmentService:**
- Generate pairing code
- Pair device successfully
- Reject expired code
- Reject consumed code
- Reject attempt limit exceeded
- One device per worker enforcement

**CertificateService:**
- Bootstrap trust
- Confirm bootstrap
- Create renewal grant
- Claim renewal
- Confirm renewal
- Reject expired grant

**SyncService:**
- Process batch with all accepted
- Process batch with partial acceptance
- Process batch with duplicate retries
- Update device sync status

**ReportingService:**
- Count encounters by month
- Filter by worker
- Filter by hotspot
- Exclude deleted encounters
- Calculate service totals
- Normalize test results
- Privacy: omit client_code/remark

**BackupService:**
- Create backup
- Verify backup integrity
- Restore drill to test directory
- WAL checkpoint before backup

### 10.3 Failure Scenarios

**Transaction Rollback:**
- Operation insert fails → projection not updated
- Projection update fails → operation not committed
- Batch update fails → operation not committed

**Restart Durability:**
- Simulate crash after commit → operation survives
- Simulate crash before commit → operation lost, retry accepted

**Concurrent Writers:**
- Two devices sync simultaneously → both succeed
- Same device two requests → second waits for first

**WAL Recovery:**
- Write operations, checkpoint, reopen → operations present
- Write operations, crash, reopen → operations present

---

## 11. Acceptance Criteria Mapping

| AC | Criterion | Verification |
|----|-----------|--------------|
| AC-1 | SQLite created with correct schema and WAL mode | Test: `test_storage_initialization` |
| AC-2 | Schema versioning enforced | Test: `test_reject_newer_schema` |
| AC-3 | Operation history append-only | Test: No UPDATE/DELETE allowed |
| AC-4 | Identical retry reuses result | Test: `test_duplicate_detection_identical` |
| AC-5 | Conflicting retry rejected | Test: `test_duplicate_detection_conflict` |
| AC-6 | Create/update/delete revisions preserved | Test: `test_revision_tracking` |
| AC-7 | Soft deletion works | Test: `test_soft_deletion` |
| AC-8 | Per-operation commit | Test: `test_partial_batch_acceptance` |
| AC-9 | Transaction durability after restart | Test: `test_restart_durability` |
| AC-10 | Concurrent writer handling | Test: `test_concurrent_syncs` |
| AC-11 | Reporting excludes deleted, doesn't count retries | Test: `test_reporting_counts` |
| AC-12 | No credentials in routine queries | Code review: reporting queries |
| AC-13 | 50+ unit tests passing | Test suite run |
| AC-14 | Integration tests passing | Test suite run |

---

## 12. References

**Contract Documents:**
- `docs/Outreach_LAN_API_Technical_Contract_v1.md` - Base API contract
- `docs/36_qr_pairing_v1.md` - QR pairing contract
- `docs/37_certificate_renewal_contract_v1.md` - Certificate renewal contract
- `docs/Outreach_Backup_Restore_Runbook.md` - Backup procedures
- `docs/Outreach_Minimal_Reporting_Data_Mapping.md` - Reporting normalization

**Roadmap:**
- `docs/REBUILD_WITH_LOVE/04_Migration_Roadmap.md` (lines 1636-1750) - WP-08A Part 1
- `docs/execution/PHASE_08.md` (lines 136-240) - WP-08A execution plan

**Existing Patterns:**
- `backend/app/core/storage.py` - Schema versioning pattern
- `backend/app/services/supervision/repository.py` - Repository pattern
- `backend/app/services/documents/storage.py` - Storage initialization pattern
- `backend/app/api/device.py` - Phase 1 device proof

**Fixtures:**
- `D:\LAN\docs\fixtures\outreach\v1\` - Shared synthetic test data

---

## 13. Next Steps

**After Design Review:**
1. Owner reviews and approves design
2. Create branch `phase-08/claude/wp-08a`
3. Implement storage initialization
4. Implement repositories (one at a time, with tests)
5. Implement services (one at a time, with tests)
6. Integration tests
7. Update PROGRESS.md at checkpoints
8. Open PR to `phase-08/integration`

**Implementation Order:**
1. Storage schema DDL and initialization
2. OperationRepository + tests
3. WorkerRepository + tests
4. HotspotRepository + tests
5. EncounterRepository + tests
6. DeviceRepository + tests
7. PairingRepository + tests
8. CertificateRepository + tests
9. BatchRepository + tests
10. BackupRepository + tests
11. AuditRepository + tests
12. RecordHandlerService + tests
13. Other services + tests
14. Integration tests
15. Documentation

---

**End of Design Document**
