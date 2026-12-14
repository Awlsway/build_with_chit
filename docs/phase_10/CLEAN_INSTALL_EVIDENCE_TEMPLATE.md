# Clean Installation Evidence Template

**Phase 10 WP-10G: Clean Installation Testing**  
**Version:** 1.0  
**Date:** December 13, 2026

---

## Instructions

This template should be completed for EACH clean machine tested. Create a copy of this file for each test machine, naming it:
- `CLEAN_INSTALL_EVIDENCE_MACHINE_1.md` (Windows 10)
- `CLEAN_INSTALL_EVIDENCE_MACHINE_2.md` (Windows 11 or Server)
- etc.

Fill in all sections with actual test results. Take screenshots at key steps and reference them by filename. Store all evidence files in `docs/phase_10/evidence/`.

**Completion Status:** This section tracks overall completion of this evidence document.

- [ ] Machine configuration documented
- [ ] Pre-installation verification complete
- [ ] ACE driver installation documented
- [ ] LAN Dashboard installation documented
- [ ] Service verification complete
- [ ] Before-first-logon test complete (CRITICAL)
- [ ] First-time user setup documented
- [ ] All 8 modules tested
- [ ] Performance measurements recorded
- [ ] Reboot test complete
- [ ] Uninstall test complete
- [ ] All screenshots collected
- [ ] Issues documented
- [ ] Evidence package complete

---

## Test Machine Information

### Machine Identification

**Machine Name:** `[e.g., TEST-WIN10-01]`

**Test Date:** `[yyyy-mm-dd]`

**Tester:** `[Name]`

**Test Session Duration:** `[Start time - End time]`

### Operating System

**OS Name:** `[e.g., Windows 10 Pro]`

**OS Version:** `[e.g., Build 19045.3803]`

**OS Architecture:** `[x64]`

**Installation Type:** `[ ] Fresh install  [ ] Factory reset  [ ] Other: ________]`

**Last Installation Date:** `[yyyy-mm-dd]`

**Windows Updates Applied:** `[ ] Yes, fully updated  [ ] No  [ ] Partially updated]`

### Hardware Specifications

**Manufacturer/Model:** `[e.g., Dell OptiPlex 7090 / VMware Virtual Machine]`

**CPU:** `[e.g., Intel Core i5-10400 @ 2.90 GHz, 6 cores]`

**RAM:** `[e.g., 8 GB DDR4]`

**Disk Type:** `[ ] SSD  [ ] HDD  [ ] NVMe]`

**Available Disk Space:** `[e.g., 150 GB free on C:]`

**Network:** `[ ] Wired Ethernet  [ ] WiFi  [ ] Speed: _____ Mbps]`

### Software State (Pre-Installation)

**Python Installed:** `[ ] No (expected)  [ ] Yes (not clean)]`

**Node.js Installed:** `[ ] No (expected)  [ ] Yes (not clean)]`

**Visual Studio Installed:** `[ ] No (expected)  [ ] Yes (not clean)]`

**Microsoft Office Installed:** `[ ] No  [ ] Yes - Version: _____ Bitness: [ ] 32-bit [ ] 64-bit]`

**Other Development Tools:** `[List if any found]`

**Clean Machine Qualification:** `[ ] PASS (truly clean)  [ ] FAIL (dev tools found)]`

---

## Phase 1: Pre-Installation Verification

### Evidence Files
- Screenshot: `winver-[machine-name].png`
- Screenshot: `programs-features-[machine-name].png`
- Text file: `systeminfo-before-[machine-name].txt`

### Verification Results

**Development Tools Check:**
```powershell
python --version
# Result: [paste output or "not recognized"]

node --version
# Result: [paste output or "not recognized"]

git --version
# Result: [paste output or "not recognized"]
```

**Result:** `[ ] PASS - No dev tools found  [ ] FAIL - Dev tools detected]`

**.NET Framework Version:**
```
Version: [e.g., 4.8.9032.0]
Release: [e.g., 528040]
```

**Result:** `[ ] PASS (>= 4.6.1)  [ ] FAIL (< 4.6.1)]`

**System Resources:**
- Total RAM: `[e.g., 8 GB]`
- Available Disk: `[e.g., 150 GB]`
- CPU Cores: `[e.g., 6]`

