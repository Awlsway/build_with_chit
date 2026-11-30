# Phase 5 Execution Plan - Calculation Services

**Version:** 1.1 (Updated after Review)  
**Phase:** 5 of 12  
**Prepared By:** Claude Code  
**Date:** 26 January 2027  
**Status:** DRAFT — Refined after baseline access and technical review

---

## 1. Phase Objective and Scope

### Goal

Turn Phase 4's reliable datasets into the clinical, logistics, cross-check, target and EDB results required by the target architecture. Build on Phase 2's shared configuration/resources, Phase 3's authorization, and Phase 4's data loading. Preserve current executable clinical/KPI and LMIS calculation meaning; revise KPI rules only after the new architecture is finished.

### In Scope

**Clinical Calculations:**
- 98 catalog identities (all KPIs from existing dashboard)
- Required helper metrics and legacy metrics
- Demographics and period outputs
- Breakdown by gender, age group, service point, risk group
- Annual, Jan-Jun, Jul-Dec period support

**Logistics Calculations:**
- LMIS transaction replay (Receive, Issue, Consumption)
- Main/sub store management
- Lot tracking and expiry management
- Consumption calculations (6-month average)
- MOS (Months of Stock) calculations
- SOH (Stock on Hand) results
- Alert generation (low stock, expiry warnings)

**Cross-Check Services:**
- 60 actual rule identities
- MIS-LMIS reconciliation rules
- Consistency checks between datasets
- Detailed findings with clues
- Selected-month vs cumulative period handling

**Target Services:**
- Clinical achievements with township mappings
- Township/alias mappings and Mx-ID relationships
- Year-specific targets (no silent fallback to other years)
- Semester/annual/monthly comparisons
- Remaining-target calculations

**EDB Services:**
- Compare clinical outputs against EDB inputs
- Packaged column/logic/output resources
- Selected semester processing
- Upload/validation contracts
- Comparison-result generation

### Out of Scope

**Phase Boundaries:**
- Complete dashboard views and reports (Phase 6)
- Document management (Phase 7)
- Outreach and phone sync (Phase 8)
- Complete backup and recovery (Phase 9)

**Deferred to Phase 6:**
- Full report presentation and print layout
- Export formatting (PDF, Excel)
- Complete UI integration beyond representative views

### Success Criteria

Phase 5 is complete when:

1. ✅ All 98 catalog identities implemented and verified
2. ✅ Phase 1 Reach calculation baseline preserved (885/719/166)
3. ✅ Logistics calculations complete (MOS, SOH, consumption)
4. ✅ 60 cross-check rules implemented with exact descriptions
5. ✅ Target services with year-specific targets (no silent fallback)
6. ✅ EDB upload/validation/comparison working
7. ✅ All APIs match retained contracts from 07
8. ✅ Authorization correct (admin/officer/guest)
9. ✅ Representative views connected and working
10. ✅ Calculations verified against existing executable
11. ✅ Type preservation (dates, nulls, decimals, rounding)
12. ✅ Period handling (annual, Jan-Jun, Jul-Dec, semester)
13. ✅ Cutoff distinction (cumulative vs selected-month vs semester)
14. ✅ Independent review complete
15. ✅ Owner UAT confirms all calculations work

---

## 2. Prerequisites

### Phase 4 Complete ✅
- Reliable MIS/LMIS loading
- Background loading with responsiveness
- Discovery and status APIs
- Cutoff management (three types)
- Snapshot management for consistent reads

### Phase 3 Available ✅
- Roles: admin, officer, guest
- Guards: require_admin, require_clinical_access
- Sessions and authorization

### Phase 2 Available ✅
- Configuration (TOML + env, reporting year)
- Storage with schema versioning
- Error handling (ErrorCode enum)
- Diagnostic logging

### Phase 1 Baseline ✅
- Reach calculation reference (885/719/166)
- Six-table inventory (2,128 rows)
- Type preservation verified
- Evidence: ADO_PARITY_RESULT.json

---

## 3. Required Decisions Before Implementation

### Product Behavior Decisions (Owner Approves)

