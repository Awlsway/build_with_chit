# WP-05F User Acceptance Testing (UAT) Procedure

**Phase:** 5 - Calculation Services  
**Work Package:** WP-05F - Integration and UAT  
**Version:** 1.0  
**Date:** Current Session  
**Prepared By:** Claude Code

---

## 1. UAT Overview

### Purpose
Verify that WP-05F integration work meets all acceptance criteria:
- All Phase 5 calculation services integrated and accessible via API
- Frontend representative views connected and functional
- Recalculation flow working (cutoff and loading triggers)
- Authorization enforced correctly
- Performance within acceptable range

### Prerequisites
- Phase 5 WP-05A through WP-05D complete (461 tests passing)
- WP-05F Batches 1-3 implemented (commits: a885cf2, ee64b91, de46f19)
- Test data sources available (MIS and LMIS Access databases)
- Application running locally or test environment

### UAT Participants
- **Project Owner**: Reviews and approves UAT results
- **Claude Code**: Provides technical support and evidence
- **Test Environment**: Local development machine (Windows)

---

## 2. Environment Setup

### Step 1: Verify Code Integration
```bash
cd D:\LAN2
git checkout phase-05/integration
git log --oneline -10
```

**Expected:** See commits a885cf2 (Batch 1), ee64b91 (Batch 2), de46f19 (Batch 3)

### Step 2: Start Application
```bash
cd backend
python -m uvicorn app.main_v2:app --reload
```

**Expected:** Server starts on http://localhost:8000

### Step 3: Load Test Data
- Option A: Configure test sources in `config.toml`
- Option B: Use actual MIS/LMIS databases from `.private/`
- Verify via UI: Data sources show "loaded successfully"

---

## 3. Acceptance Criteria Verification

### AC-1: All Services Integrated ✅

**Test:** Verify Phase 5 services integrated on phase-05/integration branch

**Procedure:**
```bash
git branch --contains HEAD
git log --oneline --all --graph | grep "WP-05"
```

**Expected:**
- On phase-05/integration branch
- Commits show WP-05A through WP-05F integration

**Evidence Location:** Git history

**Result:** ☐ PASS  ☐ FAIL

**Notes:**
_____________________________________________

---

### AC-2: Combined Regression Test Suite

**Test:** Run all Phase 5 tests (461 existing + 30 new integration = 491 tests)

**Procedure:**
```bash
cd backend
pytest tests/ -v --tb=short
```

**Expected:**
- 221 clinical tests passing (WP-05A)
- 124 logistics tests passing (WP-05B)
- 75 cross-checks tests passing (WP-05C)
- 41 targets tests passing (WP-05D)
- 30+ API integration tests passing (WP-05F)
- **Total: ~491 tests passing**
- Zero regressions from integration work

**Evidence Location:** `pytest` output, save to `docs/phase_5_evidence/WP_05F_TEST_RESULTS.txt`

**Result:** ☐ PASS  ☐ FAIL

**Notes:**
_____________________________________________

---

### AC-3: Clinical KPI Tab Connected

**Test:** Verify ClinicalKPITab displays all 98 KPIs from GET /api/data

**Procedure:**
1. Open browser: http://localhost:8000
2. Sign in as officer (officer1 / officer_pass)
3. Verify "Clinical KPIs" tab is active by default
4. Verify table shows all 98 indicators (R.No 1-98)
5. Change period selector to "January–June"
6. Verify data refreshes with different values

**Expected:**
- Tab shows "Clinical KPIs (98 indicators)"
- Key KPI cards display: Prevention Reach, HIV Testing, HIV Positive
- Table has 98 rows with R.No 1-98
- Period selector changes displayed values

**Evidence Location:** Screenshot → `docs/phase_5_evidence/WP_05F_CLINICAL_TAB.png`

**Result:** ☐ PASS  ☐ FAIL

**Notes:**
_____________________________________________

---

### AC-4: Logistics Dashboard Connected

