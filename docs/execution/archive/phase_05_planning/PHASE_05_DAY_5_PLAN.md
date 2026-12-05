# Phase 5 Day 5 Plan - Implementation Guide

**Date:** 26 January 2027  
**Goal:** Create comprehensive implementation guide for Phase 5 work packages  
**Principle:** "No guessing allowed" - Every subagent has clear specifications to follow

---

## Purpose

Create a guide that allows ANY subagent to implement ANY Phase 5 calculation without guessing:
- Exact specifications from Days 1-3
- Test framework from Day 4
- Pre-verified helper functions
- Clear "Read this first" checklists
- Import statements prepared

---

## Implementation Guide Structure

### Part 1: Overview
- Phase 5 scope and work packages
- Architecture: React → FastAPI → Python services → repositories
- Layer boundaries and responsibilities
- Testing strategy

### Part 2: Specifications by Work Package

**WP-05A: Clinical KPIs (98 KPIs)**
- Link to: PHASE_05_CLINICAL_SPECIFICATIONS.md
- Helper functions needed: parse_date, filter_by_period, filter_by_risk, etc.
- Tables: 01Client, 02IService, 03RService, 04HEService, 05HIV, PE, ICG
- Testing strategy: R.No 1 must match 885/719/166

**WP-05B: Logistics**
- Link to: PHASE_05_LOGISTICS_SPECIFICATIONS.md
- Helper functions needed: round_one_decimal, resolve_des_id, etc.
- Tables: Essential, 2Description, 5Receive, 6Issue, 7Consumption
- Exact formulas: MOS, SOH, consumption

**WP-05C: Cross-Checks (60 CCIDs)**
- Link to: PHASE_05_CROSS_CHECK_SPECIFICATIONS.md
- CCIDs 1-71 excluding gaps
- CCIDs 51-63: MIS-LMIS reconciliation (selected-month logic)
- CCID 71: Special NAP retesting logic

### Part 3: Helper Functions Inventory

**To Reuse from Phase 1/4:**
- Phase 1 Reach calculation: backend/app/services/reach.py
- Phase 4 data loading: backend/app/services/data_sources/

**To Implement New:**
- Clinical helpers: earliest_occurrence, check_retesting_flags
- Logistics helpers: round_one_decimal, calculate_expiry_window
- Cross-check helpers: per_client_aggregation, compare_dates

### Part 4: Pre-Implementation Checklist (Per Work Package)

**Before implementing ANY calculation:**

1. ✅ Read the specification document
2. ✅ Identify tables and fields used
3. ✅ Search for existing helper functions (don't guess)
4. ✅ Import proven constants/helpers
5. ✅ Document edge cases to test
6. ✅ Write unit tests DURING development
7. ✅ Verify against test framework

### Part 5: Import Statements Template

```python
# Clinical KPI implementation template
from ..services.reach import parse_date, calculate_reach  # Phase 1
from ..services.data_sources.snapshot import DataSnapshot  # Phase 4
# New helpers (to implement):
# - filter_by_period(rows, period, year)
# - filter_by_risk(rows, risk_value)
# - earliest_occurrence(rows, group_by, date_field)
```

### Part 6: Testing Guide

- Unit tests: Individual calculations
- Integration tests: Combined workflows
- Regression tests: Phase 1 baseline (885/719/166)
- Edge case tests: Null, zero, negative, missing

### Part 7: Common Pitfalls (from Phase 4 lessons)

❌ **DON'T:**
- Guess table names or formulas
- Hardcode constants (import them)
- Reimplement existing helpers
- Skip edge case testing

✅ **DO:**
- Read specifications first
- Search for existing code
- Import and reuse
- Test during development

---

## Deliverable

**File:** `PHASE_05_IMPLEMENTATION_GUIDE.md`

**Usage:**
- WP-05A subagent: Reads guide → implements clinical KPIs → no guessing
- WP-05B subagent: Reads guide → implements logistics → no guessing
- WP-05C subagent: Reads guide → implements cross-checks → no guessing

---

## Success Criteria

Implementation guide passes "no guessing" test:
- ✅ Can subagent implement R.No 10 (PWID HIV+) using ONLY the guide?
- ✅ Can subagent implement MOS calculation using ONLY the guide?
- ✅ Can subagent implement CCID 51 using ONLY the guide?

If answer is NO to any → guide needs more detail.

---

**Status:** READY TO START (after Day 4 agent completes)  
**Dependencies:** Test framework from Day 4  
**Timeline:** Day 5 (1 day)