**BASELINE ACCESS GRANTED:** ✅ Read access to `D:\LAN\docs\REBUILD_WITH_LOVE\` obtained 26 January 2027

**BASELINE DOCUMENTATION REVIEW COMPLETE:**

From Document 02 (Existing Heart):
- ✅ **KPI Catalog:** 98 catalog rows confirmed (R.No 1-98)
- ✅ **Cross-Check Rules:** 60 distinct CCID registrations confirmed (CCIDs 1-71 excluding 15, 21, 22, 34, 35, 36, 43, 44, 45, 46, 47)
- ✅ **Calculation Rules:** Clinical, logistics, cross-check, target and EDB behaviors documented
- ✅ **Data Sources:** MIS (13 canonical tables), LMIS (7 canonical tables)

From Document 07 (Existing Inventory):
- ✅ **API Routes:** 72 browser API routes, 7 device API routes confirmed
- ✅ **Components:** 23 TSX component files identified
- ✅ **Endpoints:** Exact route registrations documented

**REMAINING OWNER DECISIONS:**

1. **Incremental Review Touchpoints:** ✅ APPROVED - After WP-05A (Clinical), WP-05C (Cross-checks), WP-05F (Integration)
2. **Timeline:** ✅ APPROVED - 8-10 weeks acceptable
3. **Rounding Policy:** Confirm specific rounding behavior for clinical vs logistics (Document 02 notes "one decimal" for consumption/MOS)
4. **Missing Value Handling:** Confirm how nulls/unknowns are displayed vs calculated (Document 02 notes "unknown-value handling")
5. **Resource File Locations:** ✅ CONFIRMED AVAILABLE - Target CSV, 98-format KPI catalog, township mappings

### Technical Implementation Decisions (Developer Proposes)

Will be proposed during detailed planning once baseline access obtained:

1. Service layer organization (domain-driven vs feature-driven)
2. Calculation engine architecture (registry pattern vs direct imports)
3. Catalog metadata structure (JSON vs Python dataclasses)
4. Result caching strategy (per-request vs snapshot-level)
5. Period filtering approach (service-level vs repository-level)
6. Test strategy (unit vs integration vs end-to-end mix)

---

## 4. Work Package Structure

### Overall Approach

Build calculation services in dependency order:
1. Clinical and Logistics (independent, can run in parallel)
2. Cross-Checks (depends on both clinical and logistics)
3. Targets (depends on clinical)
4. EDB (depends on clinical and targets)

Each work package follows vertical slice pattern:
- Define behavior and contracts first
- Implement domain services
- Expose through APIs
- Connect representative views
- Verify against baseline

### Proposed Work Packages

**WP-05A: Clinical Calculation Services**
- **Goal:** Implement all 98 catalog identities
- **Deliverables:**
  - Clinical calculation engine
  - Helper metrics and demographics
  - Period filtering (annual, Jan-Jun, Jul-Dec)
  - Breakdown calculations (gender, age, service point, risk group)
  - GET /api/data endpoint
- **Verification:**
  - Phase 1 Reach baseline (885/719/166) - exact match required
  - All 98 KPIs against existing executable - capture baseline first
  - Period boundary edge cases
- **Acceptance Criteria:**
  - ✅ All 98 catalog rows (R.No 1-98) implemented
  - ✅ Phase 1 Reach: Annual=885, Jan-Jun=719, Jul-Dec=166 (exact match)
  - ✅ Automated regression tests for all 98 KPIs (baseline captured from existing executable)
  - ✅ Period filtering verified (annual/jan-jun/jul-dec)
  - ✅ Breakdowns verified (gender/age/service-point/risk-group)
  - ✅ Type preservation: dates, None, Decimal, zero, empty string
  - ✅ Unknown/missing-client handling matches baseline
  - ✅ Helper metrics included (as identified in existing metrics-clinical.ts)
  - ✅ 50+ unit tests passing
  - ✅ Integration tests with Phase 4 snapshots
  - ✅ Owner incremental review passed
- **Dependencies:** Phase 4 complete
- **Assigned:** Claude Code
- **Estimated:** 2-3 weeks
- **Checkpoint:** Week 3 - Owner incremental technical review

**WP-05B: Logistics Calculation Services**
- **Goal:** Implement LMIS transaction replay and stock calculations
- **Deliverables:**
  - Transaction replay engine
  - Lot tracking and expiry
  - Consumption calculations
  - MOS/SOH calculations
  - Alert generation
  - GET /api/lmis-data endpoint
- **Verification:**
  - Stock balances vs existing executable
  - MOS calculations with zero-consumption cases
  - Expiry window logic
  - Lot alias handling
- **Acceptance Criteria:**
  - ✅ Transaction replay for Receive/Issue/Consumption
  - ✅ Main/sub store management
  - ✅ Lot tracking with ItemID/DesID/lot resolution
  - ✅ Consumption average: totalConsumed / 6, rounded to one decimal
  - ✅ MOS calculation: combined stock / average, rounded; zero average returns zero
  - ✅ Critical stock: MOS < 1; Reorder warning: MOS < 2
  - ✅ Expiry window: end of sixth future month
  - ✅ Expiry levels: expired=critical, ≤3 months=high, within 6 months=medium
  - ✅ Alert generation (low stock, expiry warnings)
  - ✅ Negative-lot options preserved
  - ✅ 40+ unit tests passing
  - ✅ Integration tests with Phase 4 LMIS snapshots
  - ✅ Automated regression vs existing executable
- **Dependencies:** Phase 4 complete
- **Assigned:** Claude Code
- **Estimated:** 2-3 weeks

**WP-05C: Cross-Check Services**
- **Goal:** Implement 60 reconciliation rules
- **Deliverables:**
  - Cross-check engine
  - MIS-LMIS reconciliation
  - Detailed findings with clues
  - Selected-month handling
  - GET /api/audit-print-data endpoint
- **Verification:**
  - All 60 rules vs existing executable
  - Counts and descriptions exact
  - Period handling (cumulative vs selected-month)
- **Acceptance Criteria:**
  - ✅ All 60 CCID rules implemented (CCIDs 1-71 excluding 15, 21, 22, 34, 35, 36, 43, 44, 45, 46, 47)
  - ✅ CCID identity preserved separately from S.No display order
  - ✅ Exact descriptions match existing executable
  - ✅ Counts match existing executable
  - ✅ Detailed findings with clues
  - ✅ Selected-month MIS-LMIS reconciliation (CCIDs 51-63) distinct from cumulative dashboard cutoff
  - ✅ Category assignments from actual rule, not invented continuous CCID ranges
  - ✅ EID/quantity matching preserved (syphilis EID 8, HBV 6, HCV 7, syringe variants EID 1)
  - ✅ CCID 71 logic: second/later HIV-testing service rows for NAP retesting after sorting
  - ✅ 60+ unit tests (one per rule minimum)
  - ✅ Integration tests with WP-05A and WP-05B results
  - ✅ Automated regression vs existing executable
  - ✅ Owner incremental review passed
- **Dependencies:** WP-05A, WP-05B complete
- **Assigned:** Claude Code
- **Estimated:** 1-2 weeks
- **Checkpoint:** End of Week 7 - Owner incremental technical review

**WP-05D: Target Services**
- **Goal:** Implement target comparisons and remaining calculations
- **Deliverables:**
  - Target loading and mapping
  - Township/alias resolution
  - Semester/annual/monthly comparisons
  - Remaining-target calculations
  - Target data in GET /api/data response
- **Verification:**
  - Target mappings vs existing executable
  - Semester rules correct
  - No silent fallback to wrong year
- **Acceptance Criteria:**
  - ✅ Target CSV loader (resources/target.csv)
  - ✅ Column mapping: CSV "2026" → internal "total2026" field
  - ✅ Year-specific targets (no silent fallback to other years)
  - ✅ Township/alias mappings and Mx-ID relationships
  - ✅ Achievement calculation: actual / target × 100 (values may exceed 100%)
  - ✅ Remaining calculation: clamped to zero (target - actual, never negative)
  - ✅ Monthly target: semester target / 6
  - ✅ Semester/annual/monthly comparison logic
  - ✅ Separate semester rules from cumulative dashboard cutoff
  - ✅ 20+ unit tests
  - ✅ Integration tests with WP-05A clinical results
  - ✅ Automated regression vs existing executable
- **Dependencies:** WP-05A complete
- **Assigned:** Claude Code
- **Estimated:** 1 week

**WP-05E: EDB Services**
- **Goal:** Implement EDB upload, validation and comparison
- **Deliverables:**
  - EDB resource loading
  - Column mapping engine
  - Comparison logic
  - POST /api/edb-verify endpoint
  - EDB result presentation
- **Verification:**
  - Upload/validation works
  - Comparison results match existing
  - Semester selection correct
- **Acceptance Criteria:**
  - ✅ EDB CSV upload handling
  - ✅ Accepted CSV input validation
  - ✅ Column mapping to clinical outputs
  - ✅ Semester selection (jan-jun/jul-dec)
  - ✅ Comparison logic: clinical vs EDB
  - ✅ Discrepancy reporting
  - ✅ Separate semester rules from cumulative dashboard cutoff
  - ✅ Export functionality
  - ✅ 15+ unit tests
  - ✅ Integration tests with WP-05A and WP-05D results
  - ✅ Automated regression vs existing executable
- **Dependencies:** WP-05A, WP-05D complete
- **Assigned:** Claude Code
- **Estimated:** 1 week

**WP-05F: Integration and UAT**
- **Goal:** Integrate all calculation services and verify complete flows
- **Deliverables:**
  - Combined regression test suite
  - Representative view connections
  - Performance verification
  - UAT procedure and evidence
- **Verification:**
  - All calculations work together
  - Cutoff changes refresh correctly
  - Authorization enforced
  - Owner UAT pass
- **Acceptance Criteria:**
  - ✅ All services integrated on phase-05/integration branch
  - ✅ Combined regression test suite (all 98 KPIs + 60 rules + logistics)
  - ✅ Representative view connections:
    - ClinicalKPITab connected to GET /api/data
    - LogisticsDashboard connected to GET /api/lmis-data
    - CrossChecksTab connected to GET /api/audit-print-data
    - SohPrintReport connected to GET /api/soh-print-data
    - EdbVerifyTab connected to POST /api/edb-verify
  - ✅ Cutoff changes trigger recalculation
  - ✅ Loading changes trigger recalculation
  - ✅ Authorization verified (admin/officer allowed, guest/assistant denied)
  - ✅ Responsiveness maintained (calculation preparation non-blocking)
  - ✅ Performance: cold/warm timing measured, memory recorded
  - ✅ Failed preparation retains accepted data/cutoff state
  - ✅ Owner UAT procedure executed and passed
  - ✅ Owner incremental review passed
- **Dependencies:** WP-05A through WP-05E complete
- **Assigned:** Claude Code
- **Estimated:** 1 week
- **Checkpoint:** Week 10 - Owner incremental technical review and UAT

---

## 5. API Contracts (From Document 07)

**STATUS:** ✅ Extracted from Document 07 (Existing Inventory)

Document 07 confirms 72 browser API routes. Phase 5 implements these calculation-related endpoints:

| Endpoint | Method | Path | Permission | Request | Response | Responsibility |
|----------|--------|------|------------|---------|----------|----------------|
| Get clinical data | GET | /api/data | admin/officer | Query: period (annual/jan-jun/jul-dec) | Clinical KPIs with helper metrics, demographics, breakdowns by gender/age/service-point/risk-group | Clinical/dashboard results delivery |
| Get logistics data | GET | /api/lmis-data | admin/officer | None | Stock ledgers (item/lot), expiry alerts, consumption, MOS, receipt/issue logs | Logistics result delivery |
| Get audit data | GET | /api/audit-print-data | admin/officer | None | Cross-check findings with counts, descriptions, clues | Cross-check/audit report-data preparation |
| Get SOH data | GET | /api/soh-print-data | admin/officer | None | SOH print format: combined main/sub, nonzero lots, essential grouping, expiry ordering | Distinct SOH report-data preparation |
| Verify EDB | POST | /api/edb-verify | admin/officer | Body: EDB CSV upload, semester selection (jan-jun/jul-dec) | Comparison results, discrepancies, export | EDB upload/validation/comparison |

**Field-Level Specifications (To Be Detailed in WP Implementation):**

Each endpoint's exact field names, types, shapes (arrays/objects), and error formats will be extracted during WP implementation by:
1. Reading existing endpoint source code (server/routes.ts, server/metrics-clinical.ts, etc.)
2. Capturing actual response structures from existing executable
3. Documenting in WP completion evidence

**Authorization:**
- All endpoints require authentication (session-based, HttpOnly cookies)
- Role-based access: admin and officer allowed; guest/assistant denied
- Guards: requireAuth global middleware + requireRole checks per route

---

## 6. Testing Strategy

### Test Levels

**Unit Tests (Per Service):**
- Individual calculation functions
- Edge cases (nulls, zeros, negatives)
- Period boundary conditions
- Type preservation

**Integration Tests (Service Combinations):**
- Clinical + Logistics → Cross-Checks
- Clinical + Targets → Target calculations
- Clinical + Targets → EDB comparisons
- Cutoff changes refresh all dependent results

**Regression Tests (Against Baseline):**
- Phase 1 Reach: 885/719/166
- All 98 KPIs vs existing executable
- 60 cross-check rules vs existing executable
- Logistics calculations vs existing executable

**UAT Tests (Owner-Executed):**
- Complete journeys: load sources → view results
- Period changes: annual → Jan-Jun → Jul-Dec
- Cutoff changes: verify recalculation
- Authorization: admin/officer/guest access

### Test Data

**Existing Test Data:**
- Phase 1 reference files (885/719/166 baseline)
- Phase 4 test sources (isolated copies)

**New Test Data Needed:**
- Complete 98 KPI test cases
- Logistics edge cases (zero stock, expired lots)
- Cross-check boundary cases
- Target mapping variations
- EDB comparison scenarios

**Test Isolation:**
- Use Phase 2's isolated test stores
- Never touch installed demo
- Use `.private/` for sensitive test data

---

## 7. Timeline and Milestones

### Estimated Duration: 8-10 weeks

**Weeks 1-3:** WP-05A (Clinical Services)
- Week 1: Setup, catalog structure, first 20 KPIs
- Week 2: Remaining 78 KPIs, helper metrics
- Week 3: Testing, baseline verification, review

**Weeks 4-6:** WP-05B (Logistics Services)
- Week 4: Transaction replay, lot tracking
- Week 5: MOS/SOH calculations, alerts
- Week 6: Testing, baseline verification, review

**Week 7:** WP-05C (Cross-Check Services)
- Implement 60 rules, verify against baseline

**Week 8:** WP-05D (Target Services)
- Target loading, mappings, comparisons

**Week 9:** WP-05E (EDB Services)
- Upload, validation, comparison logic

**Week 10:** WP-05F (Integration and UAT)
- Combined testing, owner UAT, acceptance

### Checkpoints

**Checkpoint 1 (End of Week 3):**
- Clinical services complete
- Phase 1 Reach baseline verified (885/719/166)
- Ready for logistics services

**Checkpoint 2 (End of Week 6):**
- Logistics services complete
- Ready for cross-checks (depends on both)

**Checkpoint 3 (End of Week 9):**
- All services implemented
- Ready for integration testing

**Checkpoint 4 (End of Week 10):**
- Owner UAT complete
- Phase 5 accepted

---

## 8. Autonomy Level

**Level B - Autonomous Development**

Within approved work packages:
- ✅ Implement calculation services
- ✅ Write and run tests during development
- ✅ Commit, push, open PRs
- ✅ Make routine technical decisions
- ✅ Debug and fix in-scope defects

**Requires Owner Approval (Level C):**
- ❌ Changes to KPI formulas or business rules
- ❌ Changes to accepted baseline behavior
- ❌ Material architecture changes
- ❌ Scope additions beyond 98 KPIs / 60 rules
- ❌ Protected merge to main

---

## 9. Git Workflow

### Branches

**Protected:** `main`  
**Phase Integration:** `phase-05/integration` (create after Phase 4 merge)  
**Feature Branches:**
- `phase-05/claude/wp-05a` - Clinical services
- `phase-05/claude/wp-05b` - Logistics services
- `phase-05/claude/wp-05c` - Cross-check services
- `phase-05/claude/wp-05d` - Target services
- `phase-05/claude/wp-05e` - EDB services
- `phase-05/claude/wp-05f` - Integration and UAT

### Merge Flow

1. Work in feature branch
2. Run tests during development
3. Push and open PR to `phase-05/integration`
4. Self-review (Codex unavailable)
5. Merge to integration after review
6. Run combined regression tests
7. Owner UAT on integrated candidate
8. Owner authorizes final merge to `main`

---

## 10. Evidence Requirements

### Per Work Package

**Planning Evidence:**
- Behavior definition (inputs, outputs, edge cases)
- Contract verification (API request/response)
- Test plan (unit, integration, regression)

**Implementation Evidence:**
- Code (services, APIs, tests)
- Test results (pass/fail, counts, timing)
- Review notes (self-review checklist)

**Integration Evidence:**
- Combined test results
- Regression verification
- Performance observations

### Phase Gate Evidence

**Baseline Verification:**
- Phase 1 Reach: 885/719/166 (exact match)
- All 98 KPIs vs existing executable
- 60 cross-check rules vs existing executable
- Logistics calculations vs existing executable

**UAT Evidence:**
- UAT procedure document
- UAT results (JSON + markdown)
- Owner acceptance recorded
- Known limitations documented

---

## 11. Risks and Mitigation

### Risk 1: Baseline Documentation Access

**Risk:** Cannot extract 98 KPI definitions and 60 cross-check rules without access to Document 02/08.

**Impact:** HIGH - Cannot define exact scope or expected results.

**Mitigation:**
- Request owner to grant access to D:\LAN\docs\REBUILD_WITH_LOVE\
- OR owner provides extracted sections needed for planning
- Use Phase 1 Reach calculation as starting point

**Status:** ✅ RESOLVED - Access granted 26 January 2027; baseline documentation reviewed

### Risk 2: Calculation Complexity

**Risk:** 98 KPIs may contain complex interdependencies and edge cases.

**Impact:** MEDIUM - May extend timeline if formulas more complex than expected.

**Mitigation:**
- Build incrementally, verify frequently
- Start with Phase 1 Reach (known baseline)
- Use existing executable as reference
- Escalate formula ambiguities to owner

### Risk 3: Single Developer

**Risk:** No independent peer review during implementation (Codex unavailable).

**Impact:** MEDIUM - May miss issues that peer review would catch.

**Mitigation:**
- **Explicit Self-Review Checklist:**
  - Business logic verification: Does calculation match Document 02 description?
  - Formula correctness: Are filters, counts, aggregations correct?
  - Edge case coverage: Nulls, zeros, negatives, undated rows, missing clients
  - Type preservation: Dates, Decimal, None, empty string, zero
  - Baseline comparison: Does output match existing executable?
  - Performance: Non-blocking, responsive, memory bounded
- **Owner Deep-Dive Areas:**
  - Clinical formulas (98 KPIs): Verify against catalog and existing behavior
  - Cross-check descriptions (60 rules): Exact text match required
  - Business rules: Reach iteration, HTS earliest-eligible, positive-result codes
- **Incremental Owner Technical Reviews:**
  - **Checkpoint 1 (End of Week 3):** WP-05A Clinical services
    - Review: All 98 KPIs, Phase 1 Reach baseline verified, formulas correct
    - Owner verifies: Representative KPI calculations, edge cases, baseline match
  - **Checkpoint 2 (End of Week 7):** WP-05C Cross-check services
    - Review: All 60 rules, descriptions exact, MIS-LMIS reconciliation correct
    - Owner verifies: Cross-check counts, descriptions, clues, findings
  - **Checkpoint 3 (End of Week 10):** WP-05F Integration and UAT
    - Review: All services integrated, representative views connected, UAT ready
    - Owner performs: Complete UAT, acceptance decision
- **Enhanced Automated Testing:**
  - 200+ unit tests across all WPs (compensate for missing peer review)
  - Independent expected results captured from existing executable
  - Automated baseline regression after each change
  
**Status:** Mitigation strengthened with explicit checklists and incremental reviews

### Risk 4: Performance with Full Calculations

**Risk:** 98 KPIs + logistics + cross-checks may impact responsiveness.

**Impact:** LOW - Phase 4 established responsive loading pattern.

**Mitigation:**
- Use Phase 4's snapshot pattern for consistent reads
- Implement result caching where appropriate
- Measure and optimize during development
- Verify responsiveness during integration

---

## 12. Dependencies and Blockers

### Current Blockers

**RESOLVED:** ✅ Baseline Documentation Access

- ✅ Access granted to `D:\LAN\docs\REBUILD_WITH_LOVE\` on 26 January 2027
- ✅ Document 02 (Existing baseline) reviewed - 98 KPI definitions, 60 cross-check rules
- ✅ Document 07 (API inventory) reviewed - Exact endpoint contracts confirmed
- ✅ Resources confirmed available: 98-format KPI catalog, target.csv, township mappings

**NO CURRENT BLOCKERS** - Ready to proceed with detailed planning and owner approval

### Dependencies Met ✅

- ✅ Phase 4 complete (data loading)
- ✅ Phase 3 complete (authorization)
- ✅ Phase 2 complete (config, storage, API/errors)
- ✅ Phase 1 baseline (Reach calculation reference)
- ✅ Baseline documentation access (granted 26 January 2027)
- ✅ Owner decisions on incremental reviews (approved)
- ✅ Owner approval of 8-10 week timeline (approved)

---

## 13. Next Actions

### Before Owner Approval ✅ COMPLETE

**Claude Code:**
1. ✅ Draft Phase 5 execution plan (initial version)
2. ✅ Request baseline documentation access
3. ✅ Extract calculation requirements from baseline documentation
4. ✅ Refine work package definitions with exact scope and acceptance criteria
5. ✅ Strengthen single-developer risk mitigation
6. ✅ Present refined plan to owner for approval

**Owner:**
1. ✅ Grant access to baseline documentation
2. ✅ Approve incremental review approach (after WP-05A, WP-05C, WP-05F)
3. ✅ Approve 8-10 week timeline
4. ⏳ Review and approve refined Phase 5 execution plan (this document v1.1)
5. ⏳ Confirm remaining material decisions (rounding policy, missing value handling)

### After Owner Approval

**Claude Code:**
1. Update plan with approved material decisions (if any)
2. Commit approved plan to main
3. Create `phase-05/integration` branch
4. **Detailed Planning Phase:**
   - Run existing executable with Phase 4 test sources
   - Capture baseline outputs for all 98 KPIs, 60 cross-checks, logistics calculations
   - Store as independent expected results in `docs/phase_5_evidence/baseline/`
   - Document exact field-level API contracts by reading existing source
   - Identify target/EDB resource file locations and formats
5. Present detailed baseline capture results to owner
6. After baseline approval, create feature branch for WP-05A
7. Begin implementation (Level B autonomy)
8. Update PROGRESS.md at checkpoints

---

## 14. Open Questions for Owner

1. **Rounding Policy:**
   - Document 02 specifies "one decimal" for logistics (consumption/MOS). Confirm if this applies universally or only to logistics.
   - Clinical KPIs: Integer counts or allow decimals?
   - Cross-check counts: Integers only?

2. **Missing Value Handling:**
   - Document 02 notes "unknown-value handling" and "unknown/missing-client handling". Confirm:
   - How are nulls displayed in UI vs calculated internally?
   - Are unknown values counted, excluded, or shown separately?
   - Empty string vs None vs "Unknown" - which is used where?

3. **Baseline Capture Approval:**
   - After capturing outputs from existing executable, present for review before treating as expected results?
   - Or: Proceed with captured baseline and flag discrepancies during implementation?

4. **Parallel Work Execution:**
   - WP-05A (Clinical) and WP-05B (Logistics) can run in parallel
   - Preference: Parallel (faster, more context switching) or Sequential (simpler, one focus)?
   - **Recommendation:** Sequential - single developer benefits from focused work

5. **Representative Views - Connection Depth:**
   - Phase 5 connects "representative views" (Document 04 scope)
   - Full UI integration deferred to Phase 6
   - Confirm: Minimal viable connection (data flows, displays correctly) sufficient for Phase 5?

---

## Appendices

### Appendix A: Phase 1 Reach Baseline (Reference)

**Source:** `docs/phase_1_evidence/ADO_PARITY_RESULT.json`

**Verification Target:**
- Annual: 885
- Jan-Jun: 719
- Jul-Dec: 166

**Tables Used:**
- MIS: 01Client (950 rows)

**Calculation Logic:** (from `backend/app/services/reach.py`)
- Filter: Registered in year, within period, Risk1 == 1
- Count unique registrations
- Breakdown by gender, age, service point, risk group

**Expected Preservation:**
- Exact row counts
- Exact breakdown values
- Period boundary behavior
- Null/unknown handling

### Appendix B: Existing Service Structure

**Current Services:**
- `backend/app/services/reach.py` - Phase 1 Reach calculation
- `backend/app/services/data_sources/` - Phase 4 data access

**Proposed Phase 5 Structure:**
```
backend/app/services/
├── clinical/
│   ├── __init__.py
│   ├── catalog.py           # KPI catalog metadata
│   ├── engine.py            # Clinical calculation engine
│   ├── reach.py             # Reach calculations (from Phase 1)
│   ├── testing.py           # Testing-related KPIs
│   ├── prevention.py        # Prevention KPIs
│   └── ...                  # Other KPI categories
├── logistics/
│   ├── __init__.py
│   ├── engine.py            # Transaction replay
│   ├── lots.py              # Lot tracking
│   ├── mos.py               # MOS calculations
│   ├── soh.py               # SOH calculations
│   └── alerts.py            # Stock alerts
├── cross_checks/
│   ├── __init__.py
│   ├── engine.py            # Cross-check engine
│   └── rules.py             # 60 rule definitions
├── targets/
│   ├── __init__.py
│   ├── loader.py            # Target resource loading
│   ├── mappings.py          # Township mappings
│   └── comparisons.py       # Target comparisons
└── edb/
    ├── __init__.py
    ├── loader.py            # EDB resource loading
    ├── validator.py         # Upload validation
    └── comparator.py        # Comparison logic
