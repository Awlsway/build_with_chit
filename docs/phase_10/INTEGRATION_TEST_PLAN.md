# Phase 10: Integration Test Plan

**Project:** LAN Dashboard Rebuild  
**Phase:** 10 of 12  
**Document Version:** 1.0  
**Date:** December 2026  
**Status:** Ready for Execution

---

## Document Purpose

This document defines the integration test scenarios for Phase 10 (Installation & Packaging). Integration tests verify that all components work together correctly in a production-like deployment configuration.

**Scope:** End-to-end testing of the complete deployment package on development machine, with clear separation of what requires owner UAT on clean machines.

---

## Table of Contents

1. [Test Environment](#1-test-environment)
2. [Test Scenarios](#2-test-scenarios)
3. [Test Execution Order](#3-test-execution-order)
4. [Pass/Fail Criteria](#4-passfail-criteria)
5. [Test Data Requirements](#5-test-data-requirements)
6. [Limitations and Constraints](#6-limitations-and-constraints)

---

## 1. Test Environment

### 1.1 Development Machine Testing

**Environment:**
- Windows 10/11 development machine
- Python 3.11.9 installed
- Node.js installed
- Development tools present
- Git repository present

**Limitations:**
- Cannot verify "runs without Python" (requires clean machine)
- Cannot verify before-first-logon timing (requires reboot test)
- Cannot verify ACE offline installation (requires clean machine)

**What CAN be tested:**
- Backend executable functionality
- Frontend build completeness
- Configuration template processing
- Database initialization logic
- Script syntax and logic
- API endpoints
- Service configuration files

### 1.2 Owner UAT Environment (Future)

**Required for full acceptance:**
- 2+ clean Windows machines (VMs or physical)
- No Python, Node.js, or development tools
- Fresh Windows 10, Windows 11, or Server 2019/2022
- Network connectivity
- Sample MIS/LMIS databases
- ACE driver installer available

---

## 2. Test Scenarios

### Integration Test 1: Backend Executable Startup

**Objective:** Verify backend executable starts and responds to API requests

**Prerequisites:**
- Backend built: `backend/dist/lan-dashboard/lan-dashboard.exe`
- Configuration file exists
- Test MIS/LMIS databases available

**Test Steps:**
1. Navigate to backend dist directory
2. Create minimal test config.toml
3. Run: `lan-dashboard.exe --config config.toml`
4. Wait for startup (max 30 seconds)
5. Test health endpoint: `GET http://localhost:8000/api/health`
6. Test MIS discovery endpoint: `GET http://localhost:8000/api/mis/discovery`
7. Verify process memory usage
8. Stop process gracefully

**Expected Results:**
- Executable starts without errors
- Health endpoint returns 200 OK with valid JSON
- MIS discovery returns facility list
- Memory usage ~54 MiB (Phase 1 baseline)
- Process stops cleanly

**Pass Criteria:**
- All endpoints respond within 1 second
- No unhandled exceptions
- Clean startup and shutdown

---

### Integration Test 2: Frontend Build Verification

**Objective:** Verify frontend production build is complete and optimized

**Prerequisites:**
- Frontend built: `frontend/dist/`

**Test Steps:**
1. Verify index.html exists and has correct asset references
2. Check bundle sizes:
   - Total uncompressed < 2 MB
   - Total gzipped < 500 KB
3. Verify chunk files exist (3-5 chunks expected)
4. Check asset hashes in filenames
5. Serve frontend via backend and load in browser
6. Test all major routes load
7. Verify no console errors

**Expected Results:**
- index.html references correct hashed assets
- Bundle sizes within target range
- All routes navigate successfully
- Charts render
- Excel export available
- No 404 errors for assets

**Pass Criteria:**
- Build size targets met
- No broken asset references
- Application functional

---

### Integration Test 3: Database Initialization

**Objective:** Verify all 7 application databases initialize correctly

**Prerequisites:**
- Backend executable or Python environment
- Write access to test directory

**Test Steps:**
1. Create test `.private/` directory
2. Run database initialization:
   ```
   python -m app.setup.database_init <test-path>
   ```
3. Verify 7 databases created:
   - accounts.db
   - audit.db
   - supervision.db
   - outreach.db
   - backup_catalog.db
   - backup_jobs.db
   - documents_metadata.db
4. Check each database schema
5. Verify PRAGMA settings (WAL mode, foreign keys)
6. Run SQLite integrity check on each database

**Expected Results:**
- All 7 databases created
- Correct schemas applied
- Schema version = 1
- WAL mode enabled
- Foreign keys enabled
- Integrity check passes

**Pass Criteria:**
- All databases created without errors
- Schemas match specification
- No corruption detected

---

### Integration Test 4: Configuration Loading

**Objective:** Verify configuration template processing and runtime loading

**Prerequisites:**
- config.template.toml exists
- Backend executable or Python environment

**Test Steps:**
1. Load config.template.toml
2. Replace placeholders:
   - {{MIS_PATH}} → test MIS path
   - {{LMIS_PATH}} → test LMIS path
   - {{STORAGE_ROOT}} → test storage path
   - {{REPORTING_YEAR}} → 2026
3. Write config.toml
4. Validate TOML syntax
5. Start backend with generated config
6. Verify backend loads configuration correctly
7. Test configuration values via API or logs

**Expected Results:**
- Placeholders replaced correctly
- TOML syntax valid
- Backend loads configuration
- Paths normalized (forward slashes)
- Reporting year applied

**Pass Criteria:**
- Configuration loads without errors
- All required keys present
- Values applied correctly

---

### Integration Test 5: Service Configuration Validation

**Objective:** Verify Windows service configuration files are correct

**Prerequisites:**
- Service configuration files exist in deployment/service/

**Test Steps:**
1. Validate lan-dashboard-service.xml syntax
2. Verify executable path references
3. Verify working directory
4. Verify log configuration
5. Verify failure recovery settings
6. Check service install/uninstall scripts syntax
7. Validate PowerShell scripts with PSScriptAnalyzer

**Expected Results:**
- XML is well-formed
- Paths use %BASE% variable correctly
- Log rotation configured (10 MB × 8 files)
- Restart delays: 1 min, 2 min, 5 min
- Scripts pass syntax validation

**Pass Criteria:**
- Service XML validates
- Scripts have no syntax errors
- Configuration matches specification

---

### Integration Test 6: Installation Script Validation

**Objective:** Verify installation scripts are syntactically correct and handle errors

**Prerequisites:**
- Installation scripts exist in deployment/scripts/

**Test Steps:**
1. Run PSScriptAnalyzer on all PowerShell scripts
2. Verify required parameters defined
3. Check error handling (try/catch blocks)
4. Verify rollback logic exists
5. Test pre-flight checks in isolation:
   - Administrator check
   - Windows version check
   - .NET Framework check
   - ACE driver detection
6. Validate path normalization logic
7. Test configuration template replacement logic

**Expected Results:**
- All scripts pass static analysis
- Error handling present
- Rollback logic defined
- Pre-flight checks functional
- Path handling correct

**Pass Criteria:**
- No critical PSScriptAnalyzer warnings
- All scripts syntactically valid
- Logic tests pass

---

### Integration Test 7: End-to-End Deployment Simulation

**Objective:** Simulate full deployment cycle on development machine

**Prerequisites:**
- Complete deployment package
- Test installation directory
- Test MIS/LMIS databases

**Test Steps:**
1. Create test installation directory
2. Run configuration generation
3. Copy backend dist to test location
4. Copy frontend dist to test location
5. Copy service files to test location
6. Generate config.toml from template
7. Initialize databases
8. Start backend manually (not as service)
9. Access frontend via browser
10. Test login with test admin account
11. Verify MIS/LMIS data loads
12. Test report generation
13. Test Excel export
14. Stop backend
15. Clean up test installation

**Expected Results:**
- All files copy successfully
- Configuration generated correctly
- Databases initialize
- Backend starts and serves frontend
- Login successful
- Data loads from MIS/LMIS
- Reports generate
- Export works
- Clean shutdown

**Pass Criteria:**
- Complete deployment cycle works
- No manual fixes required
- All functionality operational

---

### Integration Test 8: Update Simulation

**Objective:** Verify update process preserves data and configuration

**Prerequisites:**
- Existing test installation (from Test 7)
- New version of backend/frontend

**Test Steps:**
1. Create test installation with v1.0
2. Create test user data:
   - Add user account
   - Upload test document
   - Create supervision record
3. Note configuration settings
4. Simulate update:
   - Backup current installation
   - Replace backend executable
   - Replace frontend dist
   - Keep config.toml
   - Keep .private/ databases
5. Start updated installation
6. Verify data preserved:
   - User account still exists
   - Document still accessible
   - Supervision record intact
7. Verify configuration unchanged

**Expected Results:**
- Update completes without data loss
- All user data preserved
- Configuration intact
- Application functional after update

**Pass Criteria:**
- Zero data loss
- Configuration preserved
- Application works after update

---

### Integration Test 9: Uninstall Simulation

**Objective:** Verify uninstall removes application cleanly with optional data preservation

**Prerequisites:**
- Test installation

**Test Steps:**
1. Install to test directory
2. Create test data
3. Scenario A: Uninstall with data preservation
   - Run uninstall with KeepData flag
   - Verify executables removed
   - Verify .private/ preserved
   - Verify config.toml preserved
4. Scenario B: Complete uninstall
   - Reinstall
   - Run uninstall without KeepData
   - Verify everything removed

**Expected Results:**
- Scenario A: Application removed, data intact
- Scenario B: Everything removed, no leftovers

**Pass Criteria:**
- Uninstall options work as expected
- No orphaned files
- Registry clean (if any entries made)

---

## 3. Test Execution Order

Execute tests in this sequence:

### Phase 1: Component-Level Tests (1-2 hours)
1. Test 2: Frontend Build Verification
2. Test 1: Backend Executable Startup
3. Test 3: Database Initialization
4. Test 4: Configuration Loading

### Phase 2: Integration-Level Tests (1-2 hours)
5. Test 5: Service Configuration Validation
6. Test 6: Installation Script Validation

### Phase 3: System-Level Tests (2-3 hours)
7. Test 7: End-to-End Deployment Simulation
8. Test 8: Update Simulation
9. Test 9: Uninstall Simulation

**Total Estimated Time:** 4-7 hours on development machine

---

## 4. Pass/Fail Criteria

### Overall Pass Criteria

Phase 10 integration tests PASS if:
- ✅ All 9 test scenarios pass
- ✅ No P0 (blocker) defects found
- ✅ All P1 (high) defects resolved or documented for UAT
- ✅ Test execution completes in estimated timeframe

### Individual Test Pass Criteria

Each test scenario has specific pass criteria listed in its definition. Generally:
- **Pass:** All expected results achieved, no errors
- **Pass with Notes:** Minor issues documented, functionality works
- **Fail:** Critical functionality broken, manual intervention required
- **Blocked:** Cannot execute due to missing prerequisite

### Defect Severity Levels

**P0 (Blocker):**
- Installation fails completely
- Backend won't start
- Critical data loss
- Security vulnerability
- **Action:** Must fix before UAT

**P1 (High):**
- Degraded functionality
- Poor performance (>2× baseline)
- User experience issues
- **Action:** Fix if possible, or document for UAT

**P2 (Medium):**
- Minor bugs
- Documentation errors
- Cosmetic issues
- **Action:** Document, fix in future update

**P3 (Low):**
- Enhancement requests
- Nice-to-have features
- **Action:** Document for future consideration

---

## 5. Test Data Requirements

### MIS/LMIS Test Databases

Required test databases:
- **MIS:** Access database with realistic facility data (can use Phase 1-9 test data)
- **LMIS:** Access database with LMIS data
- **Size:** Representative sample (100-1000 records)
- **Location:** Accessible path from test installation

### Test User Accounts

Create test accounts with different roles:
- Admin user (full permissions)
- Officer user (read/write)
- Assistant user (read-only)
- Guest user (minimal access)

### Test Documents

Upload test documents:
- PDF files (various sizes)
- Excel files
- Image files
- Edge cases: very large files (near 50 MB limit)

### Test Supervision Records

Create test supervision records:
- Draft records
- Completed records
- Records with comments
- Edge cases: very long comment text

---

## 6. Limitations and Constraints

### What Cannot Be Tested on Development Machine

**Clean Installation Testing:**
- Cannot verify "runs without Python installed"
- Cannot verify "runs without Node.js installed"
- Cannot verify ACE offline installation flow
- Cannot verify before-first-logon service startup
- **Requires:** UAT on clean machines

**Service Testing:**
- Cannot fully test Windows service integration
- Cannot test automatic startup on reboot
- Cannot test service account permissions
- Cannot test service failure recovery
- **Requires:** UAT with actual service installation

**Network/Firewall Testing:**
- Cannot test from network clients
- Cannot verify firewall rule functionality
- Cannot test with antivirus software
- **Requires:** UAT in production-like environment

**Performance Testing:**
- Development machine may have different performance characteristics
- Cannot verify performance on minimum-spec hardware
- **Requires:** UAT on target hardware

### Testing Assumptions

1. **MIS/LMIS access:** Assumes test databases available and readable
2. **Permissions:** Assumes Administrator rights on development machine
3. **Ports:** Assumes port 8000 available
4. **Disk space:** Assumes adequate disk space for test installations
5. **ACE driver:** Assumes ACE driver already installed on dev machine

### Risk Mitigation

**Risk:** Integration tests pass on dev machine but fail on clean machine  
**Mitigation:** 
- Explicit documentation of what requires UAT
- Conservative pass criteria
- Owner UAT on 2+ clean machines before acceptance

**Risk:** Test data doesn't represent production  
**Mitigation:**
- Use Phase 1-9 test data (proven)
- Test with realistic data volumes
- Edge case testing

**Risk:** Time overrun  
**Mitigation:**
- Automated tests where possible
- Prioritize critical tests
- Document any skipped tests

---

## Test Execution Instructions

### Pre-Execution Checklist

Before starting integration tests:
- [ ] Backend built and executable present
- [ ] Frontend built and dist present
- [ ] Test MIS/LMIS databases prepared
- [ ] Test installation directory available
- [ ] Administrator rights confirmed
- [ ] 4-7 hours allocated for testing
- [ ] Test results document prepared

### During Execution

1. Execute tests in order
2. Document results immediately
3. Take screenshots of key evidence
4. Log all defects found
5. Note execution time for each test
6. Stop on P0 defects, document and fix

### Post-Execution

1. Compile test results document
2. Classify defects by severity
3. Create defect tracking list
4. Identify what requires UAT
5. Update Phase 10 status
6. Prepare UAT guide for owner

---

## Appendix: Test Environment Setup

### Setup Test Installation Directory

```powershell
# Create clean test environment
$testRoot = "C:\LAN-Dashboard-Test"
Remove-Item $testRoot -Recurse -Force -ErrorAction SilentlyContinue
New-Item -Path $testRoot -ItemType Directory -Force

# Create subdirectories
New-Item -Path "$testRoot\backend" -ItemType Directory
New-Item -Path "$testRoot\frontend" -ItemType Directory
New-Item -Path "$testRoot\service" -ItemType Directory
New-Item -Path "$testRoot\.private" -ItemType Directory
```

### Setup Test Databases

```powershell
# Point to existing Phase 1-9 test databases
$misPath = "D:\LAN\.private\source\test-MIS.accdb"
$lmisPath = "D:\LAN\.private\source\test-LMIS.accdb"
```

### Cleanup After Testing

```powershell
# Remove test installation
Remove-Item $testRoot -Recurse -Force
```

---

**Document Version History:**
- 1.0 (December 2026) - Initial test plan for WP-10H

---

**Prepared by:** Claude Code  
**Review Status:** Ready for Execution
