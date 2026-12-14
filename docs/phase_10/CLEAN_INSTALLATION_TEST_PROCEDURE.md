# Clean Installation Test Procedure

**Phase 10 WP-10G: Clean Installation Testing**  
**Version:** 1.0  
**Date:** December 13, 2026  
**Status:** Ready for Execution

---

## Overview

This document defines the comprehensive test procedure for clean installation verification of the LAN Dashboard. This addresses the **Phase 1 deferred blocker** that must pass before Phase 10 acceptance and deployment approval.

**Phase 1 Closure Reference:**
> "Isolated clean-Windows test: Deferred by owner; NOT passed; coexistence PC is not reclassified as clean. Complete before deployment approval; prepare prerequisites in Phase 10 and retain native acceptance in Phase 11 under 04."

---

## Purpose and Scope

### Purpose

Verify that the LAN Dashboard:
1. Installs successfully on fresh Windows machines with no development tools
2. Operates correctly with only standard Windows components + ACE driver
3. Starts automatically before first user logon (service timing)
4. Provides full functionality after installation
5. Meets Phase 1 performance baseline

### Scope

**In Scope:**
- Fresh Windows 10, Windows 11, and Windows Server 2019/2022 installations
- Machines with NO Python, Node.js, or development tooling
- ACE driver prerequisite installation and verification
- Complete installation procedure from deployment package
- Service auto-start before first logon
- All 8 application modules functional verification
- Performance baseline comparison (Phase 1 metrics)
- Uninstallation and data preservation

**Out of Scope:**
- Coexistence testing with existing installations (Phase 1 already covered)
- Domain-joined environments (future enhancement)
- Group Policy integration (future enhancement)
- Code signing verification (deferred to Phase 11)
- Load testing or concurrent user testing (future)

---

## Test Environment Requirements

### Minimum 2 Machines Required

**Configuration 1: Windows 10/11 Professional**
- Operating System: Windows 10 Pro (Build 19045+) OR Windows 11 Pro (Build 22000+)
- Hardware: Physical PC or VM (Hyper-V, VMware, VirtualBox acceptable)
- CPU: x64, 2+ cores
- RAM: 4 GB minimum
- Disk: 10 GB free space minimum
- Network: Connected to LAN with DHCP

**Configuration 2: Windows Server 2019/2022 OR Additional Windows 10/11**
- Operating System: Windows Server 2019/2022 Standard OR Windows 10/11 (different version than Config 1)
- Hardware: Physical PC or VM
- CPU: x64, 2+ cores
- RAM: 4 GB minimum
- Disk: 10 GB free space minimum
- Network: Connected to LAN with DHCP

**Optional Configuration 3:**
- Different hardware platform (Intel vs AMD)
- Different Windows edition (Home, Pro, Enterprise)
- Different virtualization platform

### Clean Machine Criteria

A machine qualifies as "clean" if:
- ✅ Fresh OS installation OR factory reset within last 24 hours
- ✅ Windows Updates applied (recommended)
- ✅ NO Python installed (any version)
- ✅ NO Node.js installed (any version)
- ✅ NO Visual Studio or VS Code installed
- ✅ NO development tools (Git, compilers, etc.)
- ✅ Only built-in Windows components present
- ✅ Antivirus/Windows Defender enabled (default state)
- ✅ Firewall enabled (default state)

### Prerequisites to Obtain

Before beginning tests, gather:
- Microsoft 365 Access Runtime (x64) installer: AccessDatabaseEngine_X64.exe
- LAN Dashboard deployment package (from Phase 10 build)
- Sample MIS database file (.accdb) with test data
- Sample LMIS database file (.accdb) with test data
- Administrator credentials for test machines
- Network access credentials (if domain environment)

---

## Test Procedure

### Phase 1: Pre-Installation System Verification

**Objective:** Confirm clean machine state and document baseline.

**Steps:**

1. **Verify Clean State:**
   ```powershell
   # Check for Python
   python --version
   # Expected: 'python' is not recognized
   
   # Check for Node.js
   node --version
   # Expected: 'node' is not recognized
   
   # Check for Git
   git --version
   # Expected: 'git' is not recognized
   
   # Verify Windows version
   winver
   # Document version shown
   
   # Check system information
   systeminfo | findstr /B /C:"OS Name" /C:"OS Version" /C:"System Type"
   ```

2. **Document System State:**
   - Take screenshot of `winver` output
   - Take screenshot of "Programs and Features" showing minimal installed software
   - Run `systeminfo > systeminfo-before.txt`
   - Check available disk space: `Get-PSDrive C | Select-Object Used,Free`

3. **Verify Prerequisites:**
   - .NET Framework version: `reg query "HKLM\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full" /v Version`
   - Expected: 4.6.1 or later (usually pre-installed on Windows 10+)
   - Windows Defender status: `Get-MpComputerStatus`
   - Firewall status: `Get-NetFirewallProfile | Select Name,Enabled`

**Expected Results:**
- No development tools found
- Windows version confirmed (10/11/Server 2019/2022)
- .NET Framework 4.6.1+ present
- System meets minimum requirements (RAM, disk)

