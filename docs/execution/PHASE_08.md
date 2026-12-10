# Phase 8 Execution Plan: Outreach and Phone Integration

**Version:** 1.0  
**Date:** 25 January 2027  
**Status:** Draft - Awaiting Owner Approval  
**Phase:** 8 of 12  
**Prepared by:** Claude Code

---

## Executive Summary

**Goal:** Retain the existing phone-to-dashboard Outreach capability within the new architecture's separate storage, authentication and privacy boundaries. Build immutable operation history, device trust management, one-way synchronization, privacy-safe reporting and scoped backup/recovery.

**Current State:** Phases 2-7 complete and merged to master. All backend calculation services operational (Clinical KPIs, Logistics, Cross-Checks, Targets). All 7 supporting modules functional (Client Services, Documents, Supervision). Phase 8 builds NEW phone integration infrastructure with separate storage, protocols and security boundaries.

**Scope:** 5 sequential work packages building Outreach capability:
- **Part 1: Storage and Record Handling** (3-4 weeks)
- **Part 2: Phone Enrollment and Security** (3-4 weeks)
- **Part 3: Synchronization and Acknowledgements** (3-4 weeks)
- **Part 4: Reports and Screens** (2-3 weeks)
- **Part 5: Outreach-only Backup and Recovery** (2-3 weeks)

**Timeline Estimate:** 14-18 weeks (sequential execution, single developer)

**Key Deliverables:**
- Separate SQLite Outreach storage with WAL mode
- Immutable operation history + current-state projections
- QR pairing v1 and certificate trust/renewal
- Device enrollment, lifecycle and revocation
- POST /api/v1/sync/batches synchronization (protocol v1, payload schema 6)
- Summary/Records reporting screens with privacy controls
- Outreach-only backup with verification

**Critical Constraints:**
- ✋ **NO APK CHANGES** - Preserve wire contracts exactly
- ✋ **NO MIS/LMIS INTEGRATION** - Separate storage and boundaries
- ✋ **Protocol v1, Payload Schema 6** - Must preserve exactly
- ✋ **Phase 1 Device Proofs** - Use as baseline evidence
- ✋ **Fresh Stores** - No demo record import required

---

## Phase 8 Overview

### Goal Statement

Build the Outreach phone integration capability that lets authorized field workers record service encounters on Android devices and synchronize them securely to the dashboard. Preserve accepted wire contracts (protocol v1, payload schema 6), device proofs and security boundaries while implementing within the new backend architecture.

This is NOT a new clinical-entry module, MIS/LMIS integration, or APK rebuild. It retains the existing phone application's contracts and security model within the new Python/FastAPI backend.

### Dependencies (Prerequisites Met)

**Phase 1 - Device Proofs:** ✅ COMPLETE
- Native Android device contract verification
- QR pairing v1 fixtures
- Certificate renewal v1 fixtures
- Synchronization protocol v1 baseline

**Phase 2 - Shared Foundations:** ✅ COMPLETE
- Configuration (TOML + env, protected paths)
- Storage initialization with schema versioning
- Error handling (ErrorCode enum)
- Diagnostic logging with secret redaction
- Writer coordination interface

**Phase 3 - Identity and Access:** ✅ COMPLETE
- Authentication guards and session management
- Role-based permissions (admin/officer/assistant)
- Authorization framework for browser endpoints
- Selected effective multiple-role policy

**Phase 4-7 - Core Features:** ✅ COMPLETE
- MIS/LMIS data loading (Phase 4)
- Calculation services (Phase 5)
- Enhanced UI and reports (Phase 6)
- Supporting modules (Phase 7)

**Additional Prerequisites:**
- Access to Phase 1 device fixtures and proofs
- Access to Document 02 (Existing baseline), 03 (Architecture), 07 (Interface Inventory)
- Access to Outreach contract documents (QR v1, Renewal v1, API Technical Contract v1)
- Access to resources: Outreach runbook, reporting mapping

### Exclusions (Out of Scope for Phase 8)

The following are **explicitly excluded**:

**APK and Phone Changes:**
- ❌ No Android APK code changes
- ❌ No new enrollment methods (QR v1 only)
- ❌ No manual-entry pairing fallback
- ❌ No background synchronization (foreground worker-triggered only)
- ❌ No new Android features or UI changes

**Data Integration:**
- ❌ No MIS/LMIS writes or integration
- ❌ No office record editing of phone data
- ❌ No joining Outreach to MIS for client history
- ❌ No unique-person counting (encounter-based only)

**Features Deferred to Later Phases:**
- ❌ Complete-dashboard backup (Phase 9)
- ❌ Cross-store recovery barriers (Phase 9)
- ❌ Installation and packaging (Phase 10)
- ❌ Training materials and deployment (Phase 11-12)

**Outstanding Operational Decisions:**
- ⚠️ Off-computer backup procedure (manual Google Drive - needs agreement/testing)
- ⚠️ Live restore procedure documentation
- ⚠️ Device/retry reconciliation policy after recovery

### Current System State

**What Exists (From Phases 2-7):**
- ✅ Complete authentication and authorization (browser sessions)
- ✅ MIS/LMIS data loading and calculation services
- ✅ 5 operational reports (Clinical, Logistics, Cross-Checks, SOH, Targets)
- ✅ 7 supporting modules (Client Services, Documents, Supervision)
- ✅ Protected storage with schema versioning
- ✅ Configuration and error handling
- ✅ Diagnostic logging with secret redaction

**What's Missing (Phase 8 Scope):**
- ❌ Separate Outreach SQLite storage
- ❌ Device enrollment and pairing
- ❌ Certificate trust and renewal
- ❌ Phone synchronization (POST /api/v1/sync/batches)
- ❌ Outreach reporting (Summary/Records screens)
- ❌ Outreach-only backup and recovery

---

## Work Package Breakdown

### WP-08A: Storage and Record Handling

**Goal:** Provide durable, separate Outreach storage for accepted phone operations and their derived current records, ready for later synchronization and reporting.

**Duration:** 3-4 weeks

**Dependencies:**
- Phase 2 configuration, storage conventions, writer coordination
- Phase 3 authorization framework
- Phase 1 device fixtures and operation contracts

**Technical Scope:**

1. **Storage Contract:**
   - SQLite database with configurable protected path (outside application code)
   - SQLite WAL mode with explicit checkpoint behavior
   - Handle `-wal` and `-shm` files during operation, interruption, restart
   - Schema versioning and migration framework
   - Integrity checks, foreign keys, uniqueness constraints
   - Transaction semantics and failure/restart handling
   - Reject incompatible or damaged stores without silent replacement

2. **Tables and Schema:**
   - **Operation History** (append-only, immutable):
     - operation_id, device_id, worker_id, operation_type, entity_type
     - entity_id, revision, canonical_content_hash, payload_json
     - received_utc, sequence_number, batch_id
   - **Current State Projections** (derived from operations):
     - workers (worker_id, name, role, status, created, updated, deleted)
     - hotspots (hotspot_id, name, township, lat, lon, created, updated, deleted)
     - encounters (encounter_id, visit_date, worker_id, hotspot_id, services, created, updated, deleted)
   - **Device Management**:
     - devices (device_id, device_name, worker_id, pairing_date, trust_status, lifecycle_state)
     - pairing_codes (code_hash, device_id, worker_id, issued_utc, expires_utc, consumed, consumed_utc)
     - certificates (device_id, generation, issued_utc, expires_utc, receipt_confirmed, revoked)
   - **Sync Metadata**:
     - batches (batch_id, device_id, received_utc, operation_count, accepted_count, rejected_count, status)
     - sync_status (device_id, last_sync_utc, last_accepted_sequence, last_accepted_operation_id)
   - **Backup Metadata**:
     - backups (backup_id, created_utc, reason, snapshot_path, checksum, verified, verification_result)

