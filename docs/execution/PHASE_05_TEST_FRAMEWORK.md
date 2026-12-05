# Phase 5 Test Framework

**Version:** 1.0  
**Date:** 27 January 2027  
**Purpose:** Comprehensive testing strategy for Phase 5 implementation (Clinical KPIs, Logistics, Cross-Checks)

---

## 1. Phase 1 Baseline (Reference Truth)

### 1.1 Core Baseline Values

**Source:** `D:\LAN2\docs\phase_1_evidence\ADO_PARITY_RESULT.json`

**Data Integrity:**
- **Total rows:** 2,128 across 6 tables
- **01Client:** 950 rows
- **Essential (LMIS):** 12 rows
- **2Description (LMIS):** 353 rows
- **5Receive (LMIS):** 178 rows
- **6Issue (LMIS):** 230 rows
- **7Consumption (LMIS):** 405 rows

**R.No 1 (PWID Reach) - IMMUTABLE BASELINE:**
- **Annual:** 885 clients
- **Jan-Jun:** 719 clients
- **Jul-Dec:** 166 clients

**Input File Hashes:**
- **MIS:** `2bd8f3e5752c83da2a5305aeef6c6474ddd745fa4d9ac8a514892902b2524230`
- **LMIS:** `962068a42b7b7e0fdba31be31b4a2c90d4d52d4a10d099b13ba06d4259eded36`

**Configuration:**
- **Reporting Year:** 2026
- **Data Source:** ADO/ACE reader (Python)
- **Normalization:** Native datetimes, exact decimal spelling, boolean distinct from number

---

## 2. Test Input Files

### 2.1 File Locations

