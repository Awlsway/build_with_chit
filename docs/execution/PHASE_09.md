# Phase 9 Execution Plan: Complete Backup and Recovery

**Version:** 1.0  
**Date:** 10 January 2027  
**Status:** Draft - Awaiting Owner Approval  
**Phase:** 9 of 12  
**Prepared by:** Claude Code

---

## Executive Summary

**Goal:** Protect the entire dashboard data in verified encrypted archives and provide controlled recovery, building on Phases 1-8's operational modules and Phase 8's Outreach-only backup foundation. Establish complete backup/restore capability for real-data deployment readiness.

**Current State:** Phase 8 (Outreach Integration) complete and merged to master. All backend calculation services operational. All 7 supporting modules functional (Client Services, Documents, Supervision). Phase 8 delivered scoped Outreach-only backup patterns. Phase 9 extends to complete-dashboard coordination, encryption, scheduling and recovery.

**Scope:** 5 sequential work packages building complete backup/recovery capability:
- **Part 1: Contents, Protection & Security Infrastructure** (3-4 weeks)
- **Part 2: Consistent Multi-Store Capture** (4-5 weeks)
- **Part 3: Scheduling, Catalog & Retention** (2-3 weeks)
- **Part 4: Staged Restore & Recovery** (4-5 weeks)
- **Part 5: Integration Testing & UAT** (2-3 weeks)

**Timeline Estimate:** 15-20 weeks (sequential execution, single developer)

**Key Deliverables:**
- Complete-dashboard backup orchestration (MIS/LMIS, Accounts, Documents, Supervision, Client registry, Outreach)
- Encrypted archive format (SQLite container, AES-256-GCM, scrypt KDF)
- PowerShell bridge for Windows DPAPI password storage
- Cross-store write barrier coordination (HTTP middleware + repository-level)
- Daily 17:00 scheduling with retention buckets (14 daily + 8 weekly + 6 monthly)
- Staged restore with rollback capability
- Device/phone reconciliation after restore
- Native Windows/DPAPI verification

**Critical Constraints:**
- ✋ **ARCHIVE FORMAT COMPATIBILITY** - Must maintain format compatibility with existing system
- ✋ **WINDOWS-SPECIFIC DPAPI** - Password storage requires Windows, PowerShell bridge mandatory
- ✋ **CROSS-STORE COORDINATION** - Must pause ALL writes (accounts, documents, supervision, outreach, registry)
- ✋ **NATIVE EVIDENCE REQUIRED** - Real Windows/DPAPI testing required (not fixtures)
- ✋ **SECURITY** - Password never in process args, zeroed after use, recovery password kept OUTSIDE dashboard
- ✋ **ATOMICITY** - Only verified archives published, restore must be reversible

---

## Phase 9 Overview

### Goal Statement

Build complete-dashboard backup and recovery capability that protects all defined dashboard data together in verified encrypted archives and provides controlled staged recovery. Preserve accepted archive format, encryption contracts and device/security reconciliation while extending Phase 8's scoped Outreach patterns to full cross-store coordination.

This is NOT a new cloud upload feature, automatic restore UI, or complete computer recovery. It retains the existing backup format and manual off-computer procedures within the new Python/FastAPI backend.

### Dependencies (Prerequisites Met)

**Phase 1 - Feasibility:** ✅ COMPLETE
- Native Windows service operation
- ACE/ADO data access patterns
- Security baseline (bcrypt, sessions, HTTPS)

**Phase 2 - Shared Foundations:** ✅ COMPLETE
- Configuration (TOML + env, protected paths)
- Storage initialization with schema versioning
- Error handling (ErrorCode enum)
- Diagnostic logging with secret redaction
- Writer coordination interface (design exists, Phase 9 implements fully)

**Phase 3 - Identity and Access:** ✅ COMPLETE
- Authentication guards and session management
- Role-based permissions (admin/officer/assistant)
- Authorization framework for browser endpoints
- Accounts database with password hashes

**Phase 4 - Data Access:** ✅ COMPLETE
- MIS/LMIS source loading and snapshot management
- Access database reading patterns
- Immutable versioned snapshots

**Phase 5 - Calculations:** ✅ COMPLETE
- Clinical KPIs, Logistics, Cross-Checks, Targets services

**Phase 6 - Enhanced UI:** ✅ COMPLETE
- Report screens and navigation
- Configuration and state management

**Phase 7 - Supporting Modules:** ✅ COMPLETE
- Documents storage (filesystem + metadata.db)
- Supervision storage (snapshots, comments)
- Client registry (archived CSV)

**Phase 8 - Outreach Integration:** ✅ COMPLETE
- Outreach SQLite storage with WAL mode
- Scoped Outreach backup patterns
- SQLite checkpoint and verification techniques
- Device/trust/renewal state management

**Additional Prerequisites:**
- Access to existing backup system reference (D:\LAN\server\lan-backup\)
- Access to 02 (Existing baseline), 03 (Architecture), 08 (Cross-cutting behaviors)
- Access to Complete LAN Restore guide
- Native Windows environment for DPAPI testing

### Exclusions (Out of Scope for Phase 9)

The following are **explicitly excluded**:

**Features NOT Being Added:**
- ❌ No automatic cloud upload or synchronization
- ❌ No browser-based restore UI (CLI/guided tool only)
- ❌ No configuration/key import from archives (excluded by design)
- ❌ No automatic old-demo archive conversion
- ❌ No new archive encryption formats (preserve existing)
- ❌ No backup catalog browser screen (service-level only)
- ❌ No download-archive-from-browser feature

**Operational Boundaries:**
- ❌ Complete computer recovery (separate operational procedure)
- ❌ Protected-key recovery (separate operational procedure)
- ❌ TLS certificate/renewal-authority key recovery (excluded from data archive)
- ❌ Configuration file import (excluded from data archive)
- ❌ Installation and packaging (Phase 10)
- ❌ Training materials and deployment (Phase 11-12)

**Outstanding Operational Decisions:**
- ⚠️ Off-computer backup procedure (manual copy to Google Drive - needs agreement/testing)
- ⚠️ Recovery-password custody procedure (documented, not automated)
- ⚠️ Exact MIS/LMIS source-scope decision (all .accdb/.mdb in folder vs active pair only)

### Current System State

**What Exists (From Phases 2-8):**
- ✅ Complete authentication and authorization (browser sessions)
- ✅ MIS/LMIS data loading and calculation services
- ✅ 5 operational reports (Clinical, Logistics, Cross-Checks, SOH, Targets)
- ✅ 7 supporting modules (Client Services, Documents, Supervision)
- ✅ Outreach phone integration with separate storage
- ✅ Protected storage with schema versioning
- ✅ Configuration and error handling
- ✅ Diagnostic logging with secret redaction
- ✅ Phase 8 Outreach-only backup (scoped SQLite snapshot with verification)

**What's Missing (Phase 9 Scope):**
- ❌ Complete-dashboard backup orchestration
- ❌ Cross-store write barrier coordination
- ❌ Encrypted archive format (SQLite container with AES-256-GCM)
- ❌ PowerShell bridge for DPAPI password storage
- ❌ Daily scheduling and retention management
- ❌ Backup catalog and status API
- ❌ Staged restore with rollback capability
- ❌ Device/phone reconciliation after restore
- ❌ Backups dialog integration (frontend)
- ❌ Native Windows/DPAPI verification

---

## Work Package Breakdown

### WP-09A: Contents, Protection & Security Infrastructure

**Goal:** Define exactly which data a complete-dashboard archive protects, establish encrypted archive format with Windows DPAPI password storage, and validate backup contents/exclusions before implementing capture or restore.

**Duration:** 3-4 weeks

**Dependencies:**
- Phase 2 configuration, protected paths, storage conventions
- Phase 3 accounts database schema
- Phase 4 MIS/LMIS source configuration
- Phase 7 Documents, Supervision, Client registry storage contracts
- Phase 8 Outreach SQLite schema and backup metadata

**Technical Scope:**

