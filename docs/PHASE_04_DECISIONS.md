# Phase 4 Decisions - Product Behavior and Technical Implementation

**Version:** 1.1 (Owner Approved)  
**Phase:** 4 of 12  
**Work Package:** WP-04A  
**Prepared By:** Claude Code  
**Date:** 26 November 2026  
**Status:** APPROVED — Ready for implementation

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
- Validate on restore: same year, same source identities, month available
- If validation fails: use latest, log reason, show UI message

---

### Decision 2: MIS-Only Warnings ✅ APPROVED

**Decision:** Keep MIS-based clinical outputs available. Disable LMIS outputs and checks requiring both sources.

**Warning Message:**
"MIS loaded. LMIS is missing; logistics outputs and MIS–LMIS checks are unavailable."

**Behavior:**
- **Available:** All MIS-based clinical outputs (Reach, Coverage, clinical KPIs)
- **Unavailable:** LMIS logistics outputs, stock status, MIS-LMIS reconciliation
- **UI Treatment:** Keep unavailable sections visible with explanation rather than showing zero results
- Display clear warning in status area and affected dashboard sections

---

### Decision 3: LMIS-Only Warnings ✅ APPROVED

**Decision:** Keep LMIS-based logistics outputs available. Disable MIS outputs and checks requiring both sources.

**Warning Message:**
"LMIS loaded. MIS is missing; clinical outputs and MIS–LMIS checks are unavailable."

**Behavior:**
- **Available:** All LMIS-based logistics outputs (stock status, consumption, logistics KPIs)
- **Unavailable:** MIS clinical outputs, MIS-LMIS reconciliation
- **UI Treatment:** Keep unavailable sections visible with explanation rather than showing zero results
- Display clear warning in status area and affected dashboard sections

---

### Decision 4: Site Warning Policy ✅ APPROVED

**Classification:**

| Condition | Treatment | HTTP Status | Behavior |
|-----------|-----------|-------------|----------|
| **Missing site metadata or different MIS/LMIS sites** | Warning | 200 (load succeeds) | Load succeeds; warn user; do not claim site consistency was confirmed |
| **Missing optional tables** | Warning | 200 (load succeeds) | Load succeeds; identify affected outputs in warning |
| **Missing required columns/tables or incompatible types** | Block | 400 (validation error) | Block the replacement; retain previous accepted data; extra columns alone do not block |
| **Gaps in recorded months** | Warning | 200 (load succeeds) | Load succeeds; absence of records does not necessarily mean corruption |
| **Duplicate records** | Warning (where relevant) | 200 (load succeeds) | Preserve existing calculation rules; warn where relevant; do NOT automatically remove records or introduce new deduplication rules |
| **Corruption or unreadable required data** | Block | 500 (read failure) | Block the replacement; for individual questionable values, preserve existing handling and report limitations rather than silently dropping records |

**Key Principles:**
- Separate missing information (warnings) from failures preventing reliable reading (blocks)
- Validation errors (missing required schema) return 400
- Read/processing failures return 500
- Always preserve previous state when blocking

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

---

### Decision 7: Missing Year-Specific Resources ✅ APPROVED

**Decision:** Option A — Mark affected outputs unavailable

**Behavior:**
- Never substitute another year's targets or generic defaults
- Keep unrelated outputs working
- Clear message: "2024 targets not available; affected features unavailable"
- User must provide correct year resources or change reporting year in config

**Example:**
- Missing 2024 targets: target-based calculations unavailable
- Other outputs (Reach, Coverage without targets) remain available
- Clear indication of which features require missing resources

---

## Part 2: Technical Implementation Decisions (Approved)

### Decision 8: Snapshot Mechanism ✅ APPROVED

**Decision:** Immutable, versioned snapshots

**Implementation:**
- Each successful load/cutoff creates new snapshot with incremented version
- Snapshot contains: MIS data, LMIS data, cutoff, metadata, version number
- Immutable after publication
- **Each request captures one snapshot at its start and uses it throughout**
- Previous snapshot kept briefly during transition
- Garbage collection after all requests using old snapshot complete

**Rationale:** Guarantees consistency, simple concurrency, natural state preservation

---

### Decision 9: Concurrent Request Handling ✅ APPROVED

**Decision:** Bounded queue for modification requests

