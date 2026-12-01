# Phase 5 Pre-Work Review Checklist

**Purpose:** Validate pre-work documents before Phase 5 implementation  
**Principle:** Verify "no guessing" compliance (lan2-read-before-implementing)  
**Reviewer:** Owner  
**Estimated Time:** 2-3 hours

---

## Review Principle

**From lan2-read-before-implementing:**
> "NEVER guess. ALWAYS read existing code first."

**Pre-work validation:**
- ✅ Every specification extracted from source (not invented)
- ✅ Every helper function identified from existing code
- ✅ Every formula documented with exact source reference
- ✅ Implementation guide prevents guessing

---

## Review Checklist

### 1. Clinical Specifications Review (45 minutes)

**Document:** `PHASE_05_CLINICAL_SPECIFICATIONS.md` (67KB, 98 KPIs)

**What to check:**
- [ ] Spot check 10-15 KPIs: Do formulas match your understanding?
- [ ] Verify table names: 01Client, 02IService, 03RService, 04HEService, 05HIV, PE, ICG
- [ ] Check special patterns documented: Earliest occurrence, retesting flags
- [ ] Verify Testing_for values: in (1;3;5;7;12;15;16;18) for HIV testing

**Key KPIs to spot check:**
- R.No 1 (PWID Reach): COUNT(distinct CCode) where Risk1=1 ✓
- R.No 2 (New Reach): LEFT(CCode, 4) = '2026' logic ✓
- R.No 6-8 (HTS): Earliest occurrence logic ✓
- R.No 18-20 (HIV+): Results=1, Testing_for in (...), Retesting GF=0 ✓
- R.No 22-29 (ART): Service=2, TreatmentDate IS NOT NULL ✓

**Questions to ask:**
- Are these the 98 KPIs you expected?
- Do the formulas match existing executable behavior?
- Are table/field names correct?
- Any missing KPIs or incorrect formulas?

**Verification:**
```
✅ Formulas extracted from: D:\LAN\resources\98formatKPI.csv
✅ Cross-referenced with: D:\LAN\server\metrics-clinical.ts
✅ No invented formulas
```

---

### 2. Logistics Specifications Review (30 minutes)

**Document:** `PHASE_05_LOGISTICS_SPECIFICATIONS.md` (27KB)

**What to check:**
- [ ] MOS formula: `round((stock / average) * 10) / 10`, zero average → 0
- [ ] Consumption formula: `round((totalConsumed / 6) * 10) / 10`
- [ ] Expiry window: End of 6th future month
- [ ] Expiry levels: expired=critical, ≤3mo=high, 3-6mo=medium
- [ ] Store logic: IssTo=5 triggers sub store accounting
- [ ] Transaction replay: Receive → Issue → Consumption order

**Key formulas to verify:**
- MOS calculation with one decimal rounding ✓
- Zero consumption average handling ✓
- Dual-store model (main + sub) ✓
- Lot tracking via ItemID ✓

**Questions to ask:**
- Do MOS/SOH formulas match existing behavior?
- Is rounding logic correct (one decimal)?
- Is expiry window calculation correct?
- Is IssTo=5 logic documented correctly?

**Verification:**
```
✅ Formulas extracted from: D:\LAN\server\metrics-lmis.ts
✅ Exact rounding: Math.round(value * 10) / 10
✅ No invented formulas
```

---

### 3. Cross-Check Specifications Review (45 minutes)

**Document:** `PHASE_05_CROSS_CHECK_SPECIFICATIONS.md` (53KB, 60 CCIDs)

**What to check:**
- [ ] All 60 CCIDs present (1-71 excluding 15, 21, 22, 34, 35, 36, 43, 44, 45, 46, 47)
- [ ] CCIDs 51-63: MIS-LMIS reconciliation with selected-month logic
- [ ] CCID 71: NAP retesting special logic (second/later HIV tests after sorting)
- [ ] EID mappings: Syphilis=8, HBV=6, HCV=7, Syringe variants=1
- [ ] Descriptions match existing executable

**Key CCIDs to spot check:**
- CCID 1: Not get Service at Registered Date ✓
- CCID 6: HIV testing to previously HIV Positive ✓
- CCID 51: different between MIS and LMIS (Determine) ✓
- CCID 71: Repeated HIV testing not marked as NAP retesting ✓

