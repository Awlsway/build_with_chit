# Upgrade Guide

**Phase 10: Installation & Packaging**  
**Last Updated:** December 11, 2026

---

## Overview

This guide covers upgrading an existing LAN Dashboard installation to a newer version. It includes version compatibility information, upgrade procedures, rollback instructions, and testing recommendations.

---

## Table of Contents

1. [Version Compatibility](#version-compatibility)
2. [Before You Upgrade](#before-you-upgrade)
3. [Upgrade Procedures](#upgrade-procedures)
4. [Database Migrations](#database-migrations)
5. [Rollback Procedures](#rollback-procedures)
6. [Testing After Upgrade](#testing-after-upgrade)
7. [Troubleshooting Upgrades](#troubleshooting-upgrades)

---

## Version Compatibility

### Version Numbering Scheme

LAN Dashboard follows semantic versioning: **MAJOR.MINOR.PATCH**

- **MAJOR** (1.x.x) - Breaking changes, requires migration
- **MINOR** (x.1.x) - New features, backward compatible
- **PATCH** (x.x.1) - Bug fixes, fully compatible

**Examples:**
- `1.0.0` → `1.0.1` - Patch upgrade (safe, no migration)
- `1.0.1` → `1.1.0` - Minor upgrade (safe, may add features)
- `1.1.0` → `2.0.0` - Major upgrade (requires planning and migration)

---

### Upgrade Paths

#### Direct Upgrades (Safe)

| From Version | To Version | Notes |
|--------------|------------|-------|
| 1.0.x | 1.0.y | Patch updates, direct upgrade |
| 1.x.0 | 1.y.0 | Minor updates, direct upgrade |
| 1.9.x | 2.0.0 | Major update, requires migration |

#### Multi-Step Upgrades (Required)

| From Version | To Version | Required Path |
|--------------|------------|---------------|
| 1.0.x | 2.1.0 | 1.0.x → 2.0.0 → 2.1.0 |
| 1.0.x | 3.0.0 | 1.0.x → 2.0.0 → 3.0.0 |

**Rule:** Cannot skip major versions. Must upgrade to each major version sequentially.

---

### Breaking Changes by Version

#### Version 2.0.0 (Future)
- Database schema changes
- Configuration file format changes
- API endpoint changes
- Requires migration script

#### Version 1.1.0 (Future)
- New features added
- Backward compatible
- No migration required

#### Version 1.0.1 (Future)
- Bug fixes only
- Fully compatible
- Drop-in replacement

---

## Before You Upgrade

### Pre-Upgrade Checklist

#### 1. Review Release Notes

**Check for:**
- New features
- Bug fixes
- Breaking changes
- Known issues
- System requirement changes

**Location:** 
- `RELEASE_NOTES.md` in upgrade package
- Project documentation website

---

#### 2. Verify System Requirements

**Check if new version requires:**
- Different Windows version
- Updated .NET Framework
- Updated Access Database Engine
- More disk space
- More RAM

**Compare:** 
- Current system specs
- New version requirements in `SYSTEM_REQUIREMENTS.md`

---

#### 3. Create Full Backup

⚠️ **CRITICAL:** Always backup before upgrade

**Backup Checklist:**
- [ ] Create system backup via web interface
- [ ] Verify backup completed successfully
- [ ] Test backup file integrity (check file size > 0)
- [ ] Copy backup to off-site location
- [ ] Document backup password
- [ ] Record backup filename and timestamp

**Commands:**
```powershell
# Create manual backup via UI first, then:

# Copy backup to safe location
$backupFile = Get-ChildItem "C:\ProgramData\LANDashboard\.private\backups" | 
    Sort-Object LastWriteTime -Descending | 
    Select-Object -First 1

Copy-Item $backupFile.FullName "C:\Backups\PreUpgrade\$($backupFile.Name)"

# Verify copy
Get-FileHash "C:\Backups\PreUpgrade\$($backupFile.Name)" -Algorithm SHA256
```

---

#### 4. Backup Configuration

```powershell
# Backup config.toml
Copy-Item "C:\Program Files\LANDashboard\config.toml" `
    "C:\Backups\PreUpgrade\config.toml.backup"

# Backup environment variables
[System.Environment]::GetEnvironmentVariables("Machine") | 
    Where-Object {$_.Name -like "LAN_*"} | 
    Export-Csv "C:\Backups\PreUpgrade\environment.csv"
```

---

#### 5. Document Current State

**Record:**
- Current version number
- Service status (running/stopped)
- Recent user activity (check audit log)
- Current disk space
- Current database sizes
- Any custom configurations

**Commands:**
```powershell
# Check current version
Get-Content "C:\Program Files\LANDashboard\VERSION.txt"

# Check service status
Get-Service LANDashboard | Select-Object Status, StartType

# Check disk space
Get-PSDrive C | Select-Object Used, Free

# Check database sizes
Get-ChildItem "C:\ProgramData\LANDashboard\.private\*.db" | 
    Select-Object Name, Length, LastWriteTime
```

---

#### 6. Plan Maintenance Window

**Considerations:**
- Upgrade duration: 10-30 minutes (depends on version)
- User impact: System unavailable during upgrade
- Best time: Off-peak hours (evening/weekend)
- Communication: Notify users 24-48 hours in advance

**Sample Notification:**
```
Subject: LAN Dashboard Maintenance - [Date] [Time]

The LAN Dashboard system will be unavailable for maintenance on:
Date: Sunday, January 15, 2027
Time: 6:00 PM - 7:00 PM
Duration: Approximately 30 minutes

Reason: System upgrade to version X.Y.Z

During this time:
- Dashboard will be inaccessible
- Reports cannot be generated
- Please save any work before 6:00 PM

We apologize for any inconvenience.
IT Support Team
```

---

#### 7. Test on Non-Production (Recommended)

**If you have a test/development environment:**
1. Clone production environment
2. Perform upgrade on test environment
3. Test all functionality
4. Document any issues
5. Adjust upgrade procedure if needed
6. Proceed with production upgrade

---

## Upgrade Procedures

### Method 1: Automated Update Script (Recommended)

**Prerequisites:**
- Update package downloaded and extracted
- Administrator privileges
- Backup completed

**Steps:**

```powershell
# 1. Extract update package
Expand-Archive -Path "lan-dashboard-v1.1.0-update.zip" `
    -DestinationPath "C:\Temp\LANDashboard-Update"

# 2. Review update script
Get-Content "C:\Temp\LANDashboard-Update\update.ps1"

# 3. Run update script
cd "C:\Temp\LANDashboard-Update"
.\update.ps1

# Script automatically:
# - Validates current version
# - Stops service
# - Backs up current installation
# - Copies new files
# - Runs migration scripts (if needed)
# - Updates configuration (if needed)
# - Starts service
# - Verifies startup

# 4. Verify completion
Get-Content "C:\Program Files\LANDashboard\VERSION.txt"
Get-Service LANDashboard
```

**Update Script Output:**
```
LAN Dashboard Update Script v1.0
=================================

Current Version: 1.0.0
Target Version: 1.1.0
Update Type: Minor (safe upgrade)

Pre-Upgrade Checks:
[OK] Service found and running
[OK] Backup created: backup-2026-12-11-180000.lanbackup
[OK] Configuration file valid
[OK] Disk space sufficient (5.2 GB free)

Stopping service...
[OK] Service stopped

Backing up current installation...
[OK] Backup created: C:\Program Files\LANDashboard.v1.0.0.backup

Installing update...
[OK] Backend updated
[OK] Frontend updated
[OK] Service configuration preserved
[OK] Configuration file preserved

Running migrations...
[SKIP] No migrations required for this version

Starting service...
[OK] Service started

Verifying installation...
[OK] Service is running
[OK] Version: 1.1.0
[OK] Health check passed

Update completed successfully!

Next Steps:
1. Test login and reports
2. Review logs for errors
3. Notify users system is available
```

---

### Method 2: Manual Update

**Use when:**
- Automated script not available
- Custom installation paths
- Troubleshooting script issues

**Steps:**

#### Step 1: Stop Service
```powershell
Stop-Service LANDashboard

# Verify stopped
Get-Service LANDashboard
# Should show Status: Stopped
```

#### Step 2: Backup Current Installation
```powershell
# Backup entire application directory
Copy-Item "C:\Program Files\LANDashboard" `
    "C:\Program Files\LANDashboard.backup" -Recurse

# Record current version
$currentVersion = Get-Content "C:\Program Files\LANDashboard\VERSION.txt"
Write-Host "Current version: $currentVersion"
```

#### Step 3: Extract New Version
```powershell
# Extract to temporary location
Expand-Archive -Path "lan-dashboard-v1.1.0.zip" `
    -DestinationPath "C:\Temp\LANDashboard-v1.1.0"
```

#### Step 4: Replace Files
```powershell
# Replace backend executable
Copy-Item "C:\Temp\LANDashboard-v1.1.0\backend.exe" `
    "C:\Program Files\LANDashboard\backend.exe" -Force

# Replace frontend
Remove-Item "C:\Program Files\LANDashboard\frontend\dist" -Recurse -Force
Copy-Item "C:\Temp\LANDashboard-v1.1.0\frontend\dist" `
    "C:\Program Files\LANDashboard\frontend\dist" -Recurse

# DO NOT replace:
# - config.toml (preserve configuration)
# - service\ directory (preserve service config)
# - .private\ directory (preserve data)
```

#### Step 5: Update Configuration (if needed)
```powershell
# Check if config.toml needs updates
Get-Content "C:\Temp\LANDashboard-v1.1.0\config.production.toml"

# If new settings added, merge manually:
# 1. Open current config.toml
# 2. Add new settings from template
# 3. Keep existing values
```

#### Step 6: Run Migrations (if required)
```powershell
# Check if migration scripts included
Get-ChildItem "C:\Temp\LANDashboard-v1.1.0\migrations"

# Run migration scripts in order
.\migrate-1.0-to-1.1.ps1
```

#### Step 7: Start Service
```powershell
Start-Service LANDashboard

# Monitor startup
Get-Content "C:\ProgramData\LANDashboard\logs\lan-dashboard.log" `
    -Wait -Tail 20
```

#### Step 8: Verify Version
```powershell
# Check version file
Get-Content "C:\Program Files\LANDashboard\VERSION.txt"

# Check service status
Get-Service LANDashboard

# Test web interface
Invoke-WebRequest http://localhost:8000/api/health
```

---

## Database Migrations

### Understanding Migrations

**What are migrations?**
- Scripts that update database schema
- Required for major version upgrades
- Preserve existing data
- Add new tables/columns
- Modify existing structures

**When are they required?**
- Major version upgrades (1.x → 2.x)
- Some minor upgrades (if schema changes)
- Never for patch upgrades

---

### Migration Process

**Automatic Migrations:**
```powershell
# Update script runs migrations automatically
.\update.ps1

# Or run migrations manually:
cd "C:\Program Files\LANDashboard"
.\backend.exe --migrate
```

**Migration Script Output:**
```
Database Migration Tool
=======================

Detecting databases...
[OK] accounts.db (version 1)
[OK] audit.db (version 1)
[OK] supervision.db (version 1)
[OK] outreach.db (version 1)

Planned migrations:
- accounts.db: v1 → v2 (add role_permissions table)
- audit.db: v1 → v2 (add event_metadata column)

Apply migrations? (y/n): y

Applying migrations...
[OK] accounts.db migrated to v2
[OK] audit.db migrated to v2
[SKIP] supervision.db already at target version
[SKIP] outreach.db already at target version

Migration completed successfully!
All databases at version 2.
```

---

### Manual Migration (Troubleshooting)

**If automatic migration fails:**

```powershell
# 1. Stop service
Stop-Service LANDashboard

# 2. Backup databases
Copy-Item "C:\ProgramData\LANDashboard\.private\accounts.db" `
    "C:\ProgramData\LANDashboard\.private\accounts.db.pre-migration"

# 3. Run migration SQL manually
sqlite3 "C:\ProgramData\LANDashboard\.private\accounts.db" < migration-v1-to-v2.sql

# 4. Verify migration
sqlite3 "C:\ProgramData\LANDashboard\.private\accounts.db" ".schema"

# 5. Start service
Start-Service LANDashboard
```

---

## Rollback Procedures

### When to Rollback

**Rollback if:**
- Service won't start after upgrade
- Critical functionality broken
- Data corruption detected
- Performance severely degraded

**Don't rollback for:**
- Minor cosmetic issues
- Non-critical feature problems
- Configuration errors (fix instead)

---

### Rollback Steps

#### Quick Rollback (No Database Changes)

```powershell
# 1. Stop service
Stop-Service LANDashboard

# 2. Remove new version
Remove-Item "C:\Program Files\LANDashboard" -Recurse -Force

# 3. Restore backup
Copy-Item "C:\Program Files\LANDashboard.backup" `
    "C:\Program Files\LANDashboard" -Recurse

# 4. Start service
Start-Service LANDashboard

# 5. Verify
Get-Content "C:\Program Files\LANDashboard\VERSION.txt"
Get-Service LANDashboard
```

**Duration:** 5 minutes  
**Data Loss:** None (if no changes made after upgrade)

---

#### Full Rollback (With Database Restore)

⚠️ **WARNING:** Loses all changes made after upgrade

```powershell
# 1. Stop service
Stop-Service LANDashboard

# 2. Restore application files
Remove-Item "C:\Program Files\LANDashboard" -Recurse -Force
Copy-Item "C:\Program Files\LANDashboard.backup" `
    "C:\Program Files\LANDashboard" -Recurse

# 3. Restore databases via web interface:
# - Start service (with old version)
Start-Service LANDashboard

# - Open browser: http://localhost:8000
# - Login as admin
# - Navigate to Backup section
# - Select pre-upgrade backup
# - Click Restore
# - Enter backup password
# - Wait for completion

# 4. Verify rollback
Get-Content "C:\Program Files\LANDashboard\VERSION.txt"
# Should show original version

# Test all functionality
```

**Duration:** 15-20 minutes  
**Data Loss:** All changes after upgrade time

---

### Partial Rollback (Backend Only)

**Use when:** Frontend works but backend fails

```powershell
# Stop service
Stop-Service LANDashboard

# Restore only backend executable
Copy-Item "C:\Program Files\LANDashboard.backup\backend.exe" `
    "C:\Program Files\LANDashboard\backend.exe" -Force

# Start service
Start-Service LANDashboard
```

---

## Testing After Upgrade

### Immediate Tests (Critical)

**Run immediately after upgrade:**

#### 1. Service Status
```powershell
# Verify service is running
Get-Service LANDashboard | Select-Object Status, StartType
# Expected: Status=Running, StartType=Automatic
```

#### 2. Web Interface
```powershell
# Test health endpoint
Invoke-WebRequest http://localhost:8000/api/health
# Expected: HTTP 200 OK
```

#### 3. Login Test
- Open browser: `http://localhost:8000`
- Login with admin credentials
- Verify successful login

#### 4. Data Source Status
- Check data source indicators (top of page)
- Should show "MIS: Loaded" and "LMIS: Loaded"
- If not, check database connections

#### 5. Report Generation
- Navigate to each report tab:
  - Clinical KPIs
  - Logistics
  - Cross-Checks
  - SOH
  - Targets
- Verify data loads within 3 seconds
- Check for errors in browser console (F12)

---

### Extended Tests (Within 24 Hours)

#### 6. Backup System
```powershell
# Create manual backup
# Via UI: Backup section → Backup Now

# Verify backup created
Get-ChildItem "C:\ProgramData\LANDashboard\.private\backups" | 
    Sort-Object LastWriteTime -Descending | 
    Select-Object -First 1

# Check file size > 0
```

#### 7. User Management
- Create test user
- Login as test user
- Verify permissions correct
- Delete test user

#### 8. Audit Log
- Navigate to Audit Log (admin)
- Verify events are being logged
- Check for upgrade-related entries

#### 9. Document Upload/Download
- Upload test document
- Download test document
- Delete test document

#### 10. Mobile Integration (if used)
- Test device enrollment
- Test sync operation
- Verify data appears in Outreach Reports

---

### Performance Tests

```powershell
# Measure report generation time
Measure-Command {
    Invoke-WebRequest http://localhost:8000/api/data?period=M06&year=2026
}
# Expected: < 2 seconds

# Check memory usage
Get-Process backend | Select-Object WS
# Expected: < 200 MB

# Check disk I/O
Get-Counter '\PhysicalDisk(*)\Avg. Disk Queue Length'
# Expected: < 2
```

---

### Regression Testing

**Test previously working features:**
- [ ] User login and logout
- [ ] Report filters and search
- [ ] Export to Excel/PDF
- [ ] Print layouts
- [ ] Data refresh
- [ ] Session timeout
- [ ] Permission enforcement

---

## Troubleshooting Upgrades

### Issue: Service Won't Start After Upgrade

**Diagnosis:**
```powershell
# Check Event Viewer
Get-EventLog -LogName Application -Source LANDashboard -Newest 10

# Check application logs
Get-Content "C:\ProgramData\LANDashboard\logs\lan-dashboard.log" -Tail 50

# Try running backend manually
cd "C:\Program Files\LANDashboard"
.\backend.exe
# Watch for errors
```

**Solutions:**
1. Check configuration file syntax
2. Verify environment variables preserved
3. Check file permissions
4. Rollback if unresolvable

---

### Issue: Configuration Errors

**Symptoms:**
- "Invalid configuration" error
- Service stops immediately

**Solutions:**
```powershell
# Restore config from backup
Copy-Item "C:\Backups\PreUpgrade\config.toml.backup" `
    "C:\Program Files\LANDashboard\config.toml" -Force

# Or merge new settings manually
# Compare old and new config templates
```

---

### Issue: Database Migration Fails

**Symptoms:**
- Migration script errors
- Database corruption
- Missing tables/columns

**Solutions:**
```powershell
# Restore databases from backup
# Stop service
Stop-Service LANDashboard

# Remove corrupted databases
Remove-Item "C:\ProgramData\LANDashboard\.private\*.db"

# Start service and restore via UI
Start-Service LANDashboard

# Navigate to Backup → Restore
# Select pre-upgrade backup
```

---

### Issue: "Version Mismatch" Error

**Symptoms:**
- Error: "Frontend version X does not match backend version Y"

**Solutions:**
```powershell
# Ensure both frontend and backend updated
# Re-extract update package
Expand-Archive -Path "lan-dashboard-v1.1.0.zip" `
    -DestinationPath "C:\Temp\Update" -Force

# Replace both components
Stop-Service LANDashboard

Copy-Item "C:\Temp\Update\backend.exe" `
    "C:\Program Files\LANDashboard\backend.exe" -Force

Remove-Item "C:\Program Files\LANDashboard\frontend\dist" -Recurse
Copy-Item "C:\Temp\Update\frontend\dist" `
    "C:\Program Files\LANDashboard\frontend\dist" -Recurse

Start-Service LANDashboard
```

---

## Upgrade Best Practices

### Planning

1. **Read release notes thoroughly**
2. **Test on non-production first**
3. **Schedule during low-usage periods**
4. **Notify users 24-48 hours in advance**
5. **Document current state**
6. **Prepare rollback plan**

### Execution

1. **Follow documented procedures exactly**
2. **Don't skip backup step**
3. **Monitor logs during upgrade**
4. **Test immediately after completion**
5. **Keep backup available for 7 days**
6. **Document any issues encountered**

### Communication

1. **Send advance notification**
2. **Provide estimated duration**
3. **Notify when upgrade starts**
4. **Notify when system available**
5. **Report any known issues**

---

## Version-Specific Notes

### Upgrading to 1.1.0 (Future)

**New Features:**
- Enhanced reporting features
- Performance improvements

**Breaking Changes:** None

**Migration:** Not required

**Special Instructions:** None

---

### Upgrading to 2.0.0 (Future)

**New Features:**
- Major UI redesign
- New API endpoints

**Breaking Changes:**
- Configuration file format changed
- Database schema updated

**Migration:** Required (automatic)

**Special Instructions:**
- Cannot rollback after migration
- Must upgrade to 1.9.x first if coming from 1.0.x
- Review new configuration template

---

## See Also

- [CONFIGURATION_REFERENCE.md](CONFIGURATION_REFERENCE.md) - Configuration options
- [ADMINISTRATOR_MANUAL.md](ADMINISTRATOR_MANUAL.md) - Daily operations
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Common issues
- [SYSTEM_REQUIREMENTS.md](SYSTEM_REQUIREMENTS.md) - System requirements

---

**Last Updated:** December 11, 2026  
**Review:** Before each major version release