**Implementation:**
- Read requests: immediate from current snapshot
- Modification requests: queued and executed sequentially
- **Starting snapshot determined when operation begins execution** (not when queued)
- Queue depth limit: 5 pending (verify during implementation)
- Request timeout: 60 seconds in queue (verify during implementation)
- **Expired or cancelled queued operations must not later change data**
- Requests beyond limit: 503 "Service busy"

**Rationale:** Prevents races, bounded resources, reads never block

---

### Decision 10: Stale Result Prevention ✅ APPROVED

**Decision:** Version checking with check and publication inside same lock

**Implementation:**
- Atomic compare-and-swap: check current version, publish only if matches expected
- **Check and publication inside threading.Lock**
- Applies to: load operations, cutoff changes, reset, startup loading
- If version mismatch: discard draft, return error (caller can retry)

**Rationale:** Prevents lost updates, clear failure mode, coordinated state changes

---

### Decision 11: Responsiveness Approach ✅ APPROVED

**Decision:** Dedicated worker thread for ADO operations

**Implementation:**
- **Create, use and close ADO connections within worker thread**
- **Appropriate COM initialization in worker thread**
- Main FastAPI thread handles HTTP requests
- Communication via thread-safe queue
- Snapshot publication protected by threading.Lock
- **FastAPI normal request handling preserved; async/await not prohibited across application**

**Rationale:** ADO operations isolated, FastAPI responsive, COM threading requirements met

---

### Decision 12: Preparation Failure Recovery ✅ APPROVED

**Decision:** In-memory dataset preparation with explicit resource cleanup

**Implementation:**
- All preparation in memory (no intermediate dataset files)
- **Uploads can require protected temporary files** (file upload handling)
- **Cutoff persistence requires storage** (Phase 2 persistent state)
- On success: publish snapshot
- On failure: **explicitly close connections and clean temporary resources**
- Previous snapshot unchanged on failure

**Rationale:** Simple, fast, atomic, aligns with Phase 2 state ownership

---

### Decision 13: Validation Depth ✅ REVISED AND APPROVED

**Decision:** File existence + required column names and compatible types

**Discovery (GET /api/data-sources):**
- Check file existence
- Check file readable
- **Validate MIS/LMIS classification** (not just extension; verify file type)
- **Support both .accdb and .mdb**
- Report size and modification date
- Do NOT read full schema (too slow)

**Load Operation:**
- Open database connection
- **Validate required column names and compatible types** (not rough column counts)
- If validation passes: proceed with full read
- If validation fails: return 400, preserve previous state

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
- Decision 13: Validation depth — ✅ REVISED AND APPROVED (Required columns/types)

---

**All decisions approved. Implementation may proceed.**

---

**Version History:**
- 1.0 (26 Nov 2026): Initial draft for owner approval
- 1.1 (26 Nov 2026): Owner approved with clarifications

**Approval:**
- ✅ Owner Approval: 26 November 2026

---

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>

---

## Part 1: Product Behavior Decisions (Owner Approves)

These decisions define product behavior affecting user experience and system policy.

### Decision 1: Manual-Cutoff Persistence

**Question:** Does manually-changed cutoff persist across application restart?

**Context:**
- Automatic startup loading may load different sources with different available months
- User may have deliberately selected a specific cutoff month for their analysis
- Alternative: Always reset to latest available month on restart

**Options:**

**A. Manual cutoff persists across restart**
- PRO: User's deliberate choice is preserved
- PRO: Consistent with user expectation ("I set it, it stays")
- CON: After restart with different sources, persisted cutoff may be unavailable
- CON: Requires persistent storage of cutoff selection

**B. Manual cutoff resets to latest on restart**
- PRO: Always valid (latest month from newly loaded sources)
- PRO: Simpler implementation (no persistence needed)
- CON: User loses their deliberate selection
- CON: Unexpected behavior ("I set it yesterday, why did it change?")

**Recommendation:** Option A (persist across restart)
- Store manual cutoff selection in persistent state (Phase 2 storage)
- On restart: if persisted cutoff is available in newly loaded sources, use it; otherwise use latest
- Clear indication in UI when persisted cutoff is unavailable

**Owner Decision:** [ ] Approve A  [ ] Approve B  [ ] Other: _______________

---

### Decision 2: MIS-Only Warnings

**Question:** When only MIS is loaded (no LMIS), what is unavailable and what warnings should be shown?