**Location:** `D:\LAN2\.private\` (gitignored)

**MIS Database:**
- Path: `.private/test_mis_2026.mdb`
- Hash: Must match `2bd8f3e5752c83da2a5305aeef6c6474ddd745fa4d9ac8a514892902b2524230`
- Tables: 01Client, 02IService, 03RService, 04HEService, 05HIV, PE, ICG, 34CBS_testing, 35CBS_tester

**LMIS Database:**
- Path: `.private/test_lmis_2026.mdb`
- Hash: Must match `962068a42b7b7e0fdba31be31b4a2c90d4d52d4a10d099b13ba06d4259eded36`
- Tables: Essential, 2Description, 5Receive, 6Issue, 7Consumption

### 2.2 Test Data Isolation Rules

**NEVER:**
- Touch installed demo databases
- Modify production data
- Commit test databases to Git

**ALWAYS:**
- Use `.private/` directory for test data
- Verify file hashes before testing
- Use isolated copies for destructive tests

---

## 3. Test Strategy by Work Package

### 3.1 WP-05A: Clinical KPIs (98 KPIs)

#### 3.1.1 Verification Approach

**R.No 1 (PWID Reach) - Anchor Test:**
- **MUST match Phase 1 baseline exactly:** 885/719/166
- **Purpose:** Validates entire data pipeline (reader → service → calculation)
- **Failure:** Any deviation requires root cause analysis before proceeding

**R.No 2-98 - Specification Validation:**
- Verify logic against `PHASE_05_CLINICAL_SPECIFICATIONS.md`
- Test edge cases per category
- Validate breakdown dimensions (gender, age, service point, risk)

#### 3.1.2 Test Types

**Unit Tests (Per KPI):**
- Input: Filtered dataset per specification
- Output: Single numeric value
- Assertion: Matches expected value OR follows specification logic
- Coverage: All 98 KPIs

**Period Tests:**
- Annual (Jan 1 - Dec 31, 2026)
- Jan-Jun (Jan 1 - Jun 30, 2026)
- Jul-Dec (Jul 1 - Dec 31, 2026)
- Assertion: Annual = Jan-Jun + Jul-Dec (where applicable)

**Breakdown Tests:**
- Gender: Male, Female, (blank/null)
- Age groups: <15, 15-24, 25-49, ≥50
- Service points: Drop-in Center, Outreach, (others per data)
- Risk categories: PWID (Risk1=1), PWUD (Risk1=2), SP/PT/FM (Risk1>2)

**Aggregation Tests:**
- OVP KPIs (R.No 5, 9, 13, 17, 21, 25, 29, 33, 37, 41, 45, 49, 53, 57, 61, 67, 71, 75, 79)
- Formula: OVP = sum of PWUD + SP/PT/FM
- Assertion: Calculated value matches formula

**Derived KPI Tests:**
- R.No 94 (ART+MMT): Clients on both treatments (self-join on 03RService)
- R.No 95-98 (Co-infections): Combine Previous Status + Test Results

#### 3.1.3 Edge Cases

**Null/Missing Data:**
- Client with no services → Should not appear in service-based KPIs
- Service with null Testing flag → Exclude from testing counts
- Test with null Results → Exclude from positive counts

**Zero Values:**
- Zero consumption → MOS = 0 (not division by zero error)
- Zero distribution → Flag in cross-checks
- Zero tests → Valid if client category not tested

**Date Boundaries:**
- Service on 2026-01-01 00:00:00 → Included in Jan-Jun
- Service on 2026-06-30 23:59:59 → Included in Jan-Jun
- Service on 2026-07-01 00:00:00 → Included in Jul-Dec
- Service on 2026-12-31 23:59:59 → Included in Jul-Dec and Annual

**Risk Category Filtering:**
- Risk1 = 1 → PWID only
- Risk1 = 2 → PWUD only
- Risk1 > 2 → SP/PT/FM/other
- Risk1 null/0 → Should be excluded or handled per specification

**Earliest Occurrence Logic (R.No 6-8, 14-16):**
- Client with multiple HIV tests → Count only earliest test per client
- Filter: Retesting NAP = 0 (not a retest)
- Aggregation: COUNT DISTINCT CCode

**Last Month Snapshot (R.No 91, 93):**
- Active PE/ICG at end of reporting period only
- Filter: Status = 1 in December 2026 (or last month of period)
- Not cumulative across period

#### 3.1.4 Acceptance Criteria

**Mandatory:**
- R.No 1 matches 885/719/166 exactly
- All 98 KPIs have passing unit tests
- Period totals reconcile (Annual = Jan-Jun + Jul-Dec where applicable)
- Specifications followed exactly (no formula deviations)

**Owner Incremental Review:**
- After every 10 KPIs implemented
- Review calculation logic and test results
- Approve before proceeding to next batch

---

### 3.2 WP-05B: Logistics KPIs

#### 3.2.1 Verification Approach

**Transaction Replay Validation:**
- Process Receive → Issue → Consumption in chronological order
- Verify lot-level balances (mainStoreSoh + subStoreSoh)
- Aggregate to item level (DesID)
- Aggregate to essential level (EID)

**SOH Formula Verification:**
- Main Store: opening + received - issued
- Sub Store: issued_to_substore - consumed_from_substore
- Combined SOH: mainStoreSoh + subStoreSoh

**Consumption Average:**
- Formula: totalConsumed / 6 (6-month period)
- Rounding: 1 decimal place
- Zero handling: Returns 0.0 (not null)

**MOS Calculation:**
- Formula: combinedSoh / averageConsumption
- Rounding: 1 decimal place
- Zero average: MOS = 0

#### 3.2.2 Test Types

**Transaction Replay Tests:**
- Input: Chronologically sorted transactions
- Process: Replay in order (Receive → Issue → Consumption)
- Output: Lot balances, item balances, essential balances
- Assertion: Balances match expected state

**Store Accounting Tests:**
- Receive adds to Main Store
- Issue reduces Main Store
- Issue with IssTo=5 adds to Sub Store
- Consumption reduces Sub Store (only if lot issued to sub store)

**MOS Threshold Tests:**
- MOS < 1.0 → Critical stock alert
- 1.0 ≤ MOS < 2.0 → Reorder warning
- MOS ≥ 2.0 → Optimal

**Expiry Tests:**
- Expired (≤ today) → Critical severity
- ≤ 3 months → High severity
- 3-6 months → Medium severity
- > 6 months → No alert

**Lot Tracking Tests:**
- Each ItemID maintains separate balance
- Positive lots included by default
- Negative lots excluded (unless includeNegativeLots = true)

#### 3.2.3 Edge Cases

**ItemID → DesID Resolution:**
- ItemID not in 5Receive → Transaction ignored (cannot resolve)
- Multiple lots (ItemIDs) with same DesID → Aggregate correctly

**Sub Store Consumption:**
- Consumption for lot NOT issued to sub store → Records consumption but no stock deduction
- Consumption for lot issued to sub store → Deducts from subStoreSoh

**Zero Consumption:**
- averageConsumption = 0 → MOS = 0
- Zero stock + zero consumption → No alert
- Positive stock + zero consumption → Critical alert (MOS = 0)

**Negative Balances:**
- Negative lot balance → Excluded by default
- Over-consumption → May result in negative subStoreSoh (data quality issue)

**Missing Expiry Dates:**
- Lot with no ExDate → "No Expiry" label
- No expiry alert generated

#### 3.2.4 Acceptance Criteria

**Mandatory:**
- All transactions processed in chronological order
- ItemID → DesID mapping correct for all Issue/Consumption records
- SOH formulas match specification exactly
- MOS calculations match specification (1 decimal place rounding)
- Expiry alerts generated for all lots within 6-month window
- Store accounting accurate (Main vs Sub Store)

---

### 3.3 WP-05C: Cross-Checks (60 CCIDs)

#### 3.3.1 Verification Approach

**MIS Internal Checks (CCIDs 1-50):**
- Data quality within clinical tables
- Registration vs service consistency
- Testing flag vs test log reconciliation
- Referral flag vs referral log matching

**MIS-LMIS Reconciliation (CCIDs 51-63):**
- Compare clinical consumption with logistics consumption
- Reconciliation month filter (selected-month logic)
- Keyword-based and Essential-based lookups

**CBS Validation (CCIDs 65-69):**
- Bidirectional checks (05HIV.cbs ↔ 34CBS_testing)
- Demographic consistency
- Tester code validation

#### 3.3.2 Test Types

**Per-CCID Unit Tests:**
- Known-good data → Should pass (no failures)
- Known-bad data → Should fail with correct clue text
- Edge cases → Handle nulls, empty tables, boundary dates

**Cross-Table Matching Tests:**
- CCode matching (case-sensitive)
- Date matching with 24-hour tolerance (CCIDs 25-28)
- Count reconciliation (CCIDs 12-14, 17-18, 29)

**MIS-LMIS Reconciliation Tests:**
- Reconciliation month filtering (not cumulative)
- Keyword matching (case-insensitive substring)
- Essential ID matching with Otype filter
- Description exclusion keywords

**Aggregation Tests:**
- Per-client grouping (cumulative counts)
- Cross-table count comparisons
- Duplicate detection (CCID 66)

#### 3.3.3 Edge Cases

**Date Matching with Tolerance (CCIDs 25-28):**
- Same date (0 hours difference) → Match
- 23 hours difference → Match
- 25 hours difference → No match (flag as discrepancy)

**HIV Retesting Within 3 Months (CCID 19):**
- 89 days apart → No flag
- 90 days apart → No flag
- 89.9 days apart → Flag
- Multiple tests: Check all consecutive pairs

**Remark Exclusion (CCIDs 6, 16, 19, 70):**
- 05HIV.Remark starts with 'H' → Exclude client from check
- Case-insensitive after trim
- Applies to entire client, not just specific records

**MIS-LMIS Keyword Matching:**
- "determine" matches "HIV Determine Test Kit"
- "3cc" matches "Syringe 3cc" but not "Syringe 3cc Low Deadspace"
- Exclusion keywords prevent false positives

**CCID 71 (Repeated HIV Testing):**
- First test: Retesting NAP can be 0/blank (acceptable)
- Second test: Retesting NAP MUST be 1
- Third+ tests: Retesting NAP MUST be 1
- Requires sorting by ISDate within each client

**Empty Tables (CCIDs 49-50):**
- PE table empty → Flag as failure
- ICG table empty → Flag as failure
- Zero rows is a data quality issue

#### 3.3.4 Acceptance Criteria

**Mandatory:**
- All 60 CCIDs have passing unit tests
- Known-good data passes all checks
- Known-bad data fails with correct clue messages
- MIS-LMIS reconciliation uses correct month filter (not cumulative)
- Remark exclusions applied correctly
- CCID 71 sorting logic handles second/later rows correctly

**Owner Incremental Review:**
- After MIS checks (CCIDs 1-50)
- After MIS-LMIS checks (CCIDs 51-63)
- After CBS checks (CCIDs 64-71)

---

## 4. Test Data Isolation

### 4.1 Directory Structure

```
D:\LAN2\.private\
├── test_mis_2026.mdb          # Clinical data (Phase 1 baseline)
├── test_lmis_2026.mdb         # Logistics data (Phase 1 baseline)
├── test_subset_pwid.mdb       # Smaller dataset for unit tests
├── test_edge_cases.mdb        # Synthetic edge case data
└── test_results\
    ├── kpi_results.json       # Calculated KPI values
    ├── logistics_results.json # Calculated logistics metrics
    └── crosscheck_results.json # Cross-check pass/fail results