**Result:** `[ ] PASS (meets minimums)  [ ] WARN (below recommended)]`

---

## Phase 2: ACE Driver Installation

### Evidence Files
- Screenshot: `ace-installation-[machine-name].png`
- Screenshot: `ace-registry-[machine-name].png`
- Text file: `ace-verification-[machine-name].txt`

### Installation Details

**ACE Installer Version:** `[e.g., AccessDatabaseEngine_X64.exe downloaded 2026-12-13]`

**Installation Method Used:**
```
[ ] Interactive (normal)
[ ] Silent (/quiet flag)
[ ] Passive (/passive flag) - Used for Office coexistence
```

**Office Coexistence Issue Encountered:**
```
[ ] No Office present, normal install worked
[ ] 32-bit Office present, used /passive workaround
[ ] 64-bit Office present, normal install worked
[ ] Other issue: [describe]
```

**Installation Command:**
```powershell
[e.g., .\AccessDatabaseEngine_X64.exe /passive]
```

**Installation Start Time:** `[HH:MM:SS]`

**Installation End Time:** `[HH:MM:SS]`

**Installation Duration:** `[X minutes Y seconds]`

**Installation Result:** `[ ] Success  [ ] Failed - Error: ________]`

### Verification

**Registry Check:**
```powershell
Get-Item "HKLM:\SOFTWARE\Microsoft\Office\ClickToRun\REGISTRY\MACHINE\Software\Microsoft\Office\16.0\Access Connectivity Engine\Engines\ACE"

# Result: [Found / Not Found]
```

**Provider Available:** `[ ] Yes - Microsoft.ACE.OLEDB.16.0  [ ] No]`

**ACE Version Installed:** `[e.g., 16.0.5320.1000]`

**Result:** `[ ] PASS - ACE driver functional  [ ] FAIL - ACE driver not working]`

**Issues Encountered:** `[Describe any issues and resolutions]`

---

## Phase 3: LAN Dashboard Installation

### Evidence Files
- Screenshot: `install-script-start-[machine-name].png`
- Screenshot: `install-script-progress-[machine-name].png`
- Screenshot: `install-script-complete-[machine-name].png`
- Text file: `installation-log-[machine-name].txt`
- Text file: `directory-listing-[machine-name].txt`

### Deployment Package

**Package Location:** `[e.g., C:\Temp\lan-dashboard\]`

**Package Size:** `[e.g., 67 MB]`

**Package Version:** `[e.g., 1.0.0 build dd86c8e]`

### Installation Inputs

**Installation Path:** `[e.g., C:\Program Files\LAN Dashboard]`

**MIS Database Path:** `[e.g., C:\TestData\MIS.accdb]`

**LMIS Database Path:** `[e.g., C:\TestData\LMIS.accdb]`

**Reporting Year:** `[e.g., 2026]`

**Installation Mode:** `[ ] Interactive  [ ] Unattended]`

### Installation Execution

**Installation Command:**
```powershell
cd C:\Temp\lan-dashboard\deployment\scripts
.\install.ps1
```

**Installation Start Time:** `[HH:MM:SS]`

**Installation End Time:** `[HH:MM:SS]`

**Installation Duration:** `[X minutes Y seconds]`

**Target Duration:** `2-5 minutes`

**Result:** `[ ] PASS (2-5 min)  [ ] ACCEPTABLE (5-10 min)  [ ] SLOW (>10 min)]`

### Installation Phases

**Phase: Pre-flight Checks**
- Result: `[ ] Pass  [ ] Fail]`
- Notes: `[Any warnings or issues]`

**Phase: Directory Creation**
- Result: `[ ] Pass  [ ] Fail]`
- Notes: `[Any issues]`

**Phase: File Deployment**
- Backend copied: `[ ] Yes  [ ] No]`
- Frontend copied: `[ ] Yes  [ ] No]`
- Service files copied: `[ ] Yes  [ ] No]`
- Result: `[ ] Pass  [ ] Fail]`

**Phase: Configuration Generation**
- config.toml created: `[ ] Yes  [ ] No]`
- Paths correct: `[ ] Yes  [ ] No]`
- Result: `[ ] Pass  [ ] Fail]`

**Phase: Database Initialization**
- All 6 databases created: `[ ] Yes  [ ] No]`
- Result: `[ ] Pass  [ ] Fail]`