**Evidence to Collect:**
- Screenshots: winver, Programs and Features
- Text file: systeminfo-before.txt
- PowerShell output: prerequisite checks

---

### Phase 2: ACE Driver Installation

**Objective:** Install Microsoft 365 Access Runtime and verify provider availability.

**Steps:**

1. **Verify ACE Driver Not Present:**
   ```powershell
   # Check registry for ACE provider
   Get-Item "HKLM:\SOFTWARE\Microsoft\Office\ClickToRun\REGISTRY\MACHINE\Software\Microsoft\Office\16.0\Access Connectivity Engine\Engines\ACE" -ErrorAction SilentlyContinue
   # Expected: Not found
   ```

2. **Install ACE Driver:**
   ```powershell
   # Method 1: Interactive installation
   .\AccessDatabaseEngine_X64.exe
   
   # Method 2: Silent installation (if no 32-bit Office present)
   .\AccessDatabaseEngine_X64.exe /quiet
   
   # Method 3: Passive (with Office 32-bit coexistence)
   .\AccessDatabaseEngine_X64.exe /passive
   ```

3. **Verify ACE Driver Installed:**
   ```powershell
   # Check registry again
   Get-Item "HKLM:\SOFTWARE\Microsoft\Office\ClickToRun\REGISTRY\MACHINE\Software\Microsoft\Office\16.0\Access Connectivity Engine\Engines\ACE"
   
   # Check provider via OLEDB enumeration
   $provider = New-Object System.Data.OleDb.OleDbEnumerator
   $providers = $provider.GetElements()
   $providers | Where-Object { $_.SOURCES_NAME -like "*ACE*" }
   # Expected: Microsoft.ACE.OLEDB.16.0 listed
   ```

4. **Document Installation:**
   - Installation method used (interactive/silent/passive)
   - Installation time (seconds)
   - Any warnings or errors encountered
   - ACE driver version installed

**Expected Results:**
- ACE driver installs without errors
- Microsoft.ACE.OLEDB.16.0 provider available
- Installation completes in < 2 minutes

**Evidence to Collect:**
- Screenshots: installer dialogs (if interactive)
- PowerShell output: provider verification
- Installation log (if any)
- Registry screenshot showing ACE installation

**Troubleshooting:**
- If Office 32-bit installed: Use `/passive` flag
- If installation blocked by policy: Check Group Policy settings
- If provider not found: Reboot and retry verification

---

### Phase 3: LAN Dashboard Installation

**Objective:** Install LAN Dashboard using deployment package scripts.

**Steps:**

