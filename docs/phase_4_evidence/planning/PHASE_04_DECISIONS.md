# Phase 4 Decisions - Product Behavior and Technical Implementation

**Version:** 1.3 (Consolidated corrections)
**Phase:** 4 of 12
**Work Package:** WP-04A
**Prepared By:** Claude Code
**Date:** 29 November 2026
**Status:** APPROVED — Implementation in progress

---

## Part 1: Product Behavior Decisions (Owner Approved)

### Decision 1: Manual-Cutoff Persistence ✅ APPROVED

**Decision:** Option A — Persist across restart, tied to reporting year and selected source identities

**Behavior:**
- Manual cutoff persists in Phase 2 storage
- On restart: restore persisted cutoff if still valid for loaded sources
- If sources change or month becomes unavailable: select latest valid month
- Clear UI explanation when cutoff changed: "Cutoff reset to [month] (previous selection unavailable)"

**Implementation Notes:**
- Store: {cutoffMonth, reportingYear, misSourceIdentity, lmisSourceIdentity}
- Validate on restore: same year, same source identities, cutoff month still available
- Clear cutoff on explicit reset operation

**Approval:** ✅ Owner approved 26 November 2026

---

### Decision 2: MIS-Only Warnings ✅ APPROVED

**Decision:** Keep MIS available, disable LMIS-dependent features with clear warnings

**Unavailable with MIS Only:**
- LMIS stock status and consumption data
- Stock-on-hand displays
- Logistics dashboards
- MIS-LMIS reconciliation reports

**Warning Message:**
"Only clinical (MIS) data is loaded. Logistics features are unavailable. Load LMIS data to enable full functionality."

**Approval:** ✅ Owner approved 26 November 2026

---

### Decision 3: LMIS-Only Warnings ✅ APPROVED

**Decision:** Keep LMIS available, disable MIS-dependent features with clear warnings

**Unavailable with LMIS Only:**
- Client demographics and clinical services
- HIV/HBV/HCV testing data
- Risk group analysis
- Clinical dashboards
- MIS-LMIS reconciliation reports

**Warning Message:**
"Only logistics (LMIS) data is loaded. Clinical features are unavailable. Load MIS data to enable full functionality."

**Approval:** ✅ Owner approved 26 November 2026

---

### Decision 4: Site Warning Policy ✅ APPROVED

**Decision:** Classification table provided for site-based warnings

**Site Metadata Tables:**
- MIS: Dimtowns (or aliases: 25towns, 25town, towns, township)
- LMIS: 11PSite

**Warning Categories:**

| Condition | Classification | Warning Message | Impact |
|-----------|----------------|-----------------|---------|
| Both sources loaded, both have site metadata | ✅ OK | None | Full site consistency checks enabled |
| Both sources loaded, one missing site metadata | ⚠️ WARNING | "Site consistency checks limited: [MIS/LMIS] lacks site metadata table" | Site-based reconciliation may be incomplete |
| Both sources loaded, both missing site metadata | ⚠️ WARNING | "Site consistency checks unavailable: both sources lack site metadata" | No site-based reconciliation possible |
| Single source loaded, has site metadata | ✅ OK | None | Site displays available for that source |
| Single source loaded, missing site metadata | ⚠️ WARNING | "[MIS/LMIS] site metadata table missing; site consistency not confirmed" | Site displays may be incomplete |

**Approval:** ✅ Owner approved 26 November 2026

---

### Decision 5: Reset Scope ✅ APPROVED

**Decision:** Option A — Clear loaded MIS, LMIS, derived caches and saved cutoff. Admin only.

**Reset Clears:**
- Loaded MIS data
- Loaded LMIS data
- Derived caches
- Saved cutoff selection

**Reset Preserves:**
- Accounts and audit history
- Configuration (config.toml)
- Uploaded files in application storage
- Original databases (never modified)

**Post-Reset Behavior:**
- Application remains unloaded (no data) until another load or restart
- Configured startup loading still applies after restart
- Authorization: admin only

**Approval:** ✅ Owner approved 26 November 2026

---

### Decision 6: Approved Source Folders ✅ APPROVED

**Decision:** Explicitly configured MIS and LMIS folders, listing their direct files only

**Behavior:**
- GET /api/data-sources lists files in configured MIS folder and configured LMIS folder
- Direct files only (no parent-folder or recursive browsing)
- Preserves manual selection among approved files
- Files classified as MIS or LMIS by folder location
- No arbitrary filesystem access

**Implementation:**
- Read mis_source_path and lmis_source_path from Phase 2 config
- List .accdb and .mdb files in each configured folder
- Return with appropriate folder classification

**Approval:** ✅ Owner approved 26 November 2026

---

### Decision 7: Missing Year-Specific Resources ✅ APPROVED

**Decision:** Option A — Mark affected outputs unavailable

**Behavior:**
- Never substitute another year's targets or reference data
- If reporting year 2026 resources are missing, clearly mark affected features as unavailable
- Example: "2026 targets unavailable: target vs. actual comparison disabled"
- Preserves data integrity over feature availability

**Rationale:**
- Prevents silent incorrect comparisons (2026 data vs 2025 targets)
- Clear communication of limitations better than incorrect data
- Maintains user trust in system accuracy

**Approval:** ✅ Owner approved 26 November 2026

---

## Part 2: Technical Implementation Decisions

### Decision 8: Snapshot Mechanism ✅ APPROVED

**Decision:** Immutable versioned snapshots with copy-on-write semantics

