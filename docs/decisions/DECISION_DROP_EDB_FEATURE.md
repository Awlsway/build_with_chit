# Decision: Drop EDB Feature from Project Scope

**Date:** Current Session  
**Decision Maker:** Project Owner  
**Status:** APPROVED  
**Impact:** Phase 5 scope change, roadmap update

---

## Decision

**Drop EDB (Electronic Data Book) verification feature entirely from the LAN Dashboard Rebuild project.**

---

## Context

### What is EDB?

EDB is a verification tool that:
- Accepts CSV file uploads containing clinical data
- Compares uploaded data against system calculations
- Reports discrepancies for quality assurance
- Uses three configuration files: edb_column.csv, edb_logic.csv, edb_output_format.csv

### Where Was EDB Planned?

**Phase 5 (Current):**
- WP-05E: EDB Services implementation
- Success criterion #6: "EDB upload/validation/comparison working"
- POST /api/edb-verify endpoint
- Integration with clinical outputs (WP-05A) and targets (WP-05D)

**Phase 6:**
- EdbVerifyTab UI component
- EDB views and reports

**Roadmap:**
- Listed as fifth calculation service alongside clinical, logistics, cross-checks, and targets
- Mentioned in multiple phase descriptions

---

## Rationale

### Why Drop EDB?

1. **Implementation Blocker:**
   - Requires access to D:\LAN existing implementation
   - Cannot guess implementation without violating project standards (lan2-read-before-implementing)
   - Would require significant effort to reverse-engineer

2. **Not Core Functionality:**
   - EDB is a **verification tool**, not operational functionality
   - Dashboard works completely without it
   - All core calculations (clinical, logistics, cross-checks, targets) are complete
   - 461 tests passing across four complete work packages

3. **Limited Value vs Cost:**
   - EDB validates system calculations against external data
   - If system calculations are correct (verified by regression tests), external validation adds limited value
   - Cost of implementation (understanding existing logic, resource files, comparison engine) is high
   - Alternative QA approaches exist (direct database queries, spot checks, regression tests)

4. **Scope Management:**
   - Dropping non-essential features maintains project focus
   - Allows Phase 5 to close with four solid work packages
   - Reduces complexity and maintenance burden

---

## Impact Assessment

### What Changes?

**Removed:**
- WP-05E: EDB Services work package
- POST /api/edb-verify API endpoint
- EdbVerifyTab UI component (Phase 6)
- EDB-related test requirements
- EDB resource files (edb_column.csv, edb_logic.csv, edb_output_format.csv)

**Remains Intact:**
- All clinical calculations (WP-05A: 98 KPIs)
- All logistics calculations (WP-05B: MOS, SOH, consumption, alerts)
- All cross-checks (WP-05C: 60 reconciliation rules)
- All target services (WP-05D: achievement, remaining targets)
- All existing 461 tests
- Complete dashboard functionality

### Phase 5 Success Criteria Update

**Original Criterion #6:** ~~"EDB upload/validation/comparison working"~~  
**Updated:** **REMOVED** (dropped by owner decision)

**New Success Criteria Count:** 14 criteria (was 15)

### Work Package Changes

**Original Phase 5 Structure:**
- WP-05A: Clinical ✅
- WP-05B: Logistics ✅
- WP-05C: Cross-Checks ✅
- WP-05D: Targets ✅
- WP-05E: EDB ❌ **DROPPED**
- WP-05F: Integration ⏳

**Updated Phase 5 Structure:**
- WP-05A: Clinical ✅
- WP-05B: Logistics ✅
- WP-05C: Cross-Checks ✅
- WP-05D: Targets ✅
- WP-05E: Integration ⏳ (renumbered from WP-05F)

---

## Alternative Approaches Considered

### Option 1: Defer to Phase 6
**Rejected.** If not needed now, unlikely to be needed later. Deferring leaves technical debt.

### Option 2: Simplified Implementation
**Rejected.** Any EDB implementation requires understanding existing logic. Partial implementation would be incomplete and potentially incorrect.

### Option 3: Manual Verification Process
**Accepted Implicitly.** Regression tests against existing executable provide verification. Manual spot checks can supplement if needed.

---

## Documentation Updates Required

1. ✅ **This decision record** (docs/decisions/DECISION_DROP_EDB_FEATURE.md)
2. ⏳ **Phase 5 Execution Plan** (docs/execution/PHASE_05.md)
   - Remove WP-05E section
   - Update success criteria (remove #6)
   - Update WP-05F dependencies
   - Remove EDB from API contracts
3. ⏳ **Progress Tracker** (PROGRESS.md)
   - Mark WP-05E as dropped
   - Update work package status table
4. ⏳ **Migration Roadmap** (docs/REBUILD_WITH_LOVE/04_Migration_Roadmap.md)
   - Remove EDB from Phase 5 description
   - Remove EDB from Phase 6 scope
   - Update all EDB references
5. ⏳ **Resource Definitions** (backend/app/core/resources.py)
   - Comment out or remove EDB_CSV resource type
6. ⏳ **WP-05E Plan** (.claude/plans/wp-05e-edb-services-plan.md)
   - Add header noting feature was dropped

---

## Risks and Mitigation

### Risk 1: Loss of Verification Capability
**Severity:** Low  
**Mitigation:**
- Comprehensive regression tests against existing executable
- 461 unit/integration tests provide strong verification
- Manual spot checks available if needed

### Risk 2: Future Need for EDB
**Severity:** Low  
**Mitigation:**
- Decision can be reversed if compelling need arises
- All planning documentation preserved
- Could be implemented in future phase if required

### Risk 3: Incomplete Phase 5
**Severity:** Very Low  
**Impact:** Phase 5 delivers four complete calculation services (clinical, logistics, cross-checks, targets) with 461 passing tests. This is substantial value.

---

## Approval

**Owner Approval:** ✅ GRANTED (current session)  
**Rationale:** Non-essential verification tool; core calculations complete; implementation blocked on external dependencies

---

## References

- **Phase 5 Execution Plan:** docs/execution/PHASE_05.md
- **Migration Roadmap:** docs/REBUILD_WITH_LOVE/04_Migration_Roadmap.md
- **WP-05E Planning:** .claude/plans/wp-05e-edb-services-plan.md
- **lan2-read-before-implementing Skill:** Requires reading existing code before implementation; cannot guess EDB logic

---

**Version:** 1.0  
**Author:** Claude Code  
**Approved By:** Project Owner  
**Date:** Current Session
