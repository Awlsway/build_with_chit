# Phase 8 Manual Test Checklist

**Purpose**: Runtime verification tasks that require manual execution due to environment constraints  
**Date**: January 26, 2027  
**Phase**: Phase 8 - Outreach Integration  
**Prerequisites**: Python environment, Node.js, running backend server

---

## Pre-Testing Setup

### Environment Preparation
- [ ] Verify Python 3.10+ installed: `python --version`
- [ ] Verify Node.js 18+ installed: `node --version`
- [ ] Verify dependencies installed: `cd backend && pip install -r requirements.txt`
- [ ] Verify frontend dependencies: `cd frontend && npm install`
- [ ] Locate database: `backend/.private/outreach.db` exists
- [ ] Check config file: Review `config.toml` for outreach settings

---

## Phase 1: Database Verification (15 minutes)

### Database Existence and Integrity
- [ ] **Verify database exists**:
  ```bash
  ls -la backend/.private/outreach.db
  ```
  Expected: File exists with size > 0

- [ ] **Check database integrity**:
  ```bash
  sqlite3 backend/.private/outreach.db "PRAGMA integrity_check;"
  ```
  Expected: Output "ok"

### Schema Verification
- [ ] **Count tables**:
  ```bash
  sqlite3 backend/.private/outreach.db "SELECT COUNT(*) FROM sqlite_master WHERE type='table';"
  ```
  Expected: 14 tables

- [ ] **List all tables**:
  ```bash
  sqlite3 backend/.private/outreach.db ".tables"
  ```
  Expected tables:
  - outreach_audit_events
  - outreach_backups
  - outreach_certificate_renewals
  - outreach_certificate_trust
  - outreach_certificates
  - outreach_devices
  - outreach_encounters
  - outreach_hotspot_peers
  - outreach_hotspots
  - outreach_operations
  - outreach_pairing_codes
  - outreach_schema_version
  - outreach_sync_batches
  - outreach_workers

- [ ] **Check schema version**:
  ```bash
  sqlite3 backend/.private/outreach.db "SELECT version FROM outreach_schema_version;"
  ```
  Expected: 1

- [ ] **Verify WAL mode enabled**:
  ```bash
  sqlite3 backend/.private/outreach.db "PRAGMA journal_mode;"
  ```
  Expected: wal

- [ ] **Verify foreign keys enabled**:
  ```bash
  sqlite3 backend/.private/outreach.db "PRAGMA foreign_keys;"
  ```
  Expected: 1