**Phase: Service Installation**
- Service installed: `[ ] Yes  [ ] No]`
- Service started: `[ ] Yes  [ ] No]`
- Result: `[ ] Pass  [ ] Fail]`

**Phase: Firewall Configuration**
- Rule created: `[ ] Yes  [ ] No]`
- Result: `[ ] Pass  [ ] Fail]`

**Phase: Shortcuts Creation**
- Desktop shortcut: `[ ] Yes  [ ] No]`
- Start Menu: `[ ] Yes  [ ] No]`
- Result: `[ ] Pass  [ ] Fail]`

**Overall Installation Result:** `[ ] SUCCESS  [ ] FAILED]`

**Issues Encountered:** `[Describe any issues and resolutions]`

---

## Phase 4: Service Verification

### Evidence Files
- Screenshot: `service-status-[machine-name].png`
- Screenshot: `task-manager-[machine-name].png`
- Text file: `service-logs-[machine-name].txt`
- Text file: `api-health-check-[machine-name].txt`

### Service Status

**Service Check:**
```powershell
Get-Service LANDashboard | Format-List *

# Results:
Name: [e.g., LANDashboard]
DisplayName: [e.g., LAN Dashboard]
Status: [Running / Stopped / Other]
StartType: [Automatic / Manual / Disabled]
```

**Service Status Result:** `[ ] PASS (Running, Automatic)  [ ] FAIL]`

### Service Process

**Process Check:**
```powershell
Get-Process | Where-Object { $_.ProcessName -like "*lan-dashboard*" }

# Results:
ProcessName: [e.g., lan-dashboard]
WorkingSet (MB): [e.g., 56 MB]
CPU: [e.g., 0.5%]
```

**Memory Usage:**
- Actual: `[e.g., 56 MB]`
- Expected: `~54 MB (acceptable range: 40-80 MB)`
- Result: `[ ] PASS (within range)  [ ] WARN (outside range)]`

### Backend Accessibility

**Health Endpoint Test:**
```powershell
Invoke-WebRequest -Uri "http://localhost:8000/api/health" -UseBasicParsing

# Results:
StatusCode: [200 / Other]
Response Time: [e.g., 45 ms]
Content: [paste JSON response]
```

**Result:** `[ ] PASS (HTTP 200)  [ ] FAIL]`

### Service Logs

**Log File Location:** `[e.g., C:\Program Files\LAN Dashboard\logs\lan-dashboard.out.log]`

**Log File Size:** `[e.g., 15 KB]`

**Recent Log Entries:**
```
[paste last 20 lines of log]
```

**Startup Messages Present:** `[ ] Yes (Uvicorn running)  [ ] No]`

**Error Messages Present:** `[ ] No (expected)  [ ] Yes - Details: ________]`

**Result:** `[ ] PASS (clean startup)  [ ] FAIL (errors present)]`

---

## Phase 5: Before-First-Logon Test (CRITICAL - Phase 1 Deferred)

### Evidence Files
- Screenshot: `network-test-before-logon-[machine-name].png`
- Screenshot: `event-log-service-start-[machine-name].png`
- Text file: `timing-analysis-[machine-name].txt`
- Video: `reboot-test-[machine-name].mp4` (optional but recommended)

### Test Setup

**Another Machine Used for Network Test:**
- Machine name: `[e.g., LAPTOP-TEST]`
- IP address: `[e.g., 192.168.1.100]`
- Network connection to test machine: `[ ] Working]`

**Test Machine IP Address:** `[e.g., 192.168.1.50]`

**Network Reachability Verified:** `[ ] Yes - ping successful  [ ] No]`

### Reboot Procedure

**Service Startup Type Confirmed:** `[ ] Automatic]`

**Reboot Initiated:** `[HH:MM:SS]`

**Reboot Method:** `[Restart-Computer -Force]`

### Network Test (Without Logging In)

**IMPORTANT: Do NOT log into test machine during this phase.**

