# Phase 10: User Acceptance Testing (UAT) Guide

**Project:** LAN Dashboard Rebuild  
**Phase:** 10 of 12  
**Version:** 1.0  
**Date:** December 2026  
**For:** Project Owner

---

## Purpose

This guide provides step-by-step instructions for the project owner to perform User Acceptance Testing (UAT) of the Phase 10 Installation & Packaging deliverables.

**UAT Objective:** Verify that the LAN Dashboard deployment package installs and operates correctly on clean Windows machines without Python or Node.js installed.

**Critical Note:** This UAT closes the Phase 1 deferred requirement for clean installation testing, which is a **BLOCKER** for production deployment.

---

## Table of Contents

1. [UAT Prerequisites](#1-uat-prerequisites)
2. [UAT Test Machines](#2-uat-test-machines)
3. [UAT Test Scenarios](#3-uat-test-scenarios)
4. [Success Criteria](#4-success-criteria)
5. [Issue Reporting](#5-issue-reporting)
6. [UAT Checklist](#6-uat-checklist)

---

## 1. UAT Prerequisites

### 1.1 Test Machines Required

**Minimum:** 2 clean Windows machines (physical or VM)

**Recommended Configuration:**
- **Machine 1:** Windows 10 Pro (Build 19041 or later)
- **Machine 2:** Windows 11 Pro OR Windows Server 2019

**Machine Requirements:**
- Fresh Windows installation or factory reset
- **No Python installed**
- **No Node.js installed**
- **No development tools installed**
- Administrator account available
- Minimum 2 GB RAM
- Minimum 2 GB free disk space
- Network connectivity
- Modern web browser (Chrome/Edge/Firefox)

### 1.2 Software Prerequisites

Download before starting:

1. **Microsoft 365 Access Runtime x64**
   - Required for MIS/LMIS database access
   - Download: https://www.microsoft.com/en-us/download/details.aspx?id=50040
   - File: AccessDatabaseEngine_X64.exe
   - Save to USB drive or network share

2. **LAN Dashboard Deployment Package**
   - Location: D:/LAN2/deployment/
   - Contents: Backend, frontend, scripts, service, docs
   - Transfer to test machines via USB or network

### 1.3 Test Data Required

Prepare test databases:

1. **MIS Database:**
   - Sample Access database (.accdb or .mdb)
   - Should contain realistic facility data
   - Size: 10-50 MB typical
   - Copy to test machine location: D:\TestData\MIS.accdb

2. **LMIS Database:**
   - Sample Access database (.accdb or .mdb)
   - Should contain LMIS commodity data
   - Size: 5-20 MB typical
   - Copy to test machine location: D:\TestData\LMIS.accdb

### 1.4 Time Allocation

**Per Test Machine:**
- Initial setup: 15 minutes
- ACE driver installation: 10 minutes
- LAN Dashboard installation: 20-30 minutes
- Functional testing: 60-90 minutes
- Reboot testing: 15 minutes
- Cleanup/documentation: 15 minutes
- **Total: 2-3 hours per machine**

**Overall UAT:** 4-6 hours for 2 machines

---

## 2. UAT Test Machines

### 2.1 Machine Preparation

**For Each Test Machine:**

1. **Verify Clean State:**
   ```powershell
   # Check Python NOT installed
   python --version
   # Should show: 'python' is not recognized
   
   # Check Node.js NOT installed
   node --version
   # Should show: 'node' is not recognized
   ```

2. **Verify Windows Version:**
   - Run: `winver`
   - Confirm: Windows 10 Build 19041+ OR Windows 11 OR Server 2019+

3. **Verify .NET Framework:**
   - Should be pre-installed on Windows 10/11
   - Version 4.6.1 or later required
   - Check: Control Panel → Programs → Turn Windows features on/off

4. **Verify Administrator Access:**
   ```powershell
   # Open PowerShell as Administrator
   # Verify UAC prompt appeared
   ```

5. **Create Test Data Directory:**
   ```powershell
   New-Item -Path "D:\TestData" -ItemType Directory -Force
   # Copy MIS.accdb and LMIS.accdb to D:\TestData\
   ```

### 2.2 Document Machine Details

For each test machine, record:
- Machine name/ID
- Windows version (from winver)
- RAM amount
- Free disk space
- Network configuration
- Test start time

---

## 3. UAT Test Scenarios

### UAT-01: ACE Driver Installation

**Objective:** Verify ACE driver installs correctly on clean machine

**Prerequisites:**
- Clean Windows machine
- AccessDatabaseEngine_X64.exe available
- Administrator rights

**Steps:**

1. **Run ACE installer:**
   ```powershell
   # Double-click AccessDatabaseEngine_X64.exe
   # OR for silent install:
   .\AccessDatabaseEngine_X64.exe /quiet
   ```

2. **Follow installation wizard:**
   - Accept license terms
   - Choose default installation path
   - Complete installation

3. **Verify installation:**
   ```powershell
   # Check registry for ACE provider
   Get-ItemProperty "HKLM:\SOFTWARE\Microsoft\Office\*\Access Connectivity Engine" -ErrorAction SilentlyContinue
   ```

4. **Test database access:**
   - Try opening MIS.accdb with Access Runtime (if GUI available)
   - Or proceed to full installation (will verify during dashboard test)

**Expected Results:**
- ✅ ACE installer runs without errors
- ✅ Installation completes successfully
- ✅ Registry keys present for ACE provider
- ✅ No Office compatibility warnings (or handled with /passive flag)

**Pass Criteria:**
- ACE driver installed
- No blocking errors

**If Office 32-bit Already Installed:**
- Run with `/passive` flag: `AccessDatabaseEngine_X64.exe /passive`
- Acknowledge that 32-bit Office and 64-bit ACE may conflict
- Document this scenario in UAT results

---

### UAT-02: LAN Dashboard Installation

**Objective:** Perform complete installation on clean machine

**Prerequisites:**
- ACE driver installed (UAT-01)
- Deployment package copied to machine
- Administrator PowerShell open

**Steps:**

1. **Navigate to scripts directory:**
   ```powershell
   cd "C:\LAN-Dashboard-Package\deployment\scripts"
   ```

2. **Run installation script:**
   ```powershell
   .\install.ps1
   ```

3. **Respond to prompts:**
   - **Installation path:** Accept default (C:\Program Files\LAN Dashboard) OR enter custom path
   - **MIS database path:** Enter `D:\TestData\MIS.accdb`
   - **LMIS database path:** Enter `D:\TestData\LMIS.accdb`
   - **Reporting year:** Enter `2026`

4. **Observe installation progress:**
   - Pre-flight checks
   - File copying
   - Configuration generation
   - Database initialization
   - Service installation
   - Firewall configuration
   - Shortcut creation

5. **Wait for completion message:**
   - Installation should complete in 2-5 minutes
   - Note any warnings or errors

6. **Review installation log:**
   - Location shown in completion message
   - Check for any errors or warnings

**Expected Results:**
- ✅ All pre-flight checks pass (or ACE warning acknowledged)
- ✅ Files copy successfully
- ✅ Configuration generated with correct paths
- ✅ All 7 databases created
- ✅ Service installs successfully
- ✅ Service starts automatically
- ✅ Firewall rules created
- ✅ Shortcuts created on Desktop and Start Menu
- ✅ Installation completes in 2-5 minutes

**Pass Criteria:**
- Installation completes without P0 errors
- Service shows "Running" status
- All files present in installation directory

**Common Issues:**
- **ACE not found:** Install ACE driver first (UAT-01)
- **.NET Framework missing:** Install .NET 4.6.1+
- **Permission denied:** Ensure running as Administrator
- **Port 8000 in use:** Stop conflicting service

---

### UAT-03: Service Verification

**Objective:** Verify Windows service installed and running

**Prerequisites:**
- Installation completed (UAT-02)

**Steps:**

1. **Check service status:**
   ```powershell
   Get-Service -Name "LANDashboard"
   ```

2. **Verify service properties:**
   ```powershell
   Get-Service -Name "LANDashboard" | Select-Object *
   ```
   - Startup type should be "Automatic"
   - Status should be "Running"

3. **Check service logs:**
   ```powershell
   Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.out.log" -Tail 50
   ```

4. **Test service restart:**
   ```powershell
   Restart-Service -Name "LANDashboard"
   Start-Sleep -Seconds 10
   Get-Service -Name "LANDashboard"
   ```

5. **Verify service responds after restart:**
   - Open browser
   - Navigate to https://localhost:8000/api/health
   - Should return JSON response

**Expected Results:**
- ✅ Service exists and is running
- ✅ Startup type is "Automatic"
- ✅ Service logs show successful startup
- ✅ Service restarts successfully
- ✅ Health endpoint responds

**Pass Criteria:**
- Service running without errors
- Automatic startup configured
- Restart successful

---

### UAT-04: First Admin Setup

**Objective:** Create first administrator account

**Prerequisites:**
- Service running (UAT-03)
- Browser available

**Steps:**

1. **Open dashboard:**
   - Open Chrome/Edge/Firefox
   - Navigate to: https://localhost:8000
   - Accept self-signed certificate warning (expected in test environment)

2. **Verify first-admin setup appears:**
   - Should see "First Administrator Setup" page
   - Should prompt for username and password

3. **Create admin account:**
   - **Username:** testadmin
   - **Password:** TestP@ssw0rd123! (or meet complexity requirements)
   - Confirm password
   - Submit

4. **Verify account created:**
   - Should redirect to login page
   - See success message

5. **Login with new credentials:**
   - Username: testadmin
   - Password: TestP@ssw0rd123!
   - Click Login

6. **Verify dashboard loads:**
   - Should reach main dashboard
   - See navigation menu
   - See reporting year selector
   - See facility selection

**Expected Results:**
- ✅ First-admin setup page appears
- ✅ Password validation works (requires 12+ chars, complexity)
- ✅ Account created successfully
- ✅ Login successful
- ✅ Dashboard loads with navigation

**Pass Criteria:**
- Admin account created
- Login successful
- Dashboard accessible

**Common Issues:**
- **Connection refused:** Check service is running
- **Certificate warning:** Normal for self-signed cert, accept and proceed
- **Password rejected:** Ensure meets complexity requirements

---

### UAT-05: MIS/LMIS Data Loading

**Objective:** Verify MIS and LMIS data loads automatically

**Prerequisites:**
- Logged in as admin (UAT-04)

**Steps:**

1. **Wait for data loading:**
   - After login, dashboard may show "Loading MIS data..."
   - This can take 5-30 seconds depending on database size

2. **Check MIS discovery:**
   - Navigate to MIS/LMIS → Discovery (or check API directly)
   - Should see list of facilities from MIS database

3. **Verify facility count:**
   - Count should match expected facilities in test database
   - Note the count for verification

4. **Check LMIS data:**
   - Navigate to Logistics report
   - Should see commodity data

5. **Verify data refresh:**
   - Look for "Last Updated" timestamp
   - Should be recent (within last few minutes)

6. **Check for errors:**
   - Open browser Developer Tools (F12)
   - Check Console for errors
   - Should see no MIS/LMIS connection errors

**Expected Results:**
- ✅ MIS data loads automatically
- ✅ Facility list appears
- ✅ LMIS commodity data available
- ✅ No connection errors in console
- ✅ Data loads in reasonable time (< 1 minute)

**Pass Criteria:**
- Data loaded successfully
- Facility count > 0
- No critical errors

**Common Issues:**
- **Data not loading:** Check MIS/LMIS paths in config.toml
- **ACE error:** Verify ACE driver installed correctly
- **Permission denied:** Check database file permissions

---

### UAT-06: Report Generation

**Objective:** Verify all 5 reports generate correctly

**Prerequisites:**
- MIS/LMIS data loaded (UAT-05)

**Steps:**

1. **Test Clinical KPIs Report:**
   - Navigate to Reports → Clinical KPIs
   - Select facility
   - Select reporting period
   - Click Generate/View
   - Verify indicators appear (98 KPIs expected)
   - Check for data values (not all zeros/nulls)

2. **Test Logistics Report:**
   - Navigate to Reports → Logistics
   - Select facility
   - View SOH (Stock on Hand)
   - View MOS (Months of Stock)
   - Verify commodity data appears

3. **Test Cross-Checks Report:**
   - Navigate to Reports → Cross-Checks
   - View MIS-LMIS reconciliation
   - Should show comparison results

4. **Test SOH Report:**
   - Navigate to Stock → Stock on Hand
   - View current stock levels
   - Verify data present

5. **Test Targets Report:**
   - Navigate to Reports → Targets
   - View target achievement
   - Check percentage calculations

**Expected Results:**
- ✅ All 5 reports accessible
- ✅ Data loads in each report
- ✅ Calculations appear correct
- ✅ No JavaScript errors
- ✅ Charts render (if present)

**Pass Criteria:**
- All reports generate
- Data present (not all zeros)
- No blocking errors

---

### UAT-07: Excel Export

**Objective:** Verify Excel export functionality

**Prerequisites:**
- Report generated (UAT-06)

**Steps:**

1. **Generate report:**
   - Choose any report (Clinical KPIs recommended)
   - Ensure data is loaded

2. **Click Export button:**
   - Look for "Export to Excel" or Excel icon
   - Click export

3. **Verify download:**
   - File should download to Downloads folder
   - Check filename includes report name and date
   - File should be .xlsx format

4. **Open exported file:**
   - Open in Excel (if available on test machine)
   - OR verify file size > 0 bytes

5. **Verify content:**
   - If Excel available: check data present
   - Verify headers
   - Verify data rows

**Expected Results:**
- ✅ Export button works
- ✅ File downloads successfully
- ✅ File is valid Excel format
- ✅ Data present in export
- ✅ Export completes in < 10 seconds

**Pass Criteria:**
- Excel file downloads
- File size > 0 bytes
- File opens without corruption errors

---

### UAT-08: Before-First-Logon Test (CRITICAL)

**Objective:** Verify service starts before user logon (Phase 1 deferred requirement)

**Prerequisites:**
- Installation complete
- Service configured for automatic startup
- **Important:** Test machine must be rebooted WITHOUT logging in

**Steps:**

1. **Prepare test:**
   - Ensure service is running
   - Close all applications
   - Log out current user (DO NOT shut down yet)

2. **Reboot machine:**
   ```powershell
   Restart-Computer
   ```

3. **DO NOT LOG IN after reboot:**
   - Machine boots to login screen
   - **Wait at login screen** (do not enter password)

4. **From another machine on same network:**
   - Open browser
   - Navigate to: `http://<test-machine-ip>:8000/api/health`
   - Should get JSON response

5. **Alternative if no network access:**
   - Wait 2 minutes at login screen
   - Login
   - Check service status immediately:
     ```powershell
     Get-Service -Name "LANDashboard" | Select-Object StartTime, Status
     ```
   - StartTime should be BEFORE your login time

6. **Verify service log:**
   - Check service log start time
   - Should show startup before user logon

**Expected Results:**
- ✅ Service starts automatically on boot
- ✅ Service accessible BEFORE user logon
- ✅ Health endpoint responds before login
- ✅ Service log shows early startup

**Pass Criteria:**
- Service running before first user logon
- Dashboard accessible from network before login

**This Test Is CRITICAL:** This was deferred from Phase 1 and is a blocker. Document precise timing and evidence.

---

### UAT-09: Reboot Persistence Test

**Objective:** Verify service restarts automatically after reboot

**Prerequisites:**
- Before-first-logon test complete (UAT-08)
- Logged in as administrator

**Steps:**

1. **Note service status:**
   ```powershell
   Get-Service -Name "LANDashboard"
   # Should show: Running
   ```

2. **Reboot machine:**
   ```powershell
   Restart-Computer
   ```

3. **After reboot, login immediately**

4. **Check service status:**
   ```powershell
   Get-Service -Name "LANDashboard"
   ```

5. **Verify dashboard accessible:**
   - Open browser
   - Navigate to https://localhost:8000
   - Should load without manual service start

6. **Verify data loaded:**
   - Login
   - Check that MIS/LMIS data is available
   - Previous configuration should be intact

**Expected Results:**
- ✅ Service starts automatically after reboot
- ✅ Dashboard accessible immediately after login
- ✅ Configuration preserved
- ✅ Data loads normally

**Pass Criteria:**
- Service auto-starts on reboot
- Application functional after reboot
- No manual intervention needed

---

### UAT-10: User Administration

**Objective:** Verify user management functionality

**Prerequisites:**
- Logged in as admin (UAT-04)

**Steps:**

1. **Navigate to User Administration:**
   - Look for Users, Admin, or Settings menu
   - Click User Management

2. **Create new user:**
   - Click "Add User" or similar
   - **Username:** testofficer
   - **Password:** TestOfficer123!
   - **Role:** Officer
   - Save

3. **Verify user created:**
   - Should appear in user list
   - Check role is "Officer"

4. **Logout:**
   - Click Logout/Sign Out

5. **Login as new user:**
   - Username: testofficer
   - Password: TestOfficer123!

6. **Verify role permissions:**
   - Should have appropriate access
   - Should NOT see admin-only features

**Expected Results:**
- ✅ User creation works
- ✅ Roles assignable
- ✅ New user can login
- ✅ Permissions enforced by role

**Pass Criteria:**
- User created successfully
- Login works
- Role-based access control functional

---

### UAT-11: Backup Configuration

**Objective:** Verify backup system is accessible

**Prerequisites:**
- Logged in as admin

**Steps:**

1. **Navigate to Backup section:**
   - Look for Backup, Maintenance, or Settings

2. **Configure backup password:**
   - Should prompt for password on first access
   - Enter strong password
   - Confirm password

3. **Trigger manual backup:**
   - Click "Create Backup Now" or similar
   - Wait for backup to complete (10-30 seconds)

4. **Verify backup created:**
   - Check backup list
   - Should show recent backup with timestamp
   - Note backup file size

5. **Check backup location:**
   ```powershell
   Get-ChildItem "C:\Program Files\LAN Dashboard\.private\backups"
   ```
   - Should see .encrypted file(s)

**Expected Results:**
- ✅ Backup configuration accessible
- ✅ Password protection works
- ✅ Manual backup succeeds
- ✅ Backup file created with encryption
- ✅ Backup appears in catalog

**Pass Criteria:**
- Backup system functional
- Encrypted backup created

---

### UAT-12: Performance Verification

**Objective:** Verify performance meets Phase 1 baseline

**Prerequisites:**
- Dashboard running
- Data loaded

**Steps:**

1. **Measure memory usage:**
   ```powershell
   Get-Process -Name "lan-dashboard" | Select-Object WorkingSet64
   # Convert to MiB: WorkingSet64 / 1024 / 1024
   ```
   - Expected: ~54 MiB (Phase 1 baseline)
   - Acceptable range: 40-80 MiB

2. **Test API response time:**
   - Use browser Developer Tools (F12) → Network tab
   - Navigate to any report
   - Check request timing for API calls
   - Expected: ~500ms (Phase 1 baseline)
   - Acceptable range: < 2 seconds

3. **Test report generation time:**
   - Generate Clinical KPIs report
   - Measure time from click to data display
   - Expected: < 2 seconds for typical data

4. **Test Excel export time:**
   - Export report to Excel
   - Measure time from click to download
   - Expected: < 10 seconds

**Expected Results:**
- ✅ Memory usage 40-80 MiB
- ✅ API response < 2 seconds
- ✅ Report generation < 2 seconds
- ✅ Excel export < 10 seconds
- ✅ No memory leaks over 30 minutes

**Pass Criteria:**
- Performance within acceptable range
- No significant degradation from baseline

---

## 4. Success Criteria

### 4.1 Overall UAT Success Criteria

Phase 10 UAT PASSES if:

**Installation (Must Pass):**
- ✅ ACE driver installs on clean machine
- ✅ LAN Dashboard installs without errors
- ✅ Service installs and starts automatically
- ✅ Configuration generated correctly
- ✅ All databases created

**Before-First-Logon (BLOCKER - Must Pass):**
- ✅ Service starts before user logon
- ✅ Dashboard accessible before login (from network)
- ✅ Timing verified and documented

**Functionality (Must Pass):**
- ✅ First-admin setup works
- ✅ MIS/LMIS data loads
- ✅ All 5 reports generate
- ✅ Excel export works
- ✅ User administration works

**Persistence (Must Pass):**
- ✅ Service survives reboot
- ✅ Configuration preserved after reboot
- ✅ Data accessible after reboot

**Performance (Should Pass):**
- ✅ Memory usage reasonable (40-80 MiB)
- ✅ Response times acceptable (< 2s)

**Testing Coverage (Must Pass):**
- ✅ Tested on 2+ clean machines
- ✅ Windows 10 and Windows 11 (or Server 2019) covered
- ✅ All 12 UAT scenarios attempted

### 4.2 Pass/Fail Criteria

**PASS:** All "Must Pass" criteria met, documented evidence collected

**PASS WITH NOTES:** Minor issues documented, all critical functionality works

**FAIL:** Any "Must Pass" criterion not met, blocking issue found

### 4.3 Minimum Acceptable Results

**To Accept Phase 10:**
- Installation succeeds on 2+ clean machines
- Before-first-logon test passes (BLOCKER)
- All core reports generate
- No P0 (blocker) defects
- Performance within acceptable range

---

## 5. Issue Reporting

### 5.1 Issue Severity Classification

**P0 (Blocker):**
- Installation fails completely
- Service won't start
- Cannot access dashboard
- Data corruption
- Security vulnerability
- **Action:** MUST FIX before acceptance

**P1 (High):**
- Major functionality broken
- Severe performance degradation (>5× baseline)
- Data inconsistency
- **Action:** FIX if possible, or document workaround

**P2 (Medium):**
- Minor functionality issues
- Cosmetic problems
- Documentation errors
- **Action:** Document for future fix

**P3 (Low):**
- Enhancement requests
- Nice-to-have features
- **Action:** Note for consideration

### 5.2 Issue Report Template

For each issue found:

```
ISSUE #: [Sequential number]
SEVERITY: [P0/P1/P2/P3]
TEST SCENARIO: [UAT-XX]
MACHINE: [Machine 1/2]

DESCRIPTION:
[What went wrong]

STEPS TO REPRODUCE:
1. [Step 1]
2. [Step 2]
3. [Step 3]

EXPECTED RESULT:
[What should happen]

ACTUAL RESULT:
[What actually happened]

EVIDENCE:
[Screenshot filename, log excerpt, error message]

WORKAROUND:
[If any workaround found]
```

### 5.3 Evidence Collection

For each test scenario, collect:
- **Screenshots:** Key screens, error messages, success states
- **Logs:** Service logs, installation logs, error logs
- **System Info:** `systeminfo` output, `winver` screenshot
- **Timing Data:** Installation time, startup time, before-logon timing

Save evidence in folder structure:
```
UAT-Evidence/
├── Machine1-Windows10/
│   ├── UAT-01-ACE-Installation/
│   ├── UAT-02-Dashboard-Installation/
│   ├── UAT-08-Before-First-Logon/
│   └── ...
└── Machine2-Windows11/
    ├── UAT-01-ACE-Installation/
    └── ...
```

---

## 6. UAT Checklist

### Pre-UAT Preparation

- [ ] 2+ clean test machines prepared
- [ ] ACE driver installer downloaded
- [ ] Deployment package copied to USB/network share
- [ ] Test MIS database prepared
- [ ] Test LMIS database prepared
- [ ] UAT time allocated (4-6 hours)
- [ ] Evidence collection folder created

### Machine 1 Testing

- [ ] UAT-01: ACE driver installed
- [ ] UAT-02: LAN Dashboard installed
- [ ] UAT-03: Service verified running
- [ ] UAT-04: First admin account created
- [ ] UAT-05: MIS/LMIS data loading verified
- [ ] UAT-06: All 5 reports generated
- [ ] UAT-07: Excel export tested
- [ ] UAT-08: Before-first-logon test passed ⚠️ CRITICAL
- [ ] UAT-09: Reboot persistence verified
- [ ] UAT-10: User administration tested
- [ ] UAT-11: Backup system tested
- [ ] UAT-12: Performance measured

### Machine 2 Testing

- [ ] UAT-01: ACE driver installed
- [ ] UAT-02: LAN Dashboard installed
- [ ] UAT-03: Service verified running
- [ ] UAT-04: First admin account created
- [ ] UAT-05: MIS/LMIS data loading verified
- [ ] UAT-06: All 5 reports generated
- [ ] UAT-07: Excel export tested
- [ ] UAT-08: Before-first-logon test passed ⚠️ CRITICAL
- [ ] UAT-09: Reboot persistence verified
- [ ] UAT-12: Performance measured

### Post-UAT

- [ ] All evidence collected and organized
- [ ] All issues documented with severity
- [ ] UAT results summary written
- [ ] Pass/fail decision made
- [ ] Acceptance document signed (if PASS)

---

## 7. Expected Results Summary

### Installation Times

| Scenario | Expected Time | Acceptable Range |
|----------|---------------|------------------|
| ACE Installation | 5 minutes | 2-10 minutes |
| Dashboard Installation | 3 minutes | 2-5 minutes |
| First Admin Setup | 1 minute | < 2 minutes |
| Data Loading | 15 seconds | 5-60 seconds |

### File Sizes

| Component | Expected Size |
|-----------|---------------|
| Installation Directory | 70-90 MB |
| Backend Executable | 14 MB |
| Backend Full Dist | 67 MB |
| Application Databases | 100 KB initial |
| Backup (after test) | 5-10 MB |

### Performance Metrics

| Metric | Target | Acceptable |
|--------|--------|------------|
| Memory Usage | 54 MiB | 40-80 MiB |
| API Response | 500ms | < 2 seconds |
| Report Generation | 1 second | < 2 seconds |
| Excel Export | 5 seconds | < 10 seconds |

---

## 8. UAT Completion

### After All Testing Complete

1. **Compile UAT Results:**
   - Summarize pass/fail for each scenario
   - List all issues with severity
   - Calculate overall pass rate

2. **Write UAT Summary Report:**
   - Testing scope
   - Machines tested
   - Results summary
   - Issues found
   - Recommendation (PASS/FAIL/CONDITIONAL PASS)

3. **Review with Development Team:**
   - Present findings
   - Discuss any P0/P1 issues
   - Agree on remediation plan if needed

4. **Make Acceptance Decision:**
   - **ACCEPT:** All critical tests passed, ready for pilot
   - **ACCEPT WITH CONDITIONS:** Minor issues documented, acceptable risk
   - **REJECT:** Critical failures, requires fixes and retest

5. **Document Decision:**
   - Sign acceptance document (if accepting)
   - Create issue list for fixes (if conditional)
   - Define retest plan (if rejecting)

---

## Appendix A: Quick Start Card

**30-Minute Quick Test** (if full UAT not possible immediately):

1. Install ACE driver (5 min)
2. Run `install.ps1` with defaults (5 min)
3. Access https://localhost:8000 (1 min)
4. Create admin account (2 min)
5. Generate one report (2 min)
6. Reboot and verify service starts (10 min)
7. Document results (5 min)

This quick test verifies basic installation but does NOT replace full UAT.

---

## Appendix B: Troubleshooting Quick Reference

| Problem | Solution |
|---------|----------|
| ACE install fails | Use `/passive` flag if Office installed |
| Service won't start | Check logs in `C:\Program Files\LAN Dashboard\logs\` |
| Cannot access dashboard | Verify service running: `Get-Service LANDashboard` |
| MIS data not loading | Check database paths in config.toml |
| Port 8000 in use | Stop conflicting service or change port |
| Certificate warning | Expected with self-signed cert, accept and proceed |

For detailed troubleshooting, see: `docs/phase_10/TROUBLESHOOTING.md`

---

**UAT Guide Version:** 1.0  
**Last Updated:** December 2026  
**Owner:** Project Owner  
**Support:** Claude Code

**Ready for UAT Execution**