3. **Record Handling Logic:**
   - Distinguish append-only operation history from derived current-state tables
   - Preserve operation IDs, ownership, entity/revision identity
   - Canonical-content comparison for duplicate detection (identical retry = reuse result)
   - Conflicting reused ID = reject (don't overwrite history)
   - Create/update/delete revision semantics
   - Soft deletion: deleted encounters stay in history, excluded from active views
   - Per-operation commit semantics (not all-or-nothing batch)

4. **Repository/Service Boundary:**
   - `backend/app/services/outreach/` - Domain logic
   - `backend/app/repositories/outreach/` - SQL/storage adapters
   - Local transaction: record operation + update derived state + batch status together
   - Acknowledgement only after successful commit
   - Preserve per-operation commit (partial batch validity)

5. **Reporting Boundary:**
   - Defined read contract for active current encounters, workers, hotspots
   - Count encounters, not operation rows, retries or unique people
   - Routine reporting omits: client codes, remarks, coordinates, raw operations, secrets
   - Keep operational storage and reporting projections distinct

**Deliverables:**
- `backend/app/repositories/outreach/storage.py` - Storage initialization
- `backend/app/repositories/outreach/operations.py` - Operation history repository
- `backend/app/repositories/outreach/projections.py` - Current-state repositories
- `backend/app/repositories/outreach/devices.py` - Device/pairing/certificate storage
- `backend/app/services/outreach/record_handler.py` - Operation acceptance logic
- SQL schema definition files in `backend/migrations/outreach/`
- Schema versioning and migration framework
- Isolated unit tests for all repositories
- Integration tests for transaction/failure scenarios

**Acceptance Criteria:**
- AC-1: SQLite database created with correct schema and WAL mode
- AC-2: Schema versioning enforced (reject incompatible stores)
- AC-3: Operation history append-only (no overwrites)
- AC-4: Identical retry reuses accepted result (canonical hash comparison)
- AC-5: Conflicting retry rejected with error
- AC-6: Create/update/delete revisions preserved correctly
- AC-7: Soft deletion works (deleted=true, excluded from active views)
- AC-8: Per-operation commit (rollback doesn't undo previous operations)
- AC-9: Transaction durability after restart (WAL recovery)
- AC-10: Concurrent writer handling (SQLite locking)
- AC-11: Reporting projections exclude deleted, don't count retries
- AC-12: No credentials/secrets in routine reporting queries
- AC-13: 50+ unit tests passing
- AC-14: Integration tests for failure/restart/concurrency passing

**Testing:**
- Unit tests: initialization, schema version, identity/uniqueness
- Transaction tests: commit, rollback, restart durability
- Duplicate tests: identical vs conflicting retries
- Revision tests: create/update/delete, missing prerequisites
- Soft deletion tests: excluded from active views
- Concurrent writer tests: multiple operations
- WAL tests: checkpoint, recovery, file handling
- Reporting boundary tests: privacy, counting, exclusions

**Branch:** `phase-08/claude/wp-08a`

**Estimate:** 3-4 weeks

---

### WP-08B: Phone Enrollment and Security

**Goal:** Connect an authorized phone to the correct office, maintain its trusted identity/certificate and support controlled retirement or revocation. Preserve accepted APK contracts.

**Duration:** 3-4 weeks

**Dependencies:**
- WP-08A complete (device/pairing/certificate storage)
- Phase 1 QR pairing v1 and renewal v1 fixtures
- Phase 2 protected settings and configuration
- Phase 3 browser authorization (assistant-only enrollment)

**Technical Scope:**

1. **Storage and Configuration:**
   - Durable pairing codes, device/worker bindings, credential verifiers
   - Lifecycle state (pending, bootstrapping, active, retiring, retired, revoked)
   - Rate-limit state, trust generations, renewal grants/receipts
   - Protected credential storage (separate from reporting data)
   - No raw credentials/QR payloads in logs or audit

2. **Enrollment and Lifecycle Service:**
   - **QR Pairing v1** (server-built, locally rendered):
     - 5-minute one-use codes
     - Exact envelope/size/time rules
     - Full certificate pin
     - Atomic consumption
     - Hashed-code storage
     - Failure limits/throttles
     - Cancellation and regeneration
     - Device/worker conflict handling
   - **Lifecycle Management:**
     - Planned retirement/replacement vs revocation (lost/compromised)
     - Pending-data warnings
     - Authorized re-enrollment rules
     - Re-enrollment doesn't recover old phone's unsynced data

3. **Initial Trust and Renewal Service:**
   - **Bootstrap:**
     - Authenticated bootstrap and confirmation before sync admission
     - Pairing credentials survive pending bootstrap
   - **Renewal v1:**
     - Signed grant/claim/receipt/confirmation states
     - Exact bindings, expiry, replay rules
     - Grant issuance ≠ phone confirmation
     - Preserve device/worker/dashboard identity through renewal
     - Missing/expired trust keys pause sync (don't discard pending)
     - Controlled recovery limits (no automatic trust replacement)
   - **Certificate Lifecycle:**
     - Publication/activation belongs to infrastructure
     - Approval user doesn't directly activate certificates or download private keys

4. **API and Transport:**
   - **Browser APIs** (`/api/outreach/...`):
     - POST /api/outreach/pairing-codes/create
     - GET /api/outreach/pairing-codes/status
     - POST /api/outreach/pairing-codes/cancel
     - POST /api/outreach/pairing-codes/regenerate
     - GET /api/outreach/devices
     - POST /api/outreach/devices/{device_id}/revoke
     - POST /api/outreach/devices/{device_id}/retire
     - GET /api/outreach/renewal/readiness
     - POST /api/outreach/renewal/grant
     - GET /api/outreach/renewal/status
     - POST /api/outreach/renewal/cancel
   - **Device APIs** (port 3443, `/api/v1/...`):
     - POST /api/v1/pairing/request
     - GET /api/v1/trust/certificate
     - POST /api/v1/renewal/claim
     - POST /api/v1/renewal/confirm
     - GET /api/v1/health
   - Browser cookies never authorize device routes
   - Preserve phone port 3443, endpoint/IP/SAN/date/full-pin validation
   - Explicit enablement and disabled-state behavior

5. **Authorization:**
   - Assistant-only enrollment/device lifecycle (Phase 3 policy)
   - Admin/assistant renewal privileges
   - Officer reporting access ≠ phone administration

6. **Screens:**
   - PhoneManagement component (enrollment, device list, lifecycle)
   - CertificateRenewalManagement component (readiness, grant, confirm)
   - Locally generated QR display
   - Expiry, cancel/regenerate controls
   - Device status indicators
   - Renewal readiness/confirmation feedback
   - Setup/disabled/error/session states explicit
   - Paired phone awaiting trust ≠ fully ready
   - Renewal awaiting confirmation ≠ fully ready

**Deliverables:**
- `backend/app/services/outreach/enrollment.py` - QR pairing service
- `backend/app/services/outreach/lifecycle.py` - Device lifecycle management
- `backend/app/services/outreach/trust.py` - Bootstrap and renewal service
- `backend/app/api/outreach_management.py` - Browser management APIs
- `backend/app/api/v1/pairing.py` - Device pairing API
- `backend/app/api/v1/trust.py` - Device trust/renewal API
- `frontend/src/components/outreach/PhoneManagement.tsx` - Enrollment screen
- `frontend/src/components/outreach/CertificateRenewalManagement.tsx` - Renewal screen
- QR generation utility (server-side, local rendering)
- Certificate provisioning and validation logic
- 60+ unit tests for enrollment/lifecycle/renewal logic
- Integration tests for complete enrollment and renewal journeys
- Fixture-based verification against Phase 1 proofs

**Acceptance Criteria:**
- AC-1: QR pairing codes generated with correct envelope, pin, expiry
- AC-2: 5-minute expiry enforced
- AC-3: One-use consumption (atomic)
- AC-4: Hashed storage (no raw codes logged)
- AC-5: Failure limits and throttling enforced
- AC-6: Cancel and regenerate work correctly
- AC-7: Device/worker conflict detection
- AC-8: Bootstrap authenticated before sync admission
- AC-9: Renewal grant/claim/receipt/confirm states correct
- AC-10: Expiry and replay handling correct
- AC-11: Identity preserved through renewal
- AC-12: Missing/expired trust pauses sync (doesn't discard pending)
- AC-13: Retirement vs revocation distinction preserved
- AC-14: Pending-data warnings displayed
- AC-15: Re-enrollment authorized correctly
- AC-16: Browser APIs enforce assistant-only enrollment
- AC-17: Device APIs require correct authentication
- AC-18: Browser cookies don't authorize device routes
- AC-19: PhoneManagement screen functional
- AC-20: CertificateRenewalManagement screen functional
- AC-21: QR display works (locally generated)
- AC-22: Status indicators correct (pending/active/retiring/revoked)
- AC-23: 60+ unit tests passing
- AC-24: Fixture-based verification matches Phase 1 proofs

**Testing:**
- Fixture tests: match Phase 1 device proofs exactly
- Identity/role tests: enrollment, renewal authorization
- Expiry tests: code timeout, certificate expiry
- Cancellation tests: expired, cancelled, replayed codes
- Concurrency tests: concurrent consumption
- Throttling tests: rate limits
- Pin validation tests: wrong pins, SAN, dates, endpoints
- Device conflict tests: duplicate device, worker reassignment
- Bootstrap tests: retry, confirmation, interrupted transitions
- Renewal tests: grant expiry, claim races, receipt recovery, repeat confirmation
- Revocation tests: revoked device admission refusal
- Screen tests: UI workflows, error states, disabled states

**Branch:** `phase-08/claude/wp-08b`

**Estimate:** 3-4 weeks

---

### WP-08C: Synchronization, Retries and Acknowledgements

**Goal:** Accept the existing phone's one-way operation uploads durably and tell it exactly which operations were accepted. Preserve the accepted wire contract and pending-data safety.

**Duration:** 3-4 weeks

**Dependencies:**
- WP-08A complete (operation/projection transactions)
- WP-08B complete (device identity, confirmed trust, admission checks)
- Phase 1 synchronization protocol v1 fixtures
- Phase 2 error handling and diagnostics

**Technical Scope:**

1. **Storage and Commit Boundary:**
   - Connect sync service to WP-08A repositories (batch, operation, projection, device-status)
   - Each accepted operation + derived state durable before acknowledgement
   - One rejected operation doesn't undo separately committed valid operations
   - Interrupted-batch recovery
   - Response loss after commit handling
   - Status-update failure handling (uncertain request can retry safely)
   - Batch/operation identity and conflict checks

2. **Validation and Service Logic:**
   - Validate existing envelope contracts:
     - Worker operations (create, update)
     - Hotspot operations (create, update, delete)
     - Encounter operations (create, update, delete)
   - Validate ownership, parent dependencies, revisions
   - Provisional paired-worker confirmation
   - Child-operation admission rules
   - Process in ascending sequence order
   - Identical operations = duplicate acknowledgements (reuse result)
   - Conflicting content/revisions = permanent/retryable error rules
   - Preserve UTC event/receipt timestamps separately from local visit_date
   - Clock drift and future service dates = warning rules (no silent rewriting)

3. **Device API:**
   - **POST /api/v1/sync/batches**:
     - Protocol v1, payload schema 6 (exact fields/types/envelopes)
     - 1 MiB JSON body limit
     - 100-operation batch limit
     - Empty-batch refusal
     - One active upload per device
     - Require matching active device/worker bindings
     - Require confirmed certificate trust
     - Browser sessions can't authorize
   - **GET /api/v1/sync/status**:
     - Last accepted sequence/ID values
     - Support indicator (not authority to clear all earlier operations)
     - Safe message fields
   - Concurrent different-device requests supported
   - Actual SQLite writer behavior (no unmeasured throughput promises)
   - Preserve enablement/admission restrictions

4. **Acknowledgements and Retry Contract:**
   - HTTP 200/`ok: true` can include accepted AND rejected operations
   - Only exact accepted operation/revision entries authorize phone acknowledgement
   - Retry same batch ID only for same body
   - After partial results, remaining operations use new batch ID
   - Per-operation retryable flags
   - Request IDs, safe messages, warnings, retry-delay fields
   - Sync-status values are indicators, not cleanup authority

5. **Phone Journey (Retained, No APK Changes):**
   - Foreground worker-triggered Sync
   - Progress/Stop controls
   - Bounded transient retry policy
   - Pending or rejected operations saved for subsequent action
   - No automatic background upload
   - Stopping/timing out ≠ server rolled back

6. **Verification:**
   - Isolated valid/mixed batches
   - Ownership/type/schema refusal
   - Payload/count boundaries
   - Duplicate/conflicting batch and operation IDs
   - Missing parents/revisions
   - Soft deletion handling
   - Concurrent devices
   - Same-device overlap
   - Rollback before commit
   - Response loss after commit
   - Partial completion/restart/retry
   - Safe status fields
   - Expiry/revocation/trust admission
   - Temporary storage/refusal responses
   - Exact accepted receipts
   - Retained pending/rejected data
   - Unchanged active encounter counts on retry
   - Real-phone enrollment-to-sync journey
   - Renewal-to-sync journey
   - Outage/retry evidence

**Deliverables:**
- `backend/app/services/outreach/sync.py` - Synchronization service
- `backend/app/services/outreach/validation.py` - Payload validation
- `backend/app/api/v1/sync.py` - Device sync API
- Batch processing logic with per-operation commits
- Acknowledgement generation logic
- Retry and duplicate detection
- 70+ unit tests for sync logic, validation, retries
- Integration tests for transaction/failure/restart scenarios
- Fixture-based verification against Phase 1 proofs
- Native phone testing evidence (enrollment → sync → retry)

**Acceptance Criteria:**
- AC-1: Protocol v1, payload schema 6 preserved exactly
- AC-2: 1 MiB body limit enforced
- AC-3: 100-operation batch limit enforced
- AC-4: Empty batches refused
- AC-5: One active upload per device enforced
- AC-6: Device/worker binding required
- AC-7: Confirmed trust required
- AC-8: Browser sessions don't authorize
- AC-9: Valid operations accepted and committed
- AC-10: Invalid operations rejected with safe messages
- AC-11: Per-operation commit (no all-or-nothing)
- AC-12: Duplicate operations reuse result (no double-count)
- AC-13: Conflicting operations rejected
- AC-14: Missing parent/revision rejected
- AC-15: Soft deletion works (deleted encounters excluded from counts)
- AC-16: Rollback before commit on error
- AC-17: Response loss after commit safe (retry works)
- AC-18: Partial batch handling correct
- AC-19: Restart recovery works
- AC-20: Concurrent devices handled
- AC-21: Acknowledgements exact (only accepted operations)
- AC-22: Pending data retained on rejection
- AC-23: Retry doesn't duplicate encounters
- AC-24: Sync status values safe
- AC-25: Expiry/revocation blocks admission
- AC-26: 70+ unit tests passing
- AC-27: Fixture-based verification matches Phase 1 proofs
- AC-28: Native phone enrollment → sync journey works
- AC-29: Native phone renewal → sync journey works
- AC-30: Native phone retry handling works

**Testing:**
- Fixture tests: match Phase 1 sync proofs
- Valid batch tests: workers, hotspots, encounters
- Invalid payload tests: schema, ownership, type
- Boundary tests: 1 MiB, 100 operations
- Duplicate tests: identical batch, identical operation
- Conflict tests: conflicting batch ID, conflicting operation
- Parent tests: missing parent, missing revision
- Deletion tests: soft delete, excluded from counts
- Transaction tests: commit, rollback, restart
- Concurrency tests: different devices, same device
- Retry tests: same batch, new batch after partial
- Acknowledgement tests: exact accepted, retained pending
- Admission tests: trust, expiry, revocation
- Native tests: real phone enrollment → sync → retry

**Branch:** `phase-08/claude/wp-08c`

**Estimate:** 3-4 weeks

---

### WP-08D: Reports and Screens

**Goal:** Make accepted Outreach records usable through the retained Summary and Records views, filters and hotspot drill-down, with authorized operational status/audit access.

**Duration:** 2-3 weeks

**Dependencies:**
- WP-08A complete (current-state projections)
- WP-08C complete (accepted operation results)
- WP-08B complete (device lifecycle/status contracts)
- Phase 3 browser authorization (admin/officer/assistant)

**Technical Scope:**

1. **Data Access:**
   - Query active current encounters with worker/hotspot identities
   - Exclude deleted encounters
   - Never count operation history or retries
   - Group workers/hotspots by stable IDs (same-name entities stay separate)
   - Retiring/revoking phone doesn't erase previously accepted records
   - Consistent reads during synchronization
   - Request/refresh behavior (don't silently combine different filter selections)

2. **Reporting Service:**
   - Visit_date calendar-month boundaries
   - Shared worker/hotspot filters
   - Available-month/options behavior
   - Selected-month hotspot summaries
   - Count recognized performed tests separately from commodity sums and DIC referrals
   - Preserve test-label aliases, not-performed labels
   - Separate unrecognized-value counts from reporting mapping
   - Normalization is reporting-only (don't change sync admission or rewrite stored payloads)
   - Detail labels, quantity units, missing-value behavior

3. **API and Privacy:**
   - **Browser APIs** (`/api/outreach/report/...`):
     - GET /api/outreach/report/months (available months)
     - GET /api/outreach/report/options (workers, hotspots for selected month)
     - GET /api/outreach/report/summary (service totals for selected filters)
     - GET /api/outreach/report/records (paginated encounter records)
   - Query parameters: month, workerId, hotspotId, search, page
   - Response envelopes: existing format preserved
   - 25-record pages
   - Sorting, search scope/limits
   - Page-boundary handling
   - Admin/officer/assistant reporting policy (Phase 3)
   - Routine responses omit: client codes, remarks, coordinates, device IDs, raw operations, secrets
   - Frontend hiding ≠ sufficient (backend must enforce)

4. **Screens:**
   - Outreach navigation
   - Summary/Records tabs
   - Month/worker/hotspot controls
   - Service totals display
   - Test-result warnings
   - Hotspot summary
   - Drill-down into Records
   - Debounced record search
   - Pagination controls
   - Expanded permitted details
   - Responsive presentation
   - Filter/page reset handling
   - Stale-request handling (record search ≠ summary filter)
   - Distinct states: disabled, empty month, no matches, unavailable storage, loading, denied access, expired session
   - No synthetic preview as normal fallback

5. **Operational Status/Audit:**
   - **GET /api/outreach/status**:
     - Device status, sync status, storage status
     - Available to admin/officer/assistant
     - Permitted support fields (no credentials, QR/JWS secrets, raw payloads)
   - **GET /api/outreach/audit**:
     - Validated audit-limit contract
     - Available to admin/officer only
     - Operational diagnostics (not routine reports)
     - No credential exposure

6. **Verification:**
   - Fixed-date isolated cases: month boundaries, delayed upload, updates/deletion
   - Retry duplicates don't double-count
   - Partial rejection handling
   - Same-name IDs stay separate
   - Retired/revoked phones' records preserved
   - Recognized/unrecognized test labels
   - Summary, hotspot drill-down, Records filters/counts/pages/details
   - Search scope and limits
   - Zero-record cases
   - Quantity units
   - Direct endpoint access control
   - Forbidden fields verification
   - Audit/status role differences
   - Disabled/storage/session failures
   - Concurrent sync/refresh
   - Responsive browser journeys
   - Real accepted sync → report journey
   - Restart persistence

**Deliverables:**
- `backend/app/services/outreach/reporting.py` - Reporting service
- `backend/app/api/outreach_reporting.py` - Reporting APIs
- `backend/app/api/outreach_status.py` - Status/audit APIs
- `frontend/src/components/outreach/OutreachReports.tsx` - Main container
- `frontend/src/components/outreach/SummaryTab.tsx` - Summary view
- `frontend/src/components/outreach/RecordsTab.tsx` - Records view with pagination
- Month/worker/hotspot filter controls
- Test-label mapping and normalization
- Privacy-safe projections (no PII in routine responses)
- 50+ unit tests for reporting logic, filters, privacy
- Integration tests for sync → report journey
- UAT checklist for reporting accuracy

**Acceptance Criteria:**
- AC-1: Month boundaries correct (visit_date calendar month)
- AC-2: Available months accurate
- AC-3: Worker/hotspot options filtered by selected month
- AC-4: Summary counts encounters (not operations or retries)
- AC-5: Deleted encounters excluded
- AC-6: Same-name entities stay separate (by ID)
- AC-7: Retired/revoked phones' records preserved
- AC-8: Recognized test labels mapped correctly
- AC-9: Unrecognized values counted separately
- AC-10: Quantity units displayed correctly
- AC-11: Hotspot summary matches drill-down
- AC-12: Records pagination works (25 per page)
- AC-13: Search scope correct (record fields only)
- AC-14: Filter reset behavior correct
- AC-15: No client codes in responses
- AC-16: No remarks in responses
- AC-17: No coordinates in responses
- AC-18: No device IDs in routine responses
- AC-19: No secrets in responses
- AC-20: Status API available to admin/officer/assistant
- AC-21: Audit API available to admin/officer only
- AC-22: Officer can't access audit
- AC-23: Empty month handled correctly
- AC-24: No matches state displayed
- AC-25: Disabled state displayed when appropriate
- AC-26: Session expiry handled
- AC-27: 50+ unit tests passing
- AC-28: Sync → report journey verified with native phone
- AC-29: Responsive design works (mobile/tablet/desktop)
- AC-30: No synthetic preview in production

**Testing:**
- Month boundary tests: edge cases, delayed upload
- Counting tests: encounters vs operations vs retries
- Deletion tests: soft delete excluded
- Filter tests: month, worker, hotspot combinations
- Pagination tests: pages, boundaries, edge cases
- Search tests: scope, limits, debouncing
- Privacy tests: forbidden fields, role access
- Status tests: admin/officer/assistant access
- Audit tests: admin/officer only
- State tests: disabled, empty, error, loading
- Responsive tests: mobile, tablet, desktop
- Integration tests: sync → report journey
- Native tests: real phone data → reports

**Branch:** `phase-08/claude/wp-08d`

**Estimate:** 2-3 weeks

---

### WP-08E: Outreach-only Backup and Recovery

**Goal:** Preserve and verify the separate Outreach database and its associated backup metadata, and define safe scoped recovery.

**Duration:** 2-3 weeks

**Dependencies:**
- WP-08A complete (schema/WAL/transaction contracts)
- WP-08B complete (device identity and trust state)
- WP-08C complete (device retry state)
- WP-08D complete (report verification)
- Phase 2 protected paths and coordination interface

**Technical Scope:**

1. **Storage and Artifacts:**
   - Protected dedicated backup destination (separate from live storage and code)
   - Scoped SQLite snapshot (WAL-aware capture)
   - Checksum and minimal manifest:
     - Format/schema/application versions
     - UTC creation time
     - Byte size
     - Integrity result
     - Required entity counts (workers, hotspots, encounters, devices, operations)
     - Reason (manual, daily-sync, pre-migration, pre-deletion, baseline)
     - Verified status
   - Non-sensitive naming and backup-event records
   - WAL-aware snapshot capture (copying only main database file = insufficient)
   - NOT encrypted at this layer
   - Does NOT contain TLS/renewal keys, pairing pepper, accounts, other dashboard stores

2. **Creation and Verification Service:**
   - Manual creation (admin/officer trigger)
   - Daily-sync backup capability
   - Pre-migration/pre-deletion/baseline safeguards
   - Daily trigger: timezone/day boundary, retry after failure
   - Post-sync backup failure cannot undo committed operation
   - Post-sync backup failure cannot justify false acknowledgement
   - Verify each snapshot read-only:
     - Integrity check
     - Application/schema identity
     - Required tables exist
     - Entity counts reasonable
     - Checksum match
     - Manifest complete
   - Record failure honestly (no false success)
   - Block destructive maintenance if required pre-action backup fails

3. **Coordination:**
   - Implement real coordination for Outreach-only snapshot consistency
   - Synchronization writes
   - Device/trust/renewal writes
   - Scoped backup status/event updates
   - Select SQLite snapshot/locking or admission-control mechanism explicitly
   - Injected busy response or always-allow interface = not implementation evidence
   - Does NOT require pausing unrelated dashboard stores
   - Later complete-dashboard backup phase owns cross-store barriers

4. **Status/Manual API:**
   - **GET /api/outreach/backups/status**:
     - Most recent backup metadata
     - Backup history (limited)
     - Available to admin/officer/assistant
   - **POST /api/outreach/backups**:
     - Manual creation trigger
     - Available to admin/officer only
     - Returns safe identifiers/filenames/time/size/checksum/status
     - No record payloads or internal server paths
   - Distinct states: disabled, unavailable, permission/session errors, verification failures

5. **Restore Drill and Scoped Recovery:**
   - **Isolated Test-Directory Drill:**
     - Check snapshot integrity
     - Verify schema
     - Verify counts
     - Verify device state
     - Verify report queries
     - Does NOT replace live storage
   - **Live Recovery Procedure** (separately reviewed, administrator maintenance):
     - Preserve current state as incident copy
     - Quiesce affected listeners/writers
     - Verify and stage selected backup
     - Control database/WAL handles and files
     - Apply protected permissions
     - Verify health/data before reopening admission
     - Keep failed staging and prior state recoverable
     - Never create blank replacement as recovery
     - Record format/schema compatibility
     - Define rollback criteria

6. **Device and Retry Safety:**
   - Reconcile restored device/trust/grant/receipt state with newer phone-local state
   - Define retirement/re-enrollment policy for recovered state
   - Define pending-data policy after recovery
   - Verify duplicate/revision/status behavior post-recovery
   - Don't discard pending records
   - Separate concerns:
     - Database recovery (this part)
     - Protected-key recovery (operational procedure)
     - Complete machine recovery (later phase)

7. **Verification and Operator Guidance:**
   - Isolated manual/daily snapshots
   - WAL activity during backup
   - Concurrent sync during backup
   - Write/integrity/checksum/manifest failures
   - Insufficient space handling
   - Corrupt/incompatible backups
   - Restart/status persistence
   - Isolated restore content verification
   - Post-recovery reports/identity/retries with synthetic inputs
   - Native boundaries separate from fixtures
   - Operator steps documented
   - Retention/capacity decisions documented
   - Don't silently delete live records
   - Don't silently delete verified backups
   - Keep live backups out of release packages
   - Keep private recovery material out of release packages

**Off-Computer Procedure (Outstanding Decision):**
- ⚠️ **OPEN DECISION:** Manual weekly encrypted copy to restricted Google Drive
- Exact protection, access, recovery-secret procedure needs agreement/testing
- No automatic cloud upload selected
- No new cloud integration selected
- Historical encrypted-USB instructions not mandatory
- Distinguish scoped backup triggers/retention from complete-dashboard scheduling

**Deliverables:**
- `backend/app/services/outreach/backup.py` - Backup creation and verification
- `backend/app/services/outreach/restore.py` - Restore drill and recovery logic
- `backend/app/api/outreach_backups.py` - Backup status/manual APIs
- Coordination implementation (writer interface)
- Snapshot capture logic (WAL-aware)
- Verification logic (integrity, schema, counts)
- Restore drill implementation
- Live recovery procedure documentation
- Operator guidance documentation
- 40+ unit tests for backup/verification/restore logic
- Integration tests for snapshot consistency during sync
- UAT procedure for backup/restore drill

**Acceptance Criteria:**
- AC-1: Protected backup destination configured
- AC-2: Manual backup creation works
- AC-3: Daily-sync backup trigger implemented
- AC-4: Pre-migration/pre-deletion/baseline safeguards work
- AC-5: WAL-aware snapshot capture (not just main file)
- AC-6: Checksum generation and verification
- AC-7: Manifest complete and accurate
- AC-8: Entity counts verified
- AC-9: Corrupt backup detected and rejected
- AC-10: Incompatible schema detected and rejected
- AC-11: Verification failure recorded honestly
- AC-12: Destructive maintenance blocked if pre-backup fails
- AC-13: Coordination prevents inconsistent snapshot during sync
- AC-14: Status API works (admin/officer/assistant)
- AC-15: Manual API works (admin/officer only)
- AC-16: Restore drill verifies snapshot integrity
- AC-17: Restore drill verifies schema
- AC-18: Restore drill verifies entity counts
- AC-19: Restore drill verifies device state
- AC-20: Restore drill verifies report queries
- AC-21: Restore drill doesn't touch live storage
- AC-22: Live recovery procedure documented
- AC-23: Device/retry safety policy documented
- AC-24: Operator guidance complete
- AC-25: Retention policy documented
- AC-26: Off-computer procedure status documented (open decision)
- AC-27: 40+ unit tests passing
- AC-28: Integration tests for concurrent sync + backup passing
- AC-29: Isolated restore drill passing
- AC-30: Native recovery boundaries documented

**Testing:**
- Manual backup tests: creation, verification
- Daily backup tests: trigger, retry on failure
- WAL tests: snapshot during write activity
- Concurrent sync tests: snapshot consistency
- Verification tests: integrity, schema, counts, checksum
- Failure tests: corrupt file, incompatible schema, insufficient space
- Coordination tests: writer interface, admission control
- Restore drill tests: isolated restoration, query verification
- Post-recovery tests: device state, retry handling
- Native boundary tests: separate from fixtures

**Branch:** `phase-08/claude/wp-08e`

**Estimate:** 2-3 weeks

---

## Phase 8 Overall Completion Conditions

**Phase 8 is complete when:**

1. **All Five Parts Complete:**
   - ✅ WP-08A: Storage and Record Handling - Verified with transactions/failures
   - ✅ WP-08B: Phone Enrollment and Security - Verified with fixtures and native
   - ✅ WP-08C: Synchronization and Acknowledgements - Verified with native phone
   - ✅ WP-08D: Reports and Screens - Verified sync → report journey
   - ✅ WP-08E: Outreach-only Backup and Recovery - Verified backup/restore drill

2. **Contract Preservation:**
   - Protocol v1, payload schema 6 preserved exactly (fixture verification)
   - QR pairing v1 preserved exactly (fixture verification)
   - Certificate renewal v1 preserved exactly (fixture verification)
   - No APK changes made
   - Phase 1 device proofs remain valid baseline

3. **Quality Gates Passed:**
   - All unit tests passing (270+ tests across 5 work packages)
   - All integration tests passing
   - All fixture-based verification tests passing
   - Native phone enrollment → sync → report journey verified
   - Native phone renewal → sync journey verified
   - No P0 or P1 bugs blocking workflows

4. **Security and Privacy:**
   - Credentials/secrets protected (not in logs or routine responses)
   - Client codes/remarks/coordinates not in routine reporting
   - Browser/device authentication separation verified
   - Assistant-only enrollment enforced
   - Admin/officer/assistant reporting policy enforced
   - Audit access restricted to admin/officer

5. **Documentation Complete:**
   - API documentation for all browser and device endpoints
   - User guide sections for Outreach management and reporting
   - Operator guidance for backup/recovery
   - Integration test documentation
   - UAT reports for each work package
   - Outstanding decisions documented (off-computer backup)

6. **Owner Acceptance:**
   - Owner has reviewed and accepted all five parts
   - Owner confirms Phase 8 meets requirements
   - Owner approves outstanding decision dispositions
   - Ready to proceed to Phase 9

---

## API Contracts

### Browser APIs (`/api/outreach/...`)

**Management:**
- POST /api/outreach/pairing-codes/create (assistant only)
- GET /api/outreach/pairing-codes/status (assistant only)
- POST /api/outreach/pairing-codes/cancel (assistant only)
- POST /api/outreach/pairing-codes/regenerate (assistant only)
- GET /api/outreach/devices (assistant only)
- POST /api/outreach/devices/{device_id}/revoke (assistant only)
- POST /api/outreach/devices/{device_id}/retire (assistant only)
- GET /api/outreach/renewal/readiness (admin/assistant)
- POST /api/outreach/renewal/grant (admin/assistant)
- GET /api/outreach/renewal/status (admin/assistant)
- POST /api/outreach/renewal/cancel (admin/assistant)

**Reporting:**
- GET /api/outreach/report/months (admin/officer/assistant)
- GET /api/outreach/report/options (admin/officer/assistant)
- GET /api/outreach/report/summary (admin/officer/assistant)
- GET /api/outreach/report/records (admin/officer/assistant)

**Operational:**
- GET /api/outreach/status (admin/officer/assistant)
- GET /api/outreach/audit (admin/officer only)

**Backup:**
- GET /api/outreach/backups/status (admin/officer/assistant)
- POST /api/outreach/backups (admin/officer only)

### Device APIs (`/api/v1/...` on port 3443)

**Pairing:**
- POST /api/v1/pairing/request

**Trust:**
- GET /api/v1/trust/certificate

**Renewal:**
- POST /api/v1/renewal/claim
- POST /api/v1/renewal/confirm

**Synchronization:**
- POST /api/v1/sync/batches
- GET /api/v1/sync/status

**Health:**
- GET /api/v1/health

### Wire Contract Versions

- **Protocol:** v1
- **Payload Schema:** 6
- **QR Pairing:** v1
- **Certificate Renewal:** v1
- **Storage Migration:** 8 (reference baseline, not required internal version)

---

## Testing Strategy

### Test Levels

**Unit Tests (Per Service):**
- Storage: initialization, schema, transactions
- Enrollment: QR generation, consumption, lifecycle
- Trust: bootstrap, renewal, expiry
- Sync: validation, commits, retries
- Reporting: filters, counts, privacy
- Backup: creation, verification, coordination

**Integration Tests (Service Combinations):**
- Storage + Enrollment → Device records
- Storage + Sync → Operation acceptance
- Sync + Reporting → Encounter counts
- Enrollment + Sync → Post-pairing sync
- Renewal + Sync → Post-renewal sync
- Sync + Backup → Snapshot consistency

**Fixture-Based Tests (Against Phase 1 Proofs):**
- QR pairing v1 fixtures
- Renewal v1 fixtures
- Synchronization protocol v1 fixtures
- Exact field/type/envelope matching

**Native Phone Tests (Real Android Device):**
- Enrollment → sync journey
- Renewal → sync journey
- Retry handling
- Outage recovery
- Reports after sync

**UAT Tests (Owner-Executed):**
- Complete journeys: enroll device → sync → view reports
- Lifecycle: retire device, revoke device
- Renewal: grant → claim → confirm
- Backup: create backup → verify → restore drill
- Authorization: assistant/officer/admin access

### Test Data

**Existing Test Data:**
- Phase 1 device fixtures (QR, renewal, sync)
- Phase 1 proofs (native verification results)

**New Test Data Needed:**
- Synthetic operation batches (workers, hotspots, encounters)
- Edge cases (duplicates, conflicts, deletions, retries)
- Boundary cases (limits, expiry, concurrency)
- Privacy cases (forbidden fields, role access)

**Test Isolation:**
- Use separate Outreach SQLite databases for tests
- Use Phase 2's isolated test stores
- Never touch installed demo
- Protect port 3443 during isolated tests
- Separate fixtures from native evidence

---

## Timeline and Milestones

### Estimated Duration: 14-18 weeks

**Weeks 1-4:** WP-08A (Storage and Record Handling)
- Week 1: SQLite schema, WAL setup, initialization
- Week 2: Operation history, projections, repositories
- Week 3: Transaction logic, failure handling, concurrency
- Week 4: Testing, verification, review

**Weeks 5-8:** WP-08B (Phone Enrollment and Security)
- Week 5: QR pairing service, enrollment API
- Week 6: Trust and renewal service
- Week 7: Management screens, device APIs
- Week 8: Testing, fixture verification, review

**Weeks 9-12:** WP-08C (Synchronization and Acknowledgements)
- Week 9: Sync service, validation logic
- Week 10: Batch processing, acknowledgements
- Week 11: Device API, retry handling
- Week 12: Testing, native phone verification, review

**Weeks 13-15:** WP-08D (Reports and Screens)
- Week 13: Reporting service, API
- Week 14: Summary/Records screens
- Week 15: Testing, sync → report verification, review

**Weeks 16-18:** WP-08E (Outreach-only Backup and Recovery)
- Week 16: Backup creation, verification
- Week 17: Coordination, restore drill
- Week 18: Testing, documentation, review

### Checkpoints

**Checkpoint 1 (End of Week 4):**
- Storage complete
- Ready for enrollment/security

**Checkpoint 2 (End of Week 8):**
- Enrollment/security complete
- Ready for synchronization

**Checkpoint 3 (End of Week 12):**
- Synchronization complete
- Ready for reporting

**Checkpoint 4 (End of Week 15):**
- Reporting complete
- Ready for backup/recovery

**Checkpoint 5 (End of Week 18):**
- Backup/recovery complete
- Owner UAT ready
- Phase 8 complete

---

## Execution Approach

### Sequential Execution (Required)

**Why Sequential:**
- Strong dependencies between parts (each builds on previous)
- Storage must exist before enrollment
- Enrollment must exist before sync
- Sync must exist before reporting
- All must exist before backup

**No Parallel Option:**
- Unlike Phase 7 (independent modules), Phase 8 parts are dependent
- WP-08B depends on WP-08A
- WP-08C depends on WP-08A and WP-08B
- WP-08D depends on WP-08A and WP-08C
- WP-08E depends on all previous parts

### Branch Strategy

```
master
  └─ phase-08/integration (long-lived integration branch)
       ├─ phase-08/claude/wp-08a (Storage and Record Handling)
       ├─ phase-08/claude/wp-08b (Phone Enrollment and Security)
       ├─ phase-08/claude/wp-08c (Synchronization and Acknowledgements)
       ├─ phase-08/claude/wp-08d (Reports and Screens)
       └─ phase-08/claude/wp-08e (Outreach-only Backup and Recovery)
```

**Merge Pattern:**
- Complete WP-08A, merge to phase-08/integration, test
- Complete WP-08B, merge to phase-08/integration, test
- Complete WP-08C, merge to phase-08/integration, test
- Complete WP-08D, merge to phase-08/integration, test
- Complete WP-08E, merge to phase-08/integration, test
- Final merge: phase-08/integration → master after all UAT passes

**Code Separation:**
- **Storage:** `backend/app/repositories/outreach/`, `backend/app/services/outreach/`
- **APIs:** `backend/app/api/outreach_*.py`, `backend/app/api/v1/`
- **Screens:** `frontend/src/components/outreach/`
- **Tests:** `backend/tests/unit/outreach/`, `backend/tests/integration/outreach/`

---

## Risk Assessment

### High Risks

1. **Phase 1 Device Proof Availability**
   - Risk: Need access to Phase 1 fixtures and native verification results
   - Impact: HIGH - Cannot verify wire contract preservation without baseline
   - Mitigation: Confirm access to Phase 1 evidence before starting
   - Request owner to locate and provide Phase 1 device proofs

2. **Contract Documentation Access**
   - Risk: Need access to QR v1, Renewal v1, API Technical Contract v1 documents
   - Impact: HIGH - Cannot implement exact wire contracts without specifications
   - Mitigation: Request owner to provide contract documents
   - Alternative: Extract from existing codebase if documents unavailable

3. **Off-Computer Backup Decision**
   - Risk: Manual Google Drive procedure needs agreement/testing before real-data use
   - Impact: MEDIUM - Blocks real-data deployment, not Phase 8 acceptance
   - Mitigation: Document as open decision
   - Flag for owner resolution before deployment
   - Phase 8 acceptance doesn't require resolved off-computer procedure

4. **Native Phone Testing Availability**
   - Risk: Need real Android device for native verification
   - Impact: HIGH - Cannot verify enrollment → sync journey without native testing
   - Mitigation: Plan fixture-based verification first
   - Native verification as final acceptance gate
   - Owner may need to perform native testing

### Medium Risks

1. **SQLite WAL Complexity**
   - Risk: WAL mode, checkpoint behavior, file handling complex
   - Impact: MEDIUM - Could cause data loss or corruption if implemented incorrectly
   - Mitigation: Study SQLite documentation thoroughly
   - Implement comprehensive transaction/restart tests
   - Verify WAL-aware backup capture

2. **Certificate Infrastructure**
   - Risk: Certificate provisioning, activation, infrastructure coordination
   - Impact: MEDIUM - Complex operational dependencies
   - Mitigation: Document infrastructure requirements clearly
   - Separate certificate activation from approval user actions
   - Define handoff to infrastructure team

3. **Timeline Uncertainty**
   - Risk: 14-18 week estimate could slip
   - Impact: MEDIUM - Later phases delayed
   - Mitigation: Weekly progress updates
   - Adjust plan if delays occur
   - Prioritize critical paths (enrollment, sync)

4. **Single Developer Constraint**
   - Risk: No independent peer review (Codex unavailable)
   - Impact: MEDIUM - May miss issues that peer review would catch
   - Mitigation: Enhanced self-review checklists
   - Incremental owner technical reviews after each part
   - Comprehensive automated testing (270+ tests)
   - Fixture-based verification against Phase 1 proofs

### Low Risks

1. **Performance with SQLite**
   - Risk: SQLite performance may not scale to production volumes
   - Impact: LOW - Outreach volumes typically modest
   - Mitigation: Performance testing during development
   - SQLite WAL mode improves concurrency
   - Measure and optimize if needed

2. **Port 3443 Conflicts**
   - Risk: Port 3443 may conflict with other services
   - Impact: LOW - Configuration can resolve
   - Mitigation: Configurable port in settings
   - Document port requirements
   - Test with separate listener during development

---

## Success Criteria

**Phase 8 is successful if:**

1. ✅ All five parts (Storage, Enrollment, Sync, Reports, Backup) are fully functional
2. ✅ Wire contracts preserved exactly (protocol v1, payload schema 6, QR v1, renewal v1)
3. ✅ Fixture-based verification matches Phase 1 device proofs
4. ✅ Native phone enrollment → sync → report journey works
5. ✅ Native phone renewal → sync journey works
6. ✅ All unit tests passing (270+ tests)
7. ✅ All integration tests passing
8. ✅ Authorization properly enforced (assistant/officer/admin policies)
9. ✅ Privacy controls verified (no PII in routine responses)
10. ✅ Security boundaries verified (credentials protected, browser/device separation)
11. ✅ Backup/restore drill passes
12. ✅ No lost pending operations, false acknowledgements, or duplicate encounters
13. ✅ Owner acceptance received for Phase 8
14. ✅ Ready to proceed to Phase 9 (Complete-Dashboard Backup)

---

## Outstanding Decisions for Owner

Before proceeding with Phase 8 implementation, please review and answer:

1. **Phase 1 Device Proof Access:**
   - Can you provide access to Phase 1 device fixtures and native verification results?
   - Location of QR pairing v1 fixtures?
   - Location of renewal v1 fixtures?
   - Location of synchronization protocol v1 fixtures?
   - Location of native phone test evidence?

2. **Contract Documentation Access:**
   - Can you provide QR Pairing v1 contract document (36_qr_pairing_v1.md)?
   - Can you provide Certificate Renewal v1 contract document (37_certificate_renewal_contract_v1.md)?
   - Can you provide Outreach API Technical Contract v1?
   - Can you provide Outreach Backup/Restore Runbook?
   - Can you provide Outreach Minimal Reporting Data Mapping?

3. **Off-Computer Backup Procedure:**
   - Current runbook: manual weekly encrypted copy to restricted Google Drive
   - Decision needed: exact protection, access, recovery-secret procedure
   - Decision needed: agreement/testing plan before real-data use
   - **Question:** Can this decision be deferred to Phase 9 or deployment, or must it be resolved during Phase 8?

4. **Native Phone Testing:**
   - Do you have a test Android device available?
   - Can you perform native phone testing, or should we plan for owner to execute?
   - **Recommendation:** Fixture-based verification first, native as final gate

5. **Timeline:**
   - Is the 14-18 week timeline acceptable?
   - Are there any hard deadlines we should be aware of?

6. **Priorities:**
   - If timeline pressure, which parts are highest priority?
   - Can any verification be deferred to Phase 9 integration?

7. **Certificate Infrastructure:**
   - Who owns certificate provisioning and activation?
   - Is infrastructure team coordination needed?
   - Should this be documented as handoff or implemented here?

---

## Approval and Next Steps

### Approval Required

This Phase 8 execution plan requires owner approval before implementation begins.

**Approval Status:** ⏳ Pending

**Owner Signature:** _____________________

**Date:** _____________________

### After Approval

Upon approval, the following actions will be taken:

1. **Commit this plan to main:**
   - Add to `docs/execution/PHASE_08.md`
   - Commit with message "Phase 8 execution plan approved"
   - Push to main branch

2. **Gather prerequisites:**
   - Obtain Phase 1 device fixtures and proofs
   - Obtain contract documents (QR v1, Renewal v1, API v1)
   - Obtain Outreach runbook and reporting mapping
   - Confirm test Android device availability

3. **Create phase-08/integration branch:**
   - Branch from main
   - Set as base for all feature branches

4. **Update PROGRESS.md:**
   - Mark Phase 8 as "In Progress"
   - List work packages with pending status

5. **Begin WP-08A implementation:**
   - Create feature branch `phase-08/claude/wp-08a`
   - Start storage and record handling development

6. **Weekly progress updates:**
   - Demo completed work
   - Update PROGRESS.md
   - Address any blockers

---

**End of Phase 8 Execution Plan**

---

## Appendix A: Reference Documents

### Required Access

**Contract Documents:**
- 36_qr_pairing_v1.md (QR Pairing v1 specification)
- 37_certificate_renewal_contract_v1.md (Certificate Renewal v1 specification)
- Outreach_LAN_API_Technical_Contract_v1.md (Base API contract)
- Outreach_Backup_Restore_Runbook.md (Backup/restore procedures)
- Outreach_Minimal_Reporting_Data_Mapping.md (Reporting normalization)

**Baseline Documents (From REBUILD_WITH_LOVE):**
- 02_Existing_Heart.md (Existing baseline)
- 03_Target_Architecture.md (Architecture boundaries)
- 07_API_And_Routes_Specification.md (Interface inventory)
- 08_Cross_Cutting_Behaviors.md (Outreach evidence)

**Phase 1 Evidence:**
- Device fixtures (QR, renewal, sync)
- Native verification results
- ADO_PARITY_RESULT.json (data access baseline)

### Wire Contract Versions

**Current Accepted Versions (From 02 Baseline):**
- Protocol: v1
- Payload Schema: 6
- QR Pairing: v1
- Certificate Renewal: v1
- Storage Migration: 8 (reference identifier, not internal requirement)

**No New Versions:**
- Phase 8 preserves existing versions exactly
- No wire contract changes authorized
- No APK changes authorized

---

## Appendix B: SQLite Schema Overview

### Storage Migration 8 Reference

**From Document 02 baseline, the existing system uses "storage migration 8". This is a reference identifier, not a requirement that the new SQLite schema must be version 8.**

**New Schema Will Have:**
- Separate independent version number
- Schema versioning framework for future migrations
- Compatibility checks (reject incompatible stores)

### Proposed Tables (WP-08A Will Detail)

**Operation History (Immutable):**
- operations (operation_id PK, device_id FK, batch_id FK, worker_id, operation_type, entity_type, entity_id, revision, canonical_hash, payload_json, received_utc, sequence_number)

**Current State (Derived):**
- workers (worker_id PK, name, role, status, created, updated, deleted)
- hotspots (hotspot_id PK, name, township, lat, lon, created, updated, deleted)
- encounters (encounter_id PK, visit_date, worker_id FK, hotspot_id FK, services_json, created, updated, deleted)

**Device Management:**
- devices (device_id PK, device_name, worker_id FK, pairing_date, trust_status, lifecycle_state, certificate_generation, revoked, retired)
- pairing_codes (code_id PK, code_hash, device_id FK, worker_id FK, issued_utc, expires_utc, consumed, consumed_utc)
- certificates (certificate_id PK, device_id FK, generation, issued_utc, expires_utc, receipt_confirmed, revoked)
- renewal_grants (grant_id PK, device_id FK, issued_utc, expires_utc, claimed, claimed_utc, confirmed, confirmed_utc)

**Sync Metadata:**
- batches (batch_id PK, device_id FK, received_utc, operation_count, accepted_count, rejected_count, status)
- sync_status (device_id PK, last_sync_utc, last_accepted_sequence, last_accepted_operation_id)

**Backup Metadata:**
- backups (backup_id PK, created_utc, reason, snapshot_path, checksum, byte_size, verified, verification_result, entity_counts_json)
- backup_events (event_id PK, backup_id FK, event_utc, event_type, message)

### WAL Mode Configuration

- WAL mode enabled
- Checkpoint behavior: manual + periodic
- `-wal` and `-shm` file handling explicit
- Restart recovery tested

---

## Appendix C: Autonomy Level

**Level B - Autonomous Development**

Within approved work packages:
- ✅ Implement storage, enrollment, sync, reporting, backup services
- ✅ Write and run tests during development
- ✅ Commit, push, open PRs
- ✅ Make routine technical decisions (table names, function signatures, etc.)
- ✅ Debug and fix in-scope defects
- ✅ Create isolated test stores and fixtures

**Requires Owner Approval (Level C):**
- ❌ Changes to wire contracts (protocol v1, payload schema 6)
- ❌ Changes to QR pairing v1 or renewal v1 specifications
- ❌ APK changes or new enrollment methods
- ❌ Material architecture changes (separate storage boundary is approved)
- ❌ Security model changes
- ❌ Scope additions beyond 5 defined parts
- ❌ Off-computer backup procedure changes
- ❌ Protected merge to main

---

**Version History:**
- 1.0 (25 January 2027): Initial draft for owner approval

---

**Prepared by:** Claude Code  
**Date:** 25 January 2027  
**Version:** 1.0 - Draft awaiting owner approval