1. **Data Group Specification:**
   - **MIS/LMIS Sources:**
     - Explicit configured Access sources from Phase 4
     - Original file identities and relative names
     - Stable read-only capture (not RAM cache)
     - Decision: all .accdb/.mdb in folder vs active pair only (resolve with owner)
   - **Accounts:**
     - Actual `.private/accounts.db` SQLite database
     - Users, password hashes, roles, permissions, assignments
     - Management audit data
     - NOT stale legacy users.json
   - **Documents:**
     - Stored files in `.private/documents/files/`
     - Catalog metadata in `.private/documents/metadata.db`
     - Staging/recovery content explicitly accounted
   - **Client Registry:**
     - Configured archived/inactive registry CSV
     - Selected recovery requirements
   - **Supervision:**
     - Saved review snapshots in `.private/supervision.db`
     - Comments, status, actor, version metadata
     - Retained recovery files
   - **Outreach:**
     - Consistent SQLite snapshot (`.private/outreach.db`)
     - Operation history, projections, devices, trust/renewal state
     - Associated artifact metadata

2. **Archive Format Contract (Must Match Existing System):**
   - SQLite container with 3 tables: `manifest`, `files`, `chunks`
   - Magic header: "KSCLAN01" (8 bytes at start)
   - Manifest structure:
     - format_version, application_version, schema_versions (JSON)
     - archive_id (UUID), dashboard_identity
     - capture_time (ISO 8601 UTC), timezone
     - group_presence (which data groups included), file_list (name, size, hash)
   - Files table: file_id, group_name, relative_path, original_size, sha256
   - Chunks table: chunk_id, file_id, sequence, encrypted_data, auth_tag, nonce
   - Chunk size: 1 MB per chunk
   - Compression: none (preserve exact bytes for verification)

3. **Encryption and Authentication:**
   - Algorithm: AES-256-GCM (Galois/Counter Mode - authenticated encryption)
   - Key derivation: scrypt with N=32768, r=8, p=1, salt (32 bytes random per archive)
   - Master key: 256 bits derived from user password + salt
   - Per-chunk nonce: 96 bits random (never reused)
   - Authentication tag: 128 bits per chunk (tamper detection)
   - Password requirements: minimum 12 characters (preserve existing baseline)
   - Compatibility: Must decrypt archives created by old Node.js system
   - Implementation: Python cryptography library (Fernet or low-level primitives)