**Network Test Commands (from another machine):**
```powershell
# Test 1: Immediate (30 seconds after reboot)
Invoke-WebRequest -Uri "http://192.168.1.50:8000/api/health" -UseBasicParsing -TimeoutSec 5
Result: [Success / Timeout / Error]
Time: [HH:MM:SS]

# Test 2: 1 minute after reboot
Invoke-WebRequest -Uri "http://192.168.1.50:8000/api/health" -UseBasicParsing -TimeoutSec 5
Result: [Success / Timeout / Error]
Time: [HH:MM:SS]

# Test 3: 2 minutes after reboot
Invoke-WebRequest -Uri "http://192.168.1.50:8000/api/health" -UseBasicParsing -TimeoutSec 5
Result: [Success / Timeout / Error]
Time: [HH:MM:SS]
```

**First Successful Response:**
- Time: `[HH:MM:SS]`
- Elapsed since reboot: `[X minutes Y seconds]`
- Target: `< 2 minutes`

**Result:** `[ ] PASS (accessible before logon, < 2 min)  [ ] FAIL]`

### Timing Analysis (After Logging In)

**Login Performed:** `[HH:MM:SS]`

**Event Log Analysis:**
```powershell
# System boot time
Get-EventLog -LogName System -Newest 1000 | 
    Where-Object { $_.EventID -eq 6005 } | 
    Select-Object -First 1 -Property TimeGenerated

Boot Time: [HH:MM:SS]

# Service start time
Get-EventLog -LogName System -Source "Service Control Manager" -Newest 50 |
    Where-Object { $_.Message -like "*LANDashboard*started*" } |
    Select-Object TimeGenerated, Message

Service Start Time: [HH:MM:SS]
```

**Timing Summary:**
- System boot completed: `[HH:MM:SS]`
- Service started: `[HH:MM:SS]`
- Service responsive (network test): `[HH:MM:SS]`
- User logged in: `[HH:MM:SS]`

**Service Started Before Logon:** `[ ] YES (PASS)  [ ] NO (FAIL)]`

**Elapsed Time (Boot → Service Start):** `[X seconds]`

**Elapsed Time (Boot → Service Responsive):** `[X seconds]`

**Result:** `[ ] PASS - Service operational before logon  [ ] FAIL - Service not accessible]`

**CRITICAL:** This test MUST pass for Phase 1 deferred item to be closed.

**Issues Encountered:** `[Describe any issues]`

---

## Phase 6: First-Time User Setup

### Evidence Files
- Screenshot: `first-admin-setup-page-[machine-name].png`
- Screenshot: `password-validation-[machine-name].png`
- Screenshot: `login-page-[machine-name].png`
- Screenshot: `dashboard-after-login-[machine-name].png`

### Browser Used

**Browser:** `[ ] Chrome  [ ] Edge  [ ] Firefox  [ ] Other: ________]`

**Browser Version:** `[e.g., Chrome 120.0.6099.129]`

### Dashboard Access

**URL:** `https://localhost:8000`

**Certificate Warning:** `[ ] Yes (expected for self-signed)  [ ] No]`

**Certificate Accepted:** `[ ] Yes]`

### First-Admin Setup

**Setup Page Loaded:** `[ ] Yes  [ ] No]`

**Form Fields Present:** `[ ] Username  [ ] Password  [ ] Confirm Password]`

**Username Entered:** `[e.g., admin]`

**Password Complexity Tested:**
- Short password rejected: `[ ] Yes  [ ] No]`
- Weak password rejected: `[ ] Yes  [ ] No]`
- Strong password accepted: `[ ] Yes  [ ] No]`

**Password Validation Result:** `[ ] PASS  [ ] FAIL]`

**Account Creation:**
- Form submitted: `[ ] Yes]`
- Success message shown: `[ ] Yes  [ ] No]`
- Redirected to login: `[ ] Yes  [ ] No]`

**Result:** `[ ] PASS - Account created successfully  [ ] FAIL]`

### Initial Login

**Login Credentials:**
- Username entered: `[same as created]`
- Password entered: `[same as created]`
- Login button clicked: `[ ] Yes]`

**Login Result:**
- Authentication successful: `[ ] Yes  [ ] No]`
- Dashboard loaded: `[ ] Yes  [ ] No]`
- User account displayed: `[ ] Yes  [ ] No]`

**Result:** `[ ] PASS - Login successful  [ ] FAIL]`

**Dashboard Load Time:** `[e.g., 1.2 seconds]`

**Browser Console Errors:** `[ ] None (expected)  [ ] Errors present - Details: ________]`

---

## Phase 7: Functional Verification (All 8 Modules)

