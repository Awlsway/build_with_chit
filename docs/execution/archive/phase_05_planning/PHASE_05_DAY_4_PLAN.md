# Phase 5 Day 4 Plan - Baseline Test Data Capture

**Date:** 26 January 2027  
**Goal:** Capture expected outputs from existing executable for all calculations  
**Approach:** Run existing Node.js dashboard and capture baseline data

---

## Tasks

### Task 1: Setup Test Environment
- Verify existing executable location: D:\LAN
- Identify test data: Phase 1 reference files
- Prepare output capture strategy

### Task 2: Capture Clinical KPI Baselines (98 KPIs)
- Run existing executable with Phase 1 reference files
- Capture output for all 98 KPIs
- Verify against Phase 1 Reach baseline (885/719/166)
- Document period outputs (annual, Jan-Jun, Jul-Dec)
- Document breakdowns (gender, age, service point, risk)

### Task 3: Capture Logistics Baselines
- Capture MOS calculations
- Capture SOH (Stock on Hand) calculations
- Capture consumption calculations
- Capture expiry alerts
- Capture low stock alerts

### Task 4: Capture Cross-Check Baselines (60 CCIDs)
- Capture all 60 cross-check rule outputs
- Capture counts (how many failures)
- Capture descriptions (exact text)
- Capture clues/details where available

### Task 5: Document Edge Cases
- Null handling
- Zero values
- Negative values
- Missing clients
- Duplicate records

### Task 6: Create Baseline JSON
- Compile all captured data into structured JSON
- Include input hashes, configuration, cutoff dates
- Create comparison framework (expected vs actual)

---

## Output

**File:** `D:\LAN2\docs\execution\PHASE_05_BASELINE_TEST_DATA.json`

**Structure:**
```json
{
  "source": "D:\\LAN existing executable",
  "captureDate": "2027-01-26",
  "inputFiles": {
    "mis": "...",
    "misHash": "2bd8f3e5...",
    "lmis": "...",
    "lmisHash": "962068a4..."
  },
  "configuration": {
    "reportingYear": 2026,
    "cutoffMonth": "2026-12"
  },
  "clinical": {
    "kpis": [
      {
        "rNo": 1,
        "indicator": "PWID Reach",
        "value": 885,
        "breakdown": {
          "gender": {"Male": 650, "Female": 230, "Other": 5},
          "ageGroup": {"<25": 300, "25 & above": 585},
          "servicePoint": {"Outreach": 500, "DIC": 385},
          "riskGroup": {"PWID": 885}
        }
      },
      ...
    ]
  },
  "logistics": { ... },
  "crossChecks": { ... },
  "edgeCases": { ... }
}
```

---

**Status:** READY TO START  
**Parallel Tasks:** Yes - can capture clinical, logistics, cross-checks independently  
**Monitoring:** Active - check progress, restart if silent, validate output