```

### 4.2 Test Data Sources

**Phase 1 Baseline (Primary):**
- Full 2026 dataset with 2,128 rows
- Use for integration tests and final validation
- Hash verification required before each test run

**Subset Data (Unit Tests):**
- 10-20 clients with known characteristics
- Covers all risk categories (PWID, PWUD, SP/PT/FM)
- All service types represented
- Faster execution for iterative development

**Edge Case Data (Synthetic):**
- Null/missing values
- Boundary dates (year start/end, period boundaries)
- Zero consumption, zero distribution
- Duplicate records
- Invalid references (unregistered clients)

### 4.3 Test Data Never Use

**DO NOT USE:**
- Installed demo databases in `D:\LAN\`
- Production data with real client information
- Data without verified hashes
- Modified copies of reference data

---

## 5. Test Execution

### 5.1 Test Runner

**Framework:** pytest

**Command:**
```bash
# Run all Phase 5 tests
pytest backend/tests/phase_5/ -v

# Run only clinical KPI tests
pytest backend/tests/phase_5/test_clinical_kpis.py -v

# Run only R.No 1 (anchor test)
pytest backend/tests/phase_5/test_clinical_kpis.py::test_r_no_1_pwid_reach -v

# Run with coverage
pytest backend/tests/phase_5/ --cov=backend/services/clinical_kpis --cov-report=html
```

### 5.2 Automated Regression

**Trigger:** Every commit to phase-05/* branches

**Scope:**
- All 98 clinical KPIs
- All logistics calculations
- All 60 cross-checks
- R.No 1 anchor test (must pass)

**Output:**
- Pass/fail status per test
- Coverage report
- Performance benchmarks (execution time)

### 5.3 Integration Tests

**Scope:** Combined calculations across work packages

**Tests:**
- End-to-end: Reader → Services → KPIs
- Cross-WP: Clinical KPIs reference logistics data
- API: Request → Response with correct format

**Example:**
```python
def test_full_pipeline():
    # Read data
    mis_data = read_mis_database(".private/test_mis_2026.mdb")
    lmis_data = read_lmis_database(".private/test_lmis_2026.mdb")
    
    # Calculate KPIs
    clinical = calculate_clinical_kpis(mis_data, period="annual")
    logistics = calculate_logistics_metrics(lmis_data)
    crosschecks = run_crosschecks(mis_data, lmis_data)
    
    # Verify R.No 1
    assert clinical["R.No 1"]["annual"] == 885
    assert clinical["R.No 1"]["jan_jun"] == 719
    assert clinical["R.No 1"]["jul_dec"] == 166