### Record Counts
- [ ] **Check initial data** (may be empty, that's OK):
  ```bash
  sqlite3 backend/.private/outreach.db "
  SELECT 
    'workers' as table_name, COUNT(*) as count FROM outreach_workers
  UNION ALL SELECT 'hotspots', COUNT(*) FROM outreach_hotspots
  UNION ALL SELECT 'encounters', COUNT(*) FROM outreach_encounters
  UNION ALL SELECT 'devices', COUNT(*) FROM outreach_devices
  UNION ALL SELECT 'operations', COUNT(*) FROM outreach_operations;
  "
  ```
  Expected: Valid counts (0 or more for each)

---

## Phase 2: Backend Unit Tests (30 minutes)

### Schema Tests
- [ ] **Run schema tests**:
  ```bash
  cd backend
  python -m pytest tests/unit/outreach/test_schema.py -v --tb=short
  ```
  Expected: All tests pass
  - Document: Total tests
  - Document: Pass count
  - Document: Fail count (should be 0)

### Service Tests (if exist)
- [ ] **Run service tests**:
  ```bash
  cd backend
  python -m pytest tests/unit/outreach/services/ -v --tb=short 2>/dev/null || echo "No service tests found"
  ```
  Expected: All tests pass or directory doesn't exist
  - Document: Total tests
  - Document: Pass/fail counts

---

## Phase 3: Backend Integration Tests (30 minutes)

### WP-08A Integration Tests
- [ ] **Run WP-08A integration tests**:
  ```bash
  cd backend
  python -m pytest tests/integration/outreach/test_wp08a_integration.py -v --tb=short
  ```
  Expected: 24+ tests pass (from integration report)
  - Document: Total tests
  - Document: Pass count
  - Document: Fail count
  - Document: Any failures with details

### Cross-Service Integration
- [ ] **Run all integration tests**:
  ```bash
  cd backend
  python -m pytest tests/integration/outreach/ -v --tb=short
  ```
  Expected: All integration tests pass
  - Document: Total test count
  - Document: Pass/fail breakdown

---

## Phase 4: Backend API Tests (30 minutes)

### Enrollment API Tests
- [ ] **Run enrollment API tests**:
  ```bash
  cd backend
  python -m pytest tests/api/test_outreach_enrollment.py -v --tb=short
  ```
  Expected: All tests pass
  - Document: Pass/fail count

### Certificates API Tests
- [ ] **Run certificate API tests**:
  ```bash
  cd backend
  python -m pytest tests/api/test_outreach_certificates.py -v --tb=short
  ```
  Expected: All tests pass
  - Document: Pass/fail count

### Backup API Tests
- [ ] **Run backup API tests**:
  ```bash
  cd backend
  python -m pytest tests/api/test_outreach_backup.py -v --tb=short
  ```
  Expected: All tests pass
  - Document: Pass/fail count

### Reports API Tests
- [ ] **Run reports API tests**:
  ```bash
  cd backend
  python -m pytest tests/api/test_outreach_reports.py -v --tb=short
  ```
  Expected: All tests pass
  - Document: Pass/fail count

### Status API Tests
- [ ] **Run status API tests**:
  ```bash
  cd backend
  python -m pytest tests/api/test_outreach_status.py -v --tb=short
  ```
  Expected: All tests pass
  - Document: Pass/fail count

### All API Tests Combined
- [ ] **Run all API tests together**:
  ```bash
  cd backend
  python -m pytest tests/api/test_outreach_*.py -v --tb=short
  ```
  Expected: All API tests pass
  - Document: Total count
  - Document: Pass/fail summary

---

## Phase 5: Backend Startup and Health (15 minutes)

### Backend Server Startup
- [ ] **Start backend server**:
  ```bash
  cd backend
  python start.py
  # or
  python -m uvicorn app.main_v2:app --host 0.0.0.0 --port 8454
  ```
  Expected: 
  - Server starts without errors
  - No import errors
  - No configuration errors
  - Listening on port 8454

- [ ] **Check startup logs**:
  - Look for outreach router registration messages
  - Verify no errors during initialization
  - Document any warnings

### Health Endpoint
- [ ] **Test health endpoint** (in separate terminal):
  ```bash
  curl http://localhost:8454/health
  ```
  Expected: JSON response with status "ok"

### API Documentation
- [ ] **Access API docs**:
  ```bash
  curl http://localhost:8454/docs
  ```
  Expected: OpenAPI documentation HTML
  
- [ ] **Open in browser**: http://localhost:8454/docs
  - Verify all 21 Outreach endpoints visible
  - Check endpoint groupings (tags)
  - Verify schemas defined

---

## Phase 6: API Endpoint Testing (30 minutes)

**Note**: These tests verify endpoints exist and return correct HTTP codes. Full functional testing requires authentication and test data.

### Status Endpoints (Public or requires auth)
- [ ] **Test status endpoint**:
  ```bash
  curl -i http://localhost:8454/api/outreach/status
  ```
  Expected: 
  - NOT 404 (endpoint exists)
  - 401/403 (requires auth) OR 200 (if public)
  - Document: HTTP status code

### Reports Endpoints (Requires auth)
- [ ] **Test months endpoint**:
  ```bash
  curl -i http://localhost:8454/api/outreach/report/months
  ```
  Expected: 401/403 (requires auth), NOT 404

- [ ] **Test options endpoint**:
  ```bash
  curl -i http://localhost:8454/api/outreach/report/options
  ```
  Expected: 401/403 (requires auth), NOT 404

- [ ] **Test summary endpoint**:
  ```bash
  curl -i http://localhost:8454/api/outreach/report/summary
  ```
  Expected: 401/403 (requires auth), NOT 404

- [ ] **Test records endpoint**:
  ```bash
  curl -i http://localhost:8454/api/outreach/report/records
  ```
  Expected: 401/403 (requires auth), NOT 404

### Enrollment Endpoints (Requires auth)
- [ ] **Test pairing codes endpoint**:
  ```bash
  curl -i -X POST http://localhost:8454/api/outreach/pairing-codes
  ```
  Expected: 401/403 (requires auth), NOT 404

- [ ] **Test devices list endpoint**:
  ```bash
  curl -i http://localhost:8454/api/outreach/devices
  ```
  Expected: 401/403 (requires auth), NOT 404

### Backup Endpoints (Requires auth)
- [ ] **Test backup status endpoint**:
  ```bash
  curl -i http://localhost:8454/api/outreach/backups/status
  ```
  Expected: 401/403 (requires auth), NOT 404

- [ ] **Test backup creation endpoint**:
  ```bash
  curl -i -X POST http://localhost:8454/api/outreach/backups
  ```
  Expected: 401/403 (requires auth), NOT 404

### Sync Endpoints (Requires device auth)
- [ ] **Test sync batches endpoint** (port 3443 or 8454):
  ```bash
  curl -i -X POST http://localhost:8454/api/v1/sync/batches \
    -H "Content-Type: application/json" \
    -d '{}'
  ```
  Expected: 401/403 (requires device auth), NOT 404

- [ ] **Test sync status endpoint**:
  ```bash
  curl -i http://localhost:8454/api/v1/sync/status
  ```
  Expected: 401/403 (requires device auth), NOT 404

### Endpoint Summary
- [ ] **Document endpoint verification**:
  - Total endpoints tested: _____
  - Endpoints returning 404 (BAD): _____
  - Endpoints returning 401/403 (GOOD): _____
  - Endpoints returning 200 (if any public): _____

---

## Phase 7: Frontend Build and Verification (20 minutes)

### TypeScript Compilation
- [ ] **Run TypeScript type check**:
  ```bash
  cd frontend
  npm run type-check
  # or
  npx tsc --noEmit
  ```
  Expected: 
  - No compilation errors
  - Document: Total files checked
  - Document: Any warnings

### Build Process
- [ ] **Run production build**:
  ```bash
  cd frontend
  npm run build
  ```
  Expected:
  - Build succeeds
  - No errors
  - dist/ directory created
  - Document: Build time
  - Document: Bundle size
  - Document: Number of modules

### Component Verification
- [ ] **Verify components exist**:
  ```bash
  cd frontend
  ls -la src/components/outreach/
  ```
  Expected files:
  - OutreachFilters.tsx
  - OutreachReports.tsx
  - RecordsTab.tsx
  - SummaryTab.tsx

- [ ] **Check imports in main.tsx**:
  ```bash
  cd frontend
  grep -n "Outreach" src/main.tsx
  ```
  Expected:
  - Import statement present
  - Navigation entries present
  - Component render present

### Development Server (Optional)
- [ ] **Start dev server**:
  ```bash
  cd frontend
  npm run dev
  ```
  Expected: Server starts on port 5173 or similar

- [ ] **Access in browser**: http://localhost:5173
  - Login works
  - Navigate to Outreach tab
  - Verify components render
  - Check browser console for errors

---

## Phase 8: Integration Validation (30 minutes)

### Complete Workflow Test (Requires running backend + frontend)

#### Authentication Flow
- [ ] Login as admin user
- [ ] Verify session cookie set
- [ ] Navigate to Outreach tab
- [ ] Verify no immediate errors

#### Outreach Reports Screen
- [ ] **Summary Tab**:
  - Loads without errors
  - Shows month filter
  - Shows worker filter
  - Shows hotspot filter
  - Displays summary cards (may be empty)
  - No console errors

- [ ] **Records Tab**:
  - Loads without errors
  - Shows search input
  - Shows pagination controls
  - Table renders (may be empty)
  - No console errors

#### API Integration
- [ ] **Network tab inspection**:
  - Open browser DevTools > Network
  - Navigate to Outreach > Summary
  - Verify API calls made:
    - /api/outreach/report/months
    - /api/outreach/report/options
    - /api/outreach/report/summary
  - Document: HTTP status codes
  - Document: Response times
  - Document: Any errors

#### Error Handling
- [ ] **Test error states**:
  - Logout and try accessing Outreach
  - Expected: Redirect to login or error message
  - Document: Behavior

---

## Phase 9: Code Quality Verification (15 minutes)

### Python Code Quality
- [ ] **Run flake8** (if installed):
  ```bash
  cd backend
  flake8 app/repositories/outreach/ app/services/outreach/ app/api/outreach*.py
  ```
  Expected: No critical issues

- [ ] **Check for TODO/FIXME**:
  ```bash
  cd backend
  grep -rn "TODO\|FIXME" app/repositories/outreach/ app/services/outreach/
  ```
  Expected: Document any found

### TypeScript Code Quality
- [ ] **Run ESLint** (if configured):
  ```bash
  cd frontend
  npm run lint
  ```
  Expected: No critical issues

- [ ] **Check for console.log**:
  ```bash
  cd frontend
  grep -rn "console.log" src/components/outreach/
  ```
  Expected: None in production code

---

## Phase 10: Documentation Verification (10 minutes)

### Required Documentation
- [ ] **Verify docs exist**:
  ```bash
  ls -la docs/*Outreach*.md docs/execution/PHASE_08.md
  ```
  Expected files:
  - Outreach_Backup_Restore_Runbook.md
  - Outreach_LAN_API_Technical_Contract_v1.md
  - Outreach_Minimal_Reporting_Data_Mapping.md
  - PHASE_08.md

- [ ] **Check integration reports**:
  ```bash
  ls -la PHASE_8*.md WP-08*.md backend/tests/integration/outreach/*.md
  ```
  Expected:
  - PHASE_8_BACKEND_INTEGRATION_SUMMARY.md
  - WP-08D-IMPLEMENTATION-SUMMARY.md
  - WP08A_INTEGRATION_TEST_REPORT.md

### Documentation Review
- [ ] **Read PHASE_08.md**: Verify execution plan is comprehensive
- [ ] **Read Technical Contract**: Verify API contracts documented
- [ ] **Read Backup Runbook**: Verify operational procedures documented
- [ ] **Read Integration Summary**: Verify 21 endpoints documented

---

## Success Criteria

### Must Pass (Critical)
- [ ] Database has 14 tables with correct schema
- [ ] All backend tests pass (unit + integration + API)
- [ ] Backend starts without errors
- [ ] All 21 API endpoints return non-404 status
- [ ] Frontend builds successfully
- [ ] No critical TypeScript/Python errors
- [ ] Documentation is complete

### Should Pass (Important)
- [ ] Test coverage ≥ 80%
- [ ] No authentication bypasses
- [ ] Error handling works correctly
- [ ] Frontend renders without console errors
- [ ] API response times < 2 seconds
- [ ] Code quality checks pass

### Nice to Have (Optional)
- [ ] All endpoints fully functional (requires test data)
- [ ] Complete end-to-end workflows tested
- [ ] Performance benchmarks documented
- [ ] No linting warnings

---

## Test Results Summary

### Overall Status
- [ ] ✅ PASS - All critical tests passed
- [ ] ⚠️ CONDITIONAL - Most tests passed, minor issues
- [ ] ❌ FAIL - Critical tests failed

### Metrics
- **Database**: Tables: __/14, Schema version: __
- **Unit Tests**: __/__ passing (__%)
- **Integration Tests**: __/__ passing (__%)
- **API Tests**: __/__ passing (__%)
- **API Endpoints**: __/21 verified (non-404)
- **Frontend Build**: ☐ Success ☐ Failure
- **Code Quality**: ☐ Pass ☐ Issues found

### Critical Issues Found
1. _______________________________________________
2. _______________________________________________
3. _______________________________________________

### Non-Critical Issues Found
1. _______________________________________________
2. _______________________________________________
3. _______________________________________________

### Recommendations
1. _______________________________________________
2. _______________________________________________
3. _______________________________________________

---

## Sign-Off

### Tester Information
- **Tester Name**: _______________________
- **Date Completed**: _______________________
- **Environment**: _______________________
- **Time Spent**: _______________________

### Approval
- [ ] Ready for UAT
- [ ] Ready for production deployment
- [ ] Requires fixes before UAT
- [ ] Requires fixes before deployment

**Signature**: _______________________

---

**Document Version**: 1.0  
**Last Updated**: January 26, 2027  
**Next Review**: After manual testing completion
