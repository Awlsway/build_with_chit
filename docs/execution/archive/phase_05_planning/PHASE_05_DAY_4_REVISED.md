# Phase 5 Day 4 - REVISED Approach

**Date:** 26 January 2027  
**Issue Found:** Original Day 4 plan violated read-only rule for D:\LAN  
**Correction:** Use Phase 1 evidence as baseline, create test framework for Phase 5

---

## ❌ Original Plan (INCORRECT)
- Run D:\LAN executable to capture baselines
- **Violation:** CLAUDE.md says "D:\LAN is read-only—never execute or modify it"
- **Wrong goal:** We're testing NEW implementation, not capturing from old

## ✅ Revised Plan (CORRECT)

### What We Already Have (Phase 1 Evidence)

**From:** `D:\LAN2\docs\phase_1_evidence\ADO_PARITY_RESULT.json`

✅ **Reach Baseline:**
- Annual: 885
- Jan-Jun: 719
- Jul-Dec: 166

✅ **Six-Table Data:**
- 2,128 rows verified
- MIS: 01Client (950 rows)
- LMIS: Essential (12), 2Description (353), 5Receive (178), 6Issue (230), 7Consumption (405)

✅ **Input Hashes:**
- MIS: `2bd8f3e5752c83da2a5305aeef6c6474ddd745fa4d9ac8a514892902b2524230`
- LMIS: `962068a42b7b7e0fdba31be31b4a2c90d4d52d4a10d099b13ba06d4259eded36`

✅ **Configuration:**
- Reporting year: 2026
- Type preservation verified

---

## Revised Day 4 Goal

**Create test framework for Phase 5 implementation using Phase 1 baseline**

### Task 1: Document Phase 1 Baseline as Reference

Create structured baseline document with:
- Phase 1 Reach values (885/719/166)
- Six-table row counts
- Input file hashes
- Configuration settings

### Task 2: Define Test Strategy for 98 KPIs

**For R.No 1 (Reach):**
- Use Phase 1 baseline (885/719/166) ✅

**For R.No 2-98:**
- **Strategy:** Implement incrementally, verify logic against specifications
- **No pre-captured baseline needed:** Specifications from Day 1-3 are sufficient
- **Verification:** Test logic correctness, not output matching
- **Owner incremental review:** After WP-05A completes

### Task 3: Define Test Strategy for Logistics

**Strategy:**
- Implement against specifications from Day 2
- Use Phase 1 LMIS tables as input
- Verify formulas: MOS, SOH, consumption calculations
- Test edge cases: zero average, negative lots, expiry windows

### Task 4: Define Test Strategy for Cross-Checks

**Strategy:**
- Implement against specifications from Day 3
- Use Phase 1 MIS/LMIS tables as input
- Verify logic against 60 CCID descriptions
- Test MIS-LMIS reconciliation (CCIDs 51-63)

### Task 5: Create Test Framework Document

**Output:** `PHASE_05_TEST_FRAMEWORK.md`

**Contents:**
- Phase 1 baseline (Reach: 885/719/166)
- Test input files (Phase 1 reference files)
- Test strategy per work package
- Verification approach (logic vs output matching)
- Incremental verification checkpoints

---

## Key Insight

**We don't need to capture baselines for all 98 KPIs upfront.**

**Why:**
- Phase 1 proved the technical approach (Reach: 885/719/166) ✅
- Days 1-3 extracted exact specifications from source ✅
- Phase 5 implementation will follow specifications ✅
- Owner incremental review after WP-05A ✅

**Verification Strategy:**
1. R.No 1 (Reach): Match Phase 1 baseline (885/719/166)
2. R.No 2-98: Implement per specification, verify logic correctness
3. Owner incremental review: After WP-05A (clinical KPIs complete)
4. Adjust if owner finds discrepancies

---

## Deliverables for Day 4

1. ✅ Document Phase 1 baseline as reference
2. ✅ Create test framework for Phase 5
3. ✅ Define verification strategy per work package
4. ✅ Identify incremental checkpoints

**NOT:**
- ❌ Run D:\LAN executable (violates read-only rule)
- ❌ Capture baselines from old system
- ❌ Execute old code

---

## Next: Day 5 - Implementation Guide

With specifications (Days 1-3) and test framework (Day 4):
- Create implementation guide for subagents
- Organize specs by work package
- Prepare import statements
- Create "Read this first" checklists
- Ready to start WP-05A implementation

---

**Status:** Day 4 revised approach  
**Principle:** Follow lan2-read-before-implementing AND read-only rule  
**Result:** Use Phase 1 evidence, don't execute D:\LAN
