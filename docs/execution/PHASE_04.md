# Phase 4 Execution Plan - Data Access and Loading

**Version:** 1.0 (Draft for Owner Approval)  
**Phase:** 4 of 12  
**Prepared By:** Claude Code  
**Date:** 26 November 2026  
**Status:** DRAFT — Awaiting owner approval

---

## 1. Phase Objective and Scope

### Goal
Provide reliable, read-only MIS/LMIS datasets for dashboard modules. Build on Phase 1's Access proof, Phase 2's configuration/state conventions and Phase 3's authentication/authorization. Use the Phase 1 calculation to demonstrate the loading connection without depending on unfinished Phase 5 engines.

### In Scope
- **Read-only MIS/LMIS adapters** using proved ADO/ACE technology
- **Source discovery and validation** (configured paths, year matching)
- **Automatic loading at startup** when configured pair is valid
- **Manual loading options** (pair loading, individual MIS/LMIS loading)
- **Cutoff management** (dashboard cumulative cutoff, selected-month reconciliation)
- **Dataset lifecycle** (preparation, publication, invalidation on reload)
- **Source status and warnings** (site warnings, missing source diagnostics)
- **Loading service coordination** (consistent pair/cutoff publication)
- **APIs and guards** for source discovery, loading, status, cutoff and reset
- **Connected source-selection controls** in retained UI
- **Failure recovery** (preserve previous accepted state on failed loads)
- **Responsiveness verification** during loading operations

### Out of Scope (Later Phases or Never)
- Full clinical/logistics calculation engines (Phase 5)
- Complete dashboard views and reports (Phase 6)
- Clinical record editing or MIS/LMIS source writes (Never - read-only)
- Importing old demo data (use isolated test data)
- Creating indexes in source databases (Never)
- Phone/device data sources (Phase 8)

### Success Criteria
Phase 4 is complete when:
1. MIS/LMIS sources can be loaded automatically at startup
2. Manual loading (pair and individual) works with proper state management
3. Failed loads preserve previous accepted state
4. Cutoff management works with documented semantics
5. Source status/warnings provide clear diagnostics
6. Phase 1 calculation works with loaded datasets
7. Responsiveness during loading verified (login/APIs remain available)
8. Owner UAT confirms ready for Phase 5
9. All Phase 2/3 behavior preserved

---

## 2. Prerequisites and Dependencies

### Phase 3 Completion
✅ **Met:** Phase 3 merged to master on 26 November 2026 (commit 63ac4ec)

**Available from Phase 3:**
- Complete identity and session management
- Role-based authorization (admin/officer/assistant)
- First-admin setup
- Audit logging

**Available from Phase 2:**
- Configuration system (TOML + env, reporting year)
- Storage with schema versioning
- Authentication guards
- Error handling (ErrorCode enum)
- Diagnostic logging with secret redaction

**Available from Phase 1:**
- ADO/ACE Access reader proof (2,128 rows, parity confirmed)
- Representative calculation (885/719/166 matches)
- Performance baseline (0.734s encrypted read)

### Reference Documents
- ✅ 04_Migration_Roadmap.md Phase 4 section (lines 278-377)
- ✅ 03_Target_Architecture.md (data layer, section 4)
- ✅ 02_Existing_Heart.md (baseline loading behavior)
- ✅ 08_Cross_Cutting_Behaviors.md (source handling, errors)
- ✅ Phase 1 evidence (ADO reader, source validation)

### Required Decisions Before Implementation

**Must be resolved and documented before WP-04A begins:**

1. **Manual-cutoff persistence:** Does manual cutoff persist across restart?
2. **Concurrent load behavior:** How are concurrent load/cutoff requests handled?
3. **Dataset snapshot selection:** How do requests select the current consistent snapshot?
4. **Stale cache avoidance:** How are stale results/caches prevented after reload?
5. **Source/year matching policy:** How is reporting year matched to sources?
6. **Missing year-specific resources:** How are missing targets/resources handled?
7. **MIS-only operation:** Supported? What limitations/warnings?
8. **LMIS-only operation:** Supported? What limitations/warnings?
9. **Site warning policy:** Which warnings are hard stops vs. proceed-with-warning?
10. **Responsiveness approach:** Worker threads, async, or other mechanism?
11. **Preparation failure:** What state is preserved? What diagnostics provided?
12. **Reset behavior:** What does "reset" clear? How is it authorized?

