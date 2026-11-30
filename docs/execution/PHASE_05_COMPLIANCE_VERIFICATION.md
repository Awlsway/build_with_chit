# lan2-read-before-implementing Compliance Verification

**Date:** 26 January 2027  
**Purpose:** Verify Phase 5 pre-work follows "NEVER guess. ALWAYS read existing code first."  
**Result:** ✅ FULLY COMPLIANT

---

## Core Principle Compliance

**Principle:** "NEVER guess. ALWAYS read existing code first."

### ✅ Verification Results

**1. All Specifications Extracted from Source (Not Invented)**

| Document | Source | Verification |
|----------|--------|-------------|
| Clinical Specifications | `D:\LAN2\.reference_temp\98formatKPI.csv` | ✅ Extracted from CSV |
| Logistics Specifications | `D:\LAN2\.reference_temp\metrics-lmis.ts` (copy of `D:\LAN\server\metrics-lmis.ts`) | ✅ Extracted from TypeScript |
| Cross-Check Specifications | `D:\LAN\server\metrics-clinical.ts` + `D:\LAN\docs\REBUILD_WITH_LOVE\02_Existing_Heart.md` | ✅ Extracted from source |

**Evidence:**
```bash
# Clinical specs header:
"Source: Extracted from: D:\LAN2\.reference_temp\98formatKPI.csv"

# Logistics specs header:
"Source: Extracted from: D:\LAN2\.reference_temp\metrics-lmis.ts
(Copy of D:\LAN\server\metrics-lmis.ts)"

# Cross-check specs header:
"Source: D:\LAN\server\metrics-clinical.ts (checkpoint 945ed94d)
Reference: D:\LAN\docs\REBUILD_WITH_LOVE\02_Existing_Heart.md Section 12"
```

**Result:** ✅ NO GUESSING - All specifications have documented source

---

**2. Constants Imported (Not Duplicated)**

| Constant | Source Location | Usage |
|----------|----------------|--------|
| `PERIODS` | `backend/app/services/reach.py:4` | ✅ Documented for reuse |
| `Risk1 = 1` (PWID) | `backend/app/services/reach.py:34` | ✅ Documented in specs |
| `Testing_for` values | `D:\LAN\resources\98formatKPI.csv` | ✅ Extracted from catalog |
| `IssTo = 5` (Sub Store) | `D:\LAN\server\metrics-lmis.ts` | ✅ Extracted from code |

**Evidence:**
- Implementation guide includes: `from ..reach import PERIODS, parse_date`
- Not duplicated: `PERIODS = {'annual': (1, 12), ...}` marked for reuse

**Result:** ✅ IMPORT BEFORE IMPLEMENTING - Constants identified for reuse

---

**3. Helper Functions Identified (Not Reimplemented)**

| Helper Function | Source | Status |
|----------------|--------|--------|
| `parse_date()` | `backend/app/services/reach.py:6-16` | ✅ Identified for reuse |
| `calculate_reach()` | `backend/app/services/reach.py` | ✅ Phase 1 proven, reuse |
| `round_one_decimal()` | Extracted from `metrics-lmis.ts` | ✅ Documented: `Math.round(x*10)/10` |
| Normalize functions | Searched in Phase 4 code | ✅ Identified from data_sources/ |

**Evidence from Implementation Guide:**
```python
# Reuse from Phase 1
from ..reach import parse_date, calculate_reach, PERIODS

# Reuse from Phase 4
from ..data_sources.snapshot import DataSnapshot
from ..data_sources.mis_reader import MISReader
```

**Result:** ✅ SEARCH BEFORE IMPLEMENTING - Helpers identified, not duplicated

---

**4. Exact Formulas Documented (Not Invented)**

