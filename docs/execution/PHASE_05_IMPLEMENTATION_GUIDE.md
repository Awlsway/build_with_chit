# Phase 5 Implementation Guide

**Version:** 1.0  
**Date:** 26 January 2027  
**Purpose:** Complete guide for implementing Phase 5 calculations with zero guessing

**Principle:** "NEVER guess. ALWAYS read specifications first." (lan2-read-before-implementing)

---

## 1. Overview

### Phase 5 Scope
- **WP-05A:** Clinical KPIs (98 KPIs)
- **WP-05B:** Logistics calculations
- **WP-05C:** Cross-checks (60 CCIDs)
- **WP-05D:** Targets
- **WP-05E:** ~~EDB~~ **DROPPED** (see DECISION_DROP_EDB_FEATURE.md)
- **WP-05F:** Integration and UAT

### Architecture
- **Layer 1:** React frontend
- **Layer 2:** FastAPI endpoints
- **Layer 3:** Python services (calculations)
- **Layer 4:** Repositories (data access from Phase 4)

### Pre-Work Complete
- ✅ Specifications extracted (Days 1-3)
- ✅ Test framework created (Day 4)
- ✅ Implementation guide (Day 5 - this document)

---

## 2. Work Package Guide

### WP-05A: Clinical KPIs (98 KPIs)

**Specifications:** `PHASE_05_CLINICAL_SPECIFICATIONS.md`  
**Test Framework:** Section 3.1 of `PHASE_05_TEST_FRAMEWORK.md`

**Directory Structure:**
```
backend/app/services/clinical/
├── __init__.py
├── catalog.py          # KPI metadata (R.No, risk, category, Mx ID)
├── engine.py           # Main calculation engine
├── reach.py            # R.No 1 (from Phase 1 - REUSE)
├── hts.py              # R.No 6-21 (HTS-related KPIs)
├── treatment.py        # R.No 22-41 (ART, TB, HCV, MMT)
├── prevention.py       # R.No 42-77 (NS, Condoms, Training, etc.)
├── special.py          # R.No 78-98 (PE, ICG, Co-infections)
└── helpers.py          # Shared helper functions
```

**Pre-Implementation Checklist:**
1. ✅ Read PHASE_05_CLINICAL_SPECIFICATIONS.md completely
2. ✅ Identify which KPIs you're implementing (e.g., R.No 1-20)
3. ✅ Search for existing helpers in backend/app/services/
4. ✅ Import Phase 1 Reach calculation (backend/app/services/reach.py)
5. ✅ Import Phase 4 data access (backend/app/services/data_sources/)
6. ✅ Note tables used (01Client, 02IService, 03RService, etc.)
7. ✅ Note special logic (earliest occurrence, retesting flags, etc.)

**Helper Functions to Implement:**