---

## 3. Work Packages and Implementation Plan

### Work Package Breakdown

| WP ID | Component | Scope | Estimated Effort |
|-------|-----------|-------|------------------|
| WP-04A | Decisions and Contracts | Resolve 12 decisions, document loading contracts and cutoff semantics | 2-3 days |
| WP-04B | Read-Only Access Adapters | Build ADO/ACE adapters for 6 tables, preserve types/dates/nulls | 3-4 days |
| WP-04C | Source Discovery and Validation | Configured paths, year matching, schema validation | 2-3 days |
| WP-04D | Loading Service Core | Dataset preparation, pair/cutoff publication, lifecycle management | 4-5 days |
| WP-04E | Manual Loading and Reset | Individual MIS/LMIS loading, reset, failure recovery | 3-4 days |
| WP-04F | APIs and Guards | Source discovery, loading, status, cutoff endpoints with authorization | 3-4 days |
| WP-04G | UI Integration | Source selection controls, status display, cutoff controls | 3-4 days |
| WP-04H | Responsiveness and Performance | Verify non-blocking loading, measure timings | 2-3 days |
| WP-04I | Integration and Testing | Full loading flows, failure cases, restart, Phase 1 calc connection | 3-4 days |
| WP-04J | UAT Preparation | Documentation, UAT guide, handoff to Phase 5 | 1-2 days |

**Total Estimated Duration:** 26-36 days (single developer, sequential work)

### Implementation Order and Dependencies

```
WP-04A (Decisions) → Must complete before implementation
    ↓
WP-04B (Access Adapters) → Foundation for all data operations
    ↓
WP-04C (Discovery/Validation) → Can validate sources
    ↓
WP-04D (Loading Service) → Core loading logic
    ↓
WP-04E (Manual Loading) → Extends core with manual operations
    ↓
WP-04F (APIs) → Expose services through authorized endpoints
    ↓
WP-04G (UI Integration) → Connect retained controls
    ↓
WP-04H (Responsiveness) → Verify performance characteristics
    ↓
WP-04I (Integration) → Full flow verification
    ↓
WP-04J (UAT) → Final verification
```

**Key Dependencies:**
- Access adapters (WP-04B) needed before any loading can work
- Loading service (WP-04D) needed before manual operations (WP-04E)
- APIs (WP-04F) needed before UI integration (WP-04G)
- All components needed before responsiveness verification (WP-04H)

---

## 4. Work Package Details

### WP-04A: Decisions and Contracts (NEW)

**Implementer:** Claude Code (proposes) + Owner (decides)  
**Reviewer:** Owner  
**Autonomy:** Level C (requires owner approval for each decision)  
**Branch:** `phase-04/claude/wp-04a`

**Scope:**
- Resolve all 12 required decisions with owner
- Document loading contracts (automatic, pair, individual)
- Document cutoff semantics (cumulative vs. selected-month vs. semester)
- Document source/year matching policy
- Document failure recovery behavior
- Document responsiveness approach
- Create decision record document

**Deliverables:**
- `docs/PHASE_04_DECISIONS.md` - All loading/cutoff/concurrency decisions
- `docs/PHASE_04_LOADING_CONTRACTS.md` - Detailed loading behavior contracts
- Decision on manual-cutoff persistence
- Decision on concurrent request handling
- Decision on snapshot selection mechanism
- Decision on source/year matching
- Decision on MIS-only/LMIS-only support
- Decision on site warning policy
- Decision on responsiveness mechanism

**Acceptance Criteria:**
- All 12 decisions explicitly resolved and documented
- Loading contracts cover automatic, pair, and individual operations
- Cutoff semantics documented (3 types: cumulative, selected-month, semester)
- Failure recovery behavior specified
- Responsiveness approach selected and justified
- Owner has approved all decisions
- Decision documents committed to docs/