**Test:** Verify LogisticsDashboard displays data from GET /api/lmis-data

**Procedure:**
1. Click "Logistics" tab
2. Verify summary cards show: Total Items, Critical Stock, Warning Stock
3. Verify alerts section displays (if any alerts present)
4. Verify stock status table shows items with MOS and status

**Expected:**
- Summary cards populated with counts
- Stock status table shows items with combined stock, MOS, status colors
- Showing "X of Y items" message at bottom

**Evidence Location:** Screenshot → `docs/phase_5_evidence/WP_05F_LOGISTICS_TAB.png`

**Result:** ☐ PASS  ☐ FAIL

**Notes:**
_____________________________________________

---

### AC-5: Cross-Checks Tab Connected

**Test:** Verify CrossChecksTab displays data from GET /api/audit-print-data

**Procedure:**
1. Click "Cross-Checks" tab
2. Verify summary shows: Total Checks (60), Passed, Failed, Total Failures
3. Verify table lists all 60 cross-check rules (CCIDs)
4. Verify status badges show pass/fail correctly

**Expected:**
- Summary cards show correct counts (totalChecks = 60)
- Table has 60 rows with CCIDs
- Status column shows colored badges (green=pass, red=fail)

**Evidence Location:** Screenshot → `docs/phase_5_evidence/WP_05F_CROSSCHECKS_TAB.png`

**Result:** ☐ PASS  ☐ FAIL

**Notes:**
_____________________________________________

---

### AC-6: SOH Report Tab Connected

**Test:** Verify SohPrintReport displays data from GET /api/soh-print-data

**Procedure:**
1. Click "SOH Report" tab
2. Verify "Essential Items" section displays items
3. Verify "Non-Essential Items" section displays items
4. Verify only nonzero stock shown

**Expected:**
- Essential/Non-Essential separation clear
- Each item shows: description, combined stock, lot count
- Reference date displayed

**Evidence Location:** Screenshot → `docs/phase_5_evidence/WP_05F_SOH_TAB.png`

**Result:** ☐ PASS  ☐ FAIL

**Notes:**
_____________________________________________

---

### AC-7: Cutoff Changes Trigger Recalculation

**Test:** Verify cutoff update creates new snapshot and triggers frontend refresh

**Procedure:**
1. Open browser with "Clinical KPIs" tab visible
2. Note current snapshot version (bottom of SourceStatusCard or DevTools Network tab)
3. In separate terminal/tool, call cutoff API:
   ```bash
   curl -X POST http://localhost:8000/api/cutoff \
     -H "Content-Type: application/json" \
     -b cookies.txt \
     -d '{"cutoff": {"test_cutoff": true, "timestamp": "2026-12-02"}}'
   ```
4. Observe frontend within 5 seconds
5. Verify data refetches automatically (network activity in DevTools)

**Expected:**
- API returns: `{"success": true, "version": N+1, "message": "..."}`
- Frontend polls /api/data-sources/status and detects version change
- All 4 tabs refetch their data automatically
- No manual refresh needed

**Evidence Location:** 
- API response → `docs/phase_5_evidence/WP_05F_CUTOFF_API_RESPONSE.txt`
- DevTools Network log screenshot → `docs/phase_5_evidence/WP_05F_AUTO_REFRESH.png`

**Result:** ☐ PASS  ☐ FAIL

**Notes:**
_____________________________________________

---

### AC-8: Loading Changes Trigger Recalculation

**Test:** Verify data reload creates new snapshot and triggers refresh

**Procedure:**
1. Open browser with any calculation tab visible
2. Trigger manual data reload (via UI if available, or restart server with new data)
3. Observe frontend within 5 seconds
4. Verify SourceStatusCard updates to show new snapshot version
5. Verify calculation tabs refetch data automatically

**Expected:**
- DataLoader completes → new snapshot created → version increments
- Frontend detects version change via polling
- All tabs refresh with new data
- Loading indicator shows during background load

**Evidence Location:** Screenshot showing version change and auto-refresh

