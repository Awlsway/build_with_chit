# WP-05A Implementation Plan: Clinical KPIs (R.No 1-10)

**Work Package:** WP-05A - Clinical Calculation Services  
**Batch:** 1 of 10 (R.No 1-10)  
**Date:** 26 January 2027  
**Branch:** phase-05/integration → wp-05a-batch-01

---

## Principle: lan2-read-before-implementing

**"NEVER guess. ALWAYS read existing code first."**

**Before implementing:**
1. ✅ Read PHASE_05_CLINICAL_SPECIFICATIONS.md (R.No 1-10)
2. ✅ Search for existing helpers in backend/
3. ✅ Read Phase 1 Reach implementation (backend/app/services/reach.py)
4. ✅ Import proven constants/helpers
5. ✅ Document edge cases
6. ✅ Write tests DURING development
7. ✅ Verify R.No 1 = 885/719/166 (Phase 1 baseline)

---

## Batch 1 Scope: R.No 1-10

### R.No 1: PWID Reach ✅ EXISTS IN PHASE 1
- **Status:** Already implemented in Phase 1
- **File:** backend/app/services/reach.py
- **Baseline:** 885 (annual), 719 (Jan-Jun), 166 (Jul-Dec)
- **Action:** REUSE, verify still works

### R.No 2: PWID New Reach
- **Formula:** COUNT(distinct CCode) where LEFT(CCode, 4) = '2026' and Risk1 = 1
- **Tables:** 01Client
- **Helper:** filter_by_period, filter_by_risk, LEFT(CCode, 4) check

### R.No 3: PWUD Reach
- **Formula:** COUNT(distinct CCode) where Risk1 = 2
- **Tables:** 01Client
- **Helper:** filter_by_risk (Risk1 = 2)

### R.No 4: SP/PT/FM/other Reach
- **Formula:** COUNT(distinct CCode) where Risk1 > 2
- **Tables:** 01Client
- **Helper:** filter_by_risk (Risk1 > 2)

### R.No 5: OVP Reach (Aggregate)
- **Formula:** sum of R.No 3 and 4
- **Dependency:** R.No 3, R.No 4
- **Helper:** Simple addition

### R.No 6: PWID HTS (new)
- **Formula:** COUNT(distinct CCode) where earliest occurrence, Testing_for in (1;3;5;7;12;15;16;18), Retesting NAP=0, Retesting GF=0, Risk1=1
- **Tables:** 01Client, 02IService
- **Helper:** earliest_occurrence, check_retesting_flags
- **Special:** Earliest occurrence logic (GROUP BY CCode, MIN date)

### R.No 7: PWUD HTS (new)
- **Formula:** Same as R.No 6, but Risk1 = 2
- **Tables:** 01Client, 02IService
- **Helper:** earliest_occurrence, check_retesting_flags

### R.No 8: SP/PT/FM/other HTS (new)
- **Formula:** Same as R.No 6, but Risk1 > 2
- **Tables:** 01Client, 02IService
- **Helper:** earliest_occurrence, check_retesting_flags

### R.No 9: OVP HTS (new) (Aggregate)
- **Formula:** sum of R.No 7 and 8
- **Dependency:** R.No 7, R.No 8
- **Helper:** Simple addition

### R.No 10: PWID HIV+ (new)
- **Formula:** COUNT(CCode) where Results=1, Testing_for in (1;3;5;7;12;15;16;18), Retesting GF=0, Risk1=1
- **Tables:** 01Client, 05HIV
- **Helper:** check_retesting_flags, filter_by_risk
- **Note:** COUNT (not distinct) - counts test records

---

## Pre-Implementation Checklist (lan2-read-before-implementing)

### 1. Search for Existing Constants ✅

**Commands to run:**
```bash
grep -r "PERIODS\|Risk1\|Testing_for" backend/app/services/
grep -r "Retesting.*NAP\|Retesting.*GF" backend/app/services/
```

**Expected findings:**
- `PERIODS` in backend/app/services/reach.py
- Risk1 filtering logic in reach.py
- Need to document Testing_for values

**Record:**
| Constant | File | Line | Value |
|----------|------|------|-------|
| PERIODS | reach.py | 4 | {'annual': (1, 12), 'jan-jun': (1, 6), 'jul-dec': (7, 12)} |
| Risk1=1 (PWID) | reach.py | 34 | Used in filter |

---

### 2. Search for Helper Functions ✅

**Commands to run:**
```bash
grep -r "parse_date\|filter.*period" backend/app/services/
grep -r "def.*filter\|def.*parse" backend/app/services/
```