**Context:**
- Single-source operation is required by Phase 4 scope
- Some features require both MIS and LMIS (e.g., MIS-LMIS reconciliation)
- Need clear user communication about limitations

**Required Owner Input:**
- Which specific outputs/checks are unavailable with MIS only?
- Which dashboard sections should be hidden/disabled?
- What warning message should be displayed?

**Example Unavailable Features (Confirm/Revise):**
- LMIS stock status
- LMIS consumption data
- MIS-LMIS reconciliation reports
- Stock-on-hand displays
- Logistics dashboards

**Example Warning Message (Confirm/Revise):**
"Only clinical (MIS) data is loaded. Logistics features are unavailable. Load LMIS data to enable full functionality."

**Owner Decision:**
- [ ] Approve example list and message
- [ ] Provide specific unavailable features: _______________
- [ ] Provide specific warning message: _______________

---

### Decision 3: LMIS-Only Warnings

**Question:** When only LMIS is loaded (no MIS), what is unavailable and what warnings should be shown?

**Context:**
- Similar to Decision 2, but for LMIS-only operation
- Clinical features require MIS data

**Required Owner Input:**
- Which specific outputs/checks are unavailable with LMIS only?
- Which dashboard sections should be hidden/disabled?
- What warning message should be displayed?

**Example Unavailable Features (Confirm/Revise):**
- Clinical data dashboards (Reach, Coverage, etc.)
- Client-level clinical analysis
- MIS-LMIS reconciliation reports
- Clinical KPIs

**Example Warning Message (Confirm/Revise):**
"Only logistics (LMIS) data is loaded. Clinical features are unavailable. Load MIS data to enable full functionality."

**Owner Decision:**
- [ ] Approve example list and message
- [ ] Provide specific unavailable features: _______________
- [ ] Provide specific warning message: _______________

---

### Decision 4: Site Warning Policy

**Question:** Which site warnings are hard stops (block loading) vs. proceed-with-warning?

**Context:**
- Source validation may detect various issues (missing metadata, schema mismatches, etc.)
- Some issues prevent reliable operation; others are informational
- Need policy for each type of warning

**Common Site Warning Types:**
1. Missing site metadata (site names, regions, etc.)
2. Schema version mismatch (unexpected table structure)
3. Missing optional tables
4. Date range gaps (missing months in data)
5. Duplicate records detected
6. Invalid/corrupted records

**Required Owner Input:**
For each warning type above, classify as:
- **Hard stop:** Block loading, show error, require fix
- **Warning:** Allow loading, show warning, user proceeds
- **Info:** Log only, no user warning

**Owner Decision:**
1. Missing site metadata: [ ] Hard stop  [ ] Warning  [ ] Info
2. Schema version mismatch: [ ] Hard stop  [ ] Warning  [ ] Info
3. Missing optional tables: [ ] Hard stop  [ ] Warning  [ ] Info
4. Date range gaps: [ ] Hard stop  [ ] Warning  [ ] Info
5. Duplicate records: [ ] Hard stop  [ ] Warning  [ ] Info
6. Invalid/corrupted records: [ ] Hard stop  [ ] Warning  [ ] Info

Additional warnings to consider: _______________

---

### Decision 5: Reset Scope

**Question:** What does the reset operation clear?

**Context:**
- Reset provides way to clear loaded data
- Must define exactly what is cleared
- Must never clear: accounts, audit log, source files

**Options:**

**A. Reset clears: loaded MIS + LMIS data + cutoff selection**
- Leaves: accounts, audit log, source files, configuration
- Authorization: admin only

**B. Reset also clears: source file uploads in application storage**
- In addition to option A, removes uploaded MIS/LMIS files from app storage
- Does NOT delete original source files outside app
- Authorization: admin only