### Evidence Files
- Screenshot: `module-clinical-kpis-[machine-name].png`
- Screenshot: `module-logistics-[machine-name].png`
- Screenshot: `module-crosschecks-[machine-name].png`
- Screenshot: `module-soh-[machine-name].png`
- Screenshot: `module-targets-[machine-name].png`
- Screenshot: `module-clients-[machine-name].png`
- Screenshot: `module-documents-[machine-name].png`
- Screenshot: `module-supervision-[machine-name].png`
- Screenshot: `charts-rendered-[machine-name].png`
- File: `sample-export-[machine-name].xlsx`

### Module 1: Clinical KPIs

**Navigation:** `Dashboard → Clinical KPIs`

**Page Loads:** `[ ] Yes  [ ] No]`

**Data Present:** `[ ] Yes  [ ] No]`

**Indicators Displayed:** `[e.g., 98 indicators visible]`

**Expected:** `98 indicators`

**Charts Rendered:** `[ ] Yes  [ ] No]`

**Excel Export:**
- Download button clicked: `[ ] Yes]`
- File downloaded: `[ ] Yes  [ ] No]`
- File opens in Excel: `[ ] Yes  [ ] No]`
- Data correct: `[ ] Yes  [ ] No]`

**Result:** `[ ] PASS  [ ] FAIL]`

**Issues:** `[Describe any issues]`

### Module 2: Logistics

**Navigation:** `Dashboard → Logistics`

**Page Loads:** `[ ] Yes  [ ] No]`

**SOH Values Present:** `[ ] Yes  [ ] No]`

**Consumption Calculations:** `[ ] Yes  [ ] No]`

**MOS Calculations:** `[ ] Yes  [ ] No]`

**Charts Rendered:** `[ ] Yes  [ ] No]`

**Result:** `[ ] PASS  [ ] FAIL]`

**Issues:** `[Describe any issues]`

### Module 3: Cross-Checks

**Navigation:** `Dashboard → Cross-Checks`

**Page Loads:** `[ ] Yes  [ ] No]`

**Reconciliation Rules Applied:** `[e.g., 60 rules executed]`

**Expected:** `60 rules`

**Discrepancies Flagged:** `[ ] Yes  [ ] No (depends on data)]`

**Result:** `[ ] PASS  [ ] FAIL]`

**Issues:** `[Describe any issues]`

### Module 4: SOH (Stock on Hand)

**Navigation:** `Dashboard → SOH`

**Page Loads:** `[ ] Yes  [ ] No]`

**Stock Levels Displayed:** `[ ] Yes  [ ] No]`

**Facility-Level Data:** `[ ] Yes  [ ] No]`

**Result:** `[ ] PASS  [ ] FAIL]`

**Issues:** `[Describe any issues]`

### Module 5: Targets

**Navigation:** `Dashboard → Targets`

**Page Loads:** `[ ] Yes  [ ] No]`

**Achievement Calculations:** `[ ] Yes  [ ] No]`

**Comparison with Actual:** `[ ] Yes  [ ] No]`

**Result:** `[ ] PASS  [ ] FAIL]`

**Issues:** `[Describe any issues]`

### Module 6: Client Services

**Navigation:** `Dashboard → Client Services`

**Page Loads:** `[ ] Yes  [ ] No]`

**Search Functionality:** `[ ] Yes  [ ] No]`

**Client Details:** `[ ] Yes (if data available)  [ ] N/A (no test data)]`

**Result:** `[ ] PASS  [ ] FAIL]`

**Issues:** `[Describe any issues]`

### Module 7: Documents

**Navigation:** `Dashboard → Documents`

**Page Loads:** `[ ] Yes  [ ] No]`

**Upload Test:**
- Test file uploaded: `[ ] Yes  [ ] No]`
- File listed: `[ ] Yes  [ ] No]`
- File downloadable: `[ ] Yes  [ ] No]`
- File deletable: `[ ] Yes  [ ] No]`

**Result:** `[ ] PASS  [ ] FAIL]`

**Issues:** `[Describe any issues]`

### Module 8: Supervision

**Navigation:** `Dashboard → Supervision`

**Page Loads:** `[ ] Yes  [ ] No]`

**Draft Creation:** `[ ] Yes (if workflow allows)  [ ] N/A]`