4. **Protected Password Setup (Windows DPAPI Integration):**
   - **PowerShell Bridge:**
     - Python calls PowerShell scripts for DPAPI operations
     - `protect-password.ps1`: Takes plaintext password → returns DPAPI-protected blob
     - `unprotect-password.ps1`: Takes blob → returns plaintext password
     - Bridge validates PowerShell availability, script integrity
   - **Setup Flow:**
     - User enters password in browser (admin-only setup screen)
     - Backend receives over HTTPS POST, validates length
     - Backend calls PowerShell bridge to protect password
     - Protected blob stored in `.private/backup-credential.bin`
     - ACLs: service account read-only, administrator full control
     - Original password zeroed in memory immediately
   - **Credential Storage:**
     - File: `.private/backup-credential.bin`
     - Format: Binary DPAPI blob (Windows-specific)
     - Machine-bound: only decryptable on same machine with same service account
     - Recovery password: User-held separate password written down and kept OFF-COMPUTER
   - **Security Constraints:**
     - Password never in process arguments, environment variables, logs
     - Password never in HTTP responses or browser storage
     - Password zeroed after encryption/decryption operations
     - Setup can be run multiple times (replaces credential, doesn't decrypt old archives)
     - Lost credential = lost ability to create new backups (old archives safe with recovery password)

5. **Path Validation and Boundaries:**
   - Validated source paths from Phase 2 configuration
   - Protected backup destination (`.private/backups/` default)
   - Private workspace for staging/verification (`.private/backup-workspace/`)
   - Prevent source/output/scratch overlap
   - Prevent unsafe links or traversal
   - Reject paths outside approved directories
   - Service/administrator-only permissions on output directories

6. **Exclusions and Recovery Map:**
   - **Excluded from data archive:**
     - Raw configuration files (backend/app/config/, .env)
     - Browser session stores
     - CA/server private keys, TLS certificates
     - Renewal-authority private material
     - Pairing pepper (Outreach enrollment secret)
     - Ordinary application code
     - Old update recovery copies
     - Temporary files, logs, caches
   - **Included (sensitive data):**
     - Outreach enrollment verifiers/history
     - Account password hashes
     - Document metadata
     - All operational data
   - **Separate recovery procedures:**
     - Configuration/key recovery: documented operational procedure
     - Certificate replacement: infrastructure team handoff
     - Complete PC recovery: combines data restore + key/config recovery

7. **Verification Plan:**
   - Isolated stores for testing group coverage
   - Fresh/missing-store distinctions
   - Exclusion enforcement
   - Unsafe/overlapping path detection
   - Secret-free metadata verification
   - Protected setup/access/cancellation tests
   - Recovery-password portability (decrypt on different machine)
   - Native Windows DPAPI evidence (not mocked)

**Deliverables:**
- `backend/app/services/backup/archive_format.py` - Archive format constants and structures
- `backend/app/services/backup/crypto.py` - Encryption/decryption with AES-256-GCM and scrypt
- `backend/app/services/backup/dpapi_bridge.py` - PowerShell bridge for DPAPI operations
- `backend/app/services/backup/password_setup.py` - Protected setup service
- `backend/app/api/backup_setup.py` - Setup API endpoints
- `backend/scripts/protect-password.ps1` - PowerShell DPAPI protect script
- `backend/scripts/unprotect-password.ps1` - PowerShell DPAPI unprotect script
- SQL schema for backup catalog (`.private/backup-catalog.db`)
- Group/exclusion manifest documentation
- Recovery-responsibility map
- 50+ unit tests for crypto, DPAPI bridge, path validation

**Acceptance Criteria:**
- AC-1: All 6 data groups explicitly defined with source paths
- AC-2: MIS/LMIS source-scope decision documented (all vs active pair)
- AC-3: Archive format contract matches existing system (SQLite container, magic header)
- AC-4: Encryption/decryption works with AES-256-GCM and scrypt KDF
- AC-5: Can decrypt archives created by old Node.js system (compatibility verified)
- AC-6: PowerShell bridge successfully calls DPAPI protect/unprotect
- AC-7: Protected credential stored with correct ACLs
- AC-8: Password never appears in logs, process args, or HTTP responses
- AC-9: Password zeroed after use
- AC-10: Setup can be run multiple times without breaking old archives
- AC-11: Path validation prevents unsafe overlap and traversal
- AC-12: Exclusions enforced (config, keys, code not in archive)
- AC-13: 50+ unit tests passing
- AC-14: Native Windows DPAPI verification on target service account
- AC-15: Recovery-password portability verified (decrypt on different machine)

**Testing:**
- Unit tests: encryption/decryption, scrypt KDF, chunk handling
- PowerShell bridge tests: protect/unprotect roundtrip
- Path validation tests: overlap, traversal, invalid paths
- Exclusion tests: config files, keys, code not captured
- Format tests: SQLite container structure, magic header
- Compatibility tests: decrypt old archive with Python implementation
- Native tests: DPAPI on Windows service account
- Portability tests: recovery password on different machine

**Branch:** `phase-09/claude/wp-09a`

**Estimate:** 3-4 weeks

---

### WP-09B: Consistent Multi-Store Capture

**Goal:** Capture all Part 1 data groups into one authenticated encrypted archive with cross-store write barriers, verify contents, and publish safely. Extend Phase 8's scoped Outreach patterns to full dashboard coordination.

**Duration:** 4-5 weeks

**Dependencies:**
- WP-09A complete (archive format, encryption, password setup)
- Phase 2 coordination interface (implement real cross-store barriers)
- Phase 7 Documents, Supervision write operations
- Phase 8 Outreach sync/device/trust write operations
- All repository-level write operations identified

**Technical Scope:**

1. **Capture Orchestration:**
   - Fresh private job workspace with validated permissions
   - Per-job identity (UUID), capacity/size limits
   - Cancellation points and failure cleanup
   - Explicit source set from Part 1 group definitions
   - Required vs optional groups (fresh system legitimately missing some stores)
   - Never scan arbitrary directories or use default development paths

2. **Cross-Store Write Barrier (HTTP Middleware):**
   - FastAPI middleware: `BackupWriteBarrierMiddleware`
   - Pauses admission of new non-GET requests during backup
   - Returns 503 Service Unavailable with Retry-After header
   - Drains in-flight requests (30-second timeout)
   - Covers endpoints:
     - POST /api/accounts/... (user administration)
     - POST /api/documents/... (upload, delete)
     - POST /api/supervision/... (create, save, issue)
     - POST /api/registry/... (replacement)
     - POST /api/v1/sync/batches (Outreach sync)
     - POST /api/outreach/... (device, trust, renewal writes)
   - Read-only reporting continues (GET requests allowed)
   - Health checks continue (GET /health, GET /api/status)

3. **Repository-Level Coordination:**
   - Coordination interface from Phase 2: `acquire_write_lease()`, `release_write_lease()`
   - Each writable repository implements coordination:
     - `AccountsRepository` - blocks user CRUD operations
     - `DocumentsRepository` - blocks upload, delete
     - `SupervisionRepository` - blocks create, save, issue
     - `RegistryRepository` - blocks CSV replacement
     - `OutreachSyncRepository` - blocks batch processing
     - `OutreachDeviceRepository` - blocks enrollment, revocation
     - `OutreachTrustRepository` - blocks renewal operations
   - Drain in-flight operations before snapshot
   - Lock ordering to prevent deadlocks
   - Timeout handling (30 seconds max drain time)

4. **Multipart Upload Handling:**
   - Recheck multipart uploads after parsing
   - Upload crossing backup boundary rejected (503 with Retry-After)
   - Prevents partial file writes during capture

5. **SQLite WAL Checkpoint:**
   - Checkpoint all SQLite databases before capture:
     - `.private/accounts.db`
     - `.private/documents/metadata.db`
     - `.private/supervision.db`
     - `.private/outreach.db`
   - Use `PRAGMA wal_checkpoint(TRUNCATE)` to flush WAL
   - Capture main file + WAL + SHM if present
   - Verify no pending transactions

6. **Stable Source Capture:**
   - **MIS/LMIS Access Files:**
     - Record presence, file sets, identities, hashes
     - Copy .accdb/.mdb files from configured source folders
     - Treat files as coherent group (not independent copies)
     - Reject selected required-source loss or instability
     - Application barriers don't control external Access exports
     - Define operator source-stability requirements
     - Detect changes without claiming to freeze external writers
     - Never write into source Access databases
   - **SQLite Databases:**
     - WAL-aware snapshot after checkpoint
     - Capture main + WAL + SHM together
     - Verify integrity with `PRAGMA integrity_check`
   - **Filesystem Stores:**
     - Documents files: recursive copy from `.private/documents/files/`
     - Client registry CSV: copy from configured path
     - Preserve timestamps and permissions

7. **Encryption and Chunking:**
   - Read each source file in 1 MB chunks
   - Encrypt each chunk with AES-256-GCM (unique nonce per chunk)
   - Generate authentication tag per chunk
   - Write encrypted chunks to SQLite container
   - Record file metadata in `files` table
   - Track progress for cancellation/resume

8. **Verification (Isolated Reconstruction):**
   - Reopen/decrypt archive in protected work storage
   - Reconstruct all captured files
   - Compare group presence, names, lengths, hashes
   - Verify SQLite identity, schema, integrity with `PRAGMA integrity_check`
   - Verify entity counts match recorded values
   - Reject corruption or missing authentication
   - Recheck source stability over capture boundary

9. **Publication and Cleanup:**
   - Safe ordering: verification → stability check → workspace cleanup → lease release → publication
   - No-overwrite final archive move to `.private/backups/`
   - Atomic rename for publication
   - Preserve earlier verified backups
   - Release barriers on every failure path
   - Cleanup failure preserves encrypted partial under controlled access
   - Hand verified job metadata to WP-09C for catalog recording
   - Publish success only after all checks pass

10. **Failure and Interruption Policy:**
    - Private workspace, encryption, source, snapshot errors detected
    - Destination space exhaustion handled
    - Interrupted jobs preserve encrypted partials for review
    - Failed capture cannot trigger pruning
    - Cannot overwrite previous accepted archive
    - Barriers always released (even on failure)
    - Rejected phone writes remain retryable (preserve pending-data safety)

**Deliverables:**
- `backend/app/middleware/backup_barrier.py` - FastAPI middleware for write blocking
- `backend/app/services/backup/coordinator.py` - Cross-store coordination orchestrator
- `backend/app/services/backup/capture.py` - Multi-group capture service
- `backend/app/services/backup/chunking.py` - File chunking and encryption
- `backend/app/services/backup/verification.py` - Archive verification service
- `backend/app/repositories/coordination_mixin.py` - Coordination interface implementation
- Updated all writable repositories with coordination
- 70+ unit tests for coordination, capture, encryption, verification
- 30+ integration tests for barrier, drain, snapshot consistency
- Documentation on coordination protocol and lock ordering

**Acceptance Criteria:**
- AC-1: HTTP middleware blocks non-GET requests during backup
- AC-2: 503 responses include Retry-After header
- AC-3: In-flight requests drain within 30 seconds
- AC-4: All 7 writable repositories implement coordination
- AC-5: SQLite WAL checkpoint successful on all databases
- AC-6: MIS/LMIS files captured from configured sources
- AC-7: All 6 data groups captured into encrypted archive
- AC-8: Archive follows SQLite container format with magic header
- AC-9: Encryption uses AES-256-GCM with unique nonces
- AC-10: Chunking uses 1 MB chunks
- AC-11: Verification reconstructs and validates all files
- AC-12: SQLite integrity check passes on reconstructed databases
- AC-13: Entity counts match recorded values
- AC-14: Source stability verified over capture boundary
- AC-15: Publication atomic (no-overwrite move)
- AC-16: Earlier backups preserved
- AC-17: Barriers released on all failure paths
- AC-18: Failed capture doesn't trigger pruning
- AC-19: Rejected phone writes remain retryable
- AC-20: 70+ unit tests passing
- AC-21: 30+ integration tests passing
- AC-22: Concurrent sync during backup handled correctly
- AC-23: Multipart upload crossing boundary rejected

**Testing:**
- Unit tests: coordination interface, capture logic, chunking, encryption
- Barrier tests: HTTP middleware, drain timeout, 503 responses
- Coordination tests: repository-level barriers, lock ordering
- WAL tests: checkpoint, capture with active writes
- Stability tests: source changes during capture
- Verification tests: reconstruction, integrity checks, hash validation
- Failure tests: workspace errors, encryption failures, source loss
- Cleanup tests: workspace removal, barrier release
- Integration tests: complete capture cycle with concurrent activity
- Native tests: actual Windows service, real database files

**Branch:** `phase-09/claude/wp-09b`

**Estimate:** 4-5 weeks

---

### WP-09C: Scheduling, Catalog & Retention

**Goal:** Make Part 2's verified archive producer usable through automatic daily scheduling and Backups dialog, while tracking completed jobs and safely retaining recovery points.

**Duration:** 2-3 weeks

**Dependencies:**
- WP-09A complete (password setup, archive format)
- WP-09B complete (verified capture/publication)
- Phase 3 authorization (admin/officer/assistant access)
- Phase 6 frontend shell and navigation

**Technical Scope:**

1. **Backup Catalog (SQLite Database):**
   - File: `.private/backup-catalog.db`
   - Schema versioning and migration framework
   - Tables:
     - `backups` - backup_id PK, created_utc, reason, archive_path, archive_size, checksum_sha256, verified, verification_result, retained_until
     - `backup_groups` - backup_id FK, group_name, file_count, total_size, entity_counts_json
     - `backup_events` - event_id PK, backup_id FK, event_utc, event_type (started, capturing, verifying, published, failed), message
   - Atomic catalog update after verified publication
   - Validation on startup (reject damaged catalog)
   - Restart state recovery

2. **Job State Management:**
   - One active backup job maximum (enforced)
   - Job states: idle, scheduled_pending, manual_pending, running, verifying, publishing, completed, failed
   - Persist job state across restart
   - Atomic state transitions with catalog updates
   - Recovery from interrupted jobs

3. **Daily Scheduling (17:00 Local Time):**
   - Scheduler service runs in background thread
   - Daily trigger at 17:00 in dashboard PC's local timezone
   - One latest catch-up after downtime (not every missed day)
   - Initial enabled-start catch-up (first backup on new installation)
   - Timezone/DST handling with explicit timezone configuration
   - Clock rollback/forward detection
   - Day boundary calculation in local time
   - Scheduler coordinates with installer first-backup verification
   - Running job prevents new scheduled job (queued for next day)

4. **Manual Trigger:**
   - POST /api/lan-backups endpoint (admin/officer only)
   - Asynchronous acceptance (202 Accepted response)
   - Already-running conflict (409 Conflict response)
   - Returns job_id for status polling
   - Manual trigger independent of scheduled retry delay
   - Five-minute automatic retry backoff on failure

5. **Status and Results:**
   - GET /api/lan-backups/status endpoint (admin/officer/assistant access)
   - Response envelope:
     ```json
     {
       "success": true,
       "backup": {
         "latest_backup": { "backup_id", "created_utc", "archive_size", "verified", "groups" },
         "latest_attempt": { "backup_id", "status", "created_utc", "error_message" },
         "next_scheduled": "ISO timestamp or null",
         "setup_required": false,
         "storage_available": true
       }
     }
     ```
   - Distinguish: latest attempt vs latest verified backup vs running vs setup-required
   - Missing/corrupt latest artifact marked as damaged (attempt replacement)
   - Catalog/read/context failures have explicit recoverable behavior
   - No silent catalog reset or broad directory cleanup

6. **Retention Policy:**
   - Buckets:
     - 14 most recent daily backups
     - 8 weekly backups (one per week, retain newest each week)
     - 6 monthly backups (one per month, retain newest each month)
   - Recent daily buckets also retain manual snapshots (not fixed 28-file limit)
   - Clock rollback: preserve newly captured archive despite date anomaly
   - Pruning only after verified publication and durable catalog completion
   - Validate exact catalog-owned targets before removal
   - Never delete unknown files, source data, Outreach-only bundles, keys, unrelated backups
   - Pruning failure recorded as review warning (doesn't turn successful capture into failure)
   - No silent application to Outreach-only artifacts or Phase 8's retention

7. **Frontend Integration:**
   - Connect existing Backups dialog in account menu
   - Display: latest backup date/size/status, schedule (daily 17:00), error message
   - "Back Up Now" button (admin/officer only)
   - Asynchronous handling: show "Creating backup..." during 202 response
   - Polling for job completion
   - Setup-required state: show "Setup Required" message with link
   - Running state: show progress, disable "Back Up Now" button
   - Failed state: show error message with retry option
   - Responsive design, session expiry handling

8. **Browser API Contracts:**
   - GET /api/lan-backups/status (admin/officer/assistant)
     - Returns latest backup metadata, schedule, status
     - No-store handling (setup not configured)
     - Explicit setup-required, running, failed, verified states
   - POST /api/lan-backups (admin/officer only)
     - Manual backup trigger
     - 202 Accepted (asynchronous)
     - 409 Conflict (already running)
     - 503 Service Unavailable (setup required)
     - Returns job_id for polling

9. **Operator Handoff:**
   - Document manual off-computer encrypted archive copying
   - Verification of copied bytes (checksum comparison)
   - Separate recovery-password custody instructions
   - No automatic cloud upload selected
   - Weekly manual copy to restricted Google Drive (outstanding decision)

**Deliverables:**
- `backend/app/services/backup/catalog.py` - Catalog management service
- `backend/app/services/backup/scheduler.py` - Daily scheduling service
- `backend/app/services/backup/retention.py` - Retention policy enforcement
- `backend/app/api/backup_api.py` - Status and manual trigger endpoints
- `frontend/src/components/backup/BackupsDialog.tsx` - Backups dialog UI
- Catalog SQLite schema and versioning
- Scheduler background thread integration
- 40+ unit tests for catalog, scheduling, retention
- 20+ integration tests for schedule/manual/retry/catalog

**Acceptance Criteria:**
- AC-1: Catalog database created with correct schema
- AC-2: Atomic catalog update after verified publication
- AC-3: One active job enforced
- AC-4: Daily 17:00 trigger works in local timezone
- AC-5: Initial catch-up backup on first installation
- AC-6: Latest catch-up after downtime (not every missed day)
- AC-7: Clock rollback/forward handled
- AC-8: Manual trigger returns 202 (async)
- AC-9: Already-running returns 409
- AC-10: Status endpoint returns correct state
- AC-11: Latest attempt vs latest verified distinguished
- AC-12: Retention buckets correct (14+8+6)
- AC-13: Manual snapshots retained in recent daily buckets
- AC-14: Pruning only after verified publication
- AC-15: Exact catalog-owned deletion targets validated
- AC-16: Unknown files never deleted
- AC-17: Pruning failure doesn't turn success into failure
- AC-18: Backups dialog displays correct status
- AC-19: "Back Up Now" button works (admin/officer)
- AC-20: Asynchronous polling works
- AC-21: Setup-required state displayed
- AC-22: 40+ unit tests passing
- AC-23: 20+ integration tests passing
- AC-24: Native timezone/schedule verification

**Testing:**
- Unit tests: catalog CRUD, retention logic, bucket selection
- Scheduling tests: daily trigger, catch-up, clock changes
- Retry tests: five-minute backoff, manual independent
- Overlap tests: running job prevents new job
- State tests: setup-required, running, failed, verified
- Retention tests: multiple manual snapshots, clock rollback
- Pruning tests: exact targets, unknown files preserved
- API tests: status, manual trigger, 202/409 responses
- Frontend tests: dialog display, button states, polling
- Native tests: actual timezone, scheduler in service

**Branch:** `phase-09/claude/wp-09c`

**Estimate:** 2-3 weeks

---

### WP-09D: Staged Restore & Recovery

**Goal:** Restore dashboard data to a selected archive's point in time through controlled administrator maintenance, preserving prior stores and rollback evidence. Establish device/phone reconciliation policy.

**Duration:** 4-5 weeks

**Dependencies:**
- WP-09A complete (archive format, decryption)
- WP-09B complete (verification patterns)
- WP-09C complete (catalog)
- Phase 8 device/trust/renewal state management
- Existing restore guide and operational procedures

**Technical Scope:**

1. **Guided CLI/Tool (Windows Administrator):**
   - Separate from browser backup status/manual creation
   - Command-line interface: `lan-restore.exe` or Python script
   - Operations:
     - `check` - Validate archive (default, read-only)
     - `stage` - Extract to staging directory
     - `review` - Show proposed changes
     - `restore` - Execute controlled switch
     - `rollback` - Restore from journal
   - Requires Windows administrator privileges
   - Never stops services or switches live settings in `check` mode

2. **Check and Compatibility (Read-Only Validation):**
   - Validate archive authentication/password
   - Verify SQLite container structure
   - Check magic header "KSCLAN01"
   - Validate format/application/schema compatibility
   - Explicit compatibility matrix (not equal package strings)
   - Check account/admin viability (at least one admin user)
   - Validate review identities, document references
   - Verify SQLite integrity on all databases
   - Check required groups present
   - Define compatibility boundaries (what versions can restore what)
   - Use protected verification scratch (doesn't touch live state)
   - Return report: compatible/incompatible, issues, warnings

3. **Protected Staging (Separate Directory):**
   - Reconstruct to new separate protected data destination
   - Staging path: `.private/restore-staging/<archive-id>/`
   - Decrypt all files
   - Verify bytes/group metadata
   - Leave original stores untouched
   - Reject unsafe paths, overlap, insufficient space
   - Reject corrupt references, missing required data
   - Restored Access copies remain service-read-only
   - Record archive point-in-time
   - Show what later changes cannot be recovered

4. **Review and Journal:**
   - Show verified archive/destination identities
   - Display: archive date, groups, proposed path changes
   - Require explicit operator confirmation before switch
   - Bind confirmation to checked archive/configuration identities
   - Recheck on change
   - Persist protected recovery journal:
     - Original configuration
     - Original data paths
     - Original service state
     - Staged data paths
     - Rollback instructions
   - Journal location: `.private/restore-journal.json`
   - LAN admin role doesn't grant Windows administrator or waive confirmation

5. **Controlled Switch:**
   - Drain/quiesce affected activity
   - Stop only verified service (require listeners free)
   - Don't kill unknown processes
   - Validate destination security identity
   - Reconcile staged phone state (see #6)
   - Atomically switch data-path settings in configuration
   - Preserve unrelated configuration
   - Preserve original data (archived to `.private/restore-rollback/`)
   - Rebind local backup setup to new source paths (don't replace password)
   - If setup absent, report setup required
   - Preserve catalog history
   - Mark fresh post-restore backup due

6. **Phone/Device Reconciliation After Restore:**
   - Policy: Retire restored active enrollments
   - Cancel unused pairing codes
   - Cancel outstanding renewal grants
   - Preserve archived records/history
   - Bind staged state to destination's validated identity
   - Never import/activate keys from data archive
   - Old credentials must not resume against rolled-back state
   - Fresh enrollment follows unchanged contract
   - Administrator reconciliation of pending records
   - Never reset, clear, or uninstall phone
   - Records cleared from phone after archive date cannot be invented

7. **Readiness and Acceptance:**
   - Start service
   - Verify trusted, pinned, CA-validated browser/phone HTTPS
   - No insecure fallback
   - Users sign in again (new session)
   - Verify restored accounts/roles
   - Verify documents, registry, reviews
   - Verify source loading (Phase 4 automatic/manual options retained)
   - Verify Phase 6 configured reporting year against restored source coverage
   - Verify Phase 5 matching target resources (EDB dropped)
   - Resolve year/source/target mismatches explicitly
   - Don't silently change year or substitute resources
   - Unavailable resources clearly identified
   - Check old-device refusal
   - Verify approved fresh enrollment/retry behavior
   - Create new complete backup under WP-09C
   - Service-running signal alone insufficient

8. **Failure and Interrupted Recovery:**
   - Stage-specific rollback to original configuration
   - Keep original data and failed staged data separate
   - Restart/verify original service only as appropriate to prior state
   - Preserve recovery-required state if stopping/rollback cannot finish
   - Don't claim guaranteed stopped service when stopping failed
   - Explicit Recover operation bound to journal/lock
   - Preserve ambiguous external edits for review
   - Preserve interrupted private scratch
   - Never guess settings or blindly continue

9. **Rollback Implementation:**
   - Read journal: original configuration, data paths, service state
   - Stop service (if started)
   - Restore original configuration atomically
   - Restore original data paths
   - Remove staged data
   - Restart service in original state
   - Verify rollback success
   - Preserve rollback journal as evidence

10. **Verification:**
    - Isolated: correct/wrong-password, corrupt/incompatible archives
    - Missing/admin-less accounts
    - Invalid references
    - Unsafe destinations
    - Source/configuration changes after confirmation
    - Low-space cases
    - Stop/switch/setup-rebind/start/readiness failures
    - Interrupted jobs at each durable boundary
    - Original stores unchanged
    - Rollback restores exact prior configuration
    - Post-restore capture/catalog behavior
    - Year/source/target mismatch handling
    - Destination-year mismatch resolution
    - Native: Windows admin, service token, ACL, TLS, reboot evidence
    - Phone recovery: device retirement, fresh enrollment

**Deliverables:**
- `backend/scripts/lan-restore.py` - CLI restore tool
- `backend/app/services/backup/restore_check.py` - Archive validation
- `backend/app/services/backup/restore_stage.py` - Staging service
- `backend/app/services/backup/restore_switch.py` - Controlled switch service
- `backend/app/services/backup/restore_rollback.py` - Rollback service
- `backend/app/services/backup/device_reconciliation.py` - Phone reconciliation
- Recovery journal schema and persistence
- Restore documentation and operator guide
- 60+ unit tests for restore operations
- 30+ integration tests for restore cycle
- Native verification procedure

**Acceptance Criteria:**
- AC-1: CLI tool check mode validates archive read-only
- AC-2: Password validation works
- AC-3: Magic header "KSCLAN01" verified
- AC-4: Compatibility matrix enforced
- AC-5: At least one admin user required
- AC-6: SQLite integrity checks pass
- AC-7: Staging extracts to separate directory
- AC-8: Original stores untouched during staging
- AC-9: Review shows proposed changes
- AC-10: Explicit confirmation required
- AC-11: Recovery journal persisted
- AC-12: Service stop/start controlled
- AC-13: Listeners must be free (no kill unknown processes)
- AC-14: Configuration switched atomically
- AC-15: Original data archived for rollback
- AC-16: Backup setup rebound to new paths
- AC-17: Devices retired after restore
- AC-18: Pairing codes cancelled
- AC-19: Renewal grants cancelled
- AC-20: Fresh enrollment works post-restore
- AC-21: Restored accounts/roles verified
- AC-22: Documents/registry/reviews verified
- AC-23: Source loading verified
- AC-24: Reporting year/source/target verified together
- AC-25: Mismatches resolved explicitly
- AC-26: New backup created post-restore
- AC-27: Rollback restores original configuration
- AC-28: Rollback preserves failed staging
- AC-29: 60+ unit tests passing
- AC-30: 30+ integration tests passing
- AC-31: Native Windows evidence collected

**Testing:**
- Check tests: valid/invalid archives, password, compatibility
- Staging tests: extraction, verification, unsafe paths
- Review tests: proposed changes, confirmation
- Switch tests: service stop/start, configuration switch
- Reconciliation tests: device retirement, enrollment
- Readiness tests: HTTPS, accounts, data verification
- Failure tests: stop failure, switch failure, low space
- Rollback tests: journal, restore original, verification
- Native tests: Windows admin, service, ACL, TLS

**Branch:** `phase-09/claude/wp-09d`

**Estimate:** 4-5 weeks

---

### WP-09E: Integration Testing & UAT

**Goal:** Accept contents/protection, verified capture, scheduling/status/retention and staged restore as one complete-dashboard capability after implementation. Establish native verification evidence.

**Duration:** 2-3 weeks

**Dependencies:**
- WP-09A complete (protection, encryption, password setup)
- WP-09B complete (consistent capture)
- WP-09C complete (scheduling, catalog, retention)
- WP-09D complete (staged restore, rollback)
- Native Windows environment for testing

**Technical Scope:**

1. **End-to-End Integration Tests:**
   - Complete backup cycle: setup → schedule → capture → verify → publish → catalog
   - Manual backup trigger → capture → verify → catalog
   - Retention: create 20 backups → verify correct bucket retention
   - Restore cycle: backup → restore → verify data → rollback
   - Cross-store barrier: backup during concurrent writes
   - Device reconciliation: backup → restore → verify devices retired
   - Year/source/target verification after restore

2. **Native Windows Verification:**
   - DPAPI operations on actual Windows service account
   - Service stop/start during restore
   - ACL verification on backup directories
   - TLS/HTTPS verification after restore
   - PowerShell bridge on actual Windows environment
   - Scheduler running in Windows service
   - Timezone handling with actual Windows regional settings

3. **Performance Testing:**
   - Large dataset backup (4 GB total across all groups)
   - Encryption/decryption performance
   - Verification time
   - Restore time
   - Target: backup complete within 10 minutes for typical dataset (500 MB)

4. **Failure Testing:**
   - Source instability during capture
   - Insufficient space during backup
   - Corrupt archive during restore
   - Service stop failure during restore
   - Interrupted backup (power loss simulation)
   - Interrupted restore (rollback required)
   - Catalog corruption recovery

5. **Security Testing:**
   - Password never in logs
   - Password never in process arguments
   - Password zeroed after use
   - DPAPI blob only decryptable on same machine
   - Recovery password works on different machine
   - Archive cannot be decrypted without password

6. **UAT Procedures:**
   - Setup: Configure backup password
   - Manual backup: Trigger and verify completion
   - Scheduled backup: Verify daily 17:00 trigger
   - Status: Check Backups dialog displays correct info
   - Retention: Verify old backups pruned correctly
   - Restore check: Validate archive read-only
   - Restore drill: Stage → review → restore → verify → rollback
   - Device reconciliation: Verify devices retired post-restore
   - New backup post-restore: Verify works correctly

7. **Evidence Collection:**
   - Build identities (commit SHA, package versions)
   - Input identities (source file hashes, database schemas)
   - Expected vs actual outputs (archive structure, file counts)
   - Performance measurements (backup time, restore time)
   - Native evidence (Windows service account, DPAPI, ACLs)
   - Failure outcomes (error messages, recovery steps)
   - Screen captures (Backups dialog, restore tool output)

8. **Documentation:**
   - User guide: backup setup, manual trigger, monitoring
   - Administrator guide: restore procedures, rollback
   - Operator guide: off-computer copying, recovery password custody
   - Troubleshooting guide: common issues and solutions

**Deliverables:**
- Comprehensive integration test suite (50+ tests)
- Native verification scripts and evidence
- Performance test results and benchmarks
- UAT test cases and execution checklists
- User, administrator, and operator documentation
- Troubleshooting guide
- Evidence package (logs, screenshots, metrics)

**Acceptance Criteria:**
- AC-1: All integration tests passing
- AC-2: Native DPAPI verification complete
- AC-3: Service stop/start verified
- AC-4: ACL verification complete
- AC-5: TLS/HTTPS works after restore
- AC-6: Scheduler verified in Windows service
- AC-7: Performance targets met (< 10 min for 500 MB)
- AC-8: Large dataset backup succeeds (4 GB)
- AC-9: All failure tests handled correctly
- AC-10: Password never in logs/args/responses
- AC-11: Recovery password portability verified
- AC-12: UAT procedures executed successfully
- AC-13: Retention verified with 20+ backups
- AC-14: Restore drill complete (stage → restore → rollback)
- AC-15: Device reconciliation verified
- AC-16: New backup post-restore works
- AC-17: Documentation complete
- AC-18: Evidence package collected
- AC-19: No P0/P1 blocking bugs
- AC-20: Owner UAT acceptance

**Testing:**
- Integration tests: complete workflows, cross-module
- Native tests: Windows service, DPAPI, ACL, TLS
- Performance tests: large datasets, timing
- Failure tests: interruption, corruption, errors
- Security tests: password handling, encryption
- UAT tests: owner-executed procedures

**Branch:** `phase-09/claude/wp-09e`

**Estimate:** 2-3 weeks

---

## Phase 9 Overall Completion Conditions

**Phase 9 is complete when:**

1. **Scope and Protection Explicit:**
   - Part 1's reviewed source/group/exclusion manifest complete
   - MIS/LMIS source-scope decision documented (all vs active pair)
   - Required vs legitimately absent stores distinguished
   - Actual login/account path, file/metadata groups, Outreach state accounted
   - Protected setup, encryption/authentication verified
   - Recovery-secret custody procedure documented

2. **Consistent Capture Demonstrated:**
   - Part 2's real cross-store barriers drain all affected writers
   - HTTP middleware blocks non-GET requests during backup
   - Repository-level coordination prevents late writes
   - Multipart uploads crossing boundary rejected
   - SQLite WAL checkpointed on all databases
   - Selected sources captured (read-only/stable)
   - Authenticated reconstruction matches recorded contents
   - Safe publication (no prior-archive overwrite)
   - No false success on failure
   - Barriers released on all paths

3. **Jobs and Retention Operate Honestly:**
   - Part 3's daily/catch-up/manual actions functional
   - Retry/overlap rules enforced
   - Durable catalog with atomic updates
   - Responsive status controls (Backups dialog)
   - States clear: setup-required, running, failed, verified
   - Asynchronous acceptance (202) not confused with completion
   - Retention buckets correct (14+8+6)
   - Exact catalog-owned deletion boundaries validated
   - No deletion of unrelated data
   - Complete-backup policy not applied to Outreach-only artifacts

4. **Full Recovery Loop Works:**
   - Create verified archive
   - Check/decrypt archive (read-only validation)
   - Stage to separate destination
   - Perform authorized controlled switch
   - Verify restored accounts/data/documents/registry/reviews/Outreach
   - Verify configured reporting year, restored sources, matching target resources
   - Resolve year/source/target mismatches explicitly
   - Exercise unchanged-source preservation
   - Rollback/interrupted recovery functional
   - Fresh post-restore complete backup works
   - Correct catalog/setup behavior post-restore

5. **Phone and Security State Reconciled:**
   - Complete restore follows Part 4 retirement/cancellation rules
   - Devices retired, pairing codes cancelled, grants cancelled
   - Fresh enrollment works post-restore
   - Pending records protected
   - Old credentials refused against rolled-back state
   - Destination trust/certificates/authority validated independently
   - Scoped Outreach recovery, complete data restore, protected-key recovery kept distinct

6. **Access and Workflows Sound:**
   - Browser status/manual actions functional (admin/officer/assistant)
   - Administrator maintenance boundaries clear (Windows admin required)
   - Safe phone busy responses (503 with Retry-After)
   - Expiry/denial handling at endpoints
   - Multiple-role behavior verified
   - Earlier-module write/read/source-loading workflows unaffected
   - No regression in KPI meaning

7. **Evidence Supports Claims:**
   - Source/build identities recorded
   - Archive versions, inputs, hashes documented
   - Expected/actual contents compared
   - Failure outcomes documented
   - Fixtures separated from actual Windows service/ACL/DPAPI/TLS/reboot evidence
   - Real-phone evidence for device reconciliation
   - BEH-09/12 and other observations carried as references (not substitute)
   - Unknown/deferred results labelled (not reported as passes)

**Completion Decision:** Accept Phase 9 only when all 5 parts and integrated conditions are met or have explicit approved dispositions.

---

## API Contracts

### Browser APIs (`/api/lan-backups/...`)

**Setup:**
- POST /api/lan-backups/setup (admin only) - Configure backup password
- GET /api/lan-backups/setup/status (admin only) - Check if setup complete
- DELETE /api/lan-backups/setup (admin only) - Remove setup (doesn't decrypt old archives)

**Status and Manual Control:**
- GET /api/lan-backups/status (admin/officer/assistant) - Latest backup, schedule, status
- POST /api/lan-backups (admin/officer only) - Manual backup trigger (202 async)

**Response Envelopes:**
```json
{
  "success": true,
  "backup": {
    "latest_backup": {
      "backup_id": "uuid",
      "created_utc": "ISO timestamp",
      "archive_size": 123456,
      "verified": true,
      "groups": ["mis_lmis", "accounts", "documents", "supervision", "registry", "outreach"]
    },
    "latest_attempt": {
      "backup_id": "uuid",
      "status": "completed",
      "created_utc": "ISO timestamp",
      "error_message": null
    },
    "next_scheduled": "ISO timestamp or null",
    "setup_required": false,
    "storage_available": true
  }
}
```

### CLI Tool Operations

**Restore Tool** (`lan-restore.py` or `lan-restore.exe`):
- `lan-restore check <archive-path>` - Validate archive (read-only)
- `lan-restore stage <archive-path>` - Extract to staging directory
- `lan-restore review` - Show proposed changes from staged restore
- `lan-restore restore` - Execute controlled switch (requires confirmation)
- `lan-restore rollback` - Restore from journal to original state

**Setup Tool** (`lan-backup-setup.py` or via browser):
- Interactive password entry
- DPAPI protection
- Credential storage with ACLs

---

## Testing Strategy

### Test Levels

**Unit Tests (Per Service):**
- Archive format: SQLite container, magic header, manifest
- Crypto: AES-256-GCM encryption/decryption, scrypt KDF, nonce generation
- DPAPI bridge: PowerShell protect/unprotect roundtrip
- Path validation: overlap detection, traversal prevention
- Coordination: barrier acquisition/release, timeout handling
- Capture: file chunking, encryption, metadata recording
- Verification: reconstruction, hash validation, integrity checks
- Catalog: CRUD operations, atomic updates, restart recovery
- Scheduling: daily trigger, catch-up logic, timezone handling
- Retention: bucket selection, pruning logic
- Restore: check, stage, switch, rollback operations

**Integration Tests (Service Combinations):**
- Password setup → backup creation → verification
- Scheduler → capture → catalog → retention
- Barrier coordination → concurrent writes → backup consistency
- Backup → restore → verification → rollback
- Device reconciliation → fresh enrollment after restore
- Year/source/target verification after restore

**Native Tests (Windows Environment):**
- DPAPI on actual Windows service account
- PowerShell bridge execution
- Service stop/start during restore
- ACL verification on backup directories
- TLS/HTTPS after restore
- Scheduler in Windows service context
- Timezone with actual Windows regional settings

**UAT Tests (Owner-Executed):**
- Complete journeys: setup → backup → restore
- Lifecycle: schedule → manual → retention → pruning
- Recovery: check → stage → review → restore → rollback
- Device reconciliation post-restore
- Authorization: admin/officer/assistant access verification

### Test Data

**Existing Test Data:**
- Phase 1-8 operational data (MIS/LMIS, accounts, documents, supervision, outreach)
- Synthetic protected test data for isolated testing

**New Test Data Needed:**
- Multiple backup archives for retention testing (20+ archives)
- Large dataset for performance testing (4 GB)
- Corrupt archives for failure testing
- Archives with different schema versions for compatibility testing
- Archives created by old Node.js system for format compatibility

**Test Isolation:**
- Use separate backup destinations for tests (`.private/test-backups/`)
- Use isolated catalogs (`.private/test-catalog.db`)
- Never touch installed demo or production data
- Clean up test artifacts after execution

---

## Timeline and Milestones

### Estimated Duration: 15-20 weeks

**Weeks 1-4:** WP-09A (Contents, Protection & Security Infrastructure)
- Week 1: Archive format, encryption/decryption basics
- Week 2: PowerShell bridge for DPAPI, password setup
- Week 3: Path validation, exclusion logic, group definitions
- Week 4: Testing, native DPAPI verification, review

**Weeks 5-9:** WP-09B (Consistent Multi-Store Capture)
- Week 5: HTTP middleware write barrier, coordination interface
- Week 6: Repository-level coordination implementation
- Week 7: Multi-group capture, chunking, encryption
- Week 8: Verification service, publication logic
- Week 9: Testing, failure handling, review

**Weeks 10-12:** WP-09C (Scheduling, Catalog & Retention)
- Week 10: Catalog database, scheduler service
- Week 11: Retention policy, frontend integration
- Week 12: Testing, native scheduler verification, review

**Weeks 13-17:** WP-09D (Staged Restore & Recovery)
- Week 13: CLI restore tool, check operation
- Week 14: Staging service, review and journal
- Week 15: Controlled switch, device reconciliation
- Week 16: Rollback service
- Week 17: Testing, native verification, review

**Weeks 18-20:** WP-09E (Integration Testing & UAT)
- Week 18: Integration tests, failure testing
- Week 19: Native verification, performance testing
- Week 20: UAT, documentation, owner acceptance

### Checkpoints

**Checkpoint 1 (End of Week 4):**
- Protection/encryption infrastructure complete
- DPAPI verified on Windows
- Ready for capture implementation

**Checkpoint 2 (End of Week 9):**
- Consistent capture complete
- Cross-store barriers verified
- Ready for scheduling

**Checkpoint 3 (End of Week 12):**
- Scheduling/catalog/retention complete
- Daily backups operational
- Ready for restore implementation

**Checkpoint 4 (End of Week 17):**
- Staged restore complete
- Rollback verified
- Ready for integration testing

**Checkpoint 5 (End of Week 20):**
- Integration testing complete
- Owner UAT complete
- Phase 9 complete

---

## Execution Approach

### Sequential Execution (Required)

**Why Sequential:**
- Strong dependencies between parts (each builds on previous)
- Protection/encryption must exist before capture
- Capture must exist before scheduling
- Scheduling must exist before restore (catalog dependency)
- All must exist before integration testing

**No Parallel Option:**
- Phase 9 parts are dependent (unlike Phase 7 independent modules)
- WP-09B depends on WP-09A (encryption, format)
- WP-09C depends on WP-09B (verified capture)
- WP-09D depends on WP-09A/B/C (format, catalog)
- WP-09E depends on all previous parts

### Branch Strategy

```
master
  └─ phase-09/integration (long-lived integration branch)
       ├─ phase-09/claude/wp-09a (Protection & Infrastructure)
       ├─ phase-09/claude/wp-09b (Multi-Store Capture)
       ├─ phase-09/claude/wp-09c (Scheduling & Retention)
       ├─ phase-09/claude/wp-09d (Staged Restore)
       └─ phase-09/claude/wp-09e (Integration & UAT)
```

**Merge Pattern:**
- Complete WP-09A, merge to phase-09/integration, test
- Complete WP-09B, merge to phase-09/integration, test
- Complete WP-09C, merge to phase-09/integration, test
- Complete WP-09D, merge to phase-09/integration, test
- Complete WP-09E, merge to phase-09/integration, test
- Final merge: phase-09/integration → master after all UAT passes

**Code Separation:**
- **Services:** `backend/app/services/backup/`
- **Repositories:** `backend/app/repositories/backup/`
- **APIs:** `backend/app/api/backup_*.py`
- **Middleware:** `backend/app/middleware/backup_barrier.py`
- **Scripts:** `backend/scripts/` (PowerShell, CLI tools)
- **Screens:** `frontend/src/components/backup/`
- **Tests:** `backend/tests/unit/backup/`, `backend/tests/integration/backup/`

---

## Risk Assessment

### High Risks

1. **Archive Format Compatibility**
   - Risk: Python implementation must decrypt archives created by old Node.js system
   - Impact: HIGH - Cannot recover from old backups if incompatible
   - Mitigation: Early compatibility verification with actual old archive
   - Test decryption with existing archive before full implementation
   - Document exact format/encryption parameters from old system

2. **Windows DPAPI Dependency**
   - Risk: Python → PowerShell → DPAPI bridge complex, Windows-specific
   - Impact: HIGH - Password storage broken if bridge fails
   - Mitigation: Early PowerShell bridge prototyping and testing
   - Native verification on actual Windows service account
   - Fallback documented (manual password entry each backup - not preferred)

3. **Cross-Store Coordination Complexity**
   - Risk: Coordinating writes across 7 repositories complex, deadlock potential
   - Impact: HIGH - Inconsistent backups or system deadlock
   - Mitigation: Explicit lock ordering design before implementation
   - Timeout handling on all barrier acquisitions
   - Comprehensive deadlock testing
   - Fallback: abort backup if coordination fails (don't proceed with inconsistent snapshot)

4. **Native Windows Testing Availability**
   - Risk: Native Windows service account, DPAPI, ACL testing required
   - Impact: HIGH - Cannot verify functionality without native environment
   - Mitigation: Plan native testing early in phase
   - Owner may need to perform some native testing
   - Document native test procedures for owner execution

### Medium Risks

1. **Large Dataset Performance**
   - Risk: 4 GB backup may take too long or consume excessive memory
   - Impact: MEDIUM - User experience degradation
   - Mitigation: Streaming encryption/chunking (not load entire file)
   - Performance testing with large datasets
   - Optimize if needed (target < 10 minutes for typical 500 MB)

2. **Restore Complexity**
   - Risk: Staged restore with rollback, device reconciliation complex
   - Impact: MEDIUM - Recovery failures could prevent deployment
   - Mitigation: Comprehensive restore testing
   - Multiple restore drills during development
   - Clear rollback procedures documented
   - Owner supervised restore testing

3. **Timeline Uncertainty**
   - Risk: 15-20 week estimate could slip
   - Impact: MEDIUM - Later phases delayed
   - Mitigation: Weekly progress updates
   - Adjust plan if delays occur
   - Prioritize critical paths (encryption, capture, restore)

4. **Single Developer Constraint**
   - Risk: No independent peer review (Codex unavailable)
   - Impact: MEDIUM - May miss issues that peer review would catch
   - Mitigation: Enhanced self-review checklists
   - Incremental owner technical reviews after each part
   - Comprehensive automated testing (250+ tests planned)
   - Native verification procedures

### Low Risks

1. **Retention Policy Edge Cases**
   - Risk: Clock rollback, manual snapshots, bucket boundaries edge cases
   - Impact: LOW - Wrong backup deleted (recoverable with manual intervention)
   - Mitigation: Comprehensive retention testing
   - Conservative deletion (never delete unknown files)
   - Owner review of retention logic before implementation

2. **Scheduler Timezone Handling**
   - Risk: DST transitions, timezone changes may cause missed backups
   - Impact: LOW - One missed backup (catch-up will recover)
   - Mitigation: Explicit timezone configuration
   - DST testing
   - Catch-up logic handles missed days

---

## Success Criteria

**Phase 9 is successful if:**

1. ✅ All five parts (Protection, Capture, Scheduling, Restore, Integration) fully functional
2. ✅ Archive format compatible with existing Node.js system (verified with actual old archive)
3. ✅ Cross-store write barriers prevent inconsistent snapshots
4. ✅ DPAPI password storage works on Windows service account
5. ✅ Daily 17:00 scheduling with correct retention (14+8+6 buckets)
6. ✅ Staged restore with rollback capability verified
7. ✅ Device reconciliation works (devices retired after restore)
8. ✅ All unit tests passing (250+ tests)
9. ✅ All integration tests passing
10. ✅ Native Windows verification complete (DPAPI, service, ACL, TLS)
11. ✅ Performance targets met (< 10 min for 500 MB backup)
12. ✅ Security verified (password never in logs/args/responses)
13. ✅ Recovery password portability verified (decrypt on different machine)
14. ✅ No lost data, false success, or unsafe deletion
15. ✅ Backups dialog integrated and functional
16. ✅ Owner acceptance received for Phase 9
17. ✅ Ready to proceed to Phase 10 (Packaging and Installation)

---

## Outstanding Decisions for Owner

Before proceeding with Phase 9 implementation, please review and answer:

1. **MIS/LMIS Source-Scope Decision:**
   - Current operations guide describes all .accdb/.mdb files in configured source folders
   - Phase 4 currently loads only the active pair (MIS + LMIS)
   - **Question:** Should complete backup capture:
     - Option A: All .accdb/.mdb files in configured folders (matches operations guide)
     - Option B: Only the active loaded pair (matches Phase 4 behavior)
     - **Recommendation:** Option A (all files) for complete recovery capability

2. **Off-Computer Backup Procedure:**
   - Roadmap mentions manual weekly encrypted copy to restricted Google Drive
   - **Question:** Should this be:
     - Option A: Documented as operator procedure (Phase 9 scope)
     - Option B: Deferred to Phase 11 operational handoff
     - Option C: Different procedure (USB drive, other cloud provider)
   - **Recommendation:** Option A (document procedure in Phase 9, test in Phase 11)

3. **Archive Format Compatibility Verification:**
   - Need access to actual archive created by old Node.js backup system
   - **Question:** Can you provide:
     - Sample archive file created by existing system
     - Recovery password for that archive
     - Expected contents (file list, sizes, hashes)
   - **Needed for:** Early compatibility testing (Week 2-3)

4. **Native Testing Environment:**
   - Phase 9 requires native Windows service account for DPAPI testing
   - **Question:** Testing approach:
     - Option A: Claude performs all native testing (needs access)
     - Option B: Owner performs native testing from documented procedures
     - Option C: Mix of automated + owner verification
   - **Recommendation:** Option C (Claude automates where possible, owner verifies critical native operations)

5. **Timeline:**
   - Is the 15-20 week timeline acceptable?
   - Are there any hard deadlines we should be aware of?
   - **Question:** Any phases/features that could be deferred if timeline pressure occurs?

6. **Restore Tool Deployment:**
   - Restore tool will be CLI-based (Windows administrator tool)
   - **Question:** Preferred distribution:
     - Option A: Bundled with main application (available on installed system)
     - Option B: Separate download/distribution
     - Option C: Both (included + standalone available)
   - **Recommendation:** Option A (bundled with application)

7. **Recovery Password Custody:**
   - Recovery password must be kept outside dashboard PC
   - **Question:** Preferred custody procedure:
     - Option A: Printed and stored in secure location
     - Option B: Password manager
     - Option C: Other procedure
   - **Recommendation:** Document multiple options, let operator choose

---

## Approval and Next Steps

### Approval Required

This Phase 9 execution plan requires owner approval before implementation begins.

**Approval Status:** ⏳ Pending

**Owner Signature:** _____________________

**Date:** _____________________

### After Approval

Upon approval, the following actions will be taken:

1. **Commit this plan to main:**
   - Add to `docs/execution/PHASE_09.md`
   - Commit with message "Phase 9 execution plan approved"
   - Push to main branch

2. **Gather prerequisites:**
   - Obtain sample archive from old system
   - Confirm access to native Windows testing environment
   - Review existing backup system code (D:\LAN\server\lan-backup\)

3. **Create phase-09/integration branch:**
   - Branch from main
   - Set as base for all feature branches

4. **Update PROGRESS.md:**
   - Mark Phase 9 as "In Progress"
   - List work packages with pending status

5. **Begin WP-09A implementation:**
   - Create feature branch `phase-09/claude/wp-09a`
   - Start protection and security infrastructure development

6. **Weekly progress updates:**
   - Demo completed work
   - Update PROGRESS.md
   - Address any blockers

---

**End of Phase 9 Execution Plan**

---

## Appendix A: Reference Documents

### Required Access

**Existing System Code:**
- D:\LAN\server\lan-backup\engine.ts (backup creation engine)
- D:\LAN\server\lan-backup\security.ts (encryption/decryption)
- D:\LAN\server\lan-backup\restore.ts (restore operations)
- D:\LAN\server\lan-backup\service.ts (scheduling and coordination)

**Baseline Documents (From REBUILD_WITH_LOVE):**
- 02_Existing_Heart.md (Existing baseline)
- 03_Target_Architecture.md (Architecture boundaries)
- 07_API_And_Routes_Specification.md (Interface inventory)
- 08_Cross_Cutting_Behaviors.md (Backup evidence BEH-09/12)

**Operational Guides:**
- Complete_LAN_Restore.md (Restore procedures)
- Backup operations guide (from existing system)

**Phase Evidence:**
- Phase 1-8 implementation (backend/app/, frontend/src/)
- Phase 8 Outreach backup patterns (backend/app/services/outreach/backup.py)

### Archive Format Specification (Existing System)

**SQLite Container Structure:**
```sql
-- manifest table
CREATE TABLE manifest (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
-- Keys: format_version, application_version, schema_versions, 
--       archive_id, dashboard_identity, capture_time, timezone,
--       group_presence, file_list

-- files table
CREATE TABLE files (
  file_id INTEGER PRIMARY KEY,
  group_name TEXT NOT NULL,
  relative_path TEXT NOT NULL,
  original_size INTEGER NOT NULL,
  sha256 TEXT NOT NULL
);

-- chunks table
CREATE TABLE chunks (
  chunk_id INTEGER PRIMARY KEY,
  file_id INTEGER NOT NULL,
  sequence INTEGER NOT NULL,
  encrypted_data BLOB NOT NULL,
  auth_tag BLOB NOT NULL,
  nonce BLOB NOT NULL,
  FOREIGN KEY (file_id) REFERENCES files(file_id)
);
```

**Magic Header:** "KSCLAN01" (8 bytes at database start)

**Encryption:** AES-256-GCM, scrypt(N=32768, r=8, p=1)

---

## Appendix B: Autonomy Level

**Level B - Autonomous Development**

Within approved work packages:
- ✅ Implement backup services, encryption, coordination, scheduling, restore
- ✅ Write and run tests during development
- ✅ Commit, push, open PRs
- ✅ Make routine technical decisions (function names, class structures, etc.)
- ✅ Debug and fix in-scope defects
- ✅ Create isolated test stores and fixtures

**Requires Owner Approval (Level C):**
- ❌ Changes to archive format specification
- ❌ Changes to encryption algorithm or parameters
- ❌ Changes to retention policy (14+8+6 buckets)
- ❌ Material architecture changes
- ❌ Security model changes
- ❌ Scope additions beyond 5 defined parts
- ❌ Off-computer backup automation (not selected)
- ❌ Protected merge to main

---

**Version History:**
- 1.0 (10 January 2027): Initial draft for owner approval

---

**Prepared by:** Claude Code  
**Date:** 10 January 2027  
**Version:** 1.0 - Draft awaiting owner approval