```python
# backend/app/services/clinical/helpers.py

from datetime import datetime
from typing import List, Dict, Optional

def parse_date(value) -> Optional[datetime]:
    """Parse date from various formats. Returns None for invalid/null."""
    # Reuse from Phase 1: backend/app/services/reach.py
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime.combine(value, datetime.min.time())
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    except ValueError:
        return None

def filter_by_period(rows: List[Dict], period: str, year: int, date_field: str = 'ISDate') -> List[Dict]:
    """Filter rows by period (annual, jan-jun, jul-dec)."""
    PERIODS = {'annual': (1, 12), 'jan-jun': (1, 6), 'jul-dec': (7, 12)}
    start, end = PERIODS[period]
    result = []
    for row in rows:
        dt = parse_date(row.get(date_field))
        if dt and dt.year == year and start <= dt.month <= end:
            result.append(row)
    return result

def filter_by_risk(rows: List[Dict], risk_value: int) -> List[Dict]:
    """Filter by Risk1 field: PWID=1, PWUD=2, Other>2."""
    return [r for r in rows if type(r.get('Risk1')) in (int, float) and r['Risk1'] == risk_value]

def earliest_occurrence(rows: List[Dict], group_by: str, date_field: str) -> List[Dict]:
    """Return earliest record per group (for HTS KPIs)."""
    # Used by R.No 6-8, 14-16
    from collections import defaultdict
    earliest = {}
    for row in rows:
        key = row.get(group_by)
        dt = parse_date(row.get(date_field))
        if key and dt:
            if key not in earliest or dt < parse_date(earliest[key].get(date_field)):
                earliest[key] = row
    return list(earliest.values())

def check_retesting_flags(row: Dict, nap: bool = True, gf: bool = False) -> bool:
    """Check if Retesting NAP=0 and optionally Retesting GF=0."""
    # Used by newly diagnosed KPIs
    if nap and row.get('Retesting NAP') != 0:
        return False
    if gf and row.get('Retesting GF') != 0:
        return False
    return True

def calculate_breakdown(rows: List[Dict], client_map: Dict[str, Dict]) -> Dict:
    """Calculate gender/age/service-point/risk breakdowns."""
    breakdown = {
        'gender': {'Male': 0, 'Female': 0, 'Other': 0},
        'ageGroup': {'<25': 0, '25 & above': 0, 'Unknown': 0},
        'servicePoint': {'Outreach': 0, 'DIC': 0, 'Unknown': 0},
        'riskGroup': {}
    }
    
    for row in rows:
        ccode = row.get('CCode')
        client = client_map.get(ccode, {})
        
        # Gender
        gender = 'Male' if client.get('Genders') == 1 else 'Female' if client.get('Genders') == 2 else 'Other'
        breakdown['gender'][gender] += 1
        
        # Age
        age = client.get('Age')
        try:
            young = float(0 if age is None and 'Age' in client else age) < 25
        except (ValueError, TypeError):
            young = False
        breakdown['ageGroup']['<25' if young else '25 & above'] += 1
        
        # Service Point
        point = 'Outreach' if client.get('SPoint') == 1 else 'DIC' if client.get('SPoint') == 2 else 'Unknown'
        breakdown['servicePoint'][point] += 1
    
    return breakdown
```

**Example Implementation (R.No 1 - Already exists in Phase 1):**
```python
# backend/app/services/reach.py (REUSE THIS)
from datetime import date, datetime

PERIODS = {'annual': (1, 12), 'jan-jun': (1, 6), 'jul-dec': (7, 12)}

def calculate_reach(rows, period='annual', year=2026):
    """Calculate PWID Reach (R.No 1). Already verified: 885/719/166."""
    start, end = PERIODS[period]
    # The old Map keeps the last nonempty-code row, even when outside the period.
    clients = {r['CCode']: r for r in rows if r.get('CCode')}
    breakdown = {
        'gender': {'Male': 0, 'Female': 0, 'Other': 0},
        'ageGroup': {'<25': 0, '25 & above': 0, 'Unknown': 0},
        'servicePoint': {'Outreach': 0, 'DIC': 0, 'Unknown': 0},
        'riskGroup': {'PWID': 0, 'PWUD': 0, 'Other': 0},
    }
    count = 0
    for row in rows:
        registered = parse_date(row.get('RDate'))
        client = clients.get(row.get('CCode'))
        if not registered or registered.year != year or not start <= registered.month <= end:
            continue
        if not client or type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue
        count += 1
        gender = 'Male' if client.get('Genders') == 1 else 'Female' if client.get('Genders') == 2 else 'Other'
        age = client.get('Age')
        # JS null < 25 is true; undefined < 25 is false.
        try:
            young = float(0 if age is None and 'Age' in client else age) < 25
        except (ValueError, TypeError):
            young = False
        point = 'Outreach' if client.get('SPoint') == 1 else 'DIC' if client.get('SPoint') == 2 else 'Unknown'
        for key, label in [('gender', gender), ('ageGroup', '<25' if young else '25 & above'), ('servicePoint', point), ('riskGroup', 'PWID')]:
            breakdown[key][label] += 1
    return {'id': 'reach_pwid', 'name': 'Reach (PWID)', 'category': 'Reach', 'value': count, 'breakdown': breakdown}
```