**Result:** ☐ PASS  ☐ FAIL

**Notes:**
_____________________________________________

---

### AC-9: Authorization Verified

**Test:** Verify role-based access control on calculation endpoints

**Procedure:**

#### Test 9A: Guest Role Denied
1. Sign in as guest (guest1 / guest_pass)
2. Try to access any calculation tab
3. Verify 403 Forbidden response

**Expected:** Guest cannot access clinical data (403 error)

#### Test 9B: Officer Role Allowed
1. Sign in as officer (officer1 / officer_pass)
2. Access all 4 calculation tabs
3. Verify data loads successfully

**Expected:** Officer can access all tabs (200 OK)

#### Test 9C: Admin Role Allowed
1. Sign in as admin (admin1 / admin_pass)
2. Access all 4 calculation tabs
3. Verify data loads successfully
4. Test POST /api/cutoff (admin only)

**Expected:** Admin can access all tabs + cutoff API

#### Test 9D: Unauthenticated Denied
1. Open browser in incognito/private mode
2. Navigate to http://localhost:8000
3. Try to access calculation tabs without login

**Expected:** 401 Unauthorized or redirect to login

**Evidence Location:** Manual test notes or automated test output

**Result:** ☐ PASS  ☐ FAIL

**Notes:**
_____________________________________________

---

### AC-10: Responsiveness Maintained

**Test:** Verify calculation preparation is non-blocking

**Procedure:**
1. With data loaded, rapidly switch between tabs
2. Click period selector while data loading
3. Verify UI remains responsive (no freezing)
4. Verify loading indicators show during data fetch
5. Verify main thread never blocks

**Expected:**
- Tab switching instant
- Loading spinners show during API requests
- UI controls remain clickable
- No browser "Not Responding" warnings

**Technical Verification:**
- Phase 4 established: lock-free reads, background loading
- StateManager.get_snapshot() is O(1) lock-free
- Calculations happen in API request handlers (FastAPI thread pool)
- Frontend uses async fetch (non-blocking)

**Evidence Location:** Manual observation notes

**Result:** ☐ PASS  ☐ FAIL

**Notes:**
_____________________________________________

---

### AC-11: Performance Measured

**Test:** Measure cold/warm response times and memory usage

**Procedure:**
```bash
cd backend
pytest tests/integration/test_performance.py -v -s
```

**Expected:**
- GET /api/data: < 2 seconds (cold and warm)
- GET /api/lmis-data: < 2 seconds
- GET /api/audit-print-data: < 2 seconds
- GET /api/soh-print-data: < 2 seconds
- Memory usage: < 500 MiB peak
- No significant performance degradation under load

**Comparison to Phase 1 Baseline:**
- Phase 1 Reach: ~0.5s
- Phase 5 all 98 KPIs: ~1-2s (acceptable increase for 98x more data)

**Evidence Location:** Test output → `docs/phase_5_evidence/WP_05F_PERFORMANCE_RESULTS.txt`

**Result:** ☐ PASS  ☐ FAIL

**Notes:**
_____________________________________________

---

### AC-12: Failed Preparation Retains State

**Test:** Verify atomic snapshot swap preserves data on failure

**Technical Verification:**
- StateManager.swap_snapshot() uses lock-based atomic swap
- If create_next_snapshot() fails, exception raised before swap
- Current snapshot remains unchanged on failure
- No partial updates possible

**Code Review:**
Review `backend/app/services/data_sources/state_manager.py`:
- Lines 60-78: `swap_snapshot()` with lock and version check
- Lines 80-130: `create_next_snapshot()` creates fully before swap

**Expected:**
- swap_snapshot() only called with fully constructed snapshot
- Lock prevents concurrent modification
- Version check prevents stale swaps
- Failed operations don't corrupt state

**Evidence Location:** Code review + architecture documentation (WP_05F_RECALCULATION_FLOW.md)

**Result:** ☐ PASS  ☐ FAIL

**Notes:**
_____________________________________________