**Expected findings:**
- `parse_date()` in reach.py
- Need to implement: `filter_by_risk()`, `earliest_occurrence()`, `check_retesting_flags()`

**Record:**
| Helper | Found? | Location | Action |
|--------|--------|----------|--------|
| parse_date | ✅ Yes | reach.py:6-16 | REUSE |
| filter_by_period | ⚠️ Inline | reach.py | Extract to helpers.py |
| filter_by_risk | ❌ No | - | IMPLEMENT in helpers.py |
| earliest_occurrence | ❌ No | - | IMPLEMENT in helpers.py |
| check_retesting_flags | ❌ No | - | IMPLEMENT in helpers.py |

---

### 3. Read Proven Implementations ✅

**Files to read:**
```bash
cat backend/app/services/reach.py
cat backend/app/services/data_sources/mis_reader.py
cat backend/app/services/data_sources/snapshot.py
```

**What to reuse:**
- `parse_date()` from reach.py ✅
- `calculate_reach()` from reach.py (R.No 1) ✅
- `MISReader` from mis_reader.py ✅
- `DataSnapshot` from snapshot.py ✅

---

### 4. Verify Assumptions Against Code ✅

| Assumption | Evidence | Verified? |
|------------|----------|-----------|
| PERIODS constant exists | reach.py:4 | ✅ Yes |
| parse_date() handles nulls | reach.py:6-16 | ✅ Yes |
| Risk1=1 for PWID | reach.py:34, PHASE_05_CLINICAL_SPECIFICATIONS.md | ✅ Yes |
| Testing_for values | PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 6 | ✅ Documented |
| Retesting flags | PHASE_05_CLINICAL_SPECIFICATIONS.md | ✅ Documented |

---

### 5. Import Before Implementing ✅

**Import template:**
```python
# backend/app/services/clinical/engine.py

# Reuse from Phase 1
from ..reach import parse_date, calculate_reach, PERIODS

# Reuse from Phase 4
from ..data_sources.snapshot import DataSnapshot
from ..data_sources.mis_reader import MISReader

# New clinical helpers (to implement)
from .helpers import (
    filter_by_period,
    filter_by_risk,
    earliest_occurrence,
    check_retesting_flags,
    calculate_breakdown
)
```

---

## Implementation Structure

### Directory Structure
```
backend/app/services/clinical/
├── __init__.py
├── catalog.py          # KPI metadata (R.No, risk, category, Mx ID)
├── engine.py           # Main calculation engine
├── helpers.py          # Helper functions
└── kpis/
    ├── __init__.py
    ├── reach.py        # R.No 1-5 (Reach calculations)
    └── hts.py          # R.No 6-9 (HTS calculations)
```

### Files to Create

**1. backend/app/services/clinical/catalog.py**
```python
"""KPI metadata catalog - R.No 1-98"""

KPI_CATALOG = [
    {
        "r_no": 1,
        "risk": "PWID",
        "category": "Reach",
        "indicator": "Number of people who inject drugs (PWID) reached with HIV prevention programmes",
        "mx_id": 1,
        "implemented": True  # Phase 1
    },
    {
        "r_no": 2,
        "risk": "PWID",
        "category": "New Reach",
        "indicator": "Percentage of New KP (new PWID) reached with HIV prevention programs",
        "mx_id": 2,
        "implemented": False
    },
    # ... R.No 3-10
]
```

**2. backend/app/services/clinical/helpers.py**
```python
"""Clinical calculation helper functions"""

from datetime import datetime
from typing import List, Dict, Optional

# Reuse from Phase 1
from ..reach import parse_date, PERIODS

def filter_by_period(rows: List[Dict], period: str, year: int, date_field: str = 'ISDate') -> List[Dict]:
    """Filter rows by period (annual, jan-jun, jul-dec)."""
    # Implementation from PHASE_05_IMPLEMENTATION_GUIDE.md
    pass

def filter_by_risk(rows: List[Dict], risk_value: int) -> List[Dict]:
    """Filter by Risk1 field: PWID=1, PWUD=2, Other>2."""
    # Implementation from PHASE_05_IMPLEMENTATION_GUIDE.md
    pass

def earliest_occurrence(rows: List[Dict], group_by: str, date_field: str) -> List[Dict]:
    """Return earliest record per group (for HTS KPIs)."""
    # Used by R.No 6-8
    # Group by CCode, return MIN(date) record per group
    pass

def check_retesting_flags(row: Dict) -> bool:
    """Check if Retesting NAP=0 and Retesting GF=0."""
    # Used by newly diagnosed KPIs
    pass
```