**Recommendation:** Option A
- Clear loaded datasets and cutoff
- Preserve uploaded files (they're user data)
- User can explicitly delete uploaded files through separate operation if needed

**Owner Decision:** [ ] Approve A  [ ] Approve B  [ ] Other: _______________

---

### Decision 6: Approved Source Folders

**Question:** Which folders are approved for source discovery?

**Context:**
- GET /api/data-sources must list "safe approved folders"
- Cannot allow arbitrary filesystem access
- Need explicit security boundary

**Options:**

**A. Only configured source paths from config.toml**
- Discovery returns only the configured MIS and LMIS paths
- Most restrictive, most secure
- Simplest to implement

**B. Configured paths + their parent directories**
- Allows browsing one level up from configured location
- Enables selection of sibling folders
- More flexible for user

**C. Configured source root directories**
- Define explicit "source root" in config
- Allow browsing any subfolder within that root
- Most flexible, requires careful path validation

**Recommendation:** Option A for Phase 4
- Only configured source paths discoverable
- User can update config.toml to point to different locations
- Prevents accidental exposure of filesystem structure

**Owner Decision:** [ ] Approve A  [ ] Approve B  [ ] Approve C  [ ] Other: _______________

---

### Decision 7: Missing Year-Specific Resources

**Question:** How are missing year-specific targets/resources shown?

**Context:**
- Targets, EDB templates may be year-specific
- Configured reporting year may not have matching resources
- Must not silently use another year's data

**Options:**

**A. Show as unavailable, block affected features**
- Features requiring missing resources are disabled
- Clear message: "2024 targets not available"
- User must provide correct year resources or change reporting year

**B. Show as unavailable, allow fallback to most recent**
- Warn user: "2024 targets not found, using 2023 targets"
- User explicitly approves fallback
- Requires explicit user action, not automatic

**C. Show as unavailable, provide defaults**
- Use generic/default values when year-specific missing
- Clear indication that defaults are in use

**Recommendation:** Option A
- No silent fallback or substitution
- Missing resources shown as unavailable
- Clear diagnostic message indicating which year's resources are missing
- User must provide correct resources or change configuration

**Owner Decision:** [ ] Approve A  [ ] Approve B  [ ] Approve C  [ ] Other: _______________

---

## Part 2: Technical Implementation Decisions (Developer Proposes)

These are technical mechanisms chosen by developers within product requirements. Subject to Codex independent review.

### Decision 8: Snapshot Mechanism

**Question:** How do requests get consistent data during concurrent access?

**Developer Proposal:** Version-numbered immutable snapshots

**Approach:**
- Each successful load/cutoff change creates new snapshot with incremented version number
- Snapshot contains: MIS data, LMIS data, cutoff, metadata
- Snapshots are immutable after creation
- Requests always use latest published snapshot version
- Previous snapshot kept in memory briefly during transition
- Old snapshots garbage collected after all active requests complete

**Rationale:**
- Guarantees consistency: each request sees complete consistent state
- Simple concurrency: no locks needed for reads
- Previous state naturally preserved during load attempts
- Aligns with Phase 2 state ownership (memory-based, cleared on restart)

**Alternative Considered:** Read-write locks
- Rejected: more complex, potential deadlocks, harder to reason about

**Codex Review:** Subject to independent verification

---

### Decision 9: Concurrent Request Handling

**Question:** How are overlapping load/cutoff/reset requests handled?

**Developer Proposal:** Queue concurrent modification requests

**Approach:**
- Read requests (GET /api/data-sources, GET /api/coverage-cutoff, GET /api/data): proceed immediately from current snapshot
- Modification requests (load, cutoff change, reset): queued and executed sequentially
- First modification request starts immediately
- Subsequent requests wait in queue
- Queue depth limit: 5 pending requests (reject beyond that with 503 "Service busy")
- Request timeout: 60 seconds in queue

**Rationale:**
- Prevents race conditions in state updates
- Simple to implement and reason about
- Prevents resource exhaustion (bounded queue)
- Reads never block (use snapshot)

**Alternative Considered:** Reject concurrent modifications
- Rejected: poor UX (user gets arbitrary error based on timing)

**Codex Review:** Subject to independent verification

---

### Decision 10: Stale Result Prevention

**Question:** How ensure concurrent operations don't publish stale results?

**Developer Proposal:** Atomic snapshot publication with version check

**Approach:**
- Each snapshot has monotonically increasing version number
- During load/cutoff preparation: work on draft (not published)
- Before publishing: check current published version
- Publish only if current version matches expected (no intervening publication)
- If version mismatch (another operation published first): discard draft, return error
- Caller can retry with fresh context

**Rationale:**
- Prevents "lost update" problem
- Simple compare-and-swap semantics
- Clear failure mode (retry with current state)
- Works with Decision 9 (queued requests already serialized)

**Codex Review:** Subject to independent verification

---

### Decision 11: Responsiveness Approach

**Question:** What non-blocking mechanism for loading operations?

**Developer Proposal:** Python threading with thread-safe queue

**Approach:**
- Main FastAPI application runs on main thread (handles HTTP requests)
- Loading operations execute on background worker thread
- Communication via thread-safe queue (Python queue.Queue)
- Snapshot publication protected by threading.Lock
- Worker thread sleeps when no operations pending
- FastAPI async/await NOT used (complicates ADO/pyodbc integration)

**Rationale:**
- FastAPI continues handling login/status requests during load
- Python threading sufficient for I/O-bound operations (database reads)
- pyodbc/ADO not async-native (would require complex wrapping)
- Thread-safe queue provides simple communication
- Minimal change to existing synchronous proof code

**Alternative Considered:** asyncio with run_in_executor
- Rejected: more complex, no clear benefit for I/O-bound ADO operations

**Codex Review:** Subject to independent verification

---

### Decision 12: Preparation Failure Recovery

**Question:** What intermediate state files? How cleaned up?

**Developer Proposal:** No intermediate files; in-memory only

**Approach:**
- All preparation happens in memory (read from source, validate, build structures)
- No intermediate files written during preparation
- On success: publish immutable snapshot to memory
- On failure: discard in-memory draft, previous snapshot unchanged
- No cleanup needed (memory freed by garbage collector)

**Rationale:**
- Simpler: no file I/O management
- Faster: no disk writes during preparation
- Atomic: either complete snapshot or nothing
- Phase 2 state ownership: datasets are memory-based (cleared on restart)
- No orphaned files to clean up

**Alternative Considered:** Write intermediate files
- Rejected: adds complexity, slower, no clear benefit

**Codex Review:** Subject to independent verification

---

### Decision 13: Validation Depth

**Question:** File existence check only or full schema validation upfront?

**Developer Proposal:** File existence + basic schema validation upfront

**Approach:**
- On source discovery (GET /api/data-sources):
  - Check file existence
  - Check file is readable (can open)
  - Check file is Access database (.accdb)
  - Report size and modification date
  - Do NOT read full schema (too slow)
  
- On load operation (POST /api/data-sources/load-pair, etc.):
  - Open database connection
  - Check required tables exist
  - Validate basic schema (table names, rough column count)
  - If validation passes: proceed with full read
  - If validation fails: return 400 with diagnostic, preserve previous state

**Rationale:**
- Discovery must be fast (called frequently from UI)
- Full schema check too expensive for discovery
- Load-time validation catches issues before spending time on full read
- Early validation provides better error messages
- Validation failures return 400 (not 500): they're user-correctable

**Alternative Considered:** Full schema validation on discovery
- Rejected: too slow, bad UX for file browser

**Codex Review:** Subject to independent verification

---

## Decision Record Status

**Product Decisions (Owner Approval Required):**
- Decision 1: Manual-cutoff persistence — ⏳ Pending
- Decision 2: MIS-only warnings — ⏳ Pending
- Decision 3: LMIS-only warnings — ⏳ Pending
- Decision 4: Site warning policy — ⏳ Pending
- Decision 5: Reset scope — ⏳ Pending
- Decision 6: Approved source folders — ⏳ Pending
- Decision 7: Missing year resources — ⏳ Pending

**Technical Decisions (Developer Proposed, Subject to Codex Review):**
- Decision 8: Snapshot mechanism — ✅ Proposed (version-numbered immutable snapshots)
- Decision 9: Concurrent requests — ✅ Proposed (queue modifications, reads immediate)
- Decision 10: Stale result prevention — ✅ Proposed (atomic publication with version check)
- Decision 11: Responsiveness — ✅ Proposed (Python threading with thread-safe queue)
- Decision 12: Preparation failure — ✅ Proposed (in-memory only, no intermediate files)
- Decision 13: Validation depth — ✅ Proposed (existence + basic schema upfront)

---

## Next Steps

1. **Owner reviews and approves product decisions (1-7)**
2. **Codex reviews technical decisions (8-13) during WP-04A review**
3. **Implementation proceeds after owner approval**

---

**Version History:**
- 1.0 (26 Nov 2026): Initial draft for owner approval

**Approval:**
- [ ] Owner Approval of Product Decisions (1-7): _________________ Date: _________

---

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>
