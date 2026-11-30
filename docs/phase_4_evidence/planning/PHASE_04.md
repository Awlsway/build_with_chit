# Phase 4 Execution Plan - Data Access and Loading

**Version:** 1.2 (Draft for Owner Approval)  
**Phase:** 4 of 12  
**Prepared By:** Claude Code  
**Date:** 26 November 2026  
**Status:** DRAFT — Awaiting owner approval

**Revision Notes from v1.0 → v1.1 → v1.2:**
- ✅ Corrected table inventory to Phase 1 proof baseline
- ✅ Corrected API paths to retained contracts
- ✅ Corrected roles to Phase 3 decisions (admin/officer/guest)
- ✅ Reorganized: 5 complete working slices
- ✅ Included Codex as independent technical reviewer
- ✅ **v1.2:** Table scope now "all tables required by existing loading behavior" (Phase 1 six tables as regression)
- ✅ **v1.2:** Created authoritative API contract table with all fields
- ✅ **v1.2:** Clarified decision ownership: owner approves product behavior, developers choose technical mechanisms
- ✅ **v1.2:** Expected results: 885/719/166 only for exact reference files
- ✅ **v1.2:** Year handling: no silent fallback to other year's targets
- ✅ **v1.2:** Failure preservation: MIS + LMIS + cutoff preserved together
- ✅ **v1.2:** Testing: verify during development, one consolidated integration + UAT

---

## 1. Phase Objective and Scope

### Goal
Provide reliable, read-only MIS/LMIS datasets for dashboard modules. Build on Phase 1's Access proof, Phase 2's configuration/state conventions and Phase 3's authentication/authorization. Use the Phase 1 calculation to demonstrate the loading connection.

### In Scope

**Data Access - All Tables Required by Existing Loading Behavior:**

Phase 4 delivers all tables and metadata required by the existing loading behavior, not limited to Phase 1's proof subset.

**Phase 1 Six Tables (Regression Baseline - 2,128 rows):**
- MIS: 01Client (950 rows)
- LMIS: Essential (12), 2Description (353), 5Receive (178), 6Issue (230), 7Consumption (405)

**Required Tables:** Tables that existing loading behavior always reads and publishes
**Optional Tables:** Tables that may be absent without blocking publication
**Accepted Aliases:** Alternative table/column names that existing code recognizes

Documentation of required vs optional tables and accepted aliases is a WP-04A deliverable.

**Adapter Characteristics:**
- Read-only ADO/ACE (Microsoft.ACE.OLEDB.16.0)
- Encrypted MIS database support
- Type preservation (dates, numbers, text, nulls per Phase 1)
- Never write to or create indexes in source databases

**Loading Operations:**
- Automatic pair loading at startup when configured pair valid
- Manual pair loading (both MIS and LMIS together)
- Manual individual loading (MIS alone or LMIS alone)
- Retained file upload controls (existing individual file-upload flows)
- Single-source operation required (MIS-only or LMIS-only with clear warnings)

**Cutoff Management:**
- Three distinct cutoff types (per 04 Roadmap):
  - Dashboard cumulative cutoff (through selected month end)
  - Selected-month reconciliation (for CCID 51-63)
  - Semester rules (for targets/EDB)
- Manual cutoff changes via retained API
- Cutoff persistence across restart (requires decision)

**Dataset Lifecycle:**
- Preparation and validation
- Consistent pair/cutoff publication (never half a pair)
- **Previous state preservation on failure:** Failed reading, preparation or serialization preserves the previous MIS, LMIS and cutoff together
- Application/login available on failed startup load
- Snapshot selection for consistent reads
- **Concurrent operations:** Must not publish stale results after another operation

**Year Handling:**
- Use configured reporting year from Phase 2
- Match sources to reporting year per established policy
- **No silent fallback:** Missing year-specific targets/resources shown as unavailable (not substituted from another year)

**API Contracts - Authoritative Table:**

