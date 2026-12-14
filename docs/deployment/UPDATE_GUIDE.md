# LAN Dashboard - Update Guide

**Version:** 2.0  
**Last Updated:** December 2026  
**Audience:** System Administrators, Database Administrators

---

## Table of Contents

1. [Introduction](#introduction)
2. [Update Types](#update-types)
3. [Data Updates (Monthly MIS/LMIS)](#data-updates-monthly-mislmis)
4. [Program Updates (Dashboard Software)](#program-updates-dashboard-software)
5. [Pre-Update Checklist](#pre-update-checklist)
6. [Post-Update Verification](#post-update-verification)
7. [Rollback Procedures](#rollback-procedures)
8. [Version History and Breaking Changes](#version-history-and-breaking-changes)
9. [Update Best Practices](#update-best-practices)

---

## Introduction

This guide covers two distinct types of updates for the LAN Dashboard:

1. **Data Updates** - Monthly replacement of MIS/LMIS database files with new data
2. **Program Updates** - Dashboard software updates (bug fixes, new features, KPI changes)

**Each type requires different procedures and has different risk profiles.**

**Related Documentation:**
- [Administrator Manual](ADMINISTRATOR_MANUAL.md) - Service management and operations
- [Configuration Reference](CONFIGURATION_REFERENCE.md) - Configuration settings
- [Troubleshooting Guide](TROUBLESHOOTING_GUIDE.md) - Problem resolution

---

## Update Types

### Quick Reference Table

| Update Type | Frequency | Downtime | Risk Level | Requires Backup | Procedure |
|-------------|-----------|----------|------------|-----------------|-----------|
| **Data Update** | Monthly | 5-10 min | Low | Recommended | Manual file replacement |
| **Program Update** | As released | 15-30 min | Medium | Required (automatic) | Automated script |

### Data Updates

**What:** Replace MIS.accdb and LMIS.accdb files with updated data

**When:** Monthly (or per reporting cycle)

**Changes:** Source data only (reports show new data)

**Risk:** Low (can quickly revert to previous files)

**Affects:**
- KPI calculations (new data inputs)
- Report outputs (new rows/values)
- Dashboard displays (updated figures)

**Does NOT affect:**
- User accounts
- Configuration
- Application code
- Supervision records
- Outreach data
- Backups

---

### Program Updates

**What:** Replace dashboard software (backend executable, frontend files, scripts)

**When:** As released by development team (quarterly typical)

**Changes:** Application code, features, bug fixes

**Risk:** Medium (more complex, requires testing)

**May include:**
- Bug fixes
- Security patches
- New features
- KPI calculation changes
- UI improvements
- Performance optimizations
- Database schema changes

**Affects:**
- Backend executable
- Frontend assets
- Management scripts
- Possibly database schemas (migrations run automatically)

**Preserves:**
- User accounts and sessions
- Configuration (config.toml)
- All databases (accounts, audit, supervision, etc.)
- Uploaded documents
- Backup history
- MIS/LMIS database files

---

## Data Updates (Monthly MIS/LMIS)

### Overview

**Purpose:** Update dashboard with current month's health facility data

**Frequency:** Monthly (beginning of each month after data entry complete)

**Duration:** 5-10 minutes

**Downtime:** Yes (service stopped during file replacement)

**Backup:** Recommended (previous database files)

---

### Step-by-Step Procedure

#### Step 1: Obtain Updated Database Files

**Get updated files from your data entry team:**
- MIS.accdb (or .mdb)
- LMIS.accdb (or .mdb)

**Verify files before proceeding:**

```powershell
# Check file exists and is readable
Test-Path "\\Source\Updated\MIS.accdb"
Test-Path "\\Source\Updated\LMIS.accdb"

# Check file size (should not be 0 bytes)
Get-Item "\\Source\Updated\MIS.accdb" | Select-Object Name, Length, LastWriteTime
Get-Item "\\Source\Updated\LMIS.accdb" | Select-Object Name, Length, LastWriteTime
```

**Open files in Microsoft Access to verify:**
1. Try opening each file in Access
2. Check data includes expected month/year
3. Verify tables are present
4. Close Access when done

---

#### Step 2: Create Backup of Current Files

**Always backup before replacing:**

```powershell
# Create dated backup folder
$backupDate = Get-Date -Format "yyyy-MM-dd"
$backupPath = "D:\Data\Backups\$backupDate"
New-Item -Path $backupPath -ItemType Directory -Force

# Copy current databases to backup
Copy-Item "D:\Data\MIS.accdb" -Destination "$backupPath\MIS-backup.accdb" -Verbose
Copy-Item "D:\Data\LMIS.accdb" -Destination "$backupPath\LMIS-backup.accdb" -Verbose

# Verify backup succeeded
Write-Host "`nBackup verification:" -ForegroundColor Cyan
Get-ChildItem $backupPath | Select-Object Name, Length
```

**Keep at least 2 previous months' backups** (in case of issues discovered later).

---

#### Step 3: Stop the Dashboard Service

**Stop service to release file locks:**

```powershell
cd "C:\Program Files\LAN Dashboard\service"
.\stop-service.ps1
```

**Wait for service to fully stop:**

```powershell
# Verify service stopped
$service = Get-Service -Name "LANDashboard"
if ($service.Status -eq "Stopped") {
    Write-Host "✓ Service stopped" -ForegroundColor Green
} else {
    Write-Host "⚠ Service still running. Waiting..." -ForegroundColor Yellow
    Start-Sleep -Seconds 5
    Stop-Service -Name "LANDashboard" -Force
}
```

⚠️ **Important:** Service MUST be stopped. Database files cannot be replaced while in use.

**Notify users before stopping service:**
```
Subject: LAN Dashboard Maintenance - [Date] [Time]

The LAN Dashboard will be unavailable for approximately 10 minutes 
starting at [time] for monthly data updates.

Please save your work and log out before this time.

The dashboard will be back online by [time + 15 minutes].
```

---

#### Step 4: Replace Database Files

**Copy new files to production location:**

```powershell
# Replace MIS database
Copy-Item "\\Source\Updated\MIS.accdb" -Destination "D:\Data\MIS.accdb" -Force -Verbose

# Replace LMIS database  
Copy-Item "\\Source\Updated\LMIS.accdb" -Destination "D:\Data\LMIS.accdb" -Force -Verbose

# Verify new files in place
Write-Host "`nNew files:" -ForegroundColor Cyan
Get-Item "D:\Data\MIS.accdb" | Select-Object Name, Length, LastWriteTime
Get-Item "D:\Data\LMIS.accdb" | Select-Object Name, Length, LastWriteTime
```

**Check LastWriteTime shows today's date to confirm files were actually replaced.**

---

#### Step 5: Verify File Permissions

**Service account needs Read access:**

```powershell
# Check current permissions
Write-Host "`nFile permissions:" -ForegroundColor Cyan
icacls "D:\Data\MIS.accdb"
icacls "D:\Data\LMIS.accdb"
```

**Grant Read permission if needed:**

```powershell
# If using Local System (default)
icacls "D:\Data\MIS.accdb" /grant "NT AUTHORITY\SYSTEM:(R)"
icacls "D:\Data\LMIS.accdb" /grant "NT AUTHORITY\SYSTEM:(R)"

# If using custom service account (replace with your account name)
$serviceAccount = "LANDashboardService"
icacls "D:\Data\MIS.accdb" /grant "${serviceAccount}:(R)"
icacls "D:\Data\LMIS.accdb" /grant "${serviceAccount}:(R)"
```

---

#### Step 6: Start the Dashboard Service

**Restart service:**

```powershell
cd "C:\Program Files\LAN Dashboard\service"
.\start-service.ps1
```

**Service startup includes automatic data loading.** This may take 15-30 seconds.

---

#### Step 7: Verify Data Loading

**Check service logs for successful data load:**

```powershell
# Wait for startup to complete
Start-Sleep -Seconds 20

# Check output log for data loading messages
Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.out.log" -Tail 50 |
    Select-String "MIS|LMIS|loaded|rows"
```

**Expected log entries:**
```
INFO: MIS data loading started
INFO: MIS data loaded: 2,245 rows (113 added since last load)
INFO: LMIS data loading started
INFO: LMIS data loaded: 1,687 rows (144 added since last load)
INFO: Data loading complete
INFO: Service ready
```

**Check for errors:**

```powershell
Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.err.log" -Tail 50 |
    Select-String "ERROR"
```

**Expected:** No errors related to MIS/LMIS loading.

---

#### Step 8: Verify in Dashboard

**Open dashboard and check data:**

1. **Open browser:** `https://localhost:8000`

2. **Log in** with administrator account

3. **Check a report:**
   - Navigate to any clinical report
   - Verify data includes new month
   - Check row counts match expected values
   - Verify calculations are correct

4. **Check data freshness:**
   - Look for data from new month
   - Verify last update timestamp (if displayed)

**Compare to data entry team's report to verify row counts:**
- MIS rows: Expected vs. Actual
- LMIS rows: Expected vs. Actual

---

#### Step 9: Notify Users

**Send update completion notification:**

```
Subject: LAN Dashboard Updated - [Month Year] Data Available

The LAN Dashboard has been updated with data for [Month Year].

✓ MIS database: 2,245 rows (113 new records)
✓ LMIS database: 1,687 rows (144 new records)
✓ All reports updated

New data is now available in all dashboards and reports.

Dashboard URL: https://[server-ip]:8000

If you notice any discrepancies, please contact [admin contact].
```

---

### Data Update Troubleshooting

#### Problem: Service Won't Start After Update

**Symptoms:**
- Service status: Stopped
- Error in logs

**Check error log:**
```powershell
Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.err.log" -Tail 100
```

**Common errors and solutions:**

**Error: "File not found"**
- **Cause:** Database path incorrect in config.toml
- **Solution:** Verify paths in config.toml match actual file locations

**Error: "COM operation failed (0x80040e4d)"**
- **Cause:** Database file corrupted or wrong format
- **Solution:** Restore from backup, obtain fresh copy

**Error: "Access denied"**
- **Cause:** File permissions
- **Solution:** Grant service account Read permission (see Step 5)

**Error: "File already in use"**
- **Cause:** Database locked by another process
- **Solution:** 
  ```powershell
  # Find what's locking the file
  handle.exe "MIS.accdb"
  # Close locking application
  ```

---

#### Problem: Data Doesn't Appear in Dashboard

**Symptoms:**
- Dashboard loads but shows old data
- Row counts unchanged

**Checks:**

1. **Verify files were actually replaced:**
   ```powershell
   Get-Item "D:\Data\MIS.accdb" | Select-Object LastWriteTime
   ```
   Should show today's date.

2. **Check log for data loading:**
   ```powershell
   Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.out.log" -Tail 100 |
       Select-String "loaded|rows"
   ```

3. **Clear browser cache:**
   - Browser may be showing cached page
   - Press Ctrl+Shift+R (hard refresh)
   - Or clear browser cache completely

4. **Check reporting year in config:**
   - Configuration may be set to wrong year
   - Edit config.toml: `year = 2024` (adjust as needed)
   - Restart service

---

#### Problem: Need to Revert to Previous Data

**Procedure:**

1. **Stop service:**
   ```powershell
   cd "C:\Program Files\LAN Dashboard\service"
   .\stop-service.ps1
   ```

2. **Restore from backup:**
   ```powershell
   $backupDate = "2026-12-10"  # Date of backup
   $backupPath = "D:\Data\Backups\$backupDate"
   
   Copy-Item "$backupPath\MIS-backup.accdb" -Destination "D:\Data\MIS.accdb" -Force
   Copy-Item "$backupPath\LMIS-backup.accdb" -Destination "D:\Data\LMIS.accdb" -Force
   ```

3. **Start service:**
   ```powershell
   cd "C:\Program Files\LAN Dashboard\service"
   .\start-service.ps1
   ```

4. **Verify old data restored**

---

## Program Updates (Dashboard Software)

### Overview

**Purpose:** Apply bug fixes, security patches, new features, or KPI calculation changes

**Frequency:** As released (quarterly typical)

**Duration:** 15-30 minutes

**Downtime:** Yes (service restarted)

**Backup:** Automatic (created by update script)

---

### Before You Begin

**Prerequisites:**

1. **Update package received:**
   - ZIP file or folder from development team
   - Contains: update.ps1 script and new files

2. **Administrator access:**
   - Must run as Administrator

3. **Acceptable downtime:**
   - 15-30 minutes of service interruption
   - Schedule during off-hours if possible

4. **Review release notes:**
   - Check what's changed
   - Note any breaking changes
   - Review new features

**⚠️ Warning:** Program updates are more complex than data updates. Follow procedures carefully.

---

### Update Package Contents

**Typical update package structure:**

```
lan-dashboard-update-2.1.0/
├── update.ps1                    # Update script
├── backend/
│   └── dist/
│       └── lan-dashboard/        # New backend executable
├── frontend/
│   └── dist/                     # New frontend files
├── service/
│   └── *.ps1                     # Updated service scripts
├── scripts/
│   └── *.ps1                     # Updated management scripts
├── migrations/                   # Database migrations (if any)
│   └── migrate_2.0_to_2.1.sql
└── RELEASE_NOTES.md              # Version changes
```

---

### Step-by-Step Update Procedure

#### Step 1: Read Release Notes

**Always review before updating:**

```powershell
# Display release notes
Get-Content "lan-dashboard-update-2.1.0\RELEASE_NOTES.md"
```

**Look for:**
- ✅ New features
- 🐛 Bug fixes
- ⚠️ Breaking changes
- 📊 Database migrations
- ⚙️ Configuration changes required
- 🔒 Security patches

---

#### Step 2: Create Manual Backup

**The update script creates automatic backup, but manual backup provides extra safety:**

```powershell
# Manual backup
$backupDate = Get-Date -Format "yyyy-MM-dd-HHmmss"
$backupPath = "$env:USERPROFILE\Documents\LAN-Dashboard-Backups\pre-update-$backupDate"
New-Item -Path $backupPath -ItemType Directory -Force

# Backup configuration
Copy-Item "C:\Program Files\LAN Dashboard\backend\config.toml" -Destination "$backupPath\" -Force

# Backup databases
Copy-Item "C:\Program Files\LAN Dashboard\backend\.private" -Destination "$backupPath\" -Recurse -Force

Write-Host "✓ Manual backup created: $backupPath" -ForegroundColor Green
```

**Keep this backup until you've verified the update succeeded.**

---

#### Step 3: Notify Users

**Send advance notice:**

```
Subject: LAN Dashboard Update Scheduled - [Date] [Time]

A dashboard software update will be performed on [Date] at [Time].

Expected downtime: 15-30 minutes
Scheduled start: [Time]
Expected completion: [Time + 30 minutes]

What's included:
- [List key changes from release notes]

Please save your work and log out before this time.

For questions, contact [admin contact].
```

---

#### Step 4: Run Update Script

**Extract update package and run script:**

```powershell
# Navigate to update package
cd "C:\Temp\lan-dashboard-update-2.1.0"

# Run update script as Administrator
.\update.ps1
```

**The update script will automatically:**

1. ✓ Verify running as Administrator
2. ✓ Detect current installation path
3. ✓ Verify service exists
4. ✓ **Create automatic backup**
5. ✓ Stop the service
6. ✓ Replace backend files
7. ✓ Replace frontend files
8. ✓ Update service scripts
9. ✓ Update management scripts
10. ✓ Run database migrations (if any)
11. ✓ Start the service
12. ✓ Verify service started
13. ✓ Run post-update checks

**Expected output:**

```
═══════════════════════════════════════════════════════
   LAN Dashboard Update: 2.0 → 2.1
═══════════════════════════════════════════════════════

Checking prerequisites...
✓ Administrator privileges confirmed
✓ Current installation found: C:\Program Files\LAN Dashboard
✓ Current version: 2.0.0
✓ Target version: 2.1.0

Creating backup...
✓ Backup created: C:\Users\Admin\Documents\LAN-Dashboard-Backups\backup-2.0.0-20261211-143052

Stopping service...
✓ Service stopped

Updating files...
✓ Backend updated (87.5 MB)
✓ Frontend updated (1.2 MB)
✓ Service scripts updated
✓ Management scripts updated

Running database migrations...
✓ Migration 1/1: Add email column to users table

Starting service...
✓ Service started
✓ HTTP endpoint responding

Running verification...
✓ All checks passed

═══════════════════════════════════════════════════════
   Update Complete: 2.0 → 2.1
═══════════════════════════════════════════════════════

Time taken: 4 minutes 32 seconds

Backup location:
C:\Users\Admin\Documents\LAN-Dashboard-Backups\backup-2.0.0-20261211-143052

If you encounter issues, run:
.\rollback.ps1 -BackupPath "C:\Users\Admin\Documents\LAN-Dashboard-Backups\backup-2.0.0-20261211-143052"

Release notes: RELEASE_NOTES.md
```

---

#### Step 5: Post-Update Verification

**Run comprehensive verification (see [Post-Update Verification](#post-update-verification) section below)**

---

#### Step 6: Notify Users (Completion)

**Send completion notice:**

```
Subject: LAN Dashboard Update Complete

The dashboard software update has been completed successfully.

✓ Update installed: Version 2.1.0
✓ Service running normally
✓ All verification checks passed

The dashboard is now available: https://[server-ip]:8000

What's new in this version:
- [List key new features]
- [List bug fixes]

For detailed changes, see [link to release notes if available].

If you notice any issues, please contact [admin contact].
```

---

### Manual Update (If Script Fails)

**If update.ps1 script fails, perform manual update:**

**1. Create backup:**
```powershell
# See Step 2 above
```

**2. Stop service:**
```powershell
cd "C:\Program Files\LAN Dashboard\service"
.\stop-service.ps1
```

**3. Replace backend:**
```powershell
$installPath = "C:\Program Files\LAN Dashboard"
$updatePath = "C:\Temp\lan-dashboard-update-2.1.0"

# Remove old backend
Remove-Item "$installPath\backend\dist\lan-dashboard" -Recurse -Force

# Copy new backend
Copy-Item "$updatePath\backend\dist\lan-dashboard" -Destination "$installPath\backend\dist\" -Recurse -Force
```

**4. Replace frontend:**
```powershell
# Remove old frontend
Remove-Item "$installPath\frontend\dist" -Recurse -Force

# Copy new frontend
Copy-Item "$updatePath\frontend\dist" -Destination "$installPath\frontend\" -Recurse -Force
```

**5. Update scripts:**
```powershell
# Update service scripts
Copy-Item "$updatePath\service\*.ps1" -Destination "$installPath\service\" -Force

# Update management scripts
Copy-Item "$updatePath\scripts\*.ps1" -Destination "$installPath\scripts\" -Force
```

**6. Run migrations (if any):**
```powershell
# Check for migration scripts
if (Test-Path "$updatePath\migrations") {
    Get-ChildItem "$updatePath\migrations\*.sql" | ForEach-Object {
        Write-Host "Running migration: $($_.Name)"
        # Apply to each database as needed
        sqlite3 "$installPath\backend\.private\accounts.db" < $_.FullName
    }
}
```

**7. Start service:**
```powershell
cd "$installPath\service"
.\start-service.ps1
```

**8. Verify (see Post-Update Verification section)**

---

## Pre-Update Checklist

**Complete this checklist before ANY update (data or program):**

### For Data Updates

- [ ] **New database files obtained and verified**
  - [ ] Files can be opened in Microsoft Access
  - [ ] Files contain expected data
  - [ ] File sizes are reasonable (not 0 bytes)

- [ ] **Backup current files**
  - [ ] Backup created in dated folder
  - [ ] Backup verified (files copied successfully)

- [ ] **Users notified**
  - [ ] Notification sent with date/time
  - [ ] Expected downtime communicated

- [ ] **Service can be stopped**
  - [ ] No critical operations in progress
  - [ ] Acceptable downtime window

- [ ] **Administrator access available**
  - [ ] Logged in as Administrator
  - [ ] Can run PowerShell as Administrator

---

### For Program Updates

- [ ] **Update package received and extracted**
  - [ ] ZIP extracted completely
  - [ ] update.ps1 script present
  - [ ] New files present (backend, frontend)

- [ ] **Release notes reviewed**
  - [ ] Read and understood changes
  - [ ] Noted any breaking changes
  - [ ] Aware of new features

- [ ] **Manual backup created**
  - [ ] config.toml backed up
  - [ ] Databases backed up (.private/ folder)
  - [ ] Backup location documented

- [ ] **Users notified (advance notice)**
  - [ ] 24-48 hours advance notice sent
  - [ ] Downtime window communicated
  - [ ] Expected completion time provided

- [ ] **Acceptable downtime window**
  - [ ] 15-30 minutes available
  - [ ] Off-hours or low-usage time
  - [ ] No critical deadlines during update

- [ ] **Administrator access**
  - [ ] Logged in as Administrator
  - [ ] Can run PowerShell as Administrator
  - [ ] Can access service controls

- [ ] **Rollback plan ready**
  - [ ] Understand rollback procedure
  - [ ] Backup locations documented
  - [ ] Time available for rollback if needed

---

## Post-Update Verification

**After ANY update, perform these verification steps:**

### Automated Verification

**Run verification script:**

```powershell
cd "C:\Program Files\LAN Dashboard\scripts"
.\verify-installation.ps1
```

**Expected output:**
```
✓ Service running
✓ Backend executable exists
✓ Frontend files exist
✓ Configuration valid
✓ All databases accessible
✓ Firewall rules configured
✓ HTTP endpoint responding
✓ User accounts accessible

All verification checks passed!
```

---

### Manual Verification Checklist

#### Service Status

```powershell
# Check service running
Get-Service -Name "LANDashboard"

# Check process
Get-Process | Where-Object {$_.Name -like "*lan-dashboard*"}

# Check endpoint
Invoke-WebRequest -Uri "https://localhost:8000/api/health" -UseBasicParsing
```

**Expected:**
- Service: Running
- Process: Visible
- Endpoint: Status 200

---

#### Dashboard Access

1. **Open browser:** `https://localhost:8000`

2. **Login:**
   - Use administrator account
   - Login should succeed

3. **Navigate:**
   - Try multiple pages
   - Check reports load
   - Verify data displays

4. **Test features:**
   - Generate a report
   - Export to Excel (if applicable)
   - Check user administration

---

#### Data Verification (After Data Update)

1. **Check row counts:**
   - Open a report with row counts
   - Compare to expected values
   - Verify new data present

2. **Check date ranges:**
   - Verify data includes new month
   - Check last update date

3. **Spot-check calculations:**
   - Verify a few KPIs manually
   - Compare to data entry team's reports

---

#### Functionality Verification (After Program Update)

1. **Test new features** (from release notes)

2. **Test existing features:**
   - User login/logout
   - Report generation
   - Data export
   - User administration (if admin)
   - Backup creation (trigger manual backup)

3. **Check for errors:**
   ```powershell
   Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.err.log" -Tail 50
   ```

4. **Performance check:**
   - Page loads quickly (< 2 seconds)
   - Reports generate in reasonable time
   - No slowness or hangs

---

#### Database Integrity

```powershell
# Check database integrity
cd "C:\Program Files\LAN Dashboard\backend\.private"

sqlite3 accounts.db "PRAGMA integrity_check;"
sqlite3 audit.db "PRAGMA integrity_check;"
sqlite3 supervision.db "PRAGMA integrity_check;"
sqlite3 outreach.db "PRAGMA integrity_check;"
```

**Expected:** All return `ok`

---

## Rollback Procedures

### When to Rollback

**Consider rollback if:**
- Service won't start after update
- Critical features broken
- Data corruption detected
- Major performance degradation
- Users cannot access dashboard
- Errors in service logs

**Do NOT rollback for:**
- Minor UI glitches (can fix separately)
- Expected breaking changes (documented in release notes)
- User confusion with new features (provide training instead)

---

### Rollback for Data Updates

**Simple file restoration:**

**1. Stop service:**
```powershell
cd "C:\Program Files\LAN Dashboard\service"
.\stop-service.ps1
```

**2. Restore previous files:**
```powershell
$backupDate = "2026-12-10"  # Date of backup before update
$backupPath = "D:\Data\Backups\$backupDate"

Copy-Item "$backupPath\MIS-backup.accdb" -Destination "D:\Data\MIS.accdb" -Force
Copy-Item "$backupPath\LMIS-backup.accdb" -Destination "D:\Data\LMIS.accdb" -Force

Write-Host "✓ Previous database files restored" -ForegroundColor Green
```

**3. Start service:**
```powershell
cd "C:\Program Files\LAN Dashboard\service"
.\start-service.ps1
```

**4. Verify:**
- Dashboard loads
- Shows previous month's data
- No errors in logs

**5. Investigate issue with new files before retrying**

---

### Rollback for Program Updates

#### Automated Rollback (Recommended)

**Use rollback script provided by update:**

```powershell
# Navigate to update package
cd "C:\Temp\lan-dashboard-update-2.1.0"

# Run rollback script with backup location
.\rollback.ps1 -BackupPath "C:\Users\Admin\Documents\LAN-Dashboard-Backups\backup-2.0.0-20261211-143052"
```

**Script will:**
1. Stop service
2. Restore configuration
3. Restore databases
4. **Note:** Backend/frontend executables NOT rolled back (requires previous version installer)
5. Start service
6. Verify

**⚠️ Limitation:** Automated rollback restores configuration and data only, not executable files.

---

#### Full Rollback (Manual)

**For complete rollback including executables:**

**Prerequisites:**
- Previous version installation package
- Or full backup of previous installation

**Procedure:**

**1. Stop service:**
```powershell
Stop-Service -Name "LANDashboard"
```

**2. Restore configuration and databases:**
```powershell
$backupPath = "C:\Users\Admin\Documents\LAN-Dashboard-Backups\backup-2.0.0-20261211-143052"
$installPath = "C:\Program Files\LAN Dashboard"

# Restore configuration
Copy-Item "$backupPath\config.toml" -Destination "$installPath\backend\" -Force

# Restore databases
Remove-Item "$installPath\backend\.private" -Recurse -Force
Copy-Item "$backupPath\.private" -Destination "$installPath\backend\" -Recurse -Force
```

**3. Restore executable files (option A: from previous installer):**
```powershell
# Run previous version installer with upgrade/repair option
# This requires keeping previous version installers
```

**3. Restore executable files (option B: from full backup):**
```powershell
# If you have full backup of previous installation
$fullBackupPath = "C:\Backups\LAN-Dashboard-2.0.0-full"

Remove-Item "$installPath\backend\dist" -Recurse -Force
Copy-Item "$fullBackupPath\backend\dist" -Destination "$installPath\backend\" -Recurse -Force

Remove-Item "$installPath\frontend\dist" -Recurse -Force
Copy-Item "$fullBackupPath\frontend\dist" -Destination "$installPath\frontend\" -Recurse -Force
```

**4. Start service:**
```powershell
Start-Service -Name "LANDashboard"
```

**5. Verify:**
```powershell
cd "$installPath\scripts"
.\verify-installation.ps1
```

---

### Post-Rollback Actions

**After successful rollback:**

1. **Document what happened:**
   - What failed
   - Error messages
   - Logs collected

2. **Notify users:**
   ```
   Subject: LAN Dashboard Update Rolled Back
   
   The dashboard update has been rolled back due to [brief reason].
   
   The dashboard is now running the previous version and is fully operational.
   
   We will investigate the issue and reschedule the update.
   ```

3. **Investigate failure:**
   - Review error logs
   - Contact development team if needed
   - Determine root cause

4. **Plan retry:**
   - Fix underlying issue
   - Test update in isolated environment
   - Reschedule update when ready

---

## Version History and Breaking Changes

### Version 2.0 (Current Release)

**Released:** December 2026

**What's new:**
- Initial Phase 10 deployment
- Complete installation package
- Automated backups
- Full documentation suite

**Breaking changes:** None (initial release)

**Upgrade from:** N/A (initial deployment)

---

### Future Versions

**Version 2.1 (Planned - Example)**

**Expected:** Q1 2027

**Planned features:**
- Enhanced user administration
- Additional KPI indicators
- Performance improvements

**Breaking changes:** TBD

**Upgrade from:** Version 2.0

---

**Note:** This section will be updated with each new release. Always review release notes before updating.

---

## Update Best Practices

### General Best Practices

1. **Always backup before updates**
   - Automated backups are good, manual backups are better
   - Keep backups for at least 30 days

2. **Test updates in non-production first** (if available)
   - Test server or virtual machine
   - Verify functionality before production update

3. **Schedule updates during off-hours**
   - Evening or weekend
   - Low-usage periods
   - After month-end reporting complete

4. **Give advance notice to users**
   - 24-48 hours for program updates
   - 1-2 hours for data updates
   - Include expected downtime

5. **Monitor after updates**
   - Watch logs for first few hours
   - Check for user-reported issues
   - Verify performance

6. **Document everything**
   - What was updated
   - When it was updated
   - Any issues encountered
   - Resolutions applied

---

### Data Update Best Practices

1. **Verify source files first**
   - Open in Access to check
   - Confirm data completeness
   - Check file sizes

2. **Maintain backup rotation**
   - Keep at least 2 previous months
   - Delete older backups to save space
   - Archive important historical data

3. **Update during consistent time**
   - Same day each month (e.g., 1st Monday)
   - Same time (e.g., 6:00 PM)
   - Users will expect it

4. **Quick verification after update**
   - Spot-check a few reports
   - Compare row counts
   - Verify new data present

---

### Program Update Best Practices

1. **Read release notes thoroughly**
   - Understand what's changing
   - Note breaking changes
   - Plan for new features

2. **Keep previous version installer**
   - Enables full rollback if needed
   - Store in safe location
   - Label clearly with version

3. **Test new features after update**
   - Walk through new functionality
   - Verify expected behavior
   - Train users on changes

4. **Monitor performance**
   - First day after update
   - Check resource usage
   - Watch for slowness

5. **Plan training for major updates**
   - New features need explanation
   - Create user guides if needed
   - Offer training sessions

---

## Related Documentation

- **[Administrator Manual](ADMINISTRATOR_MANUAL.md)** - Service and user management
- **[Configuration Reference](CONFIGURATION_REFERENCE.md)** - Configuration options
- **[Troubleshooting Guide](TROUBLESHOOTING_GUIDE.md)** - Problem resolution
- **[Installation Guide](INSTALLATION_GUIDE.md)** - Installation procedures
- **[System Requirements](SYSTEM_REQUIREMENTS.md)** - System specifications

---

## Getting Help

### Update Support

**Before updating:**
- Review all relevant documentation
- Understand the procedure completely
- Prepare backup and rollback plans

**During update issues:**
1. Check error logs
2. Consult Troubleshooting Guide
3. Attempt rollback if needed
4. Contact IT support

**After update issues:**
1. Document the problem
2. Collect logs and error messages
3. Contact development team or IT support
4. Provide diagnostic information

---

**Document Version:** 1.0  
**Last Updated:** December 2026  
**Part of:** LAN Dashboard Phase 10 Documentation Suite