**Key Decisions Required:**
1. Manual-cutoff persistence across restart
2. Concurrent load/cutoff request handling
3. Dataset snapshot selection by requests
4. Stale cache avoidance after reload
5. Source/year matching policy
6. Missing year-specific resources handling
7. MIS-only operation support/limitations
8. LMIS-only operation support/limitations
9. Site warning policy (hard-stop vs. warning)
10. Responsiveness mechanism selection
11. Preparation failure state preservation
12. Reset behavior and authorization

---

### WP-04B: Read-Only Access Adapters

**Implementer:** Claude Code  
**Reviewer:** Owner  
**Autonomy:** Level B (autonomous within approved contracts)  
**Branch:** `phase-04/claude/wp-04b`

**Scope:**
- Build ADO/ACE adapters for 6 MIS/LMIS tables
- Preserve Phase 1 proof code where valid
- Maintain types, dates, nulls, aliases from 08 schema metadata
- Never write to or create indexes in source databases
- Handle encrypted MIS databases
- Provide consistent table/column access interface

**Tables to Support:**
- MIS: 01Client, 02IService, 03FService, 04PService
- LMIS: 01RegLMIS, 02TransLMIS

**Deliverables:**
- `backend/app/repositories/access_adapter.py` - ADO/ACE connection management
- `backend/app/repositories/mis_repository.py` - MIS table readers
- `backend/app/repositories/lmis_repository.py` - LMIS table readers
- Read-only connection enforcement
- Type preservation (dates, numbers, text, nulls)
- Password-protected MIS handling
- Connection pooling/resource management
- Unit tests for adapter functionality

**Acceptance Criteria:**
- All 6 tables readable with correct types
- Phase 1 parity maintained (2,128 rows total)
- No writes to source databases
- No index creation in source databases
- Encrypted MIS databases supported
- Missing/null values preserved correctly
- Connection errors handled with diagnostics
- Performance comparable to Phase 1 (0.734s baseline)
- Tests cover read operations, errors, type preservation

**Technical Approach:**
- Reuse Phase 1 ADO proof code
- Use Microsoft.ACE.OLEDB.16.0 provider
- Read-only connection mode enforced
- Preserve Phase 1 date/type handling

---

### WP-04C: Source Discovery and Validation

**Implementer:** Claude Code  
**Reviewer:** Owner  
**Autonomy:** Level B  
**Branch:** `phase-04/claude/wp-04c`

**Scope:**
- Discover sources from configured paths
- Validate MIS/LMIS file existence and accessibility
- Check schema version and required tables
- Match source to reporting year per WP-04A decisions
- Generate site warnings per WP-04A policy
- Validate path case sensitivity (Windows behavior)
- Handle missing, partial, or invalid configurations

**Deliverables:**
- `backend/app/services/sources/discovery.py` - Source discovery logic
- `backend/app/services/sources/validation.py` - Schema validation
- `backend/app/services/sources/year_matcher.py` - Source/year matching
- Schema version checking (use 08 metadata)
- Required table existence checks
- Site warning generation
- Configuration validation
- Unit tests for discovery and validation

**Acceptance Criteria:**
- Configured source paths discovered correctly
- File existence and accessibility validated
- Schema version checked against expected structure
- Source/year matching works per WP-04A decision
- Site warnings generated per WP-04A policy
- Windows path case behavior preserved
- Missing configuration handled with clear diagnostics
- Invalid paths rejected with helpful errors
- Tests cover valid/invalid/missing/partial configurations

**Configuration Integration:**
- Use Phase 2 configuration system
- Read MIS/LMIS paths from config.toml
- Use configured reporting year
- Validate before attempting load

---

### WP-04D: Loading Service Core

**Implementer:** Claude Code  
**Reviewer:** Owner  
**Autonomy:** Level B  
**Branch:** `phase-04/claude/wp-04d`

