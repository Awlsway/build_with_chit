# Phase 5 Pre-Work Plan - Specification Extraction

**Purpose:** Extract concrete specifications from baseline before implementation  
**Duration:** 3-5 days  
**Principle:** "NEVER guess. ALWAYS read existing code first." (lan2-read-before-implementing)

---

## Why This Pre-Work Is Critical

Phase 4 taught us: **Guessing leads to rework.**

**What happens if we skip this:**
- Subagents guess formulas → wrong calculations → rework
- Subagents guess table joins → wrong data → rework
- Subagents guess helpers → duplicate code → technical debt
- 98 KPIs × guessing = weeks of rework

**What this pre-work prevents:**
- ✅ Concrete specifications for each KPI
- ✅ Identified reusable helpers from existing code
- ✅ Captured baseline test data
- ✅ Clear implementation guide for subagents

---

## Pre-Work Tasks

### Day 1: Clinical KPI Specification Extraction

**Goal:** Extract complete specifications for all 98 KPIs

**Tasks:**

1. **Read 98-format KPI catalog completely**
   - File: `D:\LAN\resources\98formatKPI.csv`
   - Extract: R.No, Risk, Category, Indicator, Calculation Logic, Mx ID
   - Document: Table joins, filters, aggregations
   - Output: `PHASE_05_CLINICAL_SPECIFICATIONS.md`

2. **Read existing clinical calculation code**
   - File: `D:\LAN\server\metrics-clinical.ts`
   - Extract: Actual calculation functions
   - Identify: Helper functions, period filtering, breakdowns
   - Document: Exact logic for each KPI

3. **Search for reusable helpers**
   ```bash
   grep -r "parse.*date\|filter.*period\|calculate.*breakdown" D:\LAN\server\
   grep -r "helper\|util\|normalize" D:\LAN\server\
   ```
   - Document: Which helpers to reuse vs reimplement
   - Create: Import statements for reuse

4. **Extract breakdown patterns**
   - Gender: Male/Female/Other
   - Age: <25/25 & above/Unknown
   - Service Point: Outreach/DIC/Unknown
   - Risk Group: PWID/PWUD/Other
   - Document: Exact logic from existing code

**Deliverable:** `PHASE_05_CLINICAL_SPECIFICATIONS.md` with:
- All 98 KPI specifications
- Reusable helper inventory
- Breakdown logic patterns
- Table join patterns

---

### Day 2: Logistics Specification Extraction

**Goal:** Extract complete specifications for LMIS calculations

**Tasks:**

1. **Read existing logistics calculation code**
   - File: `D:\LAN\server\metrics-lmis.ts`
   - Extract: Transaction replay logic
   - Document: Lot tracking, MOS, SOH, consumption
   - Output: `PHASE_05_LOGISTICS_SPECIFICATIONS.md`

2. **Extract LMIS table usage**
   - Tables: Essential, 2Description, 5Receive, 6Issue, 7Consumption
   - Document: Fields used, joins, aggregations
   - Identify: ItemID/DesID mappings

3. **Document calculation formulas**
   - Consumption average: totalConsumed / 6, rounded to one decimal
   - MOS: combined stock / average, rounded; zero average → zero
   - Critical stock: MOS < 1
   - Reorder warning: MOS < 2
   - Expiry levels: expired=critical, ≤3 months=high, within 6 months=medium

4. **Search for LMIS helpers**
   ```bash
   grep -r "lot.*tracking\|mos\|soh\|consumption" D:\LAN\server\
   grep -r "expiry\|alert" D:\LAN\server\
   ```

**Deliverable:** `PHASE_05_LOGISTICS_SPECIFICATIONS.md` with:
- Transaction replay specification
- MOS/SOH formulas with exact rounding
- Expiry calculation logic
- Alert generation rules
- Reusable helper inventory

---

### Day 3: Cross-Check Specification Extraction

**Goal:** Extract specifications for all 60 cross-check rules

**Tasks:**

1. **Read cross-check inventory from Document 02**
   - File: `D:\LAN\docs\REBUILD_WITH_LOVE\02_Existing_Heart.md`
   - Extract: All 60 CCID descriptions (section 12)
   - Note: CCIDs 1-71 excluding 15, 21, 22, 34, 35, 36, 43, 44, 45, 46, 47

2. **Read existing cross-check implementation**
   - File: `D:\LAN\server\metrics-clinical.ts`
   - Extract: Logic for each addCrossCheck/addLmisCheck call
   - Document: Filters, comparisons, failure details, clues

3. **Document MIS-LMIS reconciliation (CCIDs 51-63)**
   - Selected-month logic (distinct from cumulative)
   - EID mappings: syphilis=8, HBV=6, HCV=7, syringe variants=1
   - Item quantity matching

4. **Document special rules**
   - CCID 71: Second/later HIV-testing service rows for NAP retesting after sorting
   - Category assignments from actual rule (not invented CCID ranges)

**Deliverable:** `PHASE_05_CROSS_CHECK_SPECIFICATIONS.md` with:
- All 60 CCID specifications
- Exact logic for each rule
- MIS-LMIS reconciliation patterns
- Special case handling

---