**Testing:**
- Unit test per KPI
- R.No 1 MUST match 885/719/166 (regression test)
- Breakdown tests (gender, age, service point)
- Edge case tests (null, zero, missing clients)

**Acceptance:**
- ✅ R.No 1 matches Phase 1 baseline exactly
- ✅ All 98 KPIs have passing unit tests
- ✅ Specifications followed verbatim
- ✅ Owner incremental review every 10 KPIs

---

### WP-05B: Logistics

**Specifications:** `PHASE_05_LOGISTICS_SPECIFICATIONS.md`  
**Test Framework:** Section 3.2 of `PHASE_05_TEST_FRAMEWORK.md`

**Directory Structure:**
```
backend/app/services/logistics/
├── __init__.py
├── engine.py           # Transaction replay engine
├── lots.py             # Lot tracking and management
├── mos.py              # MOS calculations
├── soh.py              # SOH calculations
├── consumption.py      # Consumption calculations
├── expiry.py           # Expiry management
└── helpers.py          # Rounding, field accessors
```

**Helper Functions to Implement:**

```python
# backend/app/services/logistics/helpers.py

def round_one_decimal(value: float) -> float:
    """Round to one decimal place: Math.round(value * 10) / 10"""
    return round(value * 10) / 10

def get_field_case_insensitive(row: Dict, *field_names: str):
    """Get field value case-insensitively."""
    # From specs: handles DesID/desid, ItemID/itemID, Quantity/qty
    for name in field_names:
        # Try exact match first
        if name in row:
            return row[name]
        # Try case variations
        for key in row.keys():
            if key.lower() == name.lower():
                return row[key]
    return None

def resolve_des_id(item_id: int, receive_records: List[Dict]) -> Optional[int]:
    """Resolve ItemID → DesID via 5Receive lookup."""
    for rec in receive_records:
        rec_item_id = get_field_case_insensitive(rec, 'ItemID', 'itemID', 'ItemId', 'itemid')
        if rec_item_id is not None and int(rec_item_id) == item_id:
            des_id = get_field_case_insensitive(rec, 'DesID', 'desID', 'DesId', 'desId')
            if des_id is not None:
                return int(des_id)
    return None
```

**Key Formulas (EXACT from specifications):**

```python
# MOS calculation
def calculate_mos(combined_soh: float, avg_consumption: float) -> float:
    """
    Formula: Math.round((combined_soh / avg_consumption) * 10) / 10
    Zero average → 0
    """
    if avg_consumption == 0:
        return 0.0
    return round((combined_soh / avg_consumption) * 10) / 10

# Consumption average
def calculate_consumption_average(total_consumed: float) -> float:
    """
    Formula: Math.round((totalConsumed / 6) * 10) / 10
    6-month window hardcoded
    """
    return round((total_consumed / 6) * 10) / 10
```

**Testing:**
- Formula tests (MOS, SOH, consumption with exact rounding)
- Edge case tests (zero average, negative lots, IssTo=5 logic)
- Expiry tests (6-month window, severity levels)

**Acceptance:**
- ✅ All formulas match specifications exactly
- ✅ One decimal rounding verified
- ✅ Store logic (IssTo=5) works correctly
- ✅ All edge cases pass

---

### WP-05C: Cross-Checks (60 CCIDs)

**Specifications:** `PHASE_05_CROSS_CHECK_SPECIFICATIONS.md`  
**Test Framework:** Section 3.3 of `PHASE_05_TEST_FRAMEWORK.md`

**Directory Structure:**
```
backend/app/services/cross_checks/
├── __init__.py
├── engine.py           # Cross-check engine
├── mis_checks.py       # CCIDs 1-50 (MIS internal)
├── reconciliation.py   # CCIDs 51-63 (MIS-LMIS)
├── cbs_checks.py       # CCIDs 64-71 (CBS validation)
└── helpers.py          # Comparison, aggregation
```