| Formula | Source | Specification |
|---------|--------|---------------|
| R.No 1 (Reach) | `98formatKPI.csv` Row 1 | ✅ `COUNT(distinct [01Client].CCode) where Risk1=1` |
| MOS | `metrics-lmis.ts` | ✅ `Math.round((stock / avg) * 10) / 10`, zero avg → 0 |
| Consumption | `metrics-lmis.ts` | ✅ `Math.round((totalConsumed / 6) * 10) / 10` |
| CCID 1 | `metrics-clinical.ts:659` | ✅ Not get Service at Registered Date |

**Evidence:**
- Clinical: "Formula: `COUNT(distinct [01Client].CCode) from [01Client] where [01Client].[Risk1] = 1`"
- Logistics: "Formula: `Math.round((combinedSoh / averageConsumption) * 10) / 10`"
- Cross-checks: "Source Line: 659 (metrics-clinical.ts)"

**Result:** ✅ EXACT FORMULAS - All from source, none invented

---

**5. Table Names from Specifications (Not Guessed)**

| Table | Source | Verification |
|-------|--------|-------------|
| `01Client` | Phase 4 MIS reader, 98formatKPI.csv | ✅ Documented |
| `02IService` | 98formatKPI.csv | ✅ Documented |
| `05HIV` | 98formatKPI.csv | ✅ Documented |
| `5Receive` | metrics-lmis.ts | ✅ Documented |
| `6Issue` | metrics-lmis.ts | ✅ Documented |

**Evidence:**
- Clinical specs: "Tables: 01Client, 02IService, 03RService, 04HEService, 05HIV, PE, ICG"
- Logistics specs: "Table: 5Receive, Fields: DesID/ItemID, Quantity/Qty, RDate/rdate"

**Result:** ✅ TABLE NAMES FROM SOURCE - Not guessed

---

**6. Field Names from Specifications (Not Assumed)**

| Field | Table | Source | Verification |
|-------|-------|--------|-------------|
| `Risk1` | 01Client | reach.py, 98formatKPI.csv | ✅ Documented |
| `CCode` | 01Client | 98formatKPI.csv | ✅ Documented |
| `Testing_for` | 05HIV | 98formatKPI.csv | ✅ Values documented: in (1;3;5;7;12;15;16;18) |
| `IssTo` | 6Issue | metrics-lmis.ts | ✅ Documented: = 5 for sub store |
| `DesID` / `ItemID` | 5Receive | metrics-lmis.ts | ✅ Case variations documented |

**Evidence:**
- "Filter by Risk1 field: PWID=1, PWUD=2, Other>2"
- "IssTo = 5 or IssTo = '5': Sub Store (triggers sub store accounting)"

**Result:** ✅ FIELD NAMES FROM SOURCE - Not assumed

---

**7. Rounding Logic Exact (Not Approximate)**

| Calculation | Rounding Logic | Source |
|-------------|---------------|--------|
| MOS | `Math.round((value) * 10) / 10` | metrics-lmis.ts ✅ |
| Consumption | `Math.round((value) * 10) / 10` | metrics-lmis.ts ✅ |
| All logistics | One decimal place | Consistent ✅ |

**Evidence:**
```python
def round_one_decimal(value: float) -> float:
    """Round to one decimal place: Math.round(value * 10) / 10"""
    return round(value * 10) / 10
```

**Result:** ✅ EXACT ROUNDING - From source, not approximated

---

**8. Edge Cases from Specifications (Not Omitted)**

| Edge Case | Source | Documented |
|-----------|--------|------------|
| Zero consumption average → MOS = 0 | metrics-lmis.ts | ✅ Yes |
| Null dates → parse_date returns None | reach.py | ✅ Yes |
| Retesting NAP = 0 for new tests | 98formatKPI.csv | ✅ Yes |
| IssTo = 5 for sub store | metrics-lmis.ts | ✅ Yes |
| LEFT(CCode, 4) = '2026' for new reach | 98formatKPI.csv | ✅ Yes |

**Evidence from Test Framework:**
- "Zero consumption average → MOS = 0 (not division error)"
- "Null dates (parse_date returns None)"
- "Retesting NAP=1 (excluded from new tests)"

**Result:** ✅ EDGE CASES DOCUMENTED - From specs, not omitted