**Result:** `[ ] PASS  [ ] FAIL]`

**Issues:** `[Describe any issues]`

### Overall Functional Verification

**Modules Working:** `[X / 8]`

**Critical Modules (1-5):** `[ ] All working  [ ] Some failing]`

**Supporting Modules (6-8):** `[ ] All working  [ ] Some failing]`

**Result:** `[ ] PASS (all 8 modules functional)  [ ] FAIL]`

---

## Phase 8: Performance Verification

### Evidence Files
- Text file: `performance-measurements-[machine-name].txt`
- Screenshot: `task-manager-memory-[machine-name].png`
- Text file: `browser-devtools-timing-[machine-name].txt`

### Memory Usage (Multiple Samples)

**Sample 1:**
```powershell
Get-Process | Where-Object { $_.ProcessName -like "*lan-dashboard*" }
Time: [HH:MM:SS]
WorkingSet: [e.g., 54 MB]
```

**Sample 2 (after 10 minutes):**
```
Time: [HH:MM:SS]
WorkingSet: [e.g., 56 MB]
```

**Sample 3 (after 30 minutes):**
```
Time: [HH:MM:SS]
WorkingSet: [e.g., 55 MB]
```

**Average Memory:** `[e.g., 55 MB]`

**Phase 1 Baseline:** `~54 MB`

**Acceptable Range:** `40-80 MB`

**Result:** `[ ] PASS (within range)  [ ] WARN (outside range)]`

**Memory Stability:** `[ ] Stable (no growth)  [ ] Growing (leak suspected)]`

### API Response Times

**Health Endpoint:**
```powershell
Measure-Command {
    Invoke-WebRequest -Uri "http://localhost:8000/api/health" -UseBasicParsing
}

# 5 samples:
Sample 1: [e.g., 42 ms]
Sample 2: [e.g., 38 ms]
Sample 3: [e.g., 45 ms]
Sample 4: [e.g., 40 ms]
Sample 5: [e.g., 43 ms]

Average: [e.g., 42 ms]
```

**Expected:** `< 100 ms`

**Result:** `[ ] PASS  [ ] WARN]`

**Discovery Endpoint:**
```powershell
Measure-Command {
    Invoke-WebRequest -Uri "http://localhost:8000/api/discovery" -UseBasicParsing
}

# 3 samples:
Sample 1: [e.g., 485 ms]
Sample 2: [e.g., 502 ms]
Sample 3: [e.g., 490 ms]

Average: [e.g., 492 ms]
```

**Phase 1 Baseline:** `~500 ms (~0.5s)`

**Acceptable Range:** `300-1000 ms`

**Result:** `[ ] PASS (within range)  [ ] WARN (outside range)]`

### Frontend Load Time

**Measured in Browser DevTools (Network Tab):**

**Initial Load (cache cleared):**
- Total transfer size: `[e.g., 1.2 MB]`
- Load time: `[e.g., 1.8 seconds]`
- DOMContentLoaded: `[e.g., 0.9 seconds]`
- Finish: `[e.g., 1.8 seconds]`

**Expected:** `< 2 seconds`

**Result:** `[ ] PASS  [ ] ACCEPTABLE]`

**Subsequent Navigation (cached):**
- Load time: `[e.g., 0.4 seconds]`

**Expected:** `< 500 ms`

**Result:** `[ ] PASS  [ ] ACCEPTABLE]`

### Performance Summary

**Comparison to Phase 1 Baseline:**

| Metric | Phase 1 | This Test | Status |
|--------|---------|-----------|--------|
| Memory | ~54 MB | [e.g., 55 MB] | [ ] PASS [ ] WARN |
| API Response | ~0.5s | [e.g., 0.49s] | [ ] PASS [ ] WARN |
| Encrypted Read | ~0.734s | [e.g., 0.72s] | [ ] PASS [ ] WARN |

**Overall Performance Result:** `[ ] PASS - Meets baseline  [ ] WARN - Below baseline]`

---

## Phase 9: Reboot Persistence Test

### Evidence Files
- Screenshot: `service-status-after-reboot-[machine-name].png`
- Screenshot: `dashboard-after-reboot-[machine-name].png`

### Reboot Procedure

**Reboot Initiated:** `[HH:MM:SS]`

**Login After Reboot:** `[HH:MM:SS]`