**Special Rules to Implement:**

```python
# CCIDs 51-63: MIS-LMIS reconciliation
def reconcile_mis_lmis(ccid: int, mis_data, lmis_data, reconciliation_month: str):
    """
    Selected-month logic (distinct from cumulative).
    EID mappings: Syphilis=8, HBV=6, HCV=7, Syringe variants=1
    """
    # Filter to reconciliation month only
    # Example: reconciliation_month = "2026-05" for May 2026
    year, month = map(int, reconciliation_month.split('-'))
    
    # MIS: Filter tests to selected month
    mis_filtered = [
        t for t in mis_data 
        if parse_date(t.get('ISDate') or t.get('Testing Date')).year == year 
        and parse_date(t.get('ISDate') or t.get('Testing Date')).month == month
    ]
    
    # LMIS: Filter consumption to selected month
    lmis_filtered = [
        c for c in lmis_data
        if parse_date(c.get('ConDate')).year == year
        and parse_date(c.get('ConDate')).month == month
    ]
    
    # Compare counts...
    pass

# CCID 71: NAP retesting
def check_nap_retesting(client_tests: List[Dict]):
    """
    Special logic: Second/later HIV-testing service rows 
    for NAP retesting after sorting by date.
    """
    # Sort by date ascending
    sorted_tests = sorted(
        [t for t in client_tests if t.get('Testing') == 1],
        key=lambda t: parse_date(t.get('ISDate')) or datetime.min
    )
    
    # Check all tests after the first
    failures = []
    if len(sorted_tests) > 1:
        for test in sorted_tests[1:]:  # Skip first test
            if test.get('Retesting NAP') != 1:
                failures.append(test)
    
    return failures
```

**Testing:**
- All 60 CCIDs implemented
- Logic matches specifications exactly
- MIS-LMIS reconciliation (CCIDs 51-63) works
- CCID 71 special logic works

**Acceptance:**
- ✅ All 60 CCIDs pass unit tests
- ✅ Exact descriptions from specifications
- ✅ Clues provided on failure
- ✅ Owner incremental review passed

---

## 3. Import Statements Template

**For Clinical KPIs:**
```python
# Reuse from Phase 1
from ..reach import parse_date, calculate_reach, PERIODS

# Reuse from Phase 4
from ..data_sources.snapshot import DataSnapshot
from ..data_sources.mis_reader import MISReader
from ..data_sources.lmis_reader import LMISReader

# New clinical helpers
from .helpers import (
    filter_by_period,
    filter_by_risk,
    earliest_occurrence,
    check_retesting_flags,
    calculate_breakdown
)
```

**For Logistics:**
```python
# Reuse from Phase 4
from ..data_sources.snapshot import DataSnapshot
from ..data_sources.lmis_reader import LMISReader

# New logistics helpers
from .helpers import (
    round_one_decimal,
    get_field_case_insensitive,
    resolve_des_id,
    calculate_expiry_window
)
```

---

## 4. lan2-read-before-implementing Checklist

**Before writing ANY implementation code:**

### 1. Search for Existing Constants ✅
```bash
cd D:\LAN2
grep -r "PERIODS\|Risk1\|Testing_for" backend/
```
**Record findings:**
- File: backend/app/services/reach.py
- Line: 4
- Constant: PERIODS = {'annual': (1, 12), ...}

### 2. Search for Helper Functions ✅
```bash
grep -r "parse_date\|filter.*period\|calculate.*breakdown" backend/
```
**Found in:** backend/app/services/reach.py
**Decision:** REUSE, don't reimplement

### 3. Read Proven Implementations ✅
```bash
cat D:\LAN2\backend\app\services\reach.py
cat D:\LAN2\backend\app\services\data_sources\mis_reader.py
```
**What to reuse:**
- parse_date() from reach.py
- MISReader from mis_reader.py
- DataSnapshot from snapshot.py