**3. backend/app/services/clinical/kpis/reach.py**
```python
"""Reach calculations - R.No 1-5"""

from typing import Dict, List
from ...reach import calculate_reach  # R.No 1 from Phase 1
from ..helpers import filter_by_risk

def calculate_r_no_2(snapshot, period='annual', year=2026) -> Dict:
    """R.No 2: PWID New Reach - LEFT(CCode, 4) = year"""
    # Implementation
    pass

def calculate_r_no_3(snapshot, period='annual', year=2026) -> Dict:
    """R.No 3: PWUD Reach"""
    # Implementation
    pass

# ... R.No 4-5
```

**4. backend/app/services/clinical/kpis/hts.py**
```python
"""HTS calculations - R.No 6-10"""

from typing import Dict
from ..helpers import earliest_occurrence, check_retesting_flags, filter_by_risk

def calculate_r_no_6(snapshot, period='annual', year=2026) -> Dict:
    """R.No 6: PWID HTS (new) - Earliest occurrence"""
    # Implementation
    pass

# ... R.No 7-10
```

**5. backend/app/services/clinical/engine.py**
```python
"""Clinical KPI calculation engine"""

from typing import Dict, List, Optional
from ..data_sources.snapshot import DataSnapshot
from .kpis import reach, hts

def calculate_kpi(r_no: int, snapshot: DataSnapshot, period: str = 'annual', year: int = 2026) -> Dict:
    """Calculate a single KPI by R.No"""
    
    # Dispatch to appropriate module
    if 1 <= r_no <= 5:
        return reach.calculate(r_no, snapshot, period, year)
    elif 6 <= r_no <= 10:
        return hts.calculate(r_no, snapshot, period, year)
    else:
        raise ValueError(f"R.No {r_no} not implemented in this batch")

def calculate_batch(r_nos: List[int], snapshot: DataSnapshot, period: str = 'annual', year: int = 2026) -> Dict:
    """Calculate multiple KPIs"""
    results = {}
    for r_no in r_nos:
        results[r_no] = calculate_kpi(r_no, snapshot, period, year)
    return results
```

---

## Testing Strategy

### Unit Tests (Per KPI)
```python
# backend/tests/unit/test_clinical_kpis.py

def test_r_no_1_annual_matches_phase_1_baseline():
    """R.No 1 Annual MUST match Phase 1: 885."""
    snapshot = load_test_snapshot()
    result = calculate_kpi(1, snapshot, period='annual', year=2026)
    assert result['value'] == 885  # EXACT match required

def test_r_no_1_jan_jun_matches_phase_1_baseline():
    """R.No 1 Jan-Jun MUST match Phase 1: 719."""
    snapshot = load_test_snapshot()
    result = calculate_kpi(1, snapshot, period='jan-jun', year=2026)
    assert result['value'] == 719  # EXACT match required

def test_r_no_1_jul_dec_matches_phase_1_baseline():
    """R.No 1 Jul-Dec MUST match Phase 1: 166."""
    snapshot = load_test_snapshot()
    result = calculate_kpi(1, snapshot, period='jul-dec', year=2026)
    assert result['value'] == 166  # EXACT match required
```

---

## Critical Success Criteria

**R.No 1 (PWID Reach) MUST match Phase 1 baseline:**
- Annual: 885 ✅
- Jan-Jun: 719 ✅
- Jul-Dec: 166 ✅

**If R.No 1 doesn't match:**
- 🛑 STOP implementation
- Investigate root cause
- Fix data pipeline issue
- Reverify before continuing

**Once R.No 1 verified:**
- ✅ Data pipeline proven to work
- ✅ Continue R.No 2-10 implementation
- ✅ Launch WP-05B in parallel (Option B)

---

## Implementation Steps

**Step 1:** Create directory structure
**Step 2:** Implement helpers.py (extract/reuse from reach.py)
**Step 3:** Implement catalog.py (KPI metadata)
**Step 4:** Implement R.No 1 (verify baseline 885/719/166)
**Step 5:** If R.No 1 matches, implement R.No 2-5 (Reach)
**Step 6:** Implement R.No 6-10 (HTS)
**Step 7:** Write unit tests
**Step 8:** Integration test all 10 KPIs
**Step 9:** Owner incremental review

---

**Status:** READY TO START  
**Branch:** Create wp-05a-batch-01 from phase-05/integration  
**Next:** Launch implementation agents with lan2-read-before-implementing checklist