### Service Auto-Start Verification

**Service Status Check:**
```powershell
Get-Service LANDashboard | Select-Object Status, StartType

Status: [Running / Stopped / Other]
StartType: [Automatic / Manual / Disabled]
```

**Service Auto-Started:** `[ ] YES (expected)  [ ] NO (failure)]`

**Result:** `[ ] PASS  [ ] FAIL]`

### Functionality After Reboot

**Browser Access:** `https://localhost:8000`

**Dashboard Loads:** `[ ] Yes  [ ] No]`

**Login Works:** `[ ] Yes (same credentials)  [ ] No]`

**Data Persisted:** `[ ] Yes (documents, users intact)  [ ] No]`

**Clinical KPIs Load:** `[ ] Yes  [ ] No]`

**Result:** `[ ] PASS - Full functionality restored  [ ] FAIL]`

---

## Phase 10: Uninstallation Test

### Evidence Files
- Screenshot: `uninstall-script-[machine-name].png`
- Text file: `uninstall-verification-[machine-name].txt`

### Uninstall with Data Preservation

**Uninstall Command:**
```powershell
.\uninstall.ps1 -KeepData
```

**Uninstall Start Time:** `[HH:MM:SS]`

**Uninstall End Time:** `[HH:MM:SS]`

**Uninstall Duration:** `[X minutes]`

### Verification After Uninstall

**Service Removed:**
```powershell
Get-Service LANDashboard -ErrorAction SilentlyContinue
# Result: [Not found (expected) / Still exists (failure)]
```

**Backend Files Removed:**
```powershell
Test-Path "C:\Program Files\LAN Dashboard\backend"
# Result: [False (expected) / True (failure)]
```

**Data Preserved:**
```powershell
Test-Path "C:\Program Files\LAN Dashboard\.private"
# Result: [True (expected) / False (failure)]
```

**Firewall Rule Removed:**
```powershell
Get-NetFirewallRule -Name "LANDashboard-HTTP" -ErrorAction SilentlyContinue
# Result: [Not found (expected) / Still exists (acceptable)]
```

**Shortcuts Removed:**
```powershell
Test-Path "$env:PUBLIC\Desktop\LAN Dashboard.url"
# Result: [False (expected) / True (failure)]
```

**Result:** `[ ] PASS - Clean uninstall with data preserved  [ ] FAIL]`

### Reinstallation Test

**Reinstall Command:**
```powershell
.\install.ps1
# Use SAME paths as original installation
```

**Reinstall Duration:** `[X minutes]`

**Reinstall Result:** `[ ] Success  [ ] Failed]`

### Data Restoration Verification

**Previous User Account Works:**
- Login with original credentials: `[ ] Success  [ ] Failed]`

**Uploaded Documents Present:**
- Previous documents accessible: `[ ] Yes  [ ] No  [ ] N/A (none uploaded)]`

**Result:** `[ ] PASS - Data successfully restored  [ ] FAIL]`

---

## Test Summary

### Overall Test Results

| Phase | Result | Notes |
|-------|--------|-------|
| Pre-installation | [ ] PASS [ ] FAIL | |
| ACE Driver | [ ] PASS [ ] FAIL | |
| Installation | [ ] PASS [ ] FAIL | |
| Service | [ ] PASS [ ] FAIL | |
| **Before-First-Logon** | [ ] PASS [ ] FAIL | **CRITICAL - Phase 1 deferred** |
| First-Time Setup | [ ] PASS [ ] FAIL | |
| Functional (8 modules) | [ ] PASS [ ] FAIL | |
| Performance | [ ] PASS [ ] FAIL | |
| Reboot Persistence | [ ] PASS [ ] FAIL | |
| Uninstallation | [ ] PASS [ ] FAIL | |

**Total Phases Passed:** `[X / 10]`

**Critical Phases Passed:** `[X / 3]` (Installation, Service, Before-First-Logon)

### Critical Success Criteria

- [ ] Installation completed successfully (2-5 minutes)
- [ ] Service installed and auto-starts
- [ ] **Before-first-logon verified (accessible before login)** - BLOCKER
- [ ] All 8 modules functional
- [ ] Performance within acceptable range (40-80 MB, < 1s API)
- [ ] No P0 (blocker) defects

### Defects Found