**Scope:**
- Coordinate automatic loading at startup
- Prepare datasets (read, validate, cache/index as needed)
- Publish pair and cutoff consistently
- Manage dataset lifecycle (memory vs persistent per Phase 2)
- Handle preparation failures (preserve previous state)
- Coordinate concurrent access per WP-04A decisions
- Support Phase 1 calculation with consistent snapshots

**Deliverables:**
- `backend/app/services/loading/loader.py` - Core loading orchestration
- `backend/app/services/loading/dataset.py` - Dataset lifecycle management
- `backend/app/services/loading/cutoff.py` - Cutoff calculation and management
- Automatic startup loading
- Pair publication (atomic/consistent)
- Dataset snapshot selection
- Preparation failure recovery
- State preservation on failed loads
- Unit and integration tests

**Acceptance Criteria:**
- Automatic loading works at startup when config valid
- Pair published consistently (not half a pair)
- Cutoff calculated and published with pair
- Failed loads preserve previous accepted state
- Concurrent requests handled per WP-04A decision
- Dataset snapshots selected consistently
- Phase 1 calculation works with loaded data
- Missing/invalid config leaves app/login available
- Tests cover successful loads, failures, restart, concurrent access

**Key Behaviors (from 04 Roadmap):**
- Never publish half a pair
- Preserve previous state on failure
- Application/login available on failed startup load
- Support configured automatic loading
- Provide consistent snapshots to consumers

---

### WP-04E: Manual Loading and Reset

**Implementer:** Claude Code  
**Reviewer:** Owner  
**Autonomy:** Level B  
**Branch:** `phase-04/claude/wp-04e`

**Scope:**
- Manual pair loading (both MIS and LMIS together)
- Individual MIS loading (preserve other source if present)
- Individual LMIS loading (preserve other source if present)
- Manual cutoff changes
- Reset operation (clear loaded data)
- Failure recovery for manual operations
- Authorization per Phase 3 access matrix

**Deliverables:**
- `backend/app/services/loading/manual_loader.py` - Manual loading operations
- `backend/app/services/loading/reset.py` - Reset operations
- Pair loading support
- Individual source loading support
- Manual cutoff persistence per WP-04A decision
- Reset with authorization
- Failure recovery for all operations
- Unit and integration tests

**Acceptance Criteria:**
- Manual pair loading works (both sources together)
- Individual MIS loading works (preserves LMIS if present)
- Individual LMIS loading works (preserves MIS if present)
- Manual cutoff changes work per WP-04A decision
- Reset clears data per WP-04A decision
- Failed manual loads preserve previous state
- Authorization enforced (admin/officer only)
- Clear diagnostics on missing sources
- Tests cover all load types, failures, partial states

**Key Behaviors (from 04 Roadmap):**
- Preserve all existing loading options
- Individual load publishes with retained other source
- Manual cutoff persistence per decision
- Failed replacement retains previous state

---

### WP-04F: APIs and Guards

**Implementer:** Claude Code  
**Reviewer:** Owner  
**Autonomy:** Level B  
**Branch:** `phase-04/claude/wp-04f`

**Scope:**
- Source discovery endpoint
- Loading/reload endpoints (automatic, pair, individual)
- Status endpoint (loaded sources, cutoff, warnings)
- Cutoff change endpoint
- Reset endpoint
- Apply Phase 3 authorization
- Use Phase 2 error handling
- Coordinate with loading service

**Deliverables:**
- `backend/app/routes/sources.py` - Source-related endpoints
- GET /api/sources/discovery - Discover available sources
- POST /api/sources/load - Load source pair
- POST /api/sources/load-mis - Load MIS individually
- POST /api/sources/load-lmis - Load LMIS individually
- GET /api/sources/status - Current source status
- POST /api/sources/cutoff - Change manual cutoff
- POST /api/sources/reset - Reset loaded data
- Authorization guards applied
- API documentation
- Integration tests

**Acceptance Criteria:**
- All endpoints functional and authorized
- Discovery returns available source paths
- Load endpoints trigger correct loading operations
- Status returns current source/cutoff/warnings
- Cutoff endpoint changes cutoff per WP-04A decision
- Reset endpoint clears data per WP-04A decision
- Phase 3 authorization enforced (admin/officer)
- Phase 2 error handling used
- Failed operations return clear diagnostics
- Tests cover authorized/denied access, all operations