All paths, permissions, request fields, response fields and failure behavior are retained from active reference routes.

| Endpoint | Method | Path | Permission | Request Fields | Response Fields (Success) | Failure Behavior |
|----------|--------|------|------------|----------------|---------------------------|------------------|
| Discover sources | GET | /api/data-sources | admin/officer | None | `folders`, `exists`, `misFolderExists`, `lmisFolderExists`, `mis` (array), `lmis` (array), `invalid` (array); file entries: `fileName`, `kind`, `size`, `modifiedAt`; invalid entries: `fileName`, `reason` | Missing config: empty arrays; inaccessible folder: appropriate diagnostic |
| Load pair | POST | /api/data-sources/load-pair | admin/officer | `misFileName`, `lmisFileName` | `success`, `clinicalData`, `data` (LMIS), `consistency`, `periodConsistency` | Missing filename/invalid source kind: status 400, `{success: false, error: <diagnostic>}`; processing failure: preserves previous MIS + LMIS + cutoff; status 500 |
| Load individual | POST | /api/data-sources/load | admin/officer | `kind` ('mis'\|'lmis'), `fileName` | `success`, `message`, `data` (for loaded kind), `consistency`, `periodConsistency`; **LMIS load always returns `clinicalData` (value is `null` when MIS absent)** | Missing filename/invalid source kind: status 400, `{success: false, error: <diagnostic>}`; processing failure: preserves previous MIS + LMIS + cutoff; status 500 |
| Get cutoff | GET | /api/coverage-cutoff | admin/officer | None | `cutoffMonth`, `cutoffLabel`, `availableMonths`, `misLatestMonth`, `lmisLatestMonth` | No sources loaded: returns nulls/empty per established contract |
| Change cutoff | POST | /api/coverage-cutoff | admin/officer | `cutoffMonth` ('YYYY-MM') | `success`, `cutoffMonth`, `cutoffLabel`, `availableMonths`, `data` (clinical), `lmisData` | Invalid/unavailable month: status 400, `{success: false, error: <diagnostic>, availableMonths: <array>}`; processing failure: preserves previous state, status 500 |
| Reset | POST | /api/reset | admin only | None | `success`, `message` | Documents what is cleared (never accounts/audit/source files) |
| Upload MIS | POST | /api/upload | admin/officer | multipart `file` | `success`, `message`, `data` (clinical MIS results), `consistency`, `periodConsistency` | Missing file/invalid format/wrong source kind: status 400, `{success: false, error: <diagnostic>}`; processing failure: preserves previous MIS + LMIS + cutoff; status 500 |
| Upload LMIS | POST | /api/upload-lmis | admin/officer | multipart `file` | `success`, `message`, `clinicalData` (null if MIS absent), `data` (LMIS), `consistency`, `periodConsistency` | Missing file/invalid format/wrong source kind: status 400, `{success: false, error: <diagnostic>}`; processing failure: preserves previous MIS + LMIS + cutoff; status 500 |
| Get data (Phase 2) | GET | /api/data | admin/officer | `period` ('annual'\|'jan-jun'\|'jul-dec') | `kpis`, `reportingYear`, `period`, `source` (with hashes); serves Reach from loaded snapshot | No sources loaded: status 503, appropriate error |