```

---

## 6. Verification Checkpoints

### 6.1 After WP-05A: Clinical KPIs

**Owner Incremental Review:**
- Review every 10 KPIs (10 checkpoints total)
- Verify calculation logic matches specification
- Test edge cases discovered during implementation
- Approve before proceeding to next batch

**Deliverables:**
- 98 passing unit tests
- R.No 1 matches 885/719/166
- Test coverage ≥ 90%
- Performance: <5 seconds for all 98 KPIs

### 6.2 After WP-05B: Logistics

**Owner Review:**
- Verify transaction replay logic
- Check store accounting (Main vs Sub)
- Validate MOS and expiry calculations
- Review alert generation

**Deliverables:**
- All logistics tests passing
- SOH calculations correct
- MOS thresholds accurate
- Expiry alerts within 6-month window

### 6.3 After WP-05C: Cross-Checks

**Owner Incremental Review:**
- After MIS checks (CCIDs 1-50)
- After MIS-LMIS checks (CCIDs 51-63)
- After CBS checks (CCIDs 64-71)

**Deliverables:**
- All 60 CCIDs have passing tests
- Known failures detected correctly
- Clue messages accurate and helpful

### 6.4 After WP-05F: Integration

**Owner UAT:**
- Full API requests with real data
- Dashboard displays correct values
- Breakdowns sum to totals
- Periods sum correctly (Annual = Jan-Jun + Jul-Dec)

**Deliverables:**
- All integration tests passing
- API response format correct
- Performance within targets (<10s end-to-end)
- UAT pass with owner approval

---

## 7. Edge Cases to Test

### 7.1 Clinical KPIs Edge Cases

**Null/Missing Data:**
- Client with no Risk1 → Exclude from risk-based KPIs
- Service with null ISDate → Exclude from period filtering
- Test with null Testing_for → Exclude from test counts
- Referral with null DateFr → Exclude from period filtering

**Zero Values:**
- Client tested but Results = 0 → Not counted in positive KPIs
- Client with zero condoms distributed → Flag in CCID 2
- Zero services → Client excluded from service-based KPIs

**Date Edge Cases:**
- Service on 2026-01-01 00:00:00 → Jan-Jun period
- Service on 2026-06-30 23:59:59 → Jan-Jun period
- Service on 2026-07-01 00:00:00 → Jul-Dec period
- Service on 2026-12-31 23:59:59 → Jul-Dec and Annual periods
- Service on 2025-12-31 → Excluded (not in 2026)
- Service on 2027-01-01 → Excluded (not in 2026)

**Risk Category Boundaries:**
- Risk1 = 1 → PWID
- Risk1 = 2 → PWUD
- Risk1 = 3 → SP/PT/FM (Risk1 > 2)
- Risk1 = 4 → SP/PT/FM (Risk1 > 2)
- Risk1 = 0 → Should be excluded or treated as missing
- Risk1 = null → Should be excluded

**Earliest Occurrence (R.No 6-8, 14-16):**
- Client with 1 test → Count that test
- Client with 2 tests (same day) → Count first by time
- Client with 2 tests (different days) → Count earliest by date
- Client with Retesting NAP = 1 → Exclude (not earliest)

**Co-infection Logic (R.No 96-98):**
- Client with Previous HTC Status = 1 AND test Results = 1 → HIV positive (avoid double-counting)
- Client with Previous HBV Status = 1 OR test Results = 1 → HBV positive (either condition)
- Triple co-infection: All three conditions must be true

### 7.2 Logistics Edge Cases

**ItemID → DesID Resolution:**
- ItemID in 6Issue but not in 5Receive → Cannot resolve, ignore transaction
- ItemID in 7Consumption but not in 5Receive → Cannot resolve, ignore transaction

**Sub Store Logic:**
- Lot issued to IssTo = 5 → Can have consumption deducted
- Lot issued to IssTo = 1 → Cannot have consumption deducted (external issue)
- Consumption without prior issue to sub store → Recorded but no stock deduction

**Zero Consumption:**
- Item with totalConsumed = 0 → averageConsumption = 0, MOS = 0
- Item with combinedSoh > 0 and averageConsumption = 0 → MOS = 0, triggers critical alert
- Item with combinedSoh = 0 and averageConsumption = 0 → MOS = 0, no alert

**Negative Balances:**
- Lot with negative mainStoreSoh → Data quality issue (over-issued)
- Lot with negative subStoreSoh → Data quality issue (over-consumed)
- Combined negative balance → Excluded by default

**Expiry Dates:**
- Lot with no ExDate → "No Expiry", no alert
- Lot expired yesterday → Critical severity
- Lot expires in 2 months → High severity
- Lot expires in 5 months → Medium severity
- Lot expires in 8 months → No alert (beyond 6-month window)

### 7.3 Cross-Check Edge Cases

**Date Matching with Tolerance:**
- Service and referral on same date → Match
- Service and referral 12 hours apart → Match
- Service and referral 25 hours apart → No match (flag)
- Service with null date → Cannot match, flag as missing referral

**Count Reconciliation:**
- 3 service records with Testing = 1, 3 test logs → Pass
- 3 service records with Testing = 1, 2 test logs → Fail (count mismatch)
- 0 service records, 0 test logs → Pass (both zero)

**MIS-LMIS Reconciliation Month:**
- Test on 2026-05-01 with reconciliation month = 2026-05 → Included
- Test on 2026-04-30 with reconciliation month = 2026-05 → Excluded (wrong month)
- Test on 2026-05-31 23:59:59 with reconciliation month = 2026-05 → Included

**Remark Exclusion:**
- 05HIV.Remark = "H123" → Exclude client
- 05HIV.Remark = " h " (lowercase, whitespace) → Exclude client (case-insensitive after trim)
- 05HIV.Remark = "ABC" → Do not exclude
- 05HIV.Remark = null → Do not exclude

**CCID 71 Sorting:**
- Client with 1 HIV test → No flag (only one test)
- Client with 2 tests: first has Retesting NAP = 0, second has Retesting NAP = 1 → Pass
- Client with 2 tests: first has Retesting NAP = 0, second has Retesting NAP = 0 → Fail (second should be 1)
- Client with 3 tests: first = 0, second = 1, third = 0 → Fail (third should be 1)

---

## 8. Test Validation

### 8.1 Validation Against Phase 1 Evidence

**Primary Validation:**
- R.No 1 (PWID Reach) = 885/719/166
- Use identical input files (hash verification)
- Compare calculated values with Phase 1 baseline

**Acceptable Deviations:**
- None for R.No 1 (must match exactly)
- R.No 2-98: May differ if specification interpretation changed
- Document any deviations and rationale

### 8.2 Test Data Verification

**Before Each Test Run:**
```python
import hashlib