### 4. Verify Assumptions Against Code ✅

| Assumption | Evidence | Verified? |
|------------|----------|-----------|
| PERIODS constant | reach.py:4 | ✅ Yes |
| parse_date() | reach.py:6-16 | ✅ Yes |
| Risk1=1 for PWID | reach.py:34 | ✅ Yes |

### 5. Import Before Implementing ✅
```python
from ..reach import PERIODS, parse_date  # IMPORTED, not duplicated
```

---

## 5. Common Pitfalls (from Phase 4 Lessons)

### ❌ WRONG: Guessing table names
```python
# I think MIS has these tables...
mis_tables = ['01Client', '5Receive', '6Issue']  # WRONG
```

### ✅ RIGHT: Reading from specifications
```python
# From PHASE_05_CLINICAL_SPECIFICATIONS.md:
# Tables: 01Client, 02IService, 03RService, 04HEService, 05HIV, PE, ICG
```

---

### ❌ WRONG: Guessing formulas
```python
# I think MOS is stock / consumption...
mos = stock / consumption  # WRONG - no rounding
```

### ✅ RIGHT: Using exact formula from specs
```python
# From PHASE_05_LOGISTICS_SPECIFICATIONS.md line 234:
# Formula: Math.round((combinedSoh / averageConsumption) * 10) / 10
mos = round((stock / avg_consumption) * 10) / 10 if avg_consumption > 0 else 0.0
```

---

### ❌ WRONG: Reimplementing helpers
```python
def my_parse_date(value):  # WRONG - duplicates Phase 1
    ...
```

### ✅ RIGHT: Reusing existing helpers
```python
from ..reach import parse_date  # REUSE Phase 1 implementation
```

---

## 6. Testing During Development

**Write tests DURING development (not after):**

```python
# backend/tests/unit/test_clinical_kpis.py

def test_r_no_1_annual_matches_phase_1_baseline():
    """R.No 1 Annual MUST match Phase 1: 885."""
    result = calculate_reach(test_data, period='annual', year=2026)
    assert result['value'] == 885  # EXACT match required

def test_r_no_1_jan_jun_matches_phase_1_baseline():
    """R.No 1 Jan-Jun MUST match Phase 1: 719."""
    result = calculate_reach(test_data, period='jan-jun', year=2026)
    assert result['value'] == 719  # EXACT match required
```

---

## 7. Verification Checkpoints

**After every 10 KPIs (WP-05A):**
- Run unit tests
- Check R.No 1 baseline (885/719/166)
- Request owner incremental review

**After WP-05B:**
- Run logistics tests
- Verify formulas with exact rounding
- Request owner incremental review

**After WP-05C:**
- Run all 60 CCID tests
- Verify MIS-LMIS reconciliation
- Request owner incremental review

---

## 8. Success Criteria

Implementation guide passes "no guessing" test:

✅ **Can subagent implement R.No 10 using ONLY this guide?**
- Read specification: Section R.No 10 in PHASE_05_CLINICAL_SPECIFICATIONS.md
- Identify tables: 01Client, 05HIV
- Reuse helpers: parse_date, filter_by_period, filter_by_risk
- Write test: Verify against expected value
- **Answer: YES**

✅ **Can subagent implement MOS using ONLY this guide?**
- Read specification: Section 2 in PHASE_05_LOGISTICS_SPECIFICATIONS.md
- Formula: `round((stock / avg) * 10) / 10`, zero avg → 0
- Reuse helper: round_one_decimal
- Write test: Verify exact rounding
- **Answer: YES**

✅ **Can subagent implement CCID 51 using ONLY this guide?**
- Read specification: CCID 51 in PHASE_05_CROSS_CHECK_SPECIFICATIONS.md
- Logic: MIS-LMIS reconciliation, selected-month
- EID mapping: Document in specification
- Write test: Compare MIS vs LMIS counts
- **Answer: YES**

---

**If answer is NO to any → guide needs more detail.**

---