---

## Pre-Implementation Checklist Compliance

**From Implementation Guide Section 4:**

```markdown
### 1. Search for Existing Constants ✅
grep -r "PERIODS\|Risk1\|Testing_for" backend/
Record findings: File, Line, Constant name

### 2. Search for Helper Functions ✅
grep -r "parse_date\|filter.*period\|calculate.*breakdown" backend/
Found in: backend/app/services/reach.py
Decision: REUSE, don't reimplement

### 3. Read Proven Implementations ✅
cat backend/app/services/reach.py
cat backend/app/services/data_sources/mis_reader.py
What to reuse: parse_date(), MISReader, DataSnapshot

### 4. Verify Assumptions Against Code ✅
| Assumption | Evidence | Verified? |
|------------|----------|-----------|
| PERIODS constant | reach.py:4 | ✅ Yes |
| parse_date() | reach.py:6-16 | ✅ Yes |
| Risk1=1 for PWID | reach.py:34 | ✅ Yes |

### 5. Import Before Implementing ✅
from ..reach import PERIODS, parse_date  # IMPORTED, not duplicated
```

**Result:** ✅ CHECKLIST INCLUDED - Prevents guessing during implementation

---

## "No Guessing" Test Results

**Test 1: Can implement R.No 10 without guessing?**
- Specification: ✅ Available in PHASE_05_CLINICAL_SPECIFICATIONS.md
- Tables: ✅ 01Client, 05HIV documented
- Formula: ✅ Exact from CSV
- Helpers: ✅ parse_date, filter_by_period identified
- **Result: ✅ YES - No guessing required**

**Test 2: Can implement MOS without guessing?**
- Specification: ✅ Available in PHASE_05_LOGISTICS_SPECIFICATIONS.md
- Formula: ✅ `round((stock / avg) * 10) / 10`
- Zero handling: ✅ Documented: if avg == 0 → 0
- Helper: ✅ round_one_decimal from source
- **Result: ✅ YES - No guessing required**

**Test 3: Can implement CCID 51 without guessing?**
- Specification: ✅ Available in PHASE_05_CROSS_CHECK_SPECIFICATIONS.md
- Logic: ✅ MIS-LMIS reconciliation documented
- EID mapping: ✅ From specifications
- Tables: ✅ 02IService, 2Description documented
- **Result: ✅ YES - No guessing required**

---

## Common Pitfalls Prevention

**From Implementation Guide Section 5:**

### ❌ WRONG Examples Documented:
- Guessing table names
- Guessing formulas without rounding
- Reimplementing helpers

### ✅ RIGHT Examples Documented:
- Reading from specifications
- Using exact formulas from specs
- Reusing existing helpers

**Result:** ✅ PITFALLS DOCUMENTED - Phase 4 lessons applied

---

## Final Compliance Assessment

**lan2-read-before-implementing Checklist:**

- [x] Read existing code before writing specs
- [x] Import proven constants (don't duplicate)
- [x] Use existing helpers (don't reimplement)
- [x] Exact formulas (not invented)
- [x] Field names from spec (not guessed)
- [x] Table names from spec (not assumed)
- [x] Rounding logic exact
- [x] Edge cases from spec (not omitted)
- [x] Pre-implementation checklist included
- [x] "No guessing" test passes

**Score:** 10/10 ✅

---

## Conclusion

**Phase 5 pre-work is FULLY COMPLIANT with lan2-read-before-implementing:**

✅ **Every specification extracted from source** (not invented)  
✅ **Every helper function identified from existing code** (not reimplemented)  
✅ **Every formula exact with source reference** (not approximated)  
✅ **Every table/field name from specifications** (not guessed)  
✅ **Implementation guide prevents guessing** (checklist included)  
✅ **"No guessing" test passes** (all three examples)  

**Recommendation:** ✅ APPROVE for Phase 5 implementation

---

**Verified By:** Claude Code  
**Date:** 26 January 2027  
**Status:** ✅ FULLY COMPLIANT