**P0 (Blocker) Defects:**
1. `[None / List any critical blockers]`

**P1 (High) Defects:**
1. `[None / List any high-priority issues]`

**P2 (Medium) Defects:**
1. `[None / List any medium-priority issues]`

**P3 (Low) Defects:**
1. `[None / List any low-priority issues]`

### Overall Test Result

**Machine Test Status:** `[ ] PASS  [ ] FAIL]`

**Ready for Production:** `[ ] Yes  [ ] No - Blockers present]`

**Recommendation:** `[e.g., PASS - Machine qualifies for production deployment]`

---

## Issues and Resolutions

### Issue 1

**Category:** `[Installation / Service / Performance / Functional / Other]`

**Severity:** `[P0 / P1 / P2 / P3]`

**Description:** `[Detailed description of the issue]`

**Steps to Reproduce:**
1. `[Step 1]`
2. `[Step 2]`
3. `[Step 3]`

**Expected Behavior:** `[What should happen]`

**Actual Behavior:** `[What actually happened]`

**Resolution:**
```
[Description of how issue was resolved]
```

**Resolution Time:** `[X minutes]`

**Status:** `[ ] Resolved  [ ] Unresolved  [ ] Workaround applied]`

### Issue 2

(Repeat for each issue encountered)

---

## Evidence Package Checklist

Ensure all evidence files are collected and stored in `docs/phase_10/evidence/`:

**Screenshots (Pre-Installation):**
- [ ] winver-[machine-name].png
- [ ] programs-features-[machine-name].png

**Screenshots (ACE Driver):**
- [ ] ace-installation-[machine-name].png
- [ ] ace-registry-[machine-name].png

**Screenshots (Installation):**
- [ ] install-script-start-[machine-name].png
- [ ] install-script-progress-[machine-name].png
- [ ] install-script-complete-[machine-name].png

**Screenshots (Service):**
- [ ] service-status-[machine-name].png
- [ ] task-manager-[machine-name].png

**Screenshots (Before-First-Logon):**
- [ ] network-test-before-logon-[machine-name].png
- [ ] event-log-service-start-[machine-name].png

**Screenshots (First-Time Setup):**
- [ ] first-admin-setup-page-[machine-name].png
- [ ] dashboard-after-login-[machine-name].png

**Screenshots (Functional):**
- [ ] module-clinical-kpis-[machine-name].png
- [ ] module-logistics-[machine-name].png
- [ ] module-crosschecks-[machine-name].png
- [ ] module-soh-[machine-name].png
- [ ] module-targets-[machine-name].png
- [ ] module-clients-[machine-name].png
- [ ] module-documents-[machine-name].png
- [ ] module-supervision-[machine-name].png
- [ ] charts-rendered-[machine-name].png

**Screenshots (Reboot):**
- [ ] service-status-after-reboot-[machine-name].png
- [ ] dashboard-after-reboot-[machine-name].png

**Screenshots (Uninstall):**
- [ ] uninstall-script-[machine-name].png

**Text Files:**
- [ ] systeminfo-before-[machine-name].txt
- [ ] ace-verification-[machine-name].txt
- [ ] installation-log-[machine-name].txt
- [ ] directory-listing-[machine-name].txt
- [ ] service-logs-[machine-name].txt
- [ ] api-health-check-[machine-name].txt
- [ ] timing-analysis-[machine-name].txt
- [ ] performance-measurements-[machine-name].txt
- [ ] browser-devtools-timing-[machine-name].txt
- [ ] uninstall-verification-[machine-name].txt

**Exported Files:**
- [ ] sample-export-[machine-name].xlsx

**Video (Optional):**
- [ ] reboot-test-[machine-name].mp4

**Total Files:** `[Count]`

**Evidence Package Complete:** `[ ] Yes  [ ] No - Missing: ________]`

---

## Sign-Off

**Tester Name:** `[Name]`

**Tester Signature:** `____________________________`

**Test Date:** `[yyyy-mm-dd]`

**Test Completion Time:** `[Total hours spent]`

**Next Steps:**
- [ ] Evidence submitted for review
- [ ] Defects logged in tracking system
- [ ] Test report contributed to overall Phase 10 assessment

---

**Version History:**
- 1.0 (December 13, 2026): Initial evidence template for WP-10G

---

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