1. **Prepare Installation Package:**
   - Copy deployment package to test machine (e.g., `C:\Temp\lan-dashboard\`)
   - Verify all files present:
     ```powershell
     Get-ChildItem C:\Temp\lan-dashboard -Recurse | Measure-Object -Property Length -Sum
     # Verify total size ~55-105 MB
     ```

2. **Prepare Test Databases:**
   - Copy sample MIS.accdb to known location (e.g., `C:\TestData\MIS.accdb`)
   - Copy sample LMIS.accdb to known location (e.g., `C:\TestData\LMIS.accdb`)
   - Verify files readable:
     ```powershell
     Test-Path C:\TestData\MIS.accdb
     Test-Path C:\TestData\LMIS.accdb
     ```

3. **Run Installation Script:**
   ```powershell
   # Open PowerShell as Administrator
   cd C:\Temp\lan-dashboard\deployment\scripts
   
   # Run installation (interactive mode)
   .\install.ps1
   
   # Provide inputs when prompted:
   # - Installation path: Accept default (C:\Program Files\LAN Dashboard)
   # - MIS database path: C:\TestData\MIS.accdb
   # - LMIS database path: C:\TestData\LMIS.accdb
   # - Reporting year: 2026
   ```

4. **Monitor Installation Progress:**
   - Observe each installation phase
   - Note any warnings or errors
   - Record installation start and end time
   - Wait for "Installation complete" message

5. **Verify Installation Completed:**
   ```powershell
   # Check installation directory created
   Test-Path "C:\Program Files\LAN Dashboard"
   
   # Check backend executable exists
   Test-Path "C:\Program Files\LAN Dashboard\backend\lan-dashboard.exe"
   
   # Check frontend files exist
   Test-Path "C:\Program Files\LAN Dashboard\frontend\index.html"
   
   # Check configuration file created
   Test-Path "C:\Program Files\LAN Dashboard\config.toml"
   
   # Check service installed
   Get-Service LANDashboard
   
   # Check firewall rule created
   Get-NetFirewallRule -Name "LANDashboard-HTTP"
   
   # Check shortcuts created
   Test-Path "$env:PUBLIC\Desktop\LAN Dashboard.url"
   ```

**Expected Results:**
- Installation completes without errors
- Installation time: 2-5 minutes
- All files deployed correctly
- Service installed and started
- Firewall rule created
- Shortcuts created on desktop and Start Menu

**Evidence to Collect:**
- Screenshots: installation script progress
- Text file: installation log
- PowerShell output: verification commands
- Directory listing: `Get-ChildItem "C:\Program Files\LAN Dashboard" -Recurse`

**Troubleshooting:**
- If administrator check fails: Right-click PowerShell, "Run as Administrator"
- If ACE driver not found: Review Phase 2
- If service fails to start: Check service logs in installation\logs\

---

### Phase 4: Service Verification

**Objective:** Verify Windows service installed correctly and backend operational.

**Steps:**

1. **Check Service Status:**
   ```powershell
   Get-Service LANDashboard | Format-List *
   
   # Expected output:
   # Name: LANDashboard
   # DisplayName: LAN Dashboard
   # Status: Running
   # StartType: Automatic
   ```

2. **Check Service Process:**
   ```powershell
   Get-Process | Where-Object { $_.ProcessName -like "*lan-dashboard*" }
   
   # Expected: Process running
   # Note working set memory (MB)
   ```

3. **Verify Backend Responding:**
   ```powershell
   # Test health endpoint
   Invoke-WebRequest -Uri "http://localhost:8000/api/health" -UseBasicParsing
   
   # Expected: StatusCode 200
   # Expected: Content includes "status":"healthy"
   ```

4. **Check Service Logs:**
   ```powershell
   Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard.out.log" -Tail 50
   
   # Expected: "Uvicorn running on http://0.0.0.0:8000"
   # Expected: "Application startup complete"
   # Expected: NO error messages
   ```

5. **Verify MIS/LMIS Loading:**
   ```powershell
   # Check API discovery endpoint
   Invoke-WebRequest -Uri "http://localhost:8000/api/discovery" -UseBasicParsing | 
       Select-Object -ExpandProperty Content
   
   # Expected: JSON with mis_loaded: true, lmis_loaded: true
   # Expected: Row counts > 0
   ```

**Expected Results:**
- Service running with Automatic startup type
- Backend process active, memory ~54 MiB (Phase 1 baseline)
- Health endpoint returns HTTP 200
- MIS and LMIS data loaded successfully
- No errors in service logs

**Evidence to Collect:**
- Screenshots: Get-Service output, Task Manager showing process
- PowerShell output: health check, discovery endpoint
- Log file: last 100 lines of service log

---

### Phase 5: Before-First-Logon Test (DEFERRED-2)

**Objective:** Verify service starts before first user logon (Phase 1 deferred item).

**Steps:**

1. **Prepare for Reboot Test:**
   ```powershell
   # Verify service set to Automatic startup
   Get-Service LANDashboard | Select-Object StartType
   # Expected: Automatic
   
   # Note current time
   Get-Date -Format "yyyy-MM-dd HH:mm:ss"
   ```

2. **Reboot Without Logging In:**
   ```powershell
   # Initiate reboot
   Restart-Computer -Force
   ```

3. **After Reboot - From Another Machine (DO NOT LOG INTO TEST MACHINE):**
   ```powershell
   # From another machine on the network
   # Replace <TEST-MACHINE-IP> with test machine's IP address
   
   # Test health endpoint over network
   Invoke-WebRequest -Uri "http://<TEST-MACHINE-IP>:8000/api/health" -UseBasicParsing
   
   # Expected: HTTP 200 response
   # This confirms service started BEFORE any user logged in
   ```

4. **Timing Verification:**
   - Wait 2-3 minutes after reboot begins
   - Attempt health check every 30 seconds
   - Record time when first successful response received
   - Target: Service accessible within 2 minutes of system boot

5. **Login and Verify Service Start Time:**
   ```powershell
   # Now login to test machine
   # Check Windows Event Log for service start time
   Get-EventLog -LogName System -Source "Service Control Manager" -Newest 50 |
       Where-Object { $_.Message -like "*LANDashboard*started*" } |
       Select-Object TimeGenerated, Message
   
   # Compare to system boot time
   Get-EventLog -LogName System -Newest 1000 |
       Where-Object { $_.EventID -eq 6005 } |
       Select-Object -First 1 -Property TimeGenerated
   
   # Service start should be shortly after boot (within 1-2 minutes)
   ```

**Expected Results:**
- Service accessible from network before first logon
- Service starts within 2 minutes of system boot
- No user logon required for service operation
- Event log confirms service started early in boot process

**Evidence to Collect:**
- Screenshots: Network health check from another machine
- PowerShell output: Event log queries showing timing
- Video recording: Reboot process and network test (optional)
- Timing spreadsheet: Boot time, service start time, first response time

**Critical Success Criterion:**
- **This test MUST pass for Phase 1 deferred item to be closed**
- If service not accessible before logon: BLOCKER, investigate service dependencies

---

### Phase 6: First-Time User Setup

**Objective:** Verify first-admin setup and initial login.

**Steps:**

1. **Access Dashboard:**
   - Open browser (Chrome, Edge, or Firefox)
   - Navigate to: `https://localhost:8000`
   - Accept self-signed certificate warning (expected in test environment)

2. **First-Admin Setup:**
   - Verify first-admin setup page displayed
   - Create administrator account:
     - Username: `admin` (or test username)
     - Password: Strong password meeting requirements (12+ chars, mixed case, digits, symbols)
     - Confirm password
   - Click "Create Account" or "Setup Administrator"

3. **Verify Account Creation:**
   - Observe success message
   - Verify redirect to login page

4. **Initial Login:**
   - Enter created username
   - Enter created password
   - Click "Login"

5. **Verify Dashboard Access:**
   - Dashboard loads successfully
   - Navigation menu visible
   - User account shown (top-right)
   - No error messages displayed

**Expected Results:**
- First-admin setup page accessible
- Password validation works (rejects weak passwords)
- Account created successfully
- Login works with created credentials
- Dashboard loads without errors
- Session created and maintained

**Evidence to Collect:**
- Screenshots: First-admin setup page, password validation, success message
- Screenshots: Login page, dashboard after login
- Browser DevTools: Network tab showing API calls
- Database verification: `Get-Content "C:\Program Files\LAN Dashboard\.private\accounts.db"` (file exists)

---

### Phase 7: Functional Verification

**Objective:** Verify all 8 application modules function correctly.

**Steps:**

1. **Clinical KPIs Module:**
   - Navigate to Clinical KPIs report
   - Verify report loads with data
   - Check indicators display correctly (98 KPIs)
   - Verify charts render
   - Test Excel export (download works)
   - Expected: All 98 indicators calculated, charts visible

2. **Logistics Module:**
   - Navigate to Logistics report
   - Verify LMIS pipeline data loaded
   - Check SOH (Stock on Hand) values
   - Check consumption calculations
   - Check MOS (Months of Stock) calculations
   - Expected: All logistics metrics displayed correctly

3. **Cross-Checks Module:**
   - Navigate to Cross-Checks report
   - Verify MIS-LMIS reconciliation rules executed
   - Check discrepancy detection
   - Verify 60 rules applied
   - Expected: Cross-check results displayed, discrepancies flagged

4. **SOH Module:**
   - Navigate to SOH report
   - Verify stock levels displayed
   - Check facility-level stock data
   - Expected: Stock data from LMIS displayed correctly

5. **Targets Module:**
   - Navigate to Targets report
   - Verify target achievement calculations
   - Check comparison with actual performance
   - Expected: Achievement percentages calculated

6. **Client Services Module:**
   - Navigate to Client Services
   - Test client search functionality
   - View client details (if test data available)
   - Expected: Search works, details displayed

7. **Documents Module:**
   - Navigate to Documents section
   - Test document upload (small test file)
   - Verify document listed
   - Test document download
   - Test document deletion
   - Expected: Upload/download/delete operations work

8. **Supervision Module:**
   - Navigate to Supervision section
   - Create draft supervision record (if workflow allows)
   - Verify draft saved
   - Expected: Supervision workflows accessible

**Expected Results:**
- All 8 modules accessible
- Data loads correctly from MIS/LMIS
- Calculations execute without errors
- Charts render properly
- Excel export functional
- File operations work (upload/download)
- No JavaScript errors in browser console

**Evidence to Collect:**
- Screenshots: Each module loaded with data
- Screenshots: Charts rendered
- Downloaded files: Excel exports
- Browser DevTools: Console log (should be clean)
- Browser DevTools: Network tab (API response times)

---

### Phase 8: Performance Verification

**Objective:** Verify performance meets Phase 1 baseline.

**Steps:**

1. **Memory Usage:**
   ```powershell
   # Check backend process memory
   Get-Process | Where-Object { $_.ProcessName -like "*lan-dashboard*" } |
       Select-Object ProcessName, WorkingSet, PrivateMemorySize |
       ForEach-Object {
           [PSCustomObject]@{
               Process = $_.ProcessName
               WorkingSet_MB = [math]::Round($_.WorkingSet / 1MB, 2)
               PrivateMemory_MB = [math]::Round($_.PrivateMemorySize / 1MB, 2)
           }
       }
   
   # Expected: WorkingSet ~54 MB (Phase 1 baseline)
   # Acceptable range: 40-80 MB
   ```

2. **API Response Time:**
   ```powershell
   # Test health endpoint response time
   Measure-Command {
       Invoke-WebRequest -Uri "http://localhost:8000/api/health" -UseBasicParsing
   } | Select-Object TotalMilliseconds
   
   # Expected: < 100 ms
   
   # Test discovery endpoint (MIS/LMIS loading)
   Measure-Command {
       Invoke-WebRequest -Uri "http://localhost:8000/api/discovery" -UseBasicParsing
   } | Select-Object TotalMilliseconds
   
   # Expected: ~500 ms (Phase 1 baseline: ~0.5s)
   # Acceptable range: 300-1000 ms
   ```

3. **Encrypted MIS Read Time:**
   - If MIS database is encrypted, test read performance
   - Navigate to Clinical KPIs report
   - Measure page load time (browser DevTools Network tab)
   - Expected: ~734 ms (Phase 1 baseline: 0.734s)
   - Acceptable range: 500-1500 ms

4. **Frontend Load Time:**
   - Clear browser cache
   - Navigate to `https://localhost:8000`
   - Measure load time in DevTools (Performance tab or Network tab)
   - Expected: < 2 seconds for initial load
   - Expected: < 500 ms for subsequent navigation

5. **Memory Stability Test:**
   ```powershell
   # Monitor memory over 10 minutes
   1..20 | ForEach-Object {
       $mem = (Get-Process | Where-Object { $_.ProcessName -like "*lan-dashboard*" }).WorkingSet / 1MB
       Write-Host "$(Get-Date -Format 'HH:mm:ss') - Memory: $([math]::Round($mem, 2)) MB"
       Start-Sleep -Seconds 30
   }
   
   # Expected: Memory remains stable (no continuous growth)
   # Acceptable: ±10 MB variance
   ```

**Expected Results:**
- Memory usage ~54 MB (within 40-80 MB range)
- API response times < 1 second
- No memory leaks over time
- Performance comparable to Phase 1 baseline
- Frontend loads quickly

**Evidence to Collect:**
- PowerShell output: Memory measurements
- PowerShell output: Response time measurements
- Screenshots: Task Manager showing stable memory
- Browser DevTools: Performance timeline
- Spreadsheet: Performance metrics comparison (Phase 1 vs Phase 10)

---

### Phase 9: Reboot Persistence Test

**Objective:** Verify service auto-starts and maintains functionality after reboot.

**Steps:**

1. **Reboot Machine:**
   ```powershell
   Restart-Computer -Force
   ```

2. **After Reboot (Login Normally):**
   ```powershell
   # Check service started automatically
   Get-Service LANDashboard | Select-Object Status, StartType
   # Expected: Status = Running, StartType = Automatic
   
   # Check service logs for clean startup
   Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard.out.log" -Tail 50
   # Expected: Recent startup messages, no errors
   ```

3. **Verify Functionality:**
   - Open browser, navigate to `https://localhost:8000`
   - Login with previously created credentials
   - Navigate to Clinical KPIs report
   - Verify data loads correctly
   - Expected: Full functionality restored

4. **Verify Data Persistence:**
   - Check user account still exists (login works)
   - Check documents uploaded in Phase 7 still present
   - Check any supervision drafts still present
   - Expected: All user data preserved across reboot

**Expected Results:**
- Service auto-starts on reboot
- Application fully functional after reboot
- User accounts and data preserved
- No errors in logs

**Evidence to Collect:**
- Screenshots: Service status after reboot
- Screenshots: Dashboard functional after reboot
- PowerShell output: Service startup from Event Log

---

### Phase 10: Uninstallation and Data Preservation Test

**Objective:** Verify clean uninstallation and optional data preservation.

**Steps:**

1. **Test Uninstall with Data Preservation:**
   ```powershell
   cd C:\Temp\lan-dashboard\deployment\scripts
   
   # Run uninstall script
   .\uninstall.ps1 -KeepData
   
   # When prompted, confirm data preservation
   ```

2. **Verify Service Removed:**
   ```powershell
   Get-Service LANDashboard -ErrorAction SilentlyContinue
   # Expected: Service not found
   ```

3. **Verify Files Removed:**
   ```powershell
   Test-Path "C:\Program Files\LAN Dashboard\backend"
   # Expected: False (backend removed)
   
   Test-Path "C:\Program Files\LAN Dashboard\.private"
   # Expected: True (data preserved)
   ```

4. **Verify Firewall Rule Removed:**
   ```powershell
   Get-NetFirewallRule -Name "LANDashboard-HTTP" -ErrorAction SilentlyContinue
   # Expected: Not found
   ```

5. **Verify Shortcuts Removed:**
   ```powershell
   Test-Path "$env:PUBLIC\Desktop\LAN Dashboard.url"
   # Expected: False
   ```

6. **Reinstall and Verify Data Restored:**
   ```powershell
   # Run installation again
   .\install.ps1
   # Provide same paths as before
   
   # After installation, verify:
   # - Previous user account works (login with same credentials)
   # - Uploaded documents still present
   # Expected: Data preserved from previous installation
   ```

**Expected Results:**
- Uninstall removes application files
- Uninstall removes service
- Uninstall removes firewall rules
- Uninstall removes shortcuts
- User data preserved when requested
- Reinstallation restores data access

**Evidence to Collect:**
- Screenshots: Uninstall script execution
- PowerShell output: Verification commands
- Screenshots: Reinstallation success
- Login verification: Previous account works

---

## Test Matrix

| Test Case | Win 10 | Win 11 | Server 2019 | Expected Result | P1 Baseline |
|-----------|--------|--------|-------------|-----------------|-------------|
| Prerequisites check | ⬜ | ⬜ | ⬜ | Passes or warns clearly | N/A |
| ACE driver install | ⬜ | ⬜ | ⬜ | Installs successfully | ✅ Proven |
| Installation completes | ⬜ | ⬜ | ⬜ | 2-5 minutes | N/A |
| Service installs | ⬜ | ⬜ | ⬜ | Auto-start enabled | ✅ Proven |
| Service starts | ⬜ | ⬜ | ⬜ | Running after install | ✅ Proven |
| Before-first-logon | ⬜ | ⬜ | ⬜ | Accessible before login | ⚠️ DEFERRED |
| First-admin setup | ⬜ | ⬜ | ⬜ | Account created | ✅ Proven |
| MIS/LMIS loading | ⬜ | ⬜ | ⬜ | Data loads correctly | ✅ Proven (2,128 rows) |
| Clinical KPIs | ⬜ | ⬜ | ⬜ | All 98 indicators | ✅ Proven (885 total) |
| Logistics | ⬜ | ⬜ | ⬜ | SOH, MOS, consumption | ✅ Proven |
| Cross-Checks | ⬜ | ⬜ | ⬜ | 60 rules executed | ✅ Proven |
| Charts render | ⬜ | ⬜ | ⬜ | All visualizations | ✅ Proven |
| Excel export | ⬜ | ⬜ | ⬜ | Download works | ✅ Proven |
| Documents module | ⬜ | ⬜ | ⬜ | Upload/download | ✅ Proven |
| Memory usage | ⬜ | ⬜ | ⬜ | ~54 MB ±20 MB | ✅ Proven (~54 MiB) |
| API response | ⬜ | ⬜ | ⬜ | ~500 ms ±500 ms | ✅ Proven (~0.5s) |
| Encrypted read | ⬜ | ⬜ | ⬜ | ~734 ms ±500 ms | ✅ Proven (0.734s) |
| Reboot auto-start | ⬜ | ⬜ | ⬜ | Service starts | ✅ Proven |
| Uninstall clean | ⬜ | ⬜ | ⬜ | Complete removal | N/A |
| Data preservation | ⬜ | ⬜ | ⬜ | Retained on reinstall | N/A |

**Legend:**
- ⬜ Not tested yet
- ✅ PASS
- ❌ FAIL
- ⚠️ WARNING
- N/A Not applicable / No baseline

---

## Pass/Fail Criteria

### Critical (Must Pass for Phase 10 Acceptance)

1. **Installation succeeds on all test machines** (2+ machines, different Windows versions)
2. **Service installs and starts automatically** (no manual intervention)
3. **Before-first-logon verified** (service accessible before any user login) - **PHASE 1 DEFERRED**
4. **First-admin setup works** (account creation functional)
5. **MIS/LMIS data loads** (all configured sources accessible)
6. **All 8 modules functional** (Clinical KPIs, Logistics, Cross-Checks, SOH, Targets, Clients, Documents, Supervision)
7. **Performance meets baseline** (memory ~54 MB, API ~0.5s, within acceptable ranges)
8. **No P0 defects** (critical blockers)

### Important (Should Pass, Acceptable if Documented)

1. **ACE driver installs cleanly** (may require /passive on Office coexistence)
2. **Installation time 2-5 minutes** (acceptable up to 10 minutes on slow hardware)
3. **Charts render correctly** (all visualizations work)
4. **Excel export works** (download successful)
5. **Uninstall clean** (complete removal)
6. **Data preservation works** (reinstall restores data)

### Nice-to-Have (Future Improvements Acceptable)

1. **Installation under 2 minutes** (optimization opportunity)
2. **Memory under 50 MB** (optimization opportunity)
3. **API responses under 300 ms** (optimization opportunity)

---

## Defect Classification

### Severity P0 (Blocker)

**Definition:** Critical failure preventing installation, service startup, or core functionality.

**Examples:**
- Installation script fails completely
- Service fails to install or start
- Backend crashes immediately
- MIS/LMIS data fails to load
- Login broken (cannot authenticate)
- Before-first-logon test fails (service not accessible)

**Action:** MUST fix before Phase 10 acceptance. Retest after fix.

### Severity P1 (High)

**Definition:** Major functionality degraded or performance significantly below baseline.

**Examples:**
- One module (of 8) completely broken
- Performance >2x slower than baseline (e.g., memory >100 MB, API >1s)
- Charts fail to render
- Excel export broken
- Data persistence failure on reboot
- Uninstall leaves service running

**Action:** Should fix before Phase 10 acceptance. Document if deferred.

### Severity P2 (Medium)

**Definition:** Minor functionality issues, cosmetic problems, or edge cases.

**Examples:**
- Warning messages during installation (but completes)
- Slow installation (>5 minutes but <10 minutes)
- UI glitches (but functional)
- Minor calculation discrepancies (<1% error)
- Documentation inaccuracies

**Action:** Document and fix in future update. Not blocking for Phase 10.

### Severity P3 (Low)

**Definition:** Enhancement requests, polish items, future improvements.

**Examples:**
- Suggested UI improvements
- Additional validation messages
- Performance optimization opportunities
- Code refactoring suggestions

**Action:** Document for future consideration. Not blocking.

---

## Evidence Requirements

### For Each Test Machine

**Pre-Installation:**
- Screenshot: `winver` output
- Screenshot: Programs and Features (showing clean state)
- Text file: `systeminfo-before.txt`
- PowerShell output: Prerequisite checks

**Installation:**
- Screenshots: Installation script progress (3-5 key screens)
- Text file: Installation log
- PowerShell output: Verification commands
- Directory listing: Installed files

**Service Verification:**
- Screenshot: `Get-Service` output
- Screenshot: Task Manager showing process
- PowerShell output: Health endpoint response
- Text file: Service log (last 100 lines)

**Functional Verification:**
- Screenshots: Each module (8 screenshots minimum)
- Screenshots: Charts rendered (3-5 examples)
- Downloaded file: Sample Excel export
- Browser DevTools: Console log (clean)
- Browser DevTools: Network tab (response times)

**Performance:**
- PowerShell output: Memory measurements (3-5 samples)
- PowerShell output: Response time measurements
- Spreadsheet: Performance comparison (Phase 1 vs Phase 10)

**Before-First-Logon:**
- Screenshots: Network test from another machine
- PowerShell output: Event log timing analysis
- Video: Reboot and network test (optional but recommended)

**Complete Evidence Package:**
- All screenshots organized by phase
- All PowerShell output saved to text files
- Performance metrics in spreadsheet
- Summary document: machine specs, test results, issues encountered

---

## Troubleshooting Guide

### Installation Fails: "Administrator Privileges Required"

**Problem:** Script cannot run without admin rights.

**Solution:**
1. Close PowerShell
2. Right-click PowerShell icon
3. Select "Run as Administrator"
4. Run script again

### Installation Fails: "ACE Driver Not Found"

**Problem:** Microsoft.ACE.OLEDB.16.0 provider not available.

**Solution:**
1. Verify ACE driver installation: See Phase 2
2. Check provider: Use PowerShell verification from Phase 2
3. If provider not found, reinstall ACE driver
4. Reboot machine
5. Retry installation

### Service Fails to Start

**Problem:** Service status shows "Stopped" after installation.

**Solution:**
1. Check service logs: `C:\Program Files\LAN Dashboard\logs\lan-dashboard.out.log`
2. Look for error messages (MIS/LMIS path not found, ACE driver error, port conflict)
3. Verify configuration: `C:\Program Files\LAN Dashboard\config.toml`
4. Test backend manually: Run executable from PowerShell to see errors
5. Check port 8000 not in use: `netstat -ano | findstr :8000`

### Before-First-Logon Test Fails

**Problem:** Cannot access service from network before login.

**Solution:**
1. Verify service startup type: `Get-Service LANDashboard | Select StartType` (should be Automatic)
2. Check service dependencies: `sc.exe qc LANDashboard`
3. Check firewall: `Get-NetFirewallRule -Name "LANDashboard-HTTP"`
4. Verify network connectivity: Ping test machine from another machine
5. Check Windows Event Log for service start timing
6. If service starts late, may need to adjust service dependencies (future enhancement)

### MIS/LMIS Data Not Loading

**Problem:** Discovery endpoint shows `mis_loaded: false` or `lmis_loaded: false`.

**Solution:**
1. Verify database paths in config.toml are correct
2. Verify database files exist and are readable
3. Test ACE provider: Create simple OLEDB test script
4. Check service logs for specific error messages
5. Verify service account has read access to database files

### Performance Below Baseline

**Problem:** Memory usage >80 MB or API responses >1 second.

**Solution:**
1. Check if antivirus scanning executable (add exclusion)
2. Verify machine meets minimum requirements (RAM, CPU)
3. Check for background processes consuming resources
4. Test with encrypted vs non-encrypted MIS (encryption adds overhead)
5. Document actual performance; acceptable variance is ±50% from baseline

### Charts Not Rendering

**Problem:** Dashboard loads but charts show blank or errors.

**Solution:**
1. Check browser console for JavaScript errors (F12)
2. Verify frontend files deployed correctly
3. Try different browser (Chrome, Edge, Firefox)
4. Clear browser cache and reload
5. Check API responses contain data (DevTools Network tab)

### Excel Export Fails

**Problem:** Excel download doesn't work or file corrupted.

**Solution:**
1. Check browser download settings
2. Verify file actually downloaded (check Downloads folder)
3. Try opening file with Excel
4. Check API endpoint returns Excel MIME type (DevTools)
5. Test with different report (may be data-specific issue)

---

## Automated vs Manual Testing

### Automated Tests (Via `test-installation.ps1`)

The automated test script can verify:
- ✅ ACE driver presence (registry check)
- ✅ Service status (running, auto-start)
- ✅ Port 8000 accessibility (local)
- ✅ Database files created (file existence)
- ✅ Configuration file present (file existence)
- ✅ Log files present (file existence)
- ✅ API endpoints responding (HTTP 200)
- ✅ MIS/LMIS data loaded (discovery endpoint)
- ✅ Performance measurements (memory, response time)
- ✅ Firewall rules exist (Get-NetFirewallRule)
- ✅ Shortcuts created (file existence)

**Limitations:**
- ❌ Cannot verify before-first-logon (requires reboot without login)
- ❌ Cannot verify UI functionality (requires browser)
- ❌ Cannot verify charts rendering (requires visual inspection)
- ❌ Cannot verify Excel export (requires download and file inspection)
- ❌ Cannot determine clean machine state (requires manual verification)

### Manual Testing Required

The following tests MUST be performed manually:
- **Clean machine verification** (no dev tools installed)
- **Before-first-logon timing** (reboot, network test from another machine)
- **First-admin setup** (browser-based workflow)
- **Dashboard UI navigation** (all 8 modules)
- **Charts rendering** (visual verification)
- **Excel export** (download and open file)
- **Uninstall data preservation** (reinstall, verify data)

**Recommended Approach:**
1. Run automated script first (quick validation)
2. If automated tests pass, proceed with manual tests
3. If automated tests fail, fix issues before manual testing
4. Document all manual test results with screenshots

---

## Test Schedule Template

### Day 1: Machine 1 (Windows 10)

| Time | Activity | Duration | Notes |
|------|----------|----------|-------|
| 09:00 | Setup clean Windows 10 machine | 1 hour | VM or physical PC |
| 10:00 | Phase 1: Pre-installation verification | 30 min | Document clean state |
| 10:30 | Phase 2: ACE driver installation | 15 min | Install and verify |
| 10:45 | Phase 3: LAN Dashboard installation | 15 min | Run install.ps1 |
| 11:00 | Phase 4: Service verification | 30 min | Service, logs, API |
| 11:30 | Phase 5: Before-first-logon test | 30 min | Reboot, network test |
| 12:00 | Lunch | 1 hour | |
| 13:00 | Phase 6: First-time user setup | 15 min | Create account, login |
| 13:15 | Phase 7: Functional verification | 1.5 hours | All 8 modules |
| 14:45 | Phase 8: Performance verification | 45 min | Memory, timing, stability |
| 15:30 | Phase 9: Reboot persistence | 30 min | Reboot, verify |
| 16:00 | Phase 10: Uninstall test | 30 min | Uninstall, reinstall |
| 16:30 | Evidence collection and documentation | 1 hour | Organize screenshots, logs |
| 17:30 | Day 1 complete | | |

### Day 2: Machine 2 (Windows 11 or Server 2019)

Repeat same schedule with second configuration.

### Day 3: Documentation and Reporting

| Time | Activity | Duration |
|------|----------|----------|
| 09:00 | Compile evidence from both machines | 1 hour |
| 10:00 | Complete test matrix | 30 min |
| 10:30 | Write defect reports (if any) | 1 hour |
| 11:30 | Prepare test summary report | 1 hour |
| 12:30 | Review and finalize documentation | 1 hour |
| 13:30 | Submit for owner review | | |

---

## Completion Checklist

**Before declaring clean installation testing COMPLETE, verify:**

- [ ] 2+ clean machines tested successfully
- [ ] At least one Windows 10 or 11 machine tested
- [ ] At least one different Windows version tested (11 if 10 done, or Server 2019/2022)
- [ ] ACE driver installation verified on all machines
- [ ] Installation completes successfully on all machines (2-5 minutes)
- [ ] Service installs and auto-starts on all machines
- [ ] **Before-first-logon verified on all machines (PHASE 1 DEFERRED)**
- [ ] First-admin setup works on all machines
- [ ] MIS/LMIS data loads on all machines
- [ ] All 8 modules functional on at least one machine
- [ ] Performance meets Phase 1 baseline (within acceptable range)
- [ ] Reboot persistence verified on all machines
- [ ] Uninstall works correctly
- [ ] Data preservation works correctly
- [ ] No P0 defects remaining (critical blockers fixed)
- [ ] All P1 defects documented (high-priority issues)
- [ ] Complete evidence package collected from each machine
- [ ] Test matrix filled out completely
- [ ] Test summary report written
- [ ] ACE driver license reviewed (see ACE_DRIVER_LICENSE_REVIEW.md)
- [ ] Clean installation test report completed (CLEAN_INSTALLATION_TEST_REPORT.md)

**Phase 1 Deferred Item Status:**
- [ ] DEFERRED-1: Clean installation test PASSED ✅
- [ ] DEFERRED-2: Before-first-logon timing VERIFIED ✅
- [ ] DEFERRED-4: ACE driver license REVIEWED ✅

---

## Success Declaration

Clean installation testing is SUCCESSFUL when:

1. All items in completion checklist checked ✅
2. Test matrix shows ✅ PASS for all critical test cases
3. No P0 defects remaining
4. Owner review and approval of test results
5. Phase 1 deferred items (1, 2, 4) CLOSED

**Once successful, Phase 10 WP-10G is complete and Phase 10 can proceed to WP-10H (Integration Testing & UAT).**

---

## References

- **Phase 1 Closure:** `docs/phase_1_evidence/PHASE_1_CLOSURE.md`
- **Phase 10 Requirements:** `docs/phase_10/PHASE_10_REQUIREMENTS.md`
- **Phase 10 Execution Plan:** `docs/execution/PHASE_10.md`
- **Installation Scripts:** `deployment/scripts/install.ps1`
- **Automated Test Script:** `deployment/scripts/test-installation.ps1`
- **ACE Driver License Review:** `docs/phase_10/ACE_DRIVER_LICENSE_REVIEW.md`
- **Evidence Template:** `docs/phase_10/CLEAN_INSTALL_EVIDENCE_TEMPLATE.md`

---

**Version History:**
- 1.0 (December 13, 2026): Initial procedure for WP-10G execution

---

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