---

## 4. Known Limitations

Document any limitations discovered during UAT:

1. **Test Data Scope:**
   - Integration tests use minimal mock data (3 MIS clients, 2 LMIS items)
   - Full production data testing pending Phase 6 or deployment

2. **Frontend Polish:**
   - Representative views are functional but minimal
   - Full UI/UX design deferred to Phase 6

3. **Cutoff Configuration:**
   - Cutoff API accepts flexible JSON structure
   - Specific cutoff schema not yet defined (Phase 4 WP-04D work deferred)

4. **Performance:**
   - Measured with test data only
   - Production data performance to be verified with actual MIS/LMIS databases

5. **Browser Compatibility:**
   - Tested in [specify browser and version]
   - Cross-browser testing deferred to Phase 6

---

## 5. UAT Sign-Off

### Test Execution Summary

| Acceptance Criterion | Status | Evidence | Notes |
|---------------------|--------|----------|-------|
| AC-1: Services Integrated | ☐ PASS ☐ FAIL | Git history | |
| AC-2: Regression Suite | ☐ PASS ☐ FAIL | Test output | |
| AC-3: Clinical Tab | ☐ PASS ☐ FAIL | Screenshot | |
| AC-4: Logistics Tab | ☐ PASS ☐ FAIL | Screenshot | |
| AC-5: Cross-Checks Tab | ☐ PASS ☐ FAIL | Screenshot | |
| AC-6: SOH Tab | ☐ PASS ☐ FAIL | Screenshot | |
| AC-7: Cutoff Recalc | ☐ PASS ☐ FAIL | API test | |
| AC-8: Loading Recalc | ☐ PASS ☐ FAIL | Manual test | |
| AC-9: Authorization | ☐ PASS ☐ FAIL | Role tests | |
| AC-10: Responsiveness | ☐ PASS ☐ FAIL | Manual obs | |
| AC-11: Performance | ☐ PASS ☐ FAIL | Perf tests | |
| AC-12: State Safety | ☐ PASS ☐ FAIL | Code review | |

### Overall Result

☐ **PASS** - All acceptance criteria met, WP-05F approved for integration to main  
☐ **PASS with Exceptions** - Minor issues documented, approved with remediation plan  
☐ **FAIL** - Critical issues found, rework required before approval

### Approval

**Tested By:** _____________________ **Date:** __________  
**Approved By (Project Owner):** _____________________ **Date:** __________

**Signature:** _____________________

---

## 6. Next Steps

### On UAT Pass
1. Merge phase-05/integration to main (via PR with owner approval)
2. Update PROGRESS.md with Phase 5 completion status
3. Archive UAT evidence in `docs/phase_5_evidence/`
4. Proceed to Phase 6 planning

### On UAT Pass with Exceptions
1. Document exceptions and remediation plan
2. Create GitHub issues for deferred items
3. Obtain owner approval for conditional merge
4. Schedule follow-up verification

### On UAT Fail
1. Document all failing criteria with details
2. Analyze root causes
3. Create fix plan with estimated effort
4. Re-test after fixes implemented
5. Schedule UAT repeat

---

## 7. Evidence Checklist

Collect and archive the following evidence in `docs/phase_5_evidence/`:

- ☐ WP_05F_TEST_RESULTS.txt (pytest output, 491 tests)
- ☐ WP_05F_PERFORMANCE_RESULTS.txt (timing and memory)
- ☐ WP_05F_CLINICAL_TAB.png (screenshot)
- ☐ WP_05F_LOGISTICS_TAB.png (screenshot)
- ☐ WP_05F_CROSSCHECKS_TAB.png (screenshot)
- ☐ WP_05F_SOH_TAB.png (screenshot)
- ☐ WP_05F_CUTOFF_API_RESPONSE.txt (API test)
- ☐ WP_05F_AUTO_REFRESH.png (DevTools network)
- ☐ WP_05F_UAT_SIGN_OFF.pdf (this document, signed)

---

**Document End**