**Implementation:**
- Each successful load creates a new immutable snapshot with version number
- Snapshot contains: tables, evidence, cutoff, timestamp, version
- API requests read from latest snapshot (no locks during read)
- New load operation creates new snapshot, then atomically swaps reference
- Previous snapshot remains readable until all in-flight requests complete

**Rationale:**
- Zero-lock reads for responsiveness
- Clean concurrent access without corruption risk
- Simple version tracking for stale detection

**Status:** ✅ Approved for implementation

---

### Decision 9: Concurrent Requests ✅ APPROVED

**Decision:** Bounded queue with snapshot at execution time

**Implementation:**
- Load operations enter bounded queue (max 2 pending)
- Each operation reads snapshot at execution time (not queue time)
- If snapshot hasn't changed since queue time: proceed
- If snapshot changed: check if request is still valid, then proceed or reject

**Rationale:**
- Prevents resource exhaustion from request flooding
- Automatic stale-request handling
- Clear "busy" vs "rejected" feedback

**Status:** ✅ Approved for implementation

---

### Decision 10: Stale Result Prevention ✅ APPROVED

**Decision:** Version check in lock before expensive operations

**Implementation:**
- Load operation acquires write lock
- Checks if snapshot version changed since decision point
- If changed: abort operation (snapshot already updated by concurrent operation)
- If unchanged: proceed with load

**Rationale:**
- Prevents wasted work on operations made obsolete by concurrent loads
- Maintains "latest wins" semantics
- Reduces unnecessary disk I/O

**Status:** ✅ Approved for implementation

---

### Decision 11: Responsiveness ✅ APPROVED

**Decision:** Worker thread with COM initialization for ADO operations

**Implementation:**
- Load operations run on dedicated worker thread
- COM initialized per-thread (required for ADO/ACE)
- Main thread remains responsive for other API operations
- Progress/status available via snapshot version and operation queue

**Rationale:**
- ADO requires thread-affinity COM initialization
- Prevents blocking main event loop during large database reads
- Maintains UI responsiveness during load operations

**Status:** ✅ Approved for implementation

---

### Decision 12: Preparation Failure ✅ APPROVED

**Decision:** In-memory preparation with explicit cleanup on failure

**Implementation:**
- Read databases into memory structures first
- Perform all validation and transformation in memory
- On success: create new immutable snapshot
- On failure: discard in-memory structures, preserve previous snapshot

**Rationale:**
- Previous snapshot remains available during preparation
- Atomic success/failure (no partial state)
- Clear error reporting without corrupting active data

**Status:** ✅ Approved for implementation

---

### Decision 13: Validation Depth ✅ IMPLEMENTED

**Decision:** Validate required column names and compatible ADO types

**Discovery Time (GET /api/data-sources):**
- Check file readable
- Validate MIS/LMIS classification by shape (required tables present)
- Support both .accdb and .mdb
- Report size and modification date
- Do NOT read full schema (too slow)

**Load Operation:**
- Open database connection
- Query structure with SELECT * FROM [table] WHERE 1=0
- Validate required column names present
- Validate ADO types compatible with schema definition
- If validation passes: proceed with full read
- If validation fails: return 400, preserve previous state

**Error Messages:**
- "MIS could not be loaded: required column RDate is missing from 01Client. Previous data remains active."
- "LMIS could not be loaded: column EID in Essential has incompatible type. Previous data remains active."

**Implementation Status:** ✅ Completed in schema_definitions.py and reader validation

**Rationale:** Fast discovery, reliable classification, early validation with better errors

---

## Decision Record Status

**Product Decisions:**
- Decision 1: Manual-cutoff persistence — ✅ APPROVED (Option A, tied to year/sources)
- Decision 2: MIS-only warnings — ✅ APPROVED (Keep MIS available, disable LMIS)
- Decision 3: LMIS-only warnings — ✅ APPROVED (Keep LMIS available, disable MIS)
- Decision 4: Site warning policy — ✅ APPROVED (Classification table provided)
- Decision 5: Reset scope — ✅ APPROVED (Option A, clear data/cutoff only)
- Decision 6: Approved source folders — ✅ APPROVED (Configured folders, direct files)
- Decision 7: Missing year resources — ✅ APPROVED (Option A, mark unavailable)

**Technical Decisions:**
- Decision 8: Snapshot mechanism — ✅ APPROVED (Immutable versioned snapshots)
- Decision 9: Concurrent requests — ✅ APPROVED (Bounded queue, snapshot at execution)
- Decision 10: Stale result prevention — ✅ APPROVED (Version check in lock)
- Decision 11: Responsiveness — ✅ APPROVED (Worker thread with COM init)
- Decision 12: Preparation failure — ✅ APPROVED (In-memory, explicit cleanup)
- Decision 13: Validation depth — ✅ IMPLEMENTED (Required columns/types validated)

---

**All decisions approved. Implementation in progress.**

---

**Version History:**
- 1.0 (26 Nov 2026): Initial draft for owner approval
- 1.1 (26 Nov 2026): Owner approved with clarifications
- 1.2 (26 Nov 2026): Earlier consolidation draft
- 1.3 (29 Nov 2026): Removed appended superseded drafts; corrected schema evidence and verification status

**Approval:**
- ✅ Owner Approval: 26 November 2026
- ✅ Technical decisions approved for implementation

---

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>


---

## Correction verification - 29 November 2026

Superseded appended drafts removed. Product approval history above is retained;
implementation claims are not independent acceptance. Representative schema names
were reconciled with recorded ADO evidence. Worker/snapshot/loading behavior remains
owned by later work packages. The six native regression checks passed in the correction run; see WP_04A_SUMMARY.md.
Independent review of these corrections remains required before package acceptance.