```

### Appendix C: Testing Tools and Conventions

**Test Framework:** pytest (from Phase 2)

**Test Organization:**
```
backend/tests/
├── unit/
│   ├── test_clinical_*.py
│   ├── test_logistics_*.py
│   ├── test_cross_checks_*.py
│   ├── test_targets_*.py
│   └── test_edb_*.py
├── integration/
│   ├── test_clinical_integration.py
│   ├── test_logistics_integration.py
│   └── test_cross_check_integration.py
└── regression/
    ├── test_phase1_baseline.py
    ├── test_98_kpis.py
    ├── test_60_rules.py
    └── test_logistics_baseline.py
```

**Test Data Location:**
- Reference data: `docs/phase_1_evidence/`
- Test sources: `.private/test_sources/` (gitignored)
- Test stores: `.private/test_stores/` (gitignored)

---

**Version History:**
- v1.0 (25 January 2027): Initial draft for owner approval
- v1.1 (26 January 2027): Updated after baseline access granted and technical review
  - Baseline documentation access resolved (D:\LAN\docs\REBUILD_WITH_LOVE\)
  - 98 KPI catalog confirmed (R.No 1-98 from Document 02)
  - 60 cross-check rules confirmed (CCIDs 1-71 excluding gaps, from Document 02)
  - API contracts extracted from Document 07
  - Work package acceptance criteria detailed
  - Single-developer risk mitigation strengthened
  - Incremental review touchpoints defined (after WP-05A, WP-05C, WP-05F)
  - Timeline confirmed (8-10 weeks)

**Status:** DRAFT v1.1 - Ready for owner approval to proceed with detailed planning and implementation

**Prepared By:** Claude Code  
**Date:** 26 January 2027