def verify_test_data():
    # Verify MIS hash
    with open(".private/test_mis_2026.mdb", "rb") as f:
        mis_hash = hashlib.sha256(f.read()).hexdigest()
    assert mis_hash == "2bd8f3e5752c83da2a5305aeef6c6474ddd745fa4d9ac8a514892902b2524230"
    
    # Verify LMIS hash
    with open(".private/test_lmis_2026.mdb", "rb") as f:
        lmis_hash = hashlib.sha256(f.read()).hexdigest()
    assert lmis_hash == "962068a42b7b7e0fdba31be31b4a2c90d4d52d4a10d099b13ba06d4259eded36"
```

### 8.3 Regression Detection

**After Each Implementation:**
- Run all prior tests to ensure no regressions
- R.No 1 must continue to pass
- Document any intentional changes to expected values

---

## 9. Performance Targets

### 9.1 Execution Time Targets

**Clinical KPIs (98 KPIs):**
- Individual KPI: <100ms
- All 98 KPIs: <5 seconds
- With breakdowns: <10 seconds

**Logistics:**
- Transaction replay (2,128 rows): <2 seconds
- SOH calculations: <1 second
- Expiry alerts: <1 second

**Cross-Checks (60 CCIDs):**
- Individual CCID: <200ms
- All 60 CCIDs: <10 seconds

**End-to-End (Full API Request):**
- Read data: <1 second
- Calculate all metrics: <15 seconds
- Format response: <1 second
- **Total: <20 seconds**

### 9.2 Memory Targets

**Peak Memory Usage:**
- <200 MB for full dataset
- <50 MB for subset data
- No memory leaks during repeated runs

---

## 10. Test Documentation

### 10.1 Test Case Format

```python
def test_r_no_1_pwid_reach_annual():
    """
    R.No 1: PWID Reach (Annual)
    
    Specification:
    - COUNT(DISTINCT CCode) from 01Client where Risk1 = 1
    - Period: Annual (Jan 1 - Dec 31, 2026)
    
    Expected: 885 clients
    
    Edge Cases Tested:
    - Risk1 = 1 (PWID only)
    - Risk1 = 2 (PWUD excluded)
    - Risk1 null (excluded)
    - Duplicate CCode (counted once)
    """
    # Setup
    data = read_test_data("test_mis_2026.mdb")
    
    # Execute
    result = calculate_r_no_1(data, period="annual")
    
    # Assert
    assert result == 885, f"Expected 885, got {result}"