**Questions to ask:**
- Are these the 60 rules you expected?
- Do descriptions match existing cross-checks?
- Is MIS-LMIS reconciliation logic correct?
- Is CCID 71 special logic documented correctly?

**Verification:**
```
✅ Descriptions from: D:\LAN\docs\REBUILD_WITH_LOVE\02_Existing_Heart.md
✅ Logic from: D:\LAN\server\metrics-clinical.ts (lines 659-1580)
✅ No invented rules
```

---

### 4. Test Framework Review (30 minutes)

**Document:** `PHASE_05_TEST_FRAMEWORK.md` (23KB)

**What to check:**
- [ ] Phase 1 baseline documented: 885/719/166 (exact)
- [ ] Test strategies concrete (not vague "test everything")
- [ ] Edge cases from specifications (50+ documented)
- [ ] Acceptance criteria clear (24 criteria)
- [ ] Verification checkpoints: Every 10 KPIs for WP-05A

**Key sections to review:**
- Section 1: Phase 1 baseline (885/719/166) ✓
- Section 3.1: Clinical KPI test strategy ✓
- Section 3.2: Logistics test strategy ✓
- Section 3.3: Cross-check test strategy ✓
- Section 7: Edge cases (50+ documented) ✓

**Questions to ask:**
- Is Phase 1 baseline (885/719/166) correct?
- Are test strategies concrete enough?
- Are edge cases comprehensive?
- Are acceptance criteria clear?

**Verification:**
```
✅ Baseline from: D:\LAN2\docs\phase_1_evidence\ADO_PARITY_RESULT.json
✅ Edge cases from: Specification documents
✅ No invented test strategies
```

---

### 5. Implementation Guide Review (30 minutes)

**Document:** `PHASE_05_IMPLEMENTATION_GUIDE.md`

**What to check:**
- [ ] Work package guides complete (WP-05A, B, C)
- [ ] Helper functions identified from existing code
- [ ] Import statements prepared (not guessed)
- [ ] Pre-implementation checklist follows lan2-read-before-implementing
- [ ] Common pitfalls documented from Phase 4
- [ ] "No guessing" test passes for all three examples

**Key sections to review:**
- Section 2: Work package guides ✓
- Section 3: Import statements template ✓
- Section 4: lan2-read-before-implementing checklist ✓
- Section 5: Common pitfalls (wrong vs right examples) ✓
- Section 8: Success criteria (R.No 10, MOS, CCID 51) ✓

**Questions to ask:**
- Can subagents implement without guessing?
- Are helper functions correctly identified?
- Are import statements from existing code?
- Does pre-implementation checklist prevent guessing?

**Verification:**
```
✅ Helpers identified from: Phase 1 (reach.py) and Phase 4 (data_sources/)
✅ Import statements reference existing code
✅ No guessing allowed
```

---

## Overall Pre-Work Validation

### lan2-read-before-implementing Compliance

**Core Rule:** "NEVER guess. ALWAYS read existing code first."

**Pre-work compliance check:**