### Day 4: Baseline Test Data Capture

**Goal:** Capture expected outputs from existing executable

**Tasks:**

1. **Run existing executable with test data**
   - Use Phase 1 reference files (885/719/166 baseline)
   - Capture output for ALL 98 KPIs (not just Reach)
   - Capture output for all 60 cross-checks
   - Capture logistics outputs (MOS, SOH, consumption)

2. **Document edge cases**
   - Null/unknown handling
   - Zero values
   - Negative values
   - Missing clients
   - Duplicate records

3. **Create baseline comparison files**
   - Format: JSON with expected vs actual comparison
   - Include: All KPI values, breakdowns, cross-check counts
   - Document: Input hashes, configuration, cutoff dates

**Deliverable:** `PHASE_05_BASELINE_TEST_DATA.json` with:
- Expected output for all 98 KPIs
- Expected output for all 60 cross-checks
- Expected logistics outputs
- Edge case documentation

---

### Day 5: Implementation Guide & Plan Refinement

**Goal:** Create concrete implementation guide for subagents

**Tasks:**

1. **Create implementation guide**
   - Document: `PHASE_05_IMPLEMENTATION_GUIDE.md`
   - For each KPI: Specification, tables, helpers, test baseline
   - For each cross-check: Specification, logic, test baseline
   - Import statements prepared
   - "Read this first" checklist

2. **Refine Phase 5 execution plan**
   - Update with concrete specifications (not just scope)
   - Add "Pre-Implementation Checklist" per work package
   - Add exact helper function inventory
   - Add baseline test references

3. **Prepare work package briefs**
   - WP-05A: Clinical specs + helpers + baselines
   - WP-05B: Logistics specs + helpers + baselines
   - WP-05C: Cross-check specs + helpers + baselines
   - Each brief includes: "What to read first" section

**Deliverable:** `PHASE_05_IMPLEMENTATION_GUIDE.md` with:
- Concrete specifications for all calculations
- Helper function reuse inventory
- Pre-implementation checklists
- Baseline test references
- Clear "no guessing" instructions

---

## Pre-Work Checklist

Before starting implementation, verify:

### ✅ Clinical Specifications Complete
- [ ] All 98 KPI formulas extracted
- [ ] Table joins documented
- [ ] Period filtering logic documented
- [ ] Breakdown patterns documented
- [ ] Helper functions identified
- [ ] Baseline test data captured

### ✅ Logistics Specifications Complete
- [ ] Transaction replay logic documented
- [ ] MOS/SOH formulas with exact rounding
- [ ] Expiry calculation documented
- [ ] Alert rules documented
- [ ] Helper functions identified
- [ ] Baseline test data captured

### ✅ Cross-Check Specifications Complete
- [ ] All 60 CCID descriptions extracted
- [ ] Logic for each rule documented
- [ ] MIS-LMIS reconciliation patterns documented
- [ ] Special cases documented
- [ ] Baseline test data captured

### ✅ Implementation Guide Ready
- [ ] Specifications organized by work package
- [ ] Helper function reuse inventory complete
- [ ] Import statements prepared
- [ ] Pre-implementation checklists created
- [ ] "Read this first" sections written
- [ ] Baseline test references included

### ✅ No Guessing Required
- [ ] Every formula has concrete specification
- [ ] Every table join is documented
- [ ] Every helper is identified (reuse vs reimplement)
- [ ] Every calculation has baseline test data
- [ ] Subagents have clear "read this first" instructions

---

## Success Criteria

Pre-work is complete when:

1. ✅ Subagent can implement ANY KPI without guessing
2. ✅ Every specification points to baseline source
3. ✅ Every helper is identified for reuse
4. ✅ Every calculation has test baseline
5. ✅ Implementation guide passes "no guessing" test

**Test:** Can a subagent implement R.No 10 (PWID HIV+) using ONLY the guide, without guessing?
- If YES → Pre-work complete
- If NO → More extraction needed

---

## Timeline

| Day | Focus | Deliverable |
|-----|-------|-------------|
| 1 | Clinical KPIs | PHASE_05_CLINICAL_SPECIFICATIONS.md |
| 2 | Logistics | PHASE_05_LOGISTICS_SPECIFICATIONS.md |
| 3 | Cross-Checks | PHASE_05_CROSS_CHECK_SPECIFICATIONS.md |
| 4 | Baseline Tests | PHASE_05_BASELINE_TEST_DATA.json |
| 5 | Implementation Guide | PHASE_05_IMPLEMENTATION_GUIDE.md |

**Total:** 5 days → Ready to start WP-05A implementation with zero guessing

---

## After Pre-Work Complete

**Then:**
1. Start WP-05A with concrete specifications
2. Subagents follow implementation guide
3. I review against baseline (not guesses)
4. Much higher success rate, minimal rework

**Timeline Impact:**
- Pre-work: +5 days upfront
- Rework: -2 to -3 weeks saved
- **Net benefit: 1-2 weeks faster to completion**

---

**Status:** READY TO START  
**Next Action:** Begin Day 1 - Clinical KPI Specification Extraction  
**Owner Approval:** ✅ GRANTED (Option A selected)