**Authorization (from Phase 3):**
- Discovery: admin/officer
- Loading operations: admin/officer
- Status: admin/officer/assistant (read-only)
- Cutoff changes: admin/officer
- Reset: admin only

---

### WP-04G: UI Integration

**Implementer:** Claude Code  
**Reviewer:** Owner  
**Autonomy:** Level B  
**Branch:** `phase-04/claude/wp-04g`

**Scope:**
- Connect retained source-selection controls
- Display source status and warnings
- Connect cutoff controls
- Show loading/error states
- Preserve responsive behavior
- Keep unbuilt dashboards explicitly unavailable
- Use Phase 2 frontend shell

**Deliverables:**
- Updated source selection UI components
- Source status display
- Cutoff controls
- Loading indicators
- Error/warning display
- Responsive behavior maintained
- UI tests

**Acceptance Criteria:**
- Source selection controls connected to APIs
- Status display shows current sources/cutoff/warnings
- Cutoff controls allow manual changes
- Loading states shown during operations
- Errors/warnings displayed clearly
- Failed loads show helpful diagnostics
- Unbuilt features marked unavailable
- Responsive/mobile behavior preserved
- UI authorization consistent with backend
- Tests cover loading flows, errors, responsive behavior

**UI Locations:**
- Database Setup screen (source selection)
- Status indicators (header/dashboard)
- Cutoff controls (where applicable)
- Error/warning notifications

---

### WP-04H: Responsiveness and Performance

**Implementer:** Claude Code  
**Reviewer:** Owner  
**Autonomy:** Level B  
**Branch:** `phase-04/claude/wp-04h`

**Scope:**
- Verify login remains available during loading
- Verify other APIs remain responsive during loading
- Measure loading timings (cold/warm)
- Measure memory usage
- Implement responsiveness mechanism per WP-04A decision
- Compare to Phase 1 baseline (0.734s, ~54 MiB)

**Deliverables:**
- Responsiveness implementation (threads/async per decision)
- Performance measurements
- Timing comparisons to Phase 1
- Memory usage measurements
- Load tests
- Performance documentation

**Acceptance Criteria:**
- Login available during loading operations
- Other APIs responsive during loading
- Loading doesn't block request handling
- Timings comparable to Phase 1 baseline
- Memory usage reasonable (compare to ~54 MiB baseline)
- Responsiveness mechanism verified with actual loads
- Performance documented with hardware/input details
- Tests verify non-blocking behavior

**Measurements Required:**
- Cold load timing (first load after restart)
- Warm load timing (subsequent loads)
- Memory usage during/after load
- Request response times during loading
- Hardware specifications documented

---

### WP-04I: Integration and Testing

**Implementer:** Claude Code  
**Reviewer:** Owner  
**Autonomy:** Level B  
**Branch:** `phase-04/claude/wp-04i`

**Scope:**
- Full loading flow verification
- Restart behavior (auto-load, manual cutoff persistence)
- Failure cases (all identified scenarios)
- Phase 1 calculation connection
- Regression testing (Phase 2/3 preserved)
- Concurrent access scenarios
- Edge cases and boundary conditions

**Deliverables:**
- Integration test suite
- Full flow tests (startup, manual, individual, reset)
- Failure scenario tests
- Phase 1 calculation integration proof
- Restart tests
- Concurrent access tests
- Regression test execution
- Test results documentation

**Acceptance Criteria:**
- All loading flows work end-to-end
- Phase 1 calculation works with loaded data
- Failed loads preserve previous state in all cases
- Restart behavior correct per WP-04A decisions
- Concurrent access handled per WP-04A decisions
- All Phase 2/3 functionality preserved
- Site warnings work per WP-04A policy
- Edge cases handled correctly
- Test coverage comprehensive
- All tests passing