```

### 10.2 Test Evidence

**For Each Test:**
- Input data description
- Expected output
- Actual output
- Pass/fail status
- Execution time
- Any deviations from specification

**Store in:**
- `.private/test_results/`
- JSON format for automated processing
- Human-readable summary for manual review

---

## 11. Acceptance Criteria Summary

### 11.1 WP-05A: Clinical KPIs

✅ R.No 1 matches 885/719/166 exactly  
✅ All 98 KPIs have passing unit tests  
✅ Specifications followed exactly (no formula deviations)  
✅ Owner incremental review passed (every 10 KPIs)  
✅ Test coverage ≥ 90%  
✅ Performance: <5 seconds for all 98 KPIs  

### 11.2 WP-05B: Logistics

✅ All transactions processed in chronological order  
✅ ItemID → DesID mapping correct  
✅ SOH formulas match specification  
✅ MOS calculations match specification (1 decimal place)  
✅ Expiry alerts generated correctly  
✅ Store accounting accurate (Main vs Sub)  

### 11.3 WP-05C: Cross-Checks

✅ All 60 CCIDs have passing tests  
✅ Known-good data passes all checks  
✅ Known-bad data fails with correct clues  
✅ MIS-LMIS reconciliation uses correct month filter  
✅ Remark exclusions applied correctly  
✅ CCID 71 sorting logic correct  

### 11.4 WP-05F: Integration

✅ All integration tests passing  
✅ API response format correct  
✅ Dashboard displays correct values  
✅ Breakdowns sum to totals  
✅ Periods reconcile (Annual = Jan-Jun + Jul-Dec)  
✅ Performance within targets (<20s end-to-end)  
✅ Owner UAT passed  

---

## End of Test Framework

**Next Steps:**
1. Set up test data in `.private/` directory
2. Implement test harness (pytest fixtures)
3. Write unit tests in parallel with implementation
4. Run regression tests after each work package
5. Document any test failures and resolutions
6. Obtain owner approval at each checkpoint