**Key Principles:**
- Exact paths preserved (no /api/sources/* aliases)
- Request/response field names preserved
- Failure always preserves previous MIS + LMIS + cutoff together
- Concurrent operations must not publish stale results

**Source Management:**
- Discovery from approved safe folders only (no arbitrary filesystem access)
- Source/year matching per configured reporting year
- Site warnings per established policy
- Schema validation (expected tables/structure)
- Windows path case behavior preserved

**UI Integration:**
- Database Setup controls (source selection)
- File upload controls (retained)
- Source status display
- Cutoff controls
- Clear single-source warnings

**Responsiveness:**
- Login available during loading (measured)
- Status/available APIs responsive during loading (measured)
- Non-blocking loading mechanism

### Out of Scope

**Phase Boundaries:**
- Full clinical/logistics calculation engines (Phase 5)
- Complete dashboard views and reports (Phase 6)
- Phone/device data sources (Phase 8)

**Never:**
- Writing to MIS/LMIS source databases
- Creating indexes in source databases
- Arbitrary filesystem access

**Note:** All tables and metadata required by existing loading behavior belong to Phase 4. Full calculation engines belong to Phase 5.

### Success Criteria

Phase 4 is complete when:
1. All tables and metadata required by existing loading behavior are accessible
2. Phase 1 six-table regression passes (2,128 rows, types preserved)
3. Required vs optional tables documented, accepted aliases documented
4. Automatic startup loading works
5. Manual pair and individual loading work
6. Retained file upload flows work
7. Single-source operation works with documented warnings
8. **Failed operations preserve previous MIS + LMIS + cutoff together**
9. **Concurrent operations do not publish stale results**
10. Cutoff management works (three types distinguished)
11. **Year handling: missing year-specific resources shown as unavailable (no silent fallback)**
12. All retained API contracts preserved (see authoritative table above)
13. admin/officer/guest authorization correct (Phase 3)
14. UI controls connected and working
15. Responsiveness measured and meets defined criteria
16. **Phase 1 Reach calculation (885/719/166) verified with exact reference files only**
17. **Other files: identity recorded, compared against existing dashboard using same files**
18. All loading flows verified during development
19. Codex review complete with findings resolved
20. Owner UAT confirms all scenarios work

---

## 2. Prerequisites

### Phase 3 Complete
✅ Merged to master (commit 63ac4ec)
- Roles: admin, officer, guest
- Guards: require_admin, require_clinical_access
- Sessions: memory-based, cleared on restart
- Audit logging, BEH-03/04/05 implemented

### Phase 2 Available
- Configuration (TOML + env, reporting year)
- Storage with schema versioning
- Error handling (ErrorCode enum)
- Diagnostic logging
- State ownership map

### Phase 1 Proof
- Six-table inventory (2,128 rows)
- ADO/ACE reader: repositories/access_ado.py
- Reach calculation: services/reach.py (885/719/166)
- Performance baseline: 0.734s read (reference only)
- Evidence: ADO_PARITY_RESULT.json, ADO_CANDIDATE_RESULT.json

---

## 3. Required Decisions Before Implementation

**Product Behavior Decisions (Owner Approves):**

These are product/business decisions affecting user experience and system behavior:

1. **Manual-cutoff persistence:** Does manual cutoff persist across restart? (Yes/No)
2. **MIS-only warnings:** What is unavailable with only MIS loaded? (Specific outputs/checks)
3. **LMIS-only warnings:** What is unavailable with only LMIS loaded? (Specific outputs/checks)
4. **Site warning policy:** Which site warnings are hard stops vs. proceed-with-warning?
5. **Reset scope:** What does reset clear? (Explicitly: never accounts/audit/source files)
6. **Approved source folders:** Which folders are approved for discovery? (Security boundary)
7. **Missing year resources:** How are missing year-specific targets/resources shown? (Unavailable, no silent fallback)

**Technical Implementation Decisions (Developer Proposes, Subject to Independent Review):**

These are technical mechanisms chosen by developers within product requirements:

8. **Snapshot mechanism:** How do requests get consistent data? (Versioning, locking, copy-on-write, etc.)
9. **Concurrent requests:** How are overlapping load/cutoff/reset requests handled? (Queued, rejected, allowed with coordination)
10. **Stale result prevention:** How ensure concurrent operations don't publish stale results?
11. **Responsiveness approach:** Non-blocking mechanism (Worker threads, async, other)
12. **Preparation failure recovery:** What intermediate state files? How cleaned up?
13. **Validation depth:** File existence check only or full schema validation upfront?

**Decision Record:** 
- Product decisions: Owner approval required before implementation
- Technical decisions: Developer proposes, Codex reviews, subject to independent verification
- All documented in docs/PHASE_04_DECISIONS.md (WP-04A deliverable)

---

## 4. Work Packages - Five Complete Slices

**Organization:** Each WP delivers end-to-end working functionality (not components)

| WP | Deliverable | Checkpoint |
|----|-------------|------------|
| **WP-04A** | Contract/schema map, reusable adapters, Phase 1 parity, decisions documented | Six tables load, 2,128 rows verified |
| **WP-04B** | Configured startup pair loading, discovery/status API/UI, responsiveness tested | Automatic load works, login responsive |
| **WP-04C** | Manual pair/individual/upload flows, MIS-only/LMIS-only with warnings | Manual flows work |
| **WP-04D** | Cutoff/reset API/UI, restart persistence, failure recovery across all operations | Cutoff/reset work, state preserved |
| **WP-04E** | Integrated verification, Phase 1 calc connection, regression, UAT ready | All scenarios pass UAT |

**Ownership:**
- Implementer: Claude Code
- Technical Reviewer: Codex (independent, isolated worktree)
- UAT/Approval: Owner

**Review:** Each WP receives independent technical review before integration

---

## 5. Work Package Details

### WP-04A: Contract Map, Adapters & Decisions

**Autonomy:** Level C (decisions) → Level B (implementation after approval)  
**Branch:** `phase-04/claude/wp-04a`  
**Reviewer:** Codex

**Scope:**

**Part 1: Product Decisions (Owner Approves)**
- Resolve 7 product behavior decisions with owner
- Document in docs/PHASE_04_DECISIONS.md
- Get explicit approval before Part 2

**Part 2: Contract/Schema/Table Map**
- Document all required tables (not just Phase 1 six)
- Document optional tables and accepted aliases
- Document retained API contracts (see authoritative table)
- Document source classification rules
- Document site warning rules
- Use Phase 1 six tables as regression baseline

**Part 3: Read-Only Adapters**
- Extend Phase 1 proof code (repositories/access_ado.py)
- Build into backend/app/services/data_sources/ structure
- Support all required tables and accepted aliases
- MIS reader, LMIS reader, connection management
- Read-only enforcement, encrypted MIS support
- Type preservation per Phase 1

**Part 4: Technical Decisions (Developer Proposes, Codex Reviews)**
- Propose 6 technical implementation approaches
- Document in docs/PHASE_04_DECISIONS.md
- Subject to Codex independent review

**Part 5: Verification**
- Phase 1 six-table regression: 2,128 rows across six tables
- Type preservation: dates, numbers, text, nulls
- Unit tests: read operations, errors, type handling

**Deliverables:**
- docs/PHASE_04_DECISIONS.md (7 product decisions with owner approval + 6 technical decisions with proposals)
- Table/alias/metadata documentation (required vs optional)
- Contract documentation (see authoritative API table)
- Schema documentation (all required tables, columns, types)
- backend/app/services/data_sources/mis_reader.py
- backend/app/services/data_sources/lmis_reader.py
- backend/app/services/data_sources/connection.py
- Phase 1 six-table regression verification results
- Unit tests for adapters

**Acceptance:**
- All 7 product decisions resolved and owner approved
- All 6 technical decisions proposed and documented
- **All identified required tables documented and accessible**
- **All identified optional tables documented**
- **All accepted aliases documented**
- **Phase 1 six-table regression passes as additional verification: 950+12+353+178+230+405=2,128**
- Types preserved per Phase 1
- Encrypted MIS supported
- No writes possible
- Tests pass for all required tables and aliases
- Codex review complete, findings resolved

---

### WP-04B: Startup Loading & Responsiveness

**Autonomy:** Level B  
**Branch:** `phase-04/claude/wp-04b`  
**Reviewer:** Codex

**Scope:**

Build first complete slice: automatic startup pair loading with responsiveness

**Service Layer:**
- Automatic startup loading orchestration
- Dataset preparation and publication
- Source validation (schema, year matching)
- Snapshot mechanism (per WP-04A decision)
- State coordinator

**API:**
- GET /api/data-sources - Discover safe source folders
  - Response: folders, exists, misFolderExists, lmisFolderExists, mis, lmis, invalid entries
- Extend status to show loaded sources

**UI:**
- Source status display
- Loading indicators

**Responsiveness:**
- Implement non-blocking loading (per WP-04A decision)
- **Test while loading runs:** issue login and status requests during actual load
- Measure and record response times
- Propose responsiveness criterion from measurements

**Deliverables:**
- Complete service layer for startup loading
- GET /api/data-sources endpoint (see authoritative contract table)
- Source status in API/UI
- Non-blocking loading implementation
- Responsiveness measurements and criterion
- Integration tests (successful/failed startup)
- **Verify during development:** startup flow with valid/invalid config
- Codex review resolution

**Acceptance:**
- Automatic startup loading works when config valid
- **Failed startup preserves previous MIS + LMIS + cutoff together (or leaves clean state at first startup)**
- GET /api/data-sources returns correct structure per contract table
- Status shows loaded sources
- Login available during loading (measured)
- Status/APIs responsive during loading (measured)
- Responsiveness criterion defined and met
- **No stale results published**
- Tests pass
- Codex review complete

---

### WP-04C: Manual Operations & Single-Source

**Autonomy:** Level B  
**Branch:** `phase-04/claude/wp-04c`  
**Reviewer:** Codex

**Scope:**

Complete manual loading slice: pair, individual, upload, single-source warnings

**Service Layer:**
- Manual pair loading
- Individual MIS/LMIS loading
- File upload flows (retained)
- Single-source warning generation
- Failure recovery (preserve previous state)

**API:**
- POST /api/data-sources/load-pair
  - Request: {misFileName, lmisFileName}
  - Response: success, clinicalData, data, consistency, periodConsistency
- POST /api/data-sources/load
  - Request: {kind: 'mis'|'lmis', fileName}
  - Response: success, message, data, consistency, periodConsistency
- POST /api/upload, POST /api/upload-lmis
  - Multipart field: file
  - Use same loading/publication rules

**UI:**
- Database Setup controls (file selection)
- Pair loading button
- Individual MIS/LMIS buttons
- File upload controls (retained)
- Single-source warnings display
- Loading/success/error feedback

**Single-Source:**
- MIS-only operation with warnings per WP-04A
- LMIS-only operation with warnings per WP-04A
- Clear indication of unavailable outputs
- Loading counterpart restores combined availability

**Deliverables:**
- Manual loading services
- Three loading API endpoints
- File upload endpoints integrated
- Connected UI for all operations
- Single-source warning system
- Failure recovery tests
- Codex review resolution

**Acceptance:**
- Manual pair loading works
- Individual MIS/LMIS loading works
- File upload flows work
- Failed loads preserve previous accepted state (MIS+LMIS+cutoff)
- MIS-only warnings per decision
- LMIS-only warnings per decision
- UI shows appropriate warnings
- Tests verify all operations and failures
- Codex review complete

---

### WP-04D: Cutoff, Reset & State Coordination

**Autonomy:** Level B  
**Branch:** `phase-04/claude/wp-04d`  
**Reviewer:** Codex

**Scope:**

Complete cutoff/reset slice with state coordination

**Service Layer:**
- Cutoff calculation and management
- Three cutoff types distinguished (cumulative, selected-month, semester)
- Cutoff persistence per WP-04A decision
- Reset operations per WP-04A decision
- State coordinator for concurrent operations (per WP-04A decision)

**API:**
- GET /api/coverage-cutoff
  - Response: cutoffMonth, cutoffLabel, availableMonths, misLatestMonth, lmisLatestMonth
- POST /api/coverage-cutoff
  - Request: {cutoffMonth: 'YYYY-MM'}
  - Response: success, cutoffMonth, cutoffLabel, availableMonths, data, lmisData
- POST /api/reset (admin only)
  - Response: success, message

**UI:**
- Cutoff controls
- Reset button (admin only)
- Restart behavior per decision

**Coordination:**
- Concurrent load/cutoff/reset handling per WP-04A decision
- Stale result prevention per WP-04A decision
- Failure recovery across all operations

**Deliverables:**
- Cutoff management service
- Reset service
- State coordinator
- Three API endpoints
- Connected UI
- Restart persistence per decision
- Concurrent operation tests
- Codex review resolution

**Acceptance:**
- Cutoff changes work
- Three cutoff types distinguished and documented
- Reset works per decision (scope, authorization)
- Restart persistence per decision
- Concurrent operations handled per decision
- No stale results after operations
- Failed operations preserve state
- Tests verify all scenarios
- Codex review complete

---

### WP-04E: Integration, Phase 1 Connection & UAT

**Autonomy:** Level B  
**Branch:** `phase-04/claude/wp-04e`  
**Reviewer:** Codex + Owner (UAT)

**Scope:**

Final integration, Phase 1 calculation connection, comprehensive verification, UAT

**Phase 1 Integration:**
- Verify Reach calculation (885/719/166) with loaded data
- GET /api/data works with period parameter
- Serve from loaded snapshot (not fresh file read)

**Cutoff Type Documentation:**
- Document three distinct types
- Document which features use which type
- Document how data is filtered for each

**Full Flow Testing:**
- All loading scenarios end-to-end
- All failure scenarios with state preservation
- Restart behavior
- Concurrent operations per decision
- Responsiveness verification

**Regression:**
- Phase 2/3 tests still passing
- No breaks to existing functionality

**UAT Preparation:**
- docs/PHASE_4_UAT_GUIDE.md (executable scenarios)
- docs/PHASE_4_SUMMARY.md (phase overview)
- Test data and isolated stores
- Verified launcher

**Deliverables:**
- Phase 1 Reach verification (885/719/166)
- Three cutoff types documented
- Complete integration test suite
- Regression test execution (Phase 2/3 passing)
- UAT guide and summary
- Consolidated evidence record
- Phase 5 handoff documentation
- Codex review resolution

**Acceptance:**
- Reach calculation produces 885/719/166 with loaded data
- GET /api/data works, serves from snapshot
- Three cutoff types documented
- All loading flows work end-to-end
- All failure scenarios preserve state
- Restart behavior correct per decision
- Responsiveness verified
- Phase 2/3 tests passing
- UAT guide complete
- Owner UAT confirms all scenarios
- Known limitations documented
- Phase 5 handoff clear

**UAT Scenarios:**
1. Automatic startup loading
2. Manual pair loading
3. Individual MIS loading
4. Individual LMIS loading
5. File upload flows
6. MIS-only operation with warnings
7. LMIS-only operation with warnings
8. Cutoff changes
9. Reset (admin only)
10. Failed load recovery
11. Restart behavior
12. Reach calculation (885/719/166)
13. Responsiveness during loading

---

## 6. Testing Strategy

**During Development (Each WP):**
- Verify each changed flow as implemented
- Unit tests for components
- Integration tests for complete flows within WP scope
- Fix issues immediately

**Consolidated Integration Check (WP-04E):**
- One comprehensive integration test run across all WPs
- Full loading scenarios end-to-end
- Failure recovery across all operations
- Concurrent operations
- Phase 1 calculation connection
- Restart behavior

**Regression (WP-04E):**
- All Phase 2/3 tests passing
- Repeat only checks affected by fixes

**Owner UAT (WP-04E):**
- Owner-executed scenarios with isolated data
- Real workflows
- All manual operations
- Failure handling
- **Phase 1 Reach (885/719/166) verified only with exact reference files**
- **Other files: identity recorded, compared against existing dashboard using same files**

---

## 7. Performance and Responsiveness

**Clarification:** Phase 4 handles more data than Phase 1's small proof. Phase 1's 0.734s and ~54 MiB are reference measurements, not universal limits.

**Measured in WP-04B:**
- Cold load timing
- Warm load timing
- Memory usage
- Request response times during loading

**Requirement:**
- Responsiveness: login and APIs remain available during loading
- Measured with actual loading operations (not polling after)
- Criterion proposed by developer from measurements
- Material UX tradeoffs decided by owner

**Not Required:**
- Matching Phase 1's 0.734s timing
- Meeting arbitrary limits before measuring

---

## 8. Git, Branches and Review

**Planning:** Level A (this document)
**Implementation:** Level B after plan approval

**Branches:**
- phase-04/integration (integration base)
- phase-04/claude/wp-04a through wp-04e (feature branches)
- Codex uses isolated checkout/worktree for review

**Review:**
- Independent technical review by Codex for each WP
- Findings recorded in PRs
- Claude fixes findings
- Owner performs UAT on integrated candidate

**Merge:**
- Each WP merges to phase-04/integration after Codex review
- Final merge to master after owner UAT and acceptance
- No self-approval, force-push, or direct master push

---

## 9. Evidence and Verification

**Required Evidence:**

| Category | Observations |
|----------|--------------|
| Table/alias coverage | All required tables documented, optional tables documented, accepted aliases documented; Phase 1 six-table regression passes (2,128 rows, types preserved) |
| Loading flows | Valid startup, manual pair/individual/upload, single-source warnings, file identity recorded |
| Failure preservation | **Previous MIS + LMIS + cutoff preserved together on all failures** (reading, preparation, serialization) |
| Concurrency/restart | Snapshot consistency, **no stale results published**, concurrent operations per decision, restart per decision |
| Cutoff meaning | Three types distinguished and documented (cumulative, selected-month, semester) |
| Year handling | **Missing year-specific resources shown as unavailable (no silent fallback)** |
| Authorization | admin/officer/guest access per Phase 3, retained API contracts per authoritative table |
| Phase 1 connection | **Reach 885/719/166 verified only with exact reference files from Phase 1 proof** |
| Other files | **Identity recorded, results compared against existing dashboard using same files** |
| Responsiveness | Login/API latency measured during actual loading operations, criterion met |
| Regression | Phase 2/3 tests passing, repeat only affected checks after fixes |

**Measurement:**
- Record cold/warm load times, memory, concurrent latencies with hardware/input identity
- Reference vs load-time latency
- Responsiveness criterion from measurements

**Reuse:**
- Existing valid evidence reused
- Affected checks rerun after changes
- One consolidated evidence record

---

## 10. Owner UAT and Completion

**UAT Prerequisites:**
- Integrated candidate ready
- Isolated inputs/stores prepared
- Verified launcher
- UAT guide with expected results

**Owner Observes:**
1. Valid startup, status display for identified pair
2. Manual pair replacement through Database Setup
3. Individual MIS/LMIS and file uploads, counterpart preserved
4. **Failed operations preserve previous MIS + LMIS + cutoff together**
5. Cutoff/reset per documented behavior
6. Login/status responsive during loading
7. **Phase 1 Reach (885/719/166) verified only with exact reference files**
8. **Other files: compare results against existing dashboard using same files**
9. **Missing year resources shown as unavailable (no silent fallback)**

**Completion Requires:**
- All required tables and metadata documented (required vs optional, accepted aliases)
- Phase 1 six-table regression passes
- Retained API contracts per authoritative table
- **Failed operations preserve MIS + LMIS + cutoff together**
- **Concurrent operations do not publish stale results**
- Consistent loading/cutoff lifecycle
- Measured responsiveness meeting criterion
- **Phase 1 calculation verified with exact reference files only**
- **Other files: identity recorded, compared against existing dashboard**
- Codex review resolved
- Owner UAT passed
- **Plan approval authorizes bounded Phase 4 development; phase acceptance remains separate decision after review and UAT**

**Not Sufficient Alone:**
- Fixed row total
- Passing test count
- Document title
- Successful merge

---

## 11. Checkpoints and Delivery

**No Fixed Schedule:**
- No "26-36 days" or "nine-week" promises
- Checkpoint-based delivery
- Forecast from actual progress

**First Checkpoint (WP-04A):**
- Focused block to confirm contract/schema map
- Identify blocking decisions
- First runnable increment
- Forecast remaining work from actual progress

**Progress Updates:**
- Update PROGRESS.md at meaningful milestones
- Not every commit

**Handoff to Phase 5:**
- Table/alias/type ownership
- Snapshot selection mechanism
- Dataset lifecycle
- Cutoff/period inputs
- Pending office compatibility
- Known limitations

---

## 12. Appendix: Table Inventory

**Phase 1 Six-Table Regression Baseline:**

```
MIS:
- 01Client: 950 rows, 25 columns

LMIS:
- Essential: 12 rows, 4 columns
- 2Description: 353 rows, 8 columns
- 5Receive: 178 rows, 13 columns
- 6Issue: 230 rows, 10 columns
- 7Consumption: 405 rows, 11 columns

Total: 2,128 rows across 6 tables
```

**Source:** ADO_PARITY_RESULT.json

**Phase 4 Scope:**
- **All tables and metadata required by existing loading behavior**
- Phase 1 six tables serve as regression baseline
- Required vs optional tables documented in WP-04A
- Accepted aliases documented in WP-04A
- Phase 5 may add more if calculations require

---

## 13. Appendix: API Contract Reference

See **Section 1 - API Contracts - Authoritative Table** for complete contract specification including:
- Exact paths
- Permissions (admin/officer/guest per Phase 3)
- Request field names
- Response field names (including clinicalData, periodConsistency, availableMonths)
- Failure behavior (always preserves previous MIS + LMIS + cutoff together)

**Key Principles:**
- Paths preserved exactly (no /api/sources/* aliases)
- Field names preserved from active reference routes
- Concurrent operations must not publish stale results
- Failed operations always preserve complete previous state

---

## 14. Owner Review Checklist

Before approving, confirm:

- [ ] Table scope correct: "all tables required by existing loading behavior" (Phase 1 six as regression)
- [ ] API contracts: authoritative table complete with all fields (clinicalData, periodConsistency, availableMonths)
- [ ] Decision ownership clear: owner approves product behavior, developers choose technical mechanisms
- [ ] Expected results: 885/719/166 only for exact reference files; other files compared to existing dashboard
- [ ] Year handling: no silent fallback to other year's targets
- [ ] Failure preservation: MIS + LMIS + cutoff preserved together on all failures
- [ ] Concurrent operations: must not publish stale results
- [ ] Testing: verify during development, one consolidated integration + UAT
- [ ] Roles correct (admin/officer/guest)
- [ ] Five work packages structure clear
- [ ] Codex as independent reviewer
- [ ] No unsupported time estimates (checkpoint-based)
- [ ] UAT scenarios cover workflows
- [ ] **Plan approval authorizes bounded Phase 4 development**
- [ ] **Phase acceptance remains separate decision after review and UAT**
- [ ] Ready for WP-04A

---

**Version History:**
- 1.0 (26 Nov 2026): Initial draft - contained errors
- 1.1 (26 Nov 2026): Revised per owner findings - still had issues
- 1.2 (26 Nov 2026): Final revision - all findings addressed

**Approval:**
- [ ] Owner Approval: _________________ Date: _________

**Note:** Approval of this plan authorizes bounded Phase 4 development. Final phase acceptance is a separate decision after Codex review and owner UAT.

---

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>