**Test Scenarios:**
- Valid automatic startup load
- Manual pair loading
- Individual MIS loading
- Individual LMIS loading
- Failed startup load (missing/invalid config)
- Failed manual load (missing file, bad schema)
- Restart with auto-load
- Restart with manual cutoff (per decision)
- Concurrent load requests
- Concurrent load and cutoff requests
- Phase 1 calculation with loaded data
- Reset and reload
- MIS-only operation (per decision)
- LMIS-only operation (per decision)
- Source replacement (new files, same names)

---

### WP-04J: UAT Preparation

**Implementer:** Claude Code  
**Reviewer:** Owner  
**Autonomy:** Level B  
**Branch:** `phase-04/claude/wp-04j`

**Scope:**
- Prepare UAT guide for owner
- Document all loading scenarios
- Document expected behaviors
- Prepare test data
- Document known limitations
- Prepare handoff to Phase 5

**Deliverables:**
- `docs/PHASE_4_UAT_GUIDE.md` - UAT instructions
- `docs/PHASE_4_SUMMARY.md` - Phase 4 summary
- Test data preparation instructions
- Known limitations document
- Phase 5 handoff notes

**Acceptance Criteria:**
- UAT guide covers all loading scenarios
- Test data prepared and documented
- Expected behaviors clearly documented
- Known limitations explicitly stated
- Owner can execute UAT independently
- Phase 5 handoff notes clear

**UAT Scenarios:**
1. Automatic loading at startup
2. Manual pair loading
3. Individual MIS loading
4. Individual LMIS loading
5. Manual cutoff changes
6. Source status display
7. Failed load recovery
8. Reset and reload
9. Restart with auto-load
10. Phase 1 calculation with loaded data

---

## 5. Testing Strategy

### Unit Tests
- Access adapters (read operations, type preservation)
- Source discovery and validation
- Loading service (preparation, publication, failure recovery)
- Manual operations (pair, individual, reset)
- Cutoff calculation and management
- API endpoints (all operations, authorization)

### Integration Tests
- Full loading flows (automatic, manual, individual)
- Phase 1 calculation with loaded data
- Failure recovery scenarios
- Restart behavior
- Concurrent access patterns

### Performance Tests
- Loading timing measurements
- Memory usage measurements
- Responsiveness during loading
- Comparison to Phase 1 baseline

### UAT Scenarios
- Owner-executed loading workflows
- Source selection and status
- Manual operations
- Error handling and recovery
- Phase 1 calculation verification

---

## 6. Acceptance Criteria

Phase 4 is complete when:

1. **Data Access:** All 6 tables readable with types/dates/nulls preserved
2. **Automatic Loading:** Works at startup when config valid
3. **Manual Loading:** Pair and individual loading work correctly
4. **Failure Recovery:** Previous state preserved on failed loads
5. **Cutoff Management:** Works per documented semantics
6. **Source Status:** Clear diagnostics and warnings provided
7. **Reset:** Works per documented behavior and authorization
8. **APIs:** All endpoints functional and authorized
9. **UI:** Source controls connected and working
10. **Responsiveness:** Login/APIs remain available during loading
11. **Performance:** Comparable to Phase 1 baseline
12. **Phase 1 Integration:** Representative calculation works with loaded data
13. **Testing:** All tests passing with comprehensive coverage
14. **UAT:** Owner confirms all scenarios work correctly
15. **Documentation:** All decisions and behaviors documented
16. **Preservation:** Phase 2/3 functionality intact

---

## 7. Risk Assessment and Mitigation

### Technical Risks

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| Access adapter performance slower than Phase 1 | Medium | Low | Early measurement, optimization if needed |
| Concurrent access complexity | High | Medium | Clear decisions in WP-04A, careful testing |
| Failure recovery edge cases | High | Medium | Comprehensive failure scenario testing |
| Responsiveness implementation complex | Medium | Medium | Select proven approach in WP-04A |
| Source/year matching ambiguity | Medium | Medium | Clear policy in WP-04A |

### Process Risks

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| Single developer (no peer review) | Medium | Certain | Owner review of PRs, thorough UAT |
| Decision resolution delays | Medium | Low | Consolidate decisions in WP-04A upfront |
| Phase 1 proof code reuse issues | Medium | Low | Review and test adapted code carefully |