## 9. Data Access Layer (Phase 4 Integration)

**Available Data Sources:**
```python
from backend.app.services.data_sources.snapshot import DataSnapshot
from backend.app.services.data_sources.mis_reader import MISReader
from backend.app.services.data_sources.lmis_reader import LMISReader

# Example: Get current snapshot
snapshot = get_current_snapshot()

# Access MIS tables
if snapshot.has_mis():
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('02IService', [])
    
# Access LMIS tables
if snapshot.has_lmis():
    receive_rows = snapshot.lmis_data.get('5Receive', [])
    issue_rows = snapshot.lmis_data.get('6Issue', [])
```

**Table Names (Canonical):**
- **MIS:** `01Client`, `02IService`, `03RService`, `04HEService`, `05HIV`, `PE`, `ICG`
- **LMIS:** `Essential`, `2Description`, `5Receive`, `6Issue`, `7Consumption`

---

## 10. KPI Catalog Structure

**Create KPI metadata catalog:**
```python
# backend/app/services/clinical/catalog.py

KPI_CATALOG = {
    1: {
        'r_no': 1,
        'risk': 'PWID',
        'category': 'Reach',
        'indicator': 'Number of people who inject drugs (PWID) reached with HIV prevention programmes',
        'mx_id': 1,
        'tables': ['01Client'],
        'baseline': {'annual': 885, 'jan-jun': 719, 'jul-dec': 166}
    },
    # ... all 98 KPIs
}
```

---

## 11. Phase 1 Baseline Validation

**R.No 1 is the anchor test:**
```python
def test_phase_1_baseline_regression():
    """R.No 1 must match Phase 1 exactly - this is non-negotiable."""
    # Load Phase 1 test data
    snapshot = load_test_snapshot('test_mis_2026.mdb')
    
    # Calculate R.No 1
    result = calculate_kpi(1, snapshot, period='annual', year=2026)
    
    # MUST match Phase 1 baseline
    assert result['value'] == 885, f"R.No 1 Annual: Expected 885, got {result['value']}"
    
    result_h1 = calculate_kpi(1, snapshot, period='jan-jun', year=2026)
    assert result_h1['value'] == 719, f"R.No 1 Jan-Jun: Expected 719, got {result_h1['value']}"
    
    result_h2 = calculate_kpi(1, snapshot, period='jul-dec', year=2026)
    assert result_h2['value'] == 166, f"R.No 1 Jul-Dec: Expected 166, got {result_h2['value']}"
```

---

## 12. Work Package Execution Order

**Recommended sequence:**
1. **WP-05A-01:** R.No 1 (verify Phase 1 baseline)
2. **WP-05A-02:** R.No 2-10 (Reach, New Reach, HTS, HIV+)
3. **WP-05A-03:** R.No 11-20 (Continue through risk groups)
4. **WP-05A-04:** R.No 21-30 (Treatment and referrals)
5. **WP-05A-05:** R.No 31-40 (Testing and STI)
6. **WP-05A-06:** R.No 41-50 (Hepatitis)
7. **WP-05A-07:** R.No 51-60 (Hepatitis continued)
8. **WP-05A-08:** R.No 61-70 (TB and HIV-TB)
9. **WP-05A-09:** R.No 71-80 (Sessions and needles)
10. **WP-05A-10:** R.No 81-98 (Remaining KPIs)
11. **WP-05B:** Logistics calculations
12. **WP-05C:** Cross-checks (60 CCIDs)

---

**Version:** 1.0  
**Status:** READY FOR PHASE 5 IMPLEMENTATION  
**Principle:** Specifications + Test Framework + Implementation Guide = Zero Guessing

---

**Next Steps:**
1. Owner reviews this guide
2. Subagent implements WP-05A-01 (R.No 1 baseline verification)
3. Subagent implements WP-05A-02 through WP-05A-10 incrementally
4. Owner reviews every 10 KPIs
5. Proceed to WP-05B and WP-05C after WP-05A completion