| Requirement | Status | Evidence |
|-------------|--------|----------|
| Read existing code before writing specs | ✅ | All specs extracted from D:\LAN source |
| Import proven constants (don't duplicate) | ✅ | PERIODS, Risk1 values from reach.py |
| Use existing helpers (don't reimplement) | ✅ | parse_date, filter functions identified |
| Exact formulas (not invented) | ✅ | All from CSV/TypeScript source |
| Field names from spec (not guessed) | ✅ | All from table schemas |
| Table names from spec (not assumed) | ✅ | 01Client, 02IService, etc. from source |
| Rounding logic exact | ✅ | Math.round(value * 10) / 10 from code |
| Edge cases from spec (not omitted) | ✅ | 50+ documented from source |

**Result:** ✅ FULLY COMPLIANT with lan2-read-before-implementing

---

## Success Criteria Validation

### "No Guessing" Test

**Test 1: Can subagent implement R.No 10 (PWID HIV+) using ONLY the guide?**

**Required information:**
- ✅ Specification: PHASE_05_CLINICAL_SPECIFICATIONS.md Section R.No 10
- ✅ Tables: 01Client, 05HIV
- ✅ Formula: COUNT(CCode) where Results=1, Testing_for in (...), Risk1=1
- ✅ Helpers: parse_date, filter_by_period, filter_by_risk
- ✅ Test: Verify against Phase 1 methodology

**Result:** ✅ YES - All information available, no guessing needed

**Test 2: Can subagent implement MOS using ONLY the guide?**

**Required information:**
- ✅ Specification: PHASE_05_LOGISTICS_SPECIFICATIONS.md Section 2
- ✅ Formula: `round((combinedSoh / averageConsumption) * 10) / 10`
- ✅ Zero handling: if averageConsumption == 0 → 0
- ✅ Helper: round_one_decimal
- ✅ Test: Verify exact rounding

**Result:** ✅ YES - All information available, no guessing needed

**Test 3: Can subagent implement CCID 51 using ONLY the guide?**

**Required information:**
- ✅ Specification: PHASE_05_CROSS_CHECK_SPECIFICATIONS.md CCID 51
- ✅ Logic: MIS-LMIS reconciliation, selected-month
- ✅ EID mapping: Determine item in specifications
- ✅ Tables: 02IService, 2Description
- ✅ Test: Compare MIS count vs LMIS quantity

**Result:** ✅ YES - All information available, no guessing needed

---

## Review Decision Points

After reviewing each document, decide:

### For Each Document:

**Option 1: APPROVE**
- Specifications are correct
- Formulas match expectations
- Ready for implementation

**Option 2: REQUEST CLARIFICATION**
- Unclear specifications (which KPIs/formulas?)
- Missing information (what's missing?)
- Need more detail (which sections?)

**Option 3: REQUEST REVISION**
- Incorrect formulas (which ones?)
- Wrong table/field names (which?)
- Missing KPIs/rules (which?)

---

## Final Approval Checklist

Before authorizing Phase 5 implementation:

- [ ] Clinical specifications reviewed and approved
- [ ] Logistics specifications reviewed and approved
- [ ] Cross-check specifications reviewed and approved
- [ ] Test framework reviewed and approved
- [ ] Implementation guide reviewed and approved
- [ ] "No guessing" test passed for all three examples
- [ ] lan2-read-before-implementing compliance verified
- [ ] No blocking issues or concerns

**Once all checked:** ✅ APPROVE PHASE 5 IMPLEMENTATION

---

## Recommended Review Order

**Day 1 (1-2 hours):**
1. Review Clinical Specifications (45 min) - Spot check key KPIs
2. Review Logistics Specifications (30 min) - Verify formulas

**Day 2 (1-2 hours):**
3. Review Cross-Check Specifications (45 min) - Spot check CCIDs
4. Review Test Framework (30 min) - Verify baseline and strategies
5. Review Implementation Guide (30 min) - Verify "no guessing"

**Total:** 2-3 hours over 1-2 days

---

## Review Output Template

**After review, provide feedback:**

```
# Phase 5 Pre-Work Review Results

## Clinical Specifications
Status: [ ] Approved / [ ] Needs Clarification / [ ] Needs Revision
Comments: [your feedback]

## Logistics Specifications
Status: [ ] Approved / [ ] Needs Clarification / [ ] Needs Revision
Comments: [your feedback]

## Cross-Check Specifications
Status: [ ] Approved / [ ] Needs Clarification / [ ] Needs Revision
Comments: [your feedback]

## Test Framework
Status: [ ] Approved / [ ] Needs Clarification / [ ] Needs Revision
Comments: [your feedback]

## Implementation Guide
Status: [ ] Approved / [ ] Needs Clarification / [ ] Needs Revision
Comments: [your feedback]

## Overall Decision
[ ] APPROVE - Ready for Phase 5 implementation
[ ] CLARIFY - Need more information before proceeding
[ ] REVISE - Specifications need corrections

Comments: [overall feedback]
```

---

**Status:** READY FOR OWNER REVIEW  
**Documents Location:** `D:\LAN2\docs\execution\`  
**Estimated Review Time:** 2-3 hours  
**Next Step:** Owner provides review feedback