---

## 8. Dependencies on Later Phases

### Phase 5 Will Need:
- Consistent dataset snapshots from loading service
- Cutoff information (cumulative, selected-month, semester)
- Dataset lifecycle notifications (invalidation on reload)
- Read-only access to loaded MIS/LMIS data

### Phase 4 Provides:
- Read-only source adapters
- Loading service with consistent snapshots
- Cutoff management with documented semantics
- Dataset lifecycle coordination
- Source status and diagnostics

---

## 9. Rollout Plan

### Implementation Phases

**Week 1-2:** WP-04A (Decisions), WP-04B (Access Adapters)
- Resolve all decisions with owner
- Build and test access adapters
- Verify Phase 1 parity maintained

**Week 3-4:** WP-04C (Discovery), WP-04D (Loading Service)
- Implement source discovery and validation
- Build core loading service
- Verify automatic loading works

**Week 5-6:** WP-04E (Manual Loading), WP-04F (APIs)
- Implement manual loading operations
- Build all API endpoints
- Verify authorization

**Week 7-8:** WP-04G (UI), WP-04H (Responsiveness)
- Connect UI controls
- Verify responsiveness
- Measure performance

**Week 9:** WP-04I (Integration), WP-04J (UAT Prep)
- Full integration testing
- Prepare UAT
- Owner UAT execution

### Merge Strategy
- Each WP merges to `phase-04/integration` after completion
- Final merge to `main` after owner UAT approval
- Update PROGRESS.md at meaningful checkpoints

---

## 10. Success Metrics

### Functional Metrics
- 6 tables loaded correctly (Phase 1 parity: 2,128 rows)
- All loading flows working (automatic, pair, individual)
- Phase 1 calculation working with loaded data
- 100% UAT scenario pass rate

### Performance Metrics
- Loading time ≤ Phase 1 baseline (0.734s + preparation time)
- Memory usage reasonable (compare to Phase 1 ~54 MiB)
- Login remains available during loading
- Request response time acceptable during loading

### Quality Metrics
- Test coverage ≥ 80% for new code
- Zero critical/high severity bugs at UAT
- All Phase 2/3 regression tests passing
- Clear documentation for all behaviors

---

## 11. Known Limitations

### From Phase 1 (Carry Forward)
- Clean installation test not performed
- ACE driver support limitations documented but accepted
- Wider office compatibility unconfirmed

### Phase 4 Specific
- Full calculation engines not included (Phase 5)
- Complete dashboard views not included (Phase 6)
- Performance optimization deferred unless baseline exceeded
- MIS-only/LMIS-only operation support per WP-04A decisions

---

## 12. Owner Review Checklist

Before approving this plan, confirm:

- [ ] Phase 4 scope is clear and appropriate
- [ ] Work package breakdown makes sense
- [ ] Effort estimates are reasonable
- [ ] Success criteria are achievable and measurable
- [ ] Required decisions in WP-04A are acceptable
- [ ] Testing strategy is comprehensive
- [ ] UAT scenarios cover critical workflows
- [ ] Risk mitigation is adequate
- [ ] Timeline is acceptable (26-36 days estimated)
- [ ] Ready to proceed to WP-04A (decisions)

---

## Appendix A: Phase 4 Roadmap Extract

**From 04_Migration_Roadmap.md, Phase 4 section:**

Key requirements:
- Build on Phase 1 Access proof, Phase 2 config, Phase 3 auth
- Read-only MIS/LMIS adapters
- Automatic and manual loading (pair and individual)
- Cutoff management (cumulative, selected-month, semester distinctions)
- Never publish half a pair
- Preserve previous state on failure
- Application/login available on failed startup load
- Use Phase 1 calculation to demonstrate connection
- Responsiveness during loading
- Full Phase 5 engines deferred

---

**Version History:**
- 1.0 (26 Nov 2026): Initial draft for owner approval

**Approval:**
- [ ] Owner Approval: _________________ Date: _________

---

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>